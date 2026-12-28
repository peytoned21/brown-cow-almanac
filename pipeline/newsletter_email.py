"""Render a league newsletter issue as an email: HTML, plain text, win-chance charts and a phone-width preview.

Usage: python3 pipeline/newsletter_email.py LEAGUE_CONFIG ISSUE_JSON OUT_DIR [--no-preview] [--live LIVE_JSON]

A "pregame" edition (mid-week, games still to play) needs --live: its charts and title odds come from the live snapshot.

Writes into OUT_DIR:
  email.html        the email (Gmail-safe: tables, inline styles, bgcolor attributes; images as cid:att0, cid:att1, ...)
  plain.txt         the plain-text version
  chart*.png        one win-chance chart per "chart" in the issue (from the game-day replay)
  attachments.json  {"subject", "preheader", "attachments": [{"filename", "cid", "path"}]} in cid order
  preview.png       390 px wide, how it looks on a phone (needs playwright; skipped with --no-preview)

The words come from the issue (see pipeline/NEWSLETTER.md); every number in the race table comes from the fact sheet.
"""
import datetime, html, json, os, re, subprocess, sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo('America/New_York')
PALETTE = ['#c4622b', '#23508f', '#2e7d62', '#c79a2a', '#8f5b31', '#2a8ea0', '#4a4bab', '#c25d74', '#6f7a2a', '#5f8fd0', '#b2392c', '#5d6873']
INK, SOFT, RULE, WHITE, CREAM, BRASS = '#2b2118', '#7a6a5c', '#e3d8c8', '#ffffff', '#fbf6ec', '#9a6b12'
SERIF = "font-family:Georgia,'Times New Roman',serif;"
SANS = 'font-family:Helvetica,Arial,sans-serif;'


def esc(t):
    return html.escape(str(t if t is not None else ''), quote=False)


def rich(t):
    return re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', esc(t))


def plain(t):
    return re.sub(r'\*\*(.+?)\*\*', r'\1', str(t or ''))


# ------------------------------------------------------------------ charts
def chart_png(game, follow, D, path, theme):
    """Win chance of `follow` through the game, gaps over 45 minutes squeezed so Sunday isn't a sliver."""
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager as fm
    for f in fm.findSystemFonts():
        if os.path.basename(f).startswith('Inter-') and f.endswith(('Regular.otf', 'SemiBold.otf', 'Bold.otf')): fm.fontManager.addfont(f)
    fam = 'Inter' if any(x.name == 'Inter' for x in fm.fontManager.ttflist) else 'DejaVu Sans'
    plt.rcParams.update({'font.family': fam, 'font.size': 13})
    keys = [m['key'] for m in D['managers']]; MK = {m['key']: m for m in D['managers']}
    other = game['ak'] if follow == game['hk'] else game['hk']
    col = lambda k: PALETTE[keys.index(k) % len(PALETTE)]
    pts = [x for x in game['hist'] if x[2] != 'p']
    if len(pts) < 2: return None
    sgn = (lambda p: p) if follow == game['hk'] else (lambda p: 1 - p)
    xs, ys, x, labels, prev = [], [], 0.0, [], None
    for t, p, *_ in pts:
        if prev is not None:
            x += min(t - prev, 45)
        d = datetime.datetime.fromtimestamp(t * 60, ET)
        lab = d.strftime('%a')
        if not labels or labels[-1][1] != lab: labels.append((x, lab))
        xs.append(x); ys.append(sgn(p) * 100); prev = t
    fig, ax = plt.subplots(figsize=(5.52, 2.6), dpi=200)
    fig.patch.set_facecolor(WHITE); ax.set_facecolor(WHITE)
    ax.fill_between(xs, ys, 50, where=[y >= 50 for y in ys], step='post', color=theme, alpha=.18, linewidth=0)
    ax.fill_between(xs, ys, 50, where=[y < 50 for y in ys], step='post', color='#b2392c', alpha=.14, linewidth=0)
    ax.step(xs, ys, where='post', color=INK, linewidth=1.8)
    ax.axhline(50, color=RULE, linewidth=1, linestyle=(0, (3, 3)))
    won = game['win'] == follow; open_ = game['win'] is None
    i = (min if won else max)(range(len(ys)), key=lambda j: ys[j])
    t_i = datetime.datetime.fromtimestamp(pts[i][0] * 60, ET)
    note = f"{round(ys[i])}% · {t_i.strftime('%a ')}{t_i.strftime('%I:%M%p').lstrip('0').lower()}"
    ax.scatter([xs[i]], [ys[i]], s=46, color=theme, zorder=5, edgecolor=WHITE, linewidth=1.5)
    box = dict(boxstyle='round,pad=0.3', fc=WHITE, ec=RULE, lw=.8)
    if open_:   # both labels sit in the empty space under the line
        ax.plot([xs[i], xs[i]], [20, ys[i]], color=theme, lw=1, alpha=.45, zorder=2)
        left = xs[i] / max(xs[-1], 1) < .4
        ax.text(xs[i], 13, 'Peak ' + note, ha='center' if left else 'right', va='center', fontsize=11, fontweight='bold', color=theme, zorder=6, bbox=box)
    else:
        ax.annotate(note, (xs[i], ys[i]), xytext=(0, 12 if ys[i] < 50 else -20), textcoords='offset points',
                    ha='center' if 0.12 < xs[i] / max(xs[-1], 1) < .88 else ('left' if xs[i] / max(xs[-1], 1) <= .12 else 'right'),
                    fontsize=11, fontweight='bold', color=theme, zorder=6, bbox=box)
    if open_:
        ax.scatter([xs[-1]], [ys[-1]], s=60, color='#9a6b12', zorder=7, edgecolor=WHITE, linewidth=1.5, clip_on=False)
        ax.text(xs[-1], 13, f'Now {round(ys[-1])}%', ha='right', va='center', fontsize=11, fontweight='bold', color='#9a6b12', zorder=7, bbox=box)
    ax.set_ylim(0, 100); ax.set_xlim(0, xs[-1])
    ax.set_yticks([0, 50, 100]); ax.set_yticklabels(['0%', '50%', '100%'], color=SOFT, fontsize=10)
    keep = []
    for p_, l_ in labels:
        if p_ < xs[-1] * .93 and (not keep or p_ - keep[-1][0] > xs[-1] * .09): keep.append((p_, l_))
    labels = keep
    ax.set_xticks([p for p, _ in labels]); ax.set_xticklabels([l for _, l in labels], color=SOFT, fontsize=10, ha='left')
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(length=0)
    ax.text(0, 103, f"{MK[follow]['short']}'s win chance", color=INK, fontsize=12, fontweight='bold', va='bottom', transform=ax.transData)
    sc = game['hs'] if follow == game['hk'] else game['as_']; so = game['as_'] if follow == game['hk'] else game['hs']
    ax.text(xs[-1], 103, f"{'Now' if open_ else 'Won' if won else 'Lost'} {sc:.1f}–{so:.1f} vs {MK[other]['short']}", color=SOFT, fontsize=10.5, ha='right', va='bottom')
    fig.tight_layout(pad=.6)
    fig.savefig(path, facecolor=WHITE); plt.close(fig)
    return path


