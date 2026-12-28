"""Check a newsletter issue against the league's fact sheet, then save it to <league dir>/newsletter/.

Usage: python3 pipeline/newsletter_publish.py LEAGUE_CONFIG ISSUE_JSON [--check]
Exits non-zero, printing why, if the issue is malformed or uses a number the fact sheet doesn't contain.
With --check it only checks. Prints the GroupMe text when it saves.
"""
import json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(sys.argv[1])); issue = json.load(open(sys.argv[2]))
facts = json.loads(subprocess.run([sys.executable, os.path.join(ROOT, 'pipeline', 'newsletter_facts.py'), sys.argv[1]],
                                  capture_output=True, text=True, check=True).stdout)
if '--facts' in sys.argv:   # extra checked facts for a pregame: live scores, game logs
    facts['pregame'] = json.load(open(sys.argv[sys.argv.index('--facts') + 1]))
problems = []

# ---- shape
warns = []
over = bool(facts.get('seasonOver'))
for k, t in (('y', int), ('wk', int), ('title', str), ('dek', str), ('sections', list), ('groupme', str), ('subject', str), ('preheader', str)):
    if not isinstance(issue.get(k), t): problems.append(f'missing or wrong type: {k}')
if not over:
    if not (isinstance(issue.get('tiles'), list) and len(issue['tiles']) == 3 and all(isinstance(x, list) and len(x) == 2 and all(isinstance(v, str) for v in x) for x in issue['tiles'])):
        problems.append('tiles: exactly three ["value", "LABEL"] pairs (strings)')
    if not (isinstance(issue.get('bullets'), list) and len(issue['bullets']) == 3 and all(isinstance(b, str) for b in issue['bullets'])):
        problems.append('bullets: exactly three strings')
if not problems:
    want = facts.get('week', 0) + (1 if issue.get('edition') else 0)
    if issue.get('edition') not in (None, 'preview', 'pregame'): problems.append('edition can only be "preview" or "pregame"')
    if issue.get('edition') and not facts.get('playoffs'): problems.append('a preview or pregame needs a playoff round coming up')
    if not over and (issue['y'], issue['wk']) != (facts['season'], want):
        problems.append(f"issue is for {issue['y']} week {issue['wk']}, but should be {facts['season']} week {want}")
    if len(issue['title']) > 80: problems.append('title is over 80 characters')
    if len(issue['groupme']) > 700: problems.append('groupme teaser is over 700 characters')
    if not 1 <= len(issue['sections']) <= 7: problems.append('use 1–7 sections')
    for s in issue['sections']:
        tb = s.get('table')
        if tb is not None and not (isinstance(tb, dict) and isinstance(tb.get('cols'), list) and all(isinstance(r, list) and len(r) == len(tb['cols']) and all(isinstance(c, str) for c in r) for r in tb.get('rows') or [[]])):
            problems.append('table needs "cols" and "rows" of strings, the same width')
        if not isinstance(s.get('head'), str) or not isinstance(s.get('body'), list) or not all(isinstance(p, str) for p in s['body']):
            problems.append('each section needs "head" (text) and "body" (list of paragraphs)')
    words = sum(len(p.split()) for s in issue['sections'] for p in s.get('body', []))
    if words > 900: problems.append(f'{words} words; keep it under 900')
    elif words > 800: warns.append(f'{words} words of sections; aim for 450–800')
    sj = issue['subject'].strip()
    if not 3 <= len(sj.split()) <= 8 or len(sj) >= 50: problems.append(f'subject must be 3–8 words and under 50 characters: "{sj}"')
    if sj.lower() == issue['title'].strip().lower(): problems.append('subject must differ from the title')
    if re.match(r'(the )?(brown cow gazette|sunday sheet)', sj, re.I): problems.append('no paper name in the subject')
    if not issue['preheader'].startswith('Plus: ') or len(issue['preheader']) > 80: problems.append('preheader must start "Plus: " and stay under 80 characters')
    for t in issue.get('tiles') or []:
        if len(t[1]) > 16: problems.append(f'tile label over 16 characters: {t[1]}')
    hb = issue.get('heartbreak')
    if hb is not None and not (isinstance(hb, dict) and isinstance(hb.get('label'), str) and isinstance(hb.get('text'), str)):
        problems.append('heartbreak needs "label" and "text"')
    # charts: a pair of managers from one of this week's games, first name = whose win chance is drawn
    pairs = [set(a['chartKey']) for a in (facts.get('thisWeek') or {}).get('gameArcs', [])]
    if issue.get('edition') == 'pregame': pairs += [{g['a'], g['b']} for g in facts['playoffs']['matchups']]
    charts = [x.get('chart') for x in issue['sections'] + ([hb] if isinstance(hb, dict) else []) if x.get('chart')]
    if len(charts) > 2: problems.append('two charts per issue at most')
    for c in charts:
        g = c.get('game') if isinstance(c, dict) else None
        if not (isinstance(g, list) and len(g) == 2 and set(g) in pairs):
            problems.append(f'chart game {g} is not one of this week\'s games with a replay ({[sorted(p) for p in pairs]})')

