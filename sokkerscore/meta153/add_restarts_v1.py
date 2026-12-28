"""add_restarts_v1.py — v1 (28 Dec 2026): the restart counts for ONE match (live/rate_match_v11): m['restarts'] = {'A': {throw_ins, corners,
goal_kicks, free_kicks}, 'B': {...}, 'list': [{minute, kind, team, name}, ...]} from rst/restarts_v1 (throw-ins from animation 7, the rest from
where the ball rests; see that file), and per player stats.throw_ins / stats.corners / stats.goal_kicks / stats.free_kicks taken. Stats that
exist and the ratings are not touched. The bundle is loaded again here with strikes_v5.load (the plain loader with the shootout cut: a shootout's
rests must not count); M can be passed in to skip that. A taker is joined to m['players'] by side and row name; a restart whose taker is
unknown (a free kick taken from afar) or whose name is not among the players (a namesake alias) counts for the team only."""
import sys
from collections import Counter
sys.path.insert(0, './rst')
import restarts_v1


def apply(m, bundle, M=None):
    if M is None:
        import strikes_v5
        M = strikes_v5.load(bundle)
    R = restarts_v1.restarts(M)
    who = restarts_v1.occupancy(M)
    for p in m['players']:
        for k in restarts_v1.COUNTED: p['stats'][k] = 0
    byname = {(p['team'], p['name']): p for p in m['players']}
    dup = {k for k, n in Counter((p['team'], p['name']) for p in m['players']).items() if n > 1}
    lst = []
    for r in R:
        name = who(r['slot'], r['t']) if r['slot'] is not None else None
        e = dict(minute=r['minute'], kind=r['kind'], team=r['team'])
        if name: e['name'] = name
        lst.append(e)
        k = restarts_v1.KIND_KEY.get(r['kind'])
        p = byname.get((r['team'], name)) if name and (r['team'], name) not in dup else None
        if k and p: p['stats'][k] += 1
    m['restarts'] = dict(restarts_v1.counts(R), list=lst)
    return m