# ------------------------------------------------------------------ HTML pieces
def row(inner, pad='22px 24px 6px', bg=WHITE):
    return f'<tr><td bgcolor="{bg}" style="background-color:{bg};padding:{pad}">{inner}</td></tr>'


def label(t, c):
    return f'<div style="{SANS}font-size:11px;letter-spacing:2px;color:{c};font-weight:bold;padding-bottom:8px">{esc(t).upper()}</div>'


def head(word, theme):
    return (f'<table width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-bottom:10px"><tr><td style="padding:4px 0 8px;'
            f'border-bottom:2px solid {theme};{SANS}font-size:12px;letter-spacing:2.5px;color:{theme};font-weight:bold">{esc(word).upper()}</td></tr></table>')


def para(t):
    return f'<p style="{SERIF}font-size:17px;line-height:27px;color:{INK};margin:0 0 16px 0">{rich(t)}</p>'


def img(cid, alt, cap):
    c = f'<div style="{SANS}font-size:13px;line-height:19px;color:{SOFT};padding:8px 2px 0">{esc(cap)}</div>' if cap else ''
    return (f'<div style="margin:4px 0 18px"><img src="cid:{cid}" width="552" alt="{html.escape(alt)}" '
            f'style="display:block;width:100%;max-width:552px;height:auto;border:0;border-radius:8px">{c}</div>')