# ---- numbers: every figure of 10+ or with decimals must come from the fact sheet
allowed = set()
def walk(v):
    if isinstance(v, bool): return
    if isinstance(v, (int, float)):
        for x in (v, abs(v)):
            allowed.update({f'{x:.0f}', f'{x:.1f}', f'{x:.2f}'})
            if 0 <= x <= 1: allowed.update({f'{x * 100:.0f}', f'{x * 100:.1f}'})
    elif isinstance(v, str):
        allowed.update(re.findall(r'\d+(?:\.\d+)?', v.replace(',', '')))
    elif isinstance(v, dict): [walk(x) for x in v.values()]
    elif isinstance(v, list): [walk(x) for x in v]
walk(facts)
for o in facts.get('playoffOdds', []):              # week-over-week change in playoff odds, in points
    if o.get('playoffOddsLastWeek') is not None:
        allowed.add(f"{abs(o['playoffOdds'] - o['playoffOddsLastWeek']) * 100:.0f}")
for g in facts.get('nextWeek', []):
    allowed.add(f"{(1 - g['homeWinChance']) * 100:.0f}"); allowed.add(f"{g['playoffOddsSwing'] * 100:.0f}")
hbt = issue.get('heartbreak') if isinstance(issue.get('heartbreak'), dict) else {}
parts = ([issue.get(k, '') for k in ('title', 'dek', 'groupme', 'subject', 'preheader', 'signoff')] + list(issue.get('bullets') or [])
         + [str(v) for t in (issue.get('tiles') or []) for v in t] + [hbt.get('label', ''), hbt.get('text', '')]
         + [p for s in issue.get('sections', []) for p in [s.get('head', '')] + s.get('body', []) + [(s.get('chart') or {}).get('caption', '')]
            + [c for r in (s.get('table') or {}).get('rows', []) for c in r]]
         + [(hbt.get('chart') or {}).get('caption', '')])
parts = [p for p in parts if isinstance(p, str)]
text = ' '.join(parts)
for n in re.findall(r'(?<![\w.])\d[\d,]*(?:\.\d+)?', text):
    n = n.replace(',', '')
    if ('.' in n or float(n) >= 10) and n not in allowed and n.rstrip('0').rstrip('.') not in allowed and not (1990 <= float(n) <= 2100):
        problems.append(f'number not in the fact sheet: {n}')

# ---- writing: dashes, stock phrases, machine tells, repeats from the last three issues
if '\u2014' in text: problems.append('em dash: use a period, comma or parentheses')
for m in re.finditer(r'.?\u2013.?', text):
    if not re.fullmatch(r'\d\u2013\d', m.group(0)): problems.append(f'en dash outside a number range: "{m.group(0)}"')
STOCK = ['statement win', 'when the dust settled', "anyone's game", 'buckle up', 'nail-biter', 'nailbiter', 'rollercoaster', 'roller coaster',
         'down to the wire', 'game of inches', 'edge of your seat', 'heart-stopping', 'thrilling', 'stunning', 'wild ride', 'fate had other plans',
         'cruel twist', 'the rest is history', 'masterclass', 'tale of two halves', 'on notice', 'smackdown', "it's worth noting", 'worth noting',
         'needless to say', 'at the end of the day', 'dive into', 'testament to', 'when all was said and done']
