"""Exact title odds from a playoff bracket: each round's win chances carried through to the final.

Shared by build.py (weekly odds) and live.py (game-day odds). template.html has the same thing in JavaScript.
"""
from math import erf


def beats(mu, sd, a, b):
    return 0.5 * (1 + erf((mu[a] - mu[b]) / (2 * sd)))


def title_odds(B, p_home, mu, sd):
    """B: the bracket block from data.json; p_home: win chance of the home side of each game in B['games']."""
    won = [{g['h']: p, g['a']: 1 - p} for g, p in zip(B['games'], p_home)]
    def meet(x, y):
        out = {}
        for a, pa in x.items():
            for b, pb in y.items():
                w = beats(mu, sd, a, b); out[a] = out.get(a, 0) + pa * pb * w; out[b] = out.get(b, 0) + pa * pb * (1 - w)
        return out
    if B['round'] == 'Final': fin, title = {B['games'][0]['h']: 1.0, B['games'][0]['a']: 1.0}, won[0]
    else:
        semis = won if B['round'] == 'Semifinals' else [meet({b['tid']: 1.0}, won[b['plays']]) for b in B['byes']]
        fin = {**semis[0], **semis[1]}; title = meet(semis[0], semis[1])
    return fin, title
