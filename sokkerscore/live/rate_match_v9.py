"""rate_match_v9.py — v9 (22 Dec 2026, the owner, 44822695: "kupecky has only 1 goal"): rate_match_v8 with two changes.
1. Own goals (shots/own_goals_v1, shots/shot_analysis_v19): when Sokker's match report names an attacker for a goal that a defender or the keeper put into his
   own net, it is the attacker's goal; when it names nobody it is a true own goal: nobody's goal, stats.own_goals 1 for the unlucky player, no rating change.
2. shots/strikes_v7: a surname that both teams have no longer merges the two players into one row (44583260, 44583261, 44779138).
Everything else is rate_match_v8, unchanged.
usage (any folder): python -X utf8 -I live/rate_match_v9.py <bundle.txt> <report.json> <out.json> [--lineup lineup.json] [--comp "label"] [--date YYYY-MM-DD]"""
import sys, os, json, types, gc
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rate_match_v8 as _v8                       # sets the working directory and the import paths, loads the pipeline
from rate_match_v8 import ra, comp_label, is_nt, CWD0, ROOT, HAND_FIXES, target_of   # noqa: F401  (re-exported)
import strikes_v6, strikes_v7, shot_analysis_v19, own_goals_v1, add_sokker_assists_v1
from shot_analysis_v17 import occupancy

_v7 = _v8._v7
PIPELINE = 'rate_match_v9 (build_data_v36, ratings_v29, add_pen_won_v5, penalties_v2, strikes_v7, shots_v14, touches_v6, add_sokker_assists_v1, own_goals_v1)'


def _is_v6(f):
    return isinstance(f, types.FunctionType) and os.path.basename(f.__code__.co_filename) == 'strikes_v6.py' and f.__code__.co_name == 'load'


SWAPPED = []
_dicts = {id(m.__dict__): m.__dict__ for m in list(sys.modules.values()) if m is not None and hasattr(m, '__dict__')}
_dicts.update({id(o.__globals__): o.__globals__ for o in gc.get_objects() if isinstance(o, types.FunctionType)})
for _d in _dicts.values():
    if _d is strikes_v7.__dict__: continue          # its _load6 must stay strikes_v6.load
    for _k in [k for k, v in list(_d.items()) if _is_v6(v)]:
        _d[_k] = strikes_v7.load; SWAPPED.append(f"{_d.get('__name__', '?')}.{_k}")
for _need in ('strikes_v2.load', 'strikes_v6.load'):
    if _need not in SWAPPED: raise ImportError(f'rate_match_v9: {_need} was not swapped; swapped: ' + ', '.join(SWAPPED))
shot_analysis_v19.install()
LAST = {}                                       # what the own-goal and assist steps did in the last match (for checks)


def rate(bundle, report, **kw):
    strikes_v6.SEEN.clear()
    M = strikes_v7.load(bundle)                   # row names are aliases until unalias()
    who, played = occupancy(M)
    found = own_goals_v1.find(M, report, who, played, strikes_v6.bare)
    _v7._CTX['lineup'] = kw.get('lineup')
    extra = _v7.namesake_targets(bundle, report)
    _tgt = _v7._v6.target_of
    _v7._v6.target_of = lambda r: {**_tgt(r), **extra}
    shot_analysis_v19.CREDIT.update({g['t']: g['credit'] for g in found if g['credit'] is not None})
    try:
        m = _v7._v6.rate(bundle, report, **kw)
    finally:
        _v7._v6.target_of = _tgt; _v7._CTX.clear(); shot_analysis_v19.CREDIT.clear()
    LAST['assists'] = add_sokker_assists_v1.apply(m, M, who)
    own_goals_v1.add_stats(m, found); LAST['own_goals'] = found
    _v7._shot_pids(m)
    m = _v7.unalias(m, dict(strikes_v6.SEEN))
    m['pipeline'] = PIPELINE
    return m


if __name__ == '__main__':
    a = sys.argv[1:]
    opt = {}
    for k in ('--lineup', '--comp', '--date'):
        if k in a: i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    ab = lambda p: p if os.path.isabs(p) else os.path.join(CWD0, p)
    bundle, rep, out = ab(a[0]), ab(a[1]), ab(a[2])
    report = json.load(open(rep, encoding='utf-8'))
    lineup = json.load(open(ab(opt['--lineup']), encoding='utf-8')) if '--lineup' in opt else None
    m = rate(bundle, report, lineup=lineup, comp=opt.get('--comp'), date=opt.get('--date'))
    json.dump(m, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