low = text.lower()
for ph in STOCK:
    if ph in low: problems.append(f'stock phrase: "{ph}"')
if text.count('!') > 2: problems.append('more than two exclamation points')
for m in re.finditer(r"\b(not|isn't|wasn't|aren't) (just |only |merely )?[\w' ]{1,30}?[,;] (but|it's|it was)\b", low):
    warns.append(f'"not X but Y" shape: "{m.group(0)}"')
if re.search(r'\b\w+, \w+,? and \w+\b', issue.get('title', '')): warns.append('headline reads like a group of three')
sents = [x.strip() for x in re.split(r'(?<=[.?])\s+', ' '.join(p for s in issue.get('sections', []) for p in s.get('body', []))) if x.strip()]
for a, b, c in zip(sents, sents[1:], sents[2:]):
    if a.split()[:1] == b.split()[:1] == c.split()[:1]: warns.append(f'three sentences in a row open with "{a.split()[0]}"')
idx_path = os.path.join(ROOT, CFG['site']['dir'], 'newsletter', 'index.json')
past = [x for x in (json.load(open(idx_path)) if os.path.exists(idx_path) else []) if (x['y'], x['wk'], x.get('edition')) != (issue.get('y'), issue.get('wk'), issue.get('edition'))][:3]
def grams(t, n=7):
    w = re.findall(r"[a-z0-9'%.]+", t.lower()); return {' '.join(w[i:i + n]) for i in range(len(w) - n + 1)}
mine = grams(text)
for x in past:
    try: old = json.load(open(os.path.join(ROOT, CFG['site']['dir'], 'newsletter', x['file'])))
    except (OSError, ValueError): continue
    ot = ' '.join([old.get('title', ''), old.get('dek', ''), old.get('subject', ''), old.get('signoff', '')] + list(old.get('bullets') or [])
                  + [p for s in old.get('sections', []) for p in s.get('body', [])] + [(old.get('heartbreak') or {}).get('text', '')])
    for g in sorted(mine & grams(ot))[:3]:
        if not re.fullmatch(r'[\d.% ]+', g): problems.append(f'repeats week {x["wk"]}: "{g}"')
    if old.get('subject') and old['subject'].strip().lower() == str(issue.get('subject', '')).strip().lower(): problems.append(f'same subject as week {x["wk"]}')
    if old.get('signoff') and old['signoff'] == issue.get('signoff'): problems.append(f'same signoff as week {x["wk"]}')

for w in dict.fromkeys(warns): print('WARN: ' + w)
if problems:
    print('Issue rejected:\n- ' + '\n- '.join(dict.fromkeys(problems))); sys.exit(1)
if '--check' in sys.argv:
    print('Issue OK.'); sys.exit()

out = os.path.join(ROOT, CFG['site']['dir'], 'newsletter'); os.makedirs(out, exist_ok=True)
name = f"{issue['y']}-w{issue['wk']:02d}{'-' + issue['edition'] if issue.get('edition') else ''}.json"
json.dump(issue, open(os.path.join(out, name), 'w'), indent=1, ensure_ascii=False)
# previews have their own list, so the weekly job and the GroupMe post never take one for that week's recap
ip = os.path.join(out, 'previews.json' if issue.get('edition') else 'index.json')
idx = json.load(open(ip)) if os.path.exists(ip) else []
idx = [x for x in idx if (x['y'], x['wk'], x.get('edition')) != (issue['y'], issue['wk'], issue.get('edition'))]
idx.insert(0, dict(y=issue['y'], wk=issue['wk'], title=issue['title'], dek=issue['dek'], subject=issue.get('subject'), file=name, **({'edition': issue['edition']} if issue.get('edition') else {})))
idx.sort(key=lambda x: (-x['y'], -x['wk'], bool(x.get('edition'))))
json.dump(idx, open(ip, 'w'), indent=1, ensure_ascii=False)
print(f'Saved {os.path.relpath(os.path.join(out, name), ROOT)}\n\nGroupMe:\n{issue["groupme"]}')
