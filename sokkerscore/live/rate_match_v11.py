"""rate_match_v11.py — v11 (28 Dec 2026, the owner: "new match statistics such as corners, throw-ins"): rate_match_v10 plus meta153/add_restarts_v1,
which adds m['restarts'] (per team: throw-ins, corners, goal kicks, free kicks; and the list of restarts with the taker) and the per-player
counts taken (stats.throw_ins / corners / goal_kicks / free_kicks). Detector: rst/restarts_v1 (throw-ins from animation 7; corners, goal kicks
and free kicks from where the ball rests and the FOUL / OFFSIDE events), checked against the video annotation of 44496766 by
rst/test_restarts_44496766_v1.py. Ratings, the stats that existed, shots and assists are rate_match_v10's, unchanged. NOT live yet (no re-rate).
usage (any folder): python -X utf8 -I live/rate_match_v11.py <bundle.txt> <report.json> <out.json> [--lineup lineup.json] [--comp "label"] [--date YYYY-MM-DD]"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rate_match_v10 as _v10                     # sets the working directory and the import paths, loads the pipeline
from rate_match_v10 import ra, comp_label, is_nt, CWD0, ROOT, HAND_FIXES, target_of, LAST   # noqa: F401  (re-exported)
import add_restarts_v1

PIPELINE = 'rate_match_v11 (build_data_v36, ratings_v30, add_pen_won_v5, penalties_v2, strikes_v7, shots_v14, touches_v6, add_sokker_assists_v1, own_goals_v1, restarts_v1)'


def rate(bundle, report, **kw):
    m = add_restarts_v1.apply(_v10.rate(bundle, report, **kw), bundle)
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