def race(F, theme):
    odds = F.get('playoffOdds') or []
    if not odds: return '', []
    po_open = any(0 < o['playoffOdds'] < 1 for o in odds)
    alive = [o for o in odds if o['titleOdds'] > 0 or o['playoffOdds'] > 0]
    out = [o for o in odds if o not in alive]
    alive.sort(key=lambda o: (-o['titleOdds'], -o['playoffOdds']))
    th = f'{SANS}font-size:10px;letter-spacing:1.5px;color:{SOFT};font-weight:bold;padding:0 0 6px;text-align:'
    td = f'{SANS}font-size:15px;color:{INK};padding:9px 0;border-top:1px solid {RULE};'
    rows = [f'<tr><td style="{th}left">MANAGER</td><td style="{th}right">RECORD</td>'
            + (f'<td style="{th}right">PLAYOFFS</td>' if po_open else '') + f'<td style="{th}right">TITLE</td></tr>']
    txt = []
    for o in alive:
        ch = ''
        if po_open and o.get('playoffOddsLastWeek') is not None:
            d = round((o['playoffOdds'] - o['playoffOddsLastWeek']) * 100)
            if d: ch = f' <span style="color:{"#2f6b3a" if d > 0 else "#a3322a"};font-size:12px">{"▲" if d > 0 else "▼"}{abs(d)}</span>'
        pcell = ('IN' if o['playoffOdds'] >= 1 else f"{round(o['playoffOdds'] * 100)}%") if po_open else ''
        rows.append(f'<tr><td style="{td}text-align:left"><b>{esc(o["manager"])}</b><br><span style="color:{SOFT};font-size:12px">{esc(o["team"])}</span></td>'
                    f'<td style="{td}text-align:right">{esc(o["record"])}</td>'
                    + (f'<td style="{td}text-align:right">{pcell}{ch}</td>' if po_open else '')
                    + f'<td style="{td}text-align:right;font-weight:bold;color:{theme}">{round(o["titleOdds"] * 100)}%</td></tr>')
        if o.get('titleOddsBefore') is not None:
            d = round(o['titleOdds'] * 100) - round(o['titleOddsBefore'] * 100)
            if d: rows[-1] = rows[-1].replace('%</td></tr>', f'% <span style="color:{"#2f6b3a" if d > 0 else "#a3322a"};font-size:12px">{"▲" if d > 0 else "▼"}{abs(d)}</span></td></tr>')
        txt.append(f"{o['manager']} ({o['record']}): " + (f'playoffs {pcell}, ' if po_open else '') + f"title {round(o['titleOdds'] * 100)}%")
    body = f'<table width="100%" cellpadding="0" cellspacing="0" border="0">{"".join(rows)}</table>'
    if out:
        body += f'<div style="{SANS}font-size:13px;line-height:19px;color:{SOFT};padding-top:10px">Out: {esc(", ".join(o["manager"] for o in out))}</div>'
        txt.append('Out: ' + ', '.join(o['manager'] for o in out))
    note = 'Chance to make the playoffs and to win the title, from the site\'s simulations.' if po_open else 'Chance to win the title, from the site\'s simulations.'
    if any(o.get('titleOddsBefore') is not None for o in odds): note = 'Chance to win the title going into tonight, and the change since the semifinals began.'
    return head('The race', theme) + f'<div style="{SANS}font-size:13px;color:{SOFT};padding-bottom:6px">{note}</div>' + body, txt


def table(t, theme):
    if not t: return ''
    al = lambda i: 'left' if i == 0 else 'right'
    h = ''.join(f'<td style="{SANS}font-size:10px;letter-spacing:1.2px;color:{SOFT};font-weight:bold;padding:0 0 6px {0 if i == 0 else 8}px;text-align:{al(i)}">{esc(c).upper()}</td>' for i, c in enumerate(t['cols']))
    b = ''.join('<tr>' + ''.join(f'<td valign="top" style="{SANS}font-size:14px;line-height:20px;color:{INK};padding:8px 0 8px {0 if i == 0 else 8}px;border-top:1px solid {RULE};text-align:{al(i)}">{rich(c)}</td>'
                                 for i, c in enumerate(r)) + '</tr>' for r in t['rows'])
    return f'<table width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 18px"><tr>{h}</tr>{b}</table>'


