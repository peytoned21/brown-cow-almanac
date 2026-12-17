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
facts = dict(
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
    nextWeek=nxt,
    recordWatch=[w['text'] for w in (D.get('watch') or [])],
    recordWatchNote='Records and milestones in reach right now. Each line is already a checked sentence; quote its numbers as they stand.',
    seasonAwardsRace=[dict(award=a['title'], leader=a['mgr'], value=a['value'], detail=a['detail']) for a in (D.get('awards', {}).get(str(y), {}).get('list') or [])],
    allTimeRivalries=[dict(a=who(r['a']), b=who(r['b']), aWins=r['w'], bWins=r['l'], games=r['n'], playoffMeetings=r['po']) for r in D.get('rivalries', [])[:8]],
    allTimeTitles={who(m['key']): m['titles'] for m in D['managers'] if m['titles']},
    siteUrl=CFG['site']['url'],
)
print(json.dumps(facts, indent=1, ensure_ascii=False))
