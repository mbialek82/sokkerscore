"""own_goals_v1.py — v1 (22 Dec 2026, the owner, 44822695: Kupecký 1 goal instead of 2): which own goals belong to an attacker, and which are true own goals.
In the bundle (and in the report's per-player `goals`) Sokker writes the last man on the ball as the scorer, also when he puts it into his own net: at 13'
Kupecký's header was stopped on the line by the keeper and the defender Arryn kicked it in, so Sokker's player table gives Arryn "1 goal". The match report's
event list names Kupecký. the owner: "regardless if you score to opponent or own net, sokker counts this the same as a goal, so its a bug on their side. here,
sokker sees no own goal, so both go to kupecky", and "add a column for true own goals".
Rule: a SCORER whose team is not the team whose score went up is
  - the goal of the attacker the report's goal event names (credit = his slot; 19 of 23 in 304 matches, all had played the ball 7-46 ticks before);
  - a TRUE own goal when the event names nobody (credit None; 4 of 23: De Graef 44496674, Mangini three times 44496730).
When the event has a playerId whose name cannot be found on the pitch (Sokker blanks the names of deleted teams), credit is 'last': the last shot of the
scoring team before the goal. Report events are matched by the score after the goal, not by the minute (the report's minute can be one lower)."""


def find(M, report, who, played, bare=lambda n: n):
    """[{t, min, team (whose score went up), by (slot), by_name, credit: slot | 'last' | None}] for every SCORER on the wrong side."""
    ev = {tuple(e.get('score') or ()): e for e in report.get('events') or [] if 'goal' in str(e.get('type'))}
    ids = {q.get('playerId'): (T, q) for T, k in (('A', 'home'), ('B', 'away')) for q in (report.get(k) or {}).get('players') or []}
    score_at, prev = {}, (0, 0)
    for t, J, p in M['ev']:
        if J == 1 and (p[0], p[1]) != prev:
            score_at[t] = ('A' if p[0] > prev[0] else 'B', (p[0], p[1])); prev = (p[0], p[1])
    out = []
    for t, J, p in M['ev']:
        if J != 14 or not p or t not in score_at: continue
        T, sc = score_at[t]
        if ('A' if p[0] <= 10 else 'B') == T: continue
        e = ev.get(sc) or {}
        credit, pid = None, e.get('playerId')
        if pid is not None:
            credit = 'last'
            side, q = ids.get(pid, (None, None))
            if side == T and q.get('surname'):
                L = [s for s in (range(0, 11) if T == 'A' else range(11, 22)) if bare(who(s, t)) == q['surname']]
                if L:                                   # namesakes on the pitch: the one whose minutes fit the report's player
                    fit = lambda s: abs(played[who(s, t)][1] - (q.get('minuteIn') or 0)) + abs(played[who(s, t)][2] - (q.get('minuteOut') or 0))
                    credit = min(L, key=fit)
        out.append(dict(t=t, min=M['minute'](t), team=T, by=p[0], by_name=who(p[0], t), credit=credit))
    return out


def add_stats(m, found):
    """stats.own_goals on every row (true own goals only; no rating change, the owner) and m['own_goals'] with all of them."""
    n = {}
    for g in found:
        if g['credit'] is None: n[g['by_name']] = n.get(g['by_name'], 0) + 1
    missing = set(n) - {p['name'] for p in m['players']}
    if missing: raise ValueError('own_goals_v1: no row for ' + ', '.join(sorted(missing)))
    for p in m['players']: p['stats']['own_goals'] = n.get(p['name'], 0)
    m['own_goals'] = [dict(min=g['min'], team=g['team'], by=g['by_name'], true_og=g['credit'] is None) for g in found]
