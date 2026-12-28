"""rate_match_v12.py — v12 (28 Dec 2026, the owner, 45097868: "true game stats show own goal"): rate_match_v11 with shots/own_goals_v2 in place of
own_goals_v1: every goal a player puts into his own net is a true own goal (stats.own_goals, OG column), nobody's goal; the attacker Sokker's event names
no longer gets it (Rysio 1 goal, Løve Andersen 1 own goal in 45097868; Kupecký 1 goal + 2 assists in 44822695). Everything else is rate_match_v11,
unchanged (restarts included). The swap is one explicit assignment in rate_match_v9's module globals, which its rate() reads at call time.
usage (any folder): python -X utf8 -I live/rate_match_v12.py <bundle.txt> <report.json> <out.json> [--lineup lineup.json] [--comp "label"] [--date YYYY-MM-DD]"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rate_match_v11 as _v11                     # sets the working directory and the import paths, loads the pipeline
from rate_match_v11 import ra, comp_label, is_nt, CWD0, ROOT, HAND_FIXES, target_of   # noqa: F401  (re-exported)
import rate_match_v9 as _v9
import own_goals_v2

if _v9.own_goals_v1.__name__ != 'own_goals_v1': raise ImportError('rate_match_v12: rate_match_v9 does not hold own_goals_v1')
_v9.own_goals_v1 = own_goals_v2                   # rate_match_v9.rate() looks the name up in its globals on every call
PIPELINE = 'rate_match_v12 (build_data_v36, ratings_v30, add_pen_won_v5, penalties_v2, strikes_v7, shots_v14, touches_v6, add_sokker_assists_v1, own_goals_v2, restarts_v1)'


def rate(bundle, report, **kw):
    m = _v11.rate(bundle, report, **kw)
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
