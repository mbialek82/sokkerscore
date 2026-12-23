"""rate_match_v10.py — v10 (23 Dec 2026, the owner: "everyone should have it"): rate_match_v9 with ratings_v30, which gives the team-defence item to midfielders,
wingers and forwards too (until now centre-backs and full-backs only). Stats, shots, assists and own goals are rate_match_v9's, unchanged.
usage (any folder): python -X utf8 -I live/rate_match_v10.py <bundle.txt> <report.json> <out.json> [--lineup lineup.json] [--comp "label"] [--date YYYY-MM-DD]"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rate_match_v9 as _v9                       # sets the working directory and the import paths, loads the pipeline
from rate_match_v9 import ra, comp_label, is_nt, CWD0, ROOT, HAND_FIXES, target_of, LAST   # noqa: F401  (re-exported)
import ratings_v30

PIPELINE = 'rate_match_v10 (build_data_v36, ratings_v30, add_pen_won_v5, penalties_v2, strikes_v7, shots_v14, touches_v6, add_sokker_assists_v1, own_goals_v1)'


def rate(bundle, report, **kw):
    m = ratings_v30.apply(_v9.rate(bundle, report, **kw))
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
