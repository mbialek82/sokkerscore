"""shot_analysis_v19.py — v19 (22 Dec 2026): anchor_goals of shot_analysis_v17 with one change: an own goal that Sokker's match report gives to an attacker
(shots/own_goals_v1) is that attacker's goal. v15 rule (b) gave every own goal to nobody, so 19 goals in 304 matches had no scorer (Kupecký 13' in 44822695).
CREDIT (set per match by live/rate_match_v9, then cleared) maps the tick of the SCORER event to the attacker's slot, or to 'last' (the last shot of the scoring
team). His last shot within GOAL_WINDOW (60) ticks before the goal becomes the goal (it was "saved" or "woodwork"); when the detector had no shot of his there, his
last strike becomes one, as v17 already does for ordinary goals. An own goal without a credit stays nobody's goal.
The window is v17's for ordinary goals; the attackers of the 19 own goals had played the ball 7-46 ticks before.
analyse() finds anchor_goals in shot_analysis_v17's globals, so install() replaces it there; without CREDIT the result is v17's, unchanged."""
import inspect, sys
sys.path.insert(0, './shots')
import shot_analysis_v17 as _a

CREDIT = {}
EDITS = [("M['own_goals'].append((tg, sc)); continue",
          "M['own_goals'].append((tg, sc)); sc = _credit(L, tg, scorer_team[tg])\n            if sc is None: continue")]


def _credit(L, tg, T):
    c = CREDIT.get(tg)
    if c != 'last': return c
    near = [r for r in L if r['team'] == T and tg - _a.GOAL_WINDOW <= r['t'] <= tg + 3]
    return near[-1]['slot'] if near else None


_src = inspect.getsource(_a.anchor_goals)
for _o, _n in EDITS:
    if _src.count(_o) != 1: raise ImportError('shot_analysis_v19: a line of shot_analysis_v17.anchor_goals was not found once: ' + _o)
    _src = _src.replace(_o, _n)


def install():
    g = _a.__dict__; g['_credit'] = _credit
    ns = {}; exec(compile(_src, __file__, 'exec'), g, ns); g['anchor_goals'] = ns['anchor_goals']
