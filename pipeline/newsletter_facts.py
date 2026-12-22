"""Fact sheet for the weekly newsletter: everything the writer may say, and nothing it may not.

Usage: python3 pipeline/newsletter_facts.py LEAGUE_CONFIG > facts.json
The newsletter is written from this file only (see pipeline/NEWSLETTER.md). Every number in an issue must appear here.
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(sys.argv[1]))
D = json.load(open(os.path.join(ROOT, CFG['site']['dir'], 'data.json')))
MK = {m['key']: m for m in D['managers']}
cur = D['meta'].get('cur')
if not cur:
    print(json.dumps({'league': CFG['name'], 'seasonOver': True, 'champion': next(r for r in D['seasons'][-1]['rows'] if r['rank'] == 1)}, indent=1))
    sys.exit()
y, wk = cur['y'], cur['week']
REG_WK = min(wk, D['live']['machine']['reg']) if D.get('live') else wk      # last regular-season week played
who = lambda k: MK[k]['short']
rec = D['recaps'].get(f'{y}-{wk}') or {}
S = next(s for s in D['seasons'] if s['y'] == y)
rows = {r['key']: r for r in S['rows']}

games = []
for hk, hs, ak, as_ in rec.get('games', []):
    w, l = (hk, ak) if hs > as_ else (ak, hk)
    games.append(dict(winner=who(w), winnerTeam=rows[w]['team'], winnerScore=max(hs, as_), loser=who(l), loserTeam=rows[l]['team'], loserScore=min(hs, as_),
                      margin=round(abs(hs - as_), 2), allTimeSeries=D['h2h'].get(w, {}).get(l)))
P = D['power'][-1]['rows'] if D['power'] else []
hist = D['live'].get('oddsHist', {}) if D.get('live') else {}
odds = []
for o in sorted(D.get('odds', []), key=lambda o: -o['po']):
    h = hist.get(o['key'], [])
    prev = next((x for x in reversed(h) if x[0] == wk - 1), None)
    odds.append(dict(manager=who(o['key']), team=o['team'], record=f"{o['w']}–{o['l']}", playoffOdds=o['po'], titleOdds=o['title'],
                     playoffOddsLastWeek=prev[1] if prev else None, status={'po': 'clinched a playoff spot', 'div': 'clinched the division', 'out': 'eliminated'}.get(o.get('status'))))
if wk > REG_WK:
    for o in odds: o.update(playoffOdds=1.0 if o['titleOdds'] > 0 else 0.0, playoffOddsLastWeek=None, status=None)
# what everyone else did in a playoff week, and every lineup (the game-day replay may be missing)
other_games = None
if wk > REG_WK:
    from lineup import optimal as _opt
    raw_ = json.load(open(os.path.join(ROOT, CFG['site']['dir'], 'raw', f'{y}.json'))); k_ = {r['tid']: r['key'] for r in P}; Pn = raw_['players']
    nm_ = lambda e: f"{Pn.get(str(e[0]), ['?'])[0]} {e[2]:g}"
    lu = {who(k_[t]): dict(score=round(sum(e[2] for e in en if e[1] not in (20, 21)), 2), bestLineup=round(max(_opt(en, raw_['settings']['slots']), sum(e[2] for e in en if e[1] not in (20, 21))), 2),
                           starters=[nm_(e) for e in sorted(en, key=lambda e: -e[2]) if e[1] not in (20, 21)], bench=[nm_(e) for e in sorted(en, key=lambda e: -e[2]) if e[1] in (20, 21)][:4])
          for t, full, en in raw_['weeks'].get(str(wk), []) if t in k_}
    con = [dict(home=who(k_[g[1]]), homeScore=g[2], away=who(k_[g[3]]), awayScore=g[4], bracket='winners consolation' if g[5].startswith('WINNERS') else "losers' ladder")
           for g in raw_['games'] if g[0] == wk and g[5] != 'WINNERS_BRACKET' and g[1] and g[3]]
    busy = {who(k_[t]) for g in raw_['games'] if g[0] == wk and g[3] for t in (g[1], g[3])}
    other_games = dict(consolation=con, onBye=[m for m in lu if m not in busy], lineups=lu)
pv = (D.get('live') or {}).get('preview') or {}
nxt = [dict(home=who(g['hk']), homeTeam=g['ht'], homeRecord=g['hrec'], away=who(g['ak']), awayTeam=g['at'], awayRecord=g['arec'],
            homeProjected=g['hp'], awayProjected=g['ap'], homeWinChance=g['hwin'], gameOfTheWeek=bool(g.get('gotw')),
            playoffOddsSwing=g['swing'], allTimeSeriesHomeFirst=g['h2h'],
            homeTopProjected=g.get('htop'), awayTopProjected=g.get('atop')) for g in pv.get('games', [])]
# the replay of this week (pipeline/replay_archive.py): the comeback and the plays that swung games most
comeback = None; swings = []; arcs = []
import datetime
from zoneinfo import ZoneInfo
def when(minute):
    d = datetime.datetime.fromtimestamp(minute * 60, ZoneInfo('America/New_York'))
    return d.strftime('%a ') + d.strftime('%I:%M%p').lstrip('0').lower()
rp_dir = os.path.join(ROOT, CFG['site']['dir'], 'replays')
try:
    ri = next((x for x in json.load(open(os.path.join(rp_dir, 'index.json'))) if x['y'] == y and x['wk'] == wk), None)
except (OSError, ValueError):
    ri = None
if ri:
    c = ri.get('comeback')
    if c and c['low'] < 0.35:
        comeback = dict(winner=who(c['winner']), loser=who(c['loser']), lowestWinChance=c['low'], when=c['when'])
    try:
        for g in json.load(open(os.path.join(rp_dir, ri['file'])))['games']:
            # the shape of each game: how close the loser came, how low the winner sank, how often the lead flipped
            live_ = [x for x in g.get('hist', []) if x[2] != 'p']
            if len(live_) >= 2:
                hw = g['win'] == g['hk']
                wp = [(x[0], x[1] if hw else 1 - x[1]) for x in live_]      # winner's win chance over the game
                lo = min(wp, key=lambda x: x[1]); hi = max(wp, key=lambda x: 1 - x[1])
                flips = sum(1 for a_, b_ in zip(wp, wp[1:]) if (a_[1] - .5) * (b_[1] - .5) < 0)
                mv = [m for m in g['moments'] if m[9]]
                best = max(mv, key=lambda m: (m[8] if m[1] == 'h' else -m[8]) * (1 if hw else -1), default=None)
                wk_, lk_ = (g['hk'], g['ak']) if hw else (g['ak'], g['hk'])
                arcs.append(dict(winner=who(wk_), loser=who(lk_), winnerScore=g['hs'] if hw else g['as_'], loserScore=g['as_'] if hw else g['hs'],
                                 winnerLowestWinChance=round(lo[1], 3), winnerLowestWhen=when(lo[0]),
                                 loserHighestWinChance=round(1 - hi[1], 3), loserHighestWhen=when(hi[0]),
                                 leadChanges=flips,
                                 bestPlayForWinner=dict(player=best[5], play=best[9], points=best[6], winChanceSwing=round(abs(best[8]), 2), when=when(best[0])) if best and abs(best[8]) >= 0.05 else None,
                                 chartKey=[who(g['hk']), who(g['ak'])]))
            for m in g['moments']:
                mine = m[8] if m[1] == 'h' else -m[8]
                if m[6] > 0 and mine >= 0.08 and m[9]:
                    swings.append(dict(player=m[5], manager=who(g['hk'] if m[1] == 'h' else g['ak']), play=m[9], points=m[6], winChanceSwing=round(mine, 2)))
    except (OSError, ValueError, KeyError):
        pass
    swings = sorted(swings, key=lambda x: -x['winChanceSwing'])[:4]
# ---- the season so far: bench points and draft-day prices (for the playoff preview; see NEWSLETTER.md)
W_ = D.get('wrapped', {}).get(str(y), {})
benchTable = sorted([dict(manager=who(k), leftOnBench=c['bench']['left'], perWeek=round(c['bench']['left'] / c['weeks'], 1), worstWeek=c['bench']['wk'],
                          worstWeekLeft=c['bench']['worst'], lossesBestLineupWouldHaveWon=c['bench']['cost'])
                     for k, c in W_.items() if c.get('bench')], key=lambda b: -b['leftOnBench'])
bought = [r for r in S.get('draft', []) if r.get('surp') is not None]
def buy(r):
    return dict(manager=who(r['key']), player=r['player'], pos=r['pos'], paid=r['bid'], worthInHindsight=r['fair'], surplus=r['surp'], points=round(r['pts'], 1), positionRank=r['posRank'])
draftPicks = dict(best=[buy(r) for r in sorted(bought, key=lambda r: (-r['surp'], -r['pts']))[:5]],
                  worst=[buy(r) for r in sorted(bought, key=lambda r: (r['surp'], r['pts']))[:5]],
                  byManager=[dict(manager=who(t['key']), spent=t['spent'], worthInHindsight=t['fair'], surplus=t['surp'])
                             for t in next((a['teams'] for a in (D.get('auction') or {}).get('years', []) if a['y'] == y), [])]) if bought else None

# ---- the bracket: the round about to be played, with ESPN projections
def playoffs():
    from math import erf
    from lineup import optimal
    try: raw = json.load(open(os.path.join(ROOT, CFG['site']['dir'], 'raw', f'{y}.json')))
    except (OSError, ValueError): return None
    up = raw.get('upcoming') or {}; mp = up.get('mp'); st = raw['settings']
    if not mp or mp <= st['reg'] or mp != wk + 1: return None
    espn = [(g[1], g[3]) for g in raw['games'] if g[0] == mp and g[5] == 'WINNERS_BRACKET' and g[1] and g[3]]
    if not espn: return None
    tid = {r['key']: r['tid'] for r in P}; key = {t: k for k, t in tid.items()}
    pairs, warning = espn, None
    if CFG.get('pointsWildcard') and mp == st['reg'] + 1 and st['po'] == 4:
        # ESPN fills the bracket by record; the league's last spot goes to the top scorer outside the top three
        sd = sorted(S['rows'], key=lambda r: (-r['w'], -r['pf'])); top, rest = sd[:3], sd[3:]
        seeds = [r['key'] for r in top] + [max(rest, key=lambda r: r['pf'])['key']]
        pairs = [(tid[seeds[0]], tid[seeds[3]]), (tid[seeds[1]], tid[seeds[2]])]
        a, b = {t for p in espn for t in p}, {t for p in pairs for t in p}
        if a != b: warning = (f"ESPN's bracket has {', '.join(who(key[t]) for t in a - b)} where the league's points spot puts {', '.join(who(key[t]) for t in b - a)}. "
                              'The commissioner has to change it on ESPN. Tell Peyton; do not print this in the issue.')
    P_ = raw['players']; proj, stars = {}, {}
    for t, ents in up['teams'].items():
        ok = [e for e in ents if e[4] not in ('OUT', 'INJURY_RESERVE', 'SUSPENSION')]
        proj[int(t)] = round(optimal([e[:4] for e in ok], st['slots']), 1)
        stars[int(t)] = [dict(player=P_.get(str(e[0]), ['?'])[0], projected=e[2], status=e[4]) for e in sorted(ok, key=lambda e: -e[2])[:4]]
    out = []
    for h, a in pairs:
        kh, ka = key[h], key[a]; met = []
        for g in raw['games']:
            if g[0] < mp and {g[1], g[3]} == {h, a}:
                hw = g[2] > g[4]; met.append(dict(week=g[0], winner=who(key[g[1] if hw else g[3]]), score=f"{max(g[2], g[4]):.1f}–{min(g[2], g[4]):.1f}"))
        out.append(dict(a=who(kh), b=who(ka), aRecord=f"{rows[kh]['w']}–{rows[kh]['l']}", bRecord=f"{rows[ka]['w']}–{rows[ka]['l']}",
                        aProjected=proj[h], bProjected=proj[a], aWinChance=round(.5 * (1 + erf((proj[h] - proj[a]) / (2 * D['live']['sd']))), 3),
                        bWinChance=round(.5 * (1 + erf((proj[a] - proj[h]) / (2 * D['live']['sd']))), 3),
                        metThisSeason=met,
                        pastPlayoffMeetings=[dict(season=r['y'], round=r['label'], winner=who(g[0] if g[1] > g[3] else g[2]), score=f"{max(g[1], g[3]):.1f}–{min(g[1], g[3]):.1f}")
                                             for r in D['recaps'].values() if r['po'] and r['y'] < y for g in r['games'] if {g[0], g[2]} == {kh, ka}], allTimeAWins=D['h2h'].get(kh, {}).get(ka, [0, 0, 0])[0], allTimeBWins=D['h2h'].get(kh, {}).get(ka, [0, 0, 0])[1],
                        **{f'{p}{k}': v for p, q in (('a', kh), ('b', ka)) for k, v in dict(PointsPerGame=round(rows[q]['pf'] / (rows[q]['w'] + rows[q]['l']), 1), TitleOdds=next((o['titleOdds'] for o in odds if o['manager'] == who(q)), None)).items()},
                        aTopProjected=stars[h], bTopProjected=stars[a]))
    for m, (h, a) in zip(out, pairs):          # the same win chance the site shows
        b = next((g for g in ((D['live'].get('bracket') or {}).get('games') or []) if {g['h'], g['a']} == {h, a}), None)
        if b: m['aWinChance'] = b['hwin'] if b['h'] == h else round(1 - b['hwin'], 3); m['bWinChance'] = round(1 - m['aWinChance'], 3)
    last = st['reg'] + (2 if st['po'] == 4 else 3)
    return dict(week=mp, round='Final' if mp == last else 'Semifinals' if mp == last - 1 else 'Quarterfinals', matchups=out, bracketWarning=warning,
                note='Projected = best possible lineup from ESPN projections. Win chance uses the same formula as the regular-season previews.')

facts = dict(
    playoffs=playoffs(), benchTable=benchTable, draftPicks=draftPicks,
    benchNote='Points between the lineup a manager started and the best lineup he could have started, added up over the season.',
    draftNote="worthInHindsight reprices this year's auction in order of points above a replacement starter; surplus is that minus the price paid.",
    league=CFG['name'], season=y, week=wk, weeksInRegularSeason=D['live']['machine']['reg'] if D.get('live') else None,
    playoffSpots=D['live']['machine']['po'] if D.get('live') else None,
    managers={who(k): dict(fullName=MK[k]['name'], team=rows[k]['team'] if k in rows else MK[k]['team'], titles=MK[k]['titles']) for k in rows},
    thisWeek=dict(results=games, recapLines=rec.get('lines', []), comebackOfTheWeek=comeback, biggestSwingPlays=swings,
                  gameArcs=sorted(arcs, key=lambda a: -a['loserHighestWinChance']),
                  gameArcsNote='From the game-day replay. loserHighestWinChance is the heartbreak (how close the loser came, and when); winnerLowestWinChance is the comeback. Times are Eastern.',
                  replayLink=f"{CFG['site']['url']}#s-{y}" if ri else None),
    standings=[dict(manager=who(r['key']), team=r['team'], w=r['w'], l=r['l'], pointsFor=r['pf']) for r in sorted(S['rows'], key=lambda r: (-r['w'], -r['pf']))],
    historicPace=[dict(manager=who(g['key']), record=f"{g['w']}–{g['l']}", allTimeRankIfItEndedNow=g['allRank'], outOfTeamSeasons=D['greatest']['n'],
                       dominance=g['dom'], weeks=g['wks']) for g in (D.get('greatest') or {}).get('live', [])],
    historicPaceNote='Dominance compares each team-season to its own league; a partial season swings more than a full one.',
    powerRatings=[dict(manager=who(r['key']), rating=r['rating'], fromRoster=r['rRoster'], fromResults=r['rResults'], record=f"{r['w']}–{r['l']}")
                  for r in sorted(P, key=lambda r: -r['rating'])] if P and P[0].get('rating') is not None else [],
    powerRatingsNote='Points per week better or worse than an average team: 70% ESPN-projected lineup, 30% season results. The gap between two ratings is the expected margin.',
    powerRankings=[dict(rank=r['rank'], manager=who(r['key']), team=r['team'], record=f"{r['w']}–{r['l']}", movedSinceLastWeek=r.get('move', 0),
                        allPlayPct=r['allplay'], last3Avg=r['form']) for r in P],
    luck=[dict(manager=who(x['key']), wins=x['w'], winsDeserved=x['exp'], luck=x['luck']) for x in (D.get('curLuck') or [])],
    playoffOdds=odds,
    inPlayoffs=wk > REG_WK,
    inPlayoffsNote='When true, playoffOdds lists title odds for teams still alive (playoffOdds 1 = alive, 0 = out). Standings, luck and ratings are regular-season numbers.',
    otherGames=other_games,
    otherGamesNote='Playoff weeks only: consolation games, byes and lineups. lineups has every team, its starters and its bench. bestLineup is the most the team could have scored.',
    nextWeek=nxt,
    recordWatch=[w['text'] for w in (D.get('watch') or [])],
    recordWatchNote='Records and milestones in reach right now. Each line is already a checked sentence; quote its numbers as they stand.',
    seasonAwardsRace=[dict(award=a['title'], leader=a['mgr'], value=a['value'], detail=a['detail']) for a in (D.get('awards', {}).get(str(y), {}).get('list') or [])],
    allTimeRivalries=[dict(a=who(r['a']), b=who(r['b']), aWins=r['w'], bWins=r['l'], games=r['n'], playoffMeetings=r['po']) for r in D.get('rivalries', [])[:8]],
    allTimeTitles={who(m['key']): m['titles'] for m in D['managers'] if m['titles']},
    siteUrl=CFG['site']['url'],
)
print(json.dumps(facts, indent=1, ensure_ascii=False))
