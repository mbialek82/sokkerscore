"""ratings_v30.py — v30 (23 Dec 2026, the owner, after Kajoza - Team Z 0:51, 44496730: "everyone should have it"): ratings_v29 with the team-defence item
for midfielders, wingers and forwards too, at the defenders' weight.
Why: nine Kajoza outfielders stood off the pitch for the whole match; the one listed as a defender got 3.0 through the item, the eight others 6.5.
Item (ratings_v27, unchanged): +0.15 x (2.32 x minutes/90 - xG conceded while on the pitch). Until now CB and FB, now every outfield player.
The keeper stays without it (the owner's choice): he has "Goals prevented" for the shots against him.
No new calibration: the item averages -0.03 over players with 60+ minutes in matches without an 8+ score (304 matches), league mean 6.955 -> 6.939.
How it runs: a post-step on a finished ratings_v29 match, after the own goals (rate_match_v10 calls it last): the points are added to raw, a
'Team defence' row is added, the rating is clamped and rounded again, the rows re-sorted. CB, FB and GK rows are not touched. Stats are not touched.
usage: python -X utf8 -I poss/ratings_v30.py <src.json> <dst.json>"""
import sys, json
from decimal import Decimal, ROUND_HALF_UP

K_DEF, XGA_BASE = 0.15, 2.32                     # ratings_v27's constants
NEW_POS = ('CM', 'W', 'CF')
LABEL = 'Team defence'


def apply_player(m, p):
    if p['pos'] not in NEW_POS: return p
    assert not any(c['label'] == LABEL for c in p['contrib']), f"{p['name']} already has a team-defence row"
    opp = 'B' if p['team'] == 'A' else 'A'
    d = K_DEF * (XGA_BASE * max(0, p['off'] - p['on']) / 90 - sum(s['xg'] for s in m['shots'] if s['team'] == opp and p['on'] <= s['min'] <= p['off']))
    raw = p['raw'] + d
    p['contrib'] = sorted((c for c in p['contrib'] + [dict(label=LABEL, n=None, pts=round(d, 3))] if abs(c['pts']) >= 0.005), key=lambda c: -abs(c['pts']))
    p['rating'] = float(Decimal(str(round(max(3.0, min(10.0, raw)), 6))).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP))
    p['raw'] = round(raw, 2)
    return p


def apply(m):
    assert m.get('rating_version') == 'ratings_v29', f"ratings_v30 is a step on top of ratings_v29, got {m.get('rating_version')!r}"
    for p in m['players']: apply_player(m, p)
    m['rating_version'] = 'ratings_v30'
    return m


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    d = json.load(open(src, encoding='utf-8')); one = isinstance(d, dict)
    for m in ([d] if one else d): apply(m)
    json.dump(d, open(dst, 'w', encoding='utf-8'), ensure_ascii=False)
    print('ratings_v30:', 1 if one else len(d), 'matches ->', dst)