def main():
    cfg_path, issue_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(out, exist_ok=True)
    CFG = json.load(open(cfg_path)); I = json.load(open(issue_path))
    site_dir = os.path.join(ROOT, CFG['site']['dir'])
    D = json.load(open(os.path.join(site_dir, 'data.json')))
    F = json.loads(subprocess.run([sys.executable, os.path.join(ROOT, 'pipeline', 'newsletter_facts.py'), cfg_path],
                                  capture_output=True, text=True, check=True).stdout)
    theme, paper = CFG['site']['theme'], CFG['page'].get('paperName', 'The Weekly')
    bg = CFG['site'].get('bg', '#f3ecdc')
    by_short = {m['short']: m['key'] for m in D['managers']}
    url = f"{CFG['site']['url']}#news-{I['y']}-{I['wk']}{'-' + I['edition'] if I.get('edition') else ''}"

    # replay for charts
    games = []
    try:
        ri = next(x for x in json.load(open(os.path.join(site_dir, 'replays', 'index.json'))) if x['y'] == I['y'] and x['wk'] == I['wk'])
        games = json.load(open(os.path.join(site_dir, 'replays', ri['file'])))['games']
    except (StopIteration, OSError, ValueError):
        pass
    if I.get('edition') == 'pregame':
        L = json.load(open(sys.argv[sys.argv.index('--live') + 1])); key = {t['tid']: t['key'] for t in D['live']['machine']['teams']}
        games = [dict(g, hk=key[g['h']], ak=key[g['a']], win=None) for g in L['games']]
        short = {m['key']: m['short'] for m in D['managers']}; now = {short[key[o['tid']]]: o for o in L['odds']}
        for o in F['playoffOdds']:
            if o['manager'] in now: o['titleOdds'], o['titleOddsBefore'] = now[o['manager']]['title'], now[o['manager']]['title0']
    atts = []
    def chart_for(c):
        if not c or not games: return ''
        a, b = (by_short.get(n) for n in c['game'])
        g = next((g for g in games if {g['hk'], g['ak']} == {a, b}), None)
        if not g: return ''
        n = len(atts); p = os.path.join(out, f'chart{n}.png')
        if not chart_png(g, a, D, p, theme): return ''
        atts.append(dict(filename=f'chart{n}.png', cid=f'att{n}', path=os.path.abspath(p)))
        return img(f'att{n}', f"{c['game'][0]}'s win chance against {c['game'][1]}", c.get('caption'))

    when = datetime.datetime.now(ET)
    kicker = f"{I['y']} · WEEK {I['wk']}{' ' + I['edition'].upper() if I.get('edition') else ''} · {when.strftime('%a, %b ').upper()}{when.day}"
    parts, txt = [], []
    # masthead
    parts.append(f'<tr><td align="center" bgcolor="{theme}" style="background-color:{theme};padding:26px 20px 22px;border-radius:16px 16px 0 0">'
                 f'<div style="{SERIF}font-size:26px;line-height:30px;color:#ffffff;font-weight:bold;letter-spacing:.5px">{esc(paper)}</div>'
                 f'<div style="{SANS}font-size:11px;letter-spacing:2.5px;color:#ffffff;opacity:.8;padding-top:8px">{esc(kicker)}</div></td></tr>')
    # headline, dek, tiles, bullets
    top = (f'<div style="{SERIF}font-size:29px;line-height:35px;color:{INK};font-weight:bold;margin:0 0 10px">{esc(I["title"])}</div>'
           f'<div style="{SERIF}font-size:17px;line-height:25px;color:{SOFT};font-style:italic;margin:0 0 18px">{rich(I["dek"])}</div>')
    tiles = I.get('tiles') or []
    if tiles:
        cells = ''.join(f'<td width="33%" align="center" valign="top" bgcolor="{CREAM}" style="background-color:{CREAM};border-radius:10px;padding:12px 4px">'
                        f'<div style="{SERIF}font-size:26px;line-height:30px;color:{theme};font-weight:bold">{esc(v)}</div>'
                        f'<div style="{SANS}font-size:10px;letter-spacing:1.5px;color:{SOFT};font-weight:bold;padding-top:4px">{esc(l).upper()}</div></td>'
                        + ('<td width="8" style="font-size:0">&nbsp;</td>' if i < len(tiles) - 1 else '') for i, (v, l) in enumerate(tiles))
        top += f'<table width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 18px"><tr>{cells}</tr></table>'
    if I.get('bullets'):
        top += ''.join(f'<table cellpadding="0" cellspacing="0" border="0" style="margin:0 0 10px"><tr><td valign="top" style="{SANS}font-size:16px;color:{theme};font-weight:bold;padding-right:10px">›</td>'
                       f'<td style="{SANS}font-size:15px;line-height:22px;color:{INK}">{rich(b)}</td></tr></table>' for b in I['bullets'])
    parts.append(row(top, '26px 24px 10px'))
    txt += [paper.upper() + ' · ' + kicker, '', I['title'], plain(I['dek']), '']
    txt += [f'{v} {l}' for v, l in tiles] + ([''] if tiles else [])
    txt += ['› ' + plain(b) for b in I.get('bullets') or []] + ['']
    # sections, with the heartbreak after the lead
    hb = I.get('heartbreak')
    for n, s in enumerate(I['sections']):
        inner = head(s['head'], theme) + ''.join(para(p) for p in s['body']) + table(s.get('table'), theme) + chart_for(s.get('chart'))
        parts.append(row(inner))
        txt += [s['head'].upper(), ''] + [plain(p) + '\n' for p in s['body']]
        if s.get('table'): txt += [' · '.join(plain(c) for c in r) for r in s['table']['rows']] + ['']
        if n == 0 and hb:
            box = (label('Heartbreak of the week · ' + hb['label'], BRASS) + f'<div style="{SERIF}font-size:16px;line-height:25px;color:{INK}">{rich(hb["text"])}</div>')
            ch = chart_for(hb.get('chart'))
            parts.append(row(f'<table width="100%" cellpadding="0" cellspacing="0" border="0"><tr><td bgcolor="{CREAM}" style="background-color:{CREAM};'
                             f'border-left:4px solid {BRASS};border-radius:0 10px 10px 0;padding:18px 20px">{box}{("<div style=padding-top:14px>" + ch + "</div>") if ch else ""}</td></tr></table>', '8px 24px 12px'))
            txt += ['HEARTBREAK OF THE WEEK: ' + hb['label'].upper(), '', plain(hb['text']), '']
    rh, rt = race(F, theme)
    if rh:
        parts.append(row(rh, '22px 24px 14px'))
        txt += ['THE RACE', ''] + rt + ['']
    parts.append(f'<tr><td align="center" bgcolor="{WHITE}" style="background-color:{WHITE};padding:14px 24px 22px">'
                 f'<a href="{html.escape(url)}" style="display:inline-block;background-color:{theme};color:#ffffff;{SANS}font-size:14px;font-weight:bold;'
                 f'letter-spacing:1px;text-decoration:none;padding:14px 26px;border-radius:8px">{'READ IT ON THE SITE' if I.get('edition') or not games else 'READ IT ON THE SITE, WITH REPLAYS'}</a></td></tr>')
    if I.get('signoff'):
        parts.append(row(f'<div style="{SERIF}font-size:16px;line-height:24px;color:{INK};font-style:italic">{rich(I["signoff"])}</div>', '0 24px 26px'))
        txt += [plain(I['signoff']), '']
    parts[-1] = parts[-1].replace('padding:0 24px 26px', 'padding:0 24px 26px;border-radius:0 0 16px 16px', 1)
    parts.append(f'<tr><td align="center" style="padding:16px 16px 8px;{SANS}font-size:12px;line-height:18px;color:{SOFT}">'
                 f'Written from the league\'s own numbers. {'League figures come from the almanac and ESPN; NFL notes are from this morning’s reports.' if I.get('edition') == 'pregame' else 'Every figure comes from the almanac.'}<br>'
                 f'<a href="{html.escape(CFG["site"]["url"])}" style="color:{SOFT}">{esc(CFG["site"]["url"].replace("https://", ""))}</a></td></tr>')
    txt += [f'Read it on the site: {url}']
    pre = esc(I.get('preheader', '')) + '&#847; ' * 60
    doc = (f'<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
           f'<meta name="color-scheme" content="light only"><title>{esc(I["subject"])}</title></head>'
           f'<body style="margin:0;padding:0;background-color:{bg}" bgcolor="{bg}">'
           f'<div style="display:none;max-height:0;overflow:hidden;mso-hide:all">{pre}</div>'
           f'<table width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="{bg}" style="background-color:{bg}"><tr><td align="center" style="padding:16px 8px">'
           f'<table width="600" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:600px">{"".join(parts)}</table></td></tr></table></body></html>')
    open(os.path.join(out, 'email.html'), 'w').write(doc)
    open(os.path.join(out, 'plain.txt'), 'w').write('\n'.join(txt).replace('\n\n\n', '\n\n'))
    json.dump(dict(subject=I['subject'], preheader=I.get('preheader', ''), attachments=atts), open(os.path.join(out, 'attachments.json'), 'w'), indent=1)
    print(f"Wrote {out}/email.html, plain.txt, {len(atts)} chart(s)")
    if '--no-preview' not in sys.argv:
        try:
            from playwright.sync_api import sync_playwright
            pv = doc
            for a in atts: pv = pv.replace(f'cid:{a["cid"]}', 'file://' + a['path'])
            pp = os.path.join(out, '_preview.html'); open(pp, 'w').write(pv)
            with sync_playwright() as p:
                b = p.chromium.launch(); pg = b.new_page(viewport={'width': 390, 'height': 800}, device_scale_factor=2)
                pg.goto('file://' + os.path.abspath(pp)); pg.wait_for_timeout(300)
                pg.screenshot(path=os.path.join(out, 'preview.png'), full_page=True); b.close()
            print(f'Wrote {out}/preview.png')
        except Exception as ex:  # preview is a check, not a requirement
            print(f'No preview: {ex}')


if __name__ == '__main__':
    main()
