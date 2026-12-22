"""strikes_v7.py — v7 (22 Dec 2026): strikes_v6.load, and a surname that BOTH teams have is kept apart too. strikes_v6 only looked inside one team, so in 44583260
(White Cocks 5:5 Die Halbstarken) the visitors' Reckenbeil (90 minutes, 2 goals) and the home substitute Reckenbeil (10 minutes) were one row: the visitors
missed a player and the substitute had 2 goals and a 10.0. 3 of 304 matches (also 44583261 Reckenbeil, 44779138 Bracken in Australia - New Zealand).
Team B's holder of a surname that team A also has becomes '<surname>#<100 + index>' (v6 aliases use the bare index, so the two kinds never meet).
Names inside one team are handled by strikes_v6, unchanged; SEEN is strikes_v6's dictionary, so rate_match_v7's unalias undoes these aliases as well."""
import strikes_v6 as _s6
from strikes_v6 import *          # noqa
from strikes_v6 import ALIAS, SEEN, bare   # noqa: F401

_load6 = _s6.load       # kept before live/rate_match_v9 swaps every strikes_v6.load for this load


def split_teams(v):
    """Renames, in place, every plain surname of team B that team A also has; returns {alias: surname}."""
    idx = lambda t: sorted(int(k[len('Human_name') + 1:]) for k in v if k.startswith('Human_name' + t) and k[len('Human_name') + 1:].isdigit())
    a = {bare(v[f'Human_namea{i}']) for i in idx('a') if v[f'Human_namea{i}']}
    out = {}
    for i in idx('b'):
        k = f'Human_nameb{i}'; n = v[k]
        if n and ALIAS not in n and n in a: v[k] = f'{n}{ALIAS}{100 + i}'; out[v[k]] = n
    return out


def load(path):
    M = _load6(path)
    new = split_teams(M['v'])
    M['aliases'].update(new); SEEN.update(new)
    return M
