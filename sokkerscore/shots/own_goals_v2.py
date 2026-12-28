"""own_goals_v2.py — v2 (28 Dec 2026, the owner, 45097868: "true game stats show own goal"): every goal that a player puts into his own net is a TRUE own goal.
v1 (22 Dec) gave such a goal to the attacker Sokker's match-report event names (Kupecký 2 goals in 44822695) and kept it an own goal only when the event
named nobody. Sokker's own player table counts it to the defender (Løve Andersen "1 goal" in 45097868: Rysio 1, Czerbniak 2, Kupecký 1 = 0:5), and the owner
chose that count: "if sokker says rysio goal it stays rysio goal" was withdrawn after he looked at the table. The rule is uniform; the Kupecký case of v1 now
gives him 1 goal and 2 assists ("no hand change to this, i was wrong").
Rule: a SCORER whose team is not the team whose score went up is a true own goal: credit None (nobody's goal; the attacker's shot stays a shot, saved or on
target as shot_analysis_v17 saw it), stats.own_goals 1 for the unlucky player, no rating change for him (unchanged from v1). The report is no longer consulted
for this; find() keeps v1's signature so rate_match_v12 can swap it in for own_goals_v1 in rate_match_v9's globals."""


def find(M, report, who, played, bare=lambda n: n):
    """[{t, min, team (whose score went up), by (slot), by_name, credit: None}] for every SCORER on the wrong side."""
    score_at, prev = {}, (0, 0)
    for t, J, p in M['ev']:
        if J == 1 and (p[0], p[1]) != prev:
            score_at[t] = ('A' if p[0] > prev[0] else 'B', (p[0], p[1])); prev = (p[0], p[1])
    out = []
    for t, J, p in M['ev']:
        if J != 14 or not p or t not in score_at: continue
        T, sc = score_at[t]
        if ('A' if p[0] <= 10 else 'B') == T: continue
        out.append(dict(t=t, min=M['minute'](t), team=T, by=p[0], by_name=who(p[0], t), credit=None))
    return out


def add_stats(m, found):
    """stats.own_goals on every row and m['own_goals'] (true_og is always True now; the key stays for the extension)."""
    n = {}
    for g in found:
        n[g['by_name']] = n.get(g['by_name'], 0) + 1
    missing = set(n) - {p['name'] for p in m['players']}
    if missing: raise ValueError('own_goals_v2: no row for ' + ', '.join(sorted(missing)))
    for p in m['players']: p['stats']['own_goals'] = n.get(p['name'], 0)
    m['own_goals'] = [dict(min=g['min'], team=g['team'], by=g['by_name'], true_og=True) for g in found]
