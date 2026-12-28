"""restarts_v1.py — v1 (28 Dec 2026, the owner: "new match statistics such as corners, throw-ins"): dead-ball restarts from a bundle.
The Score tab has no event for them, so they come from the ball and the players:
  throw-in   the start of player animation 7 (the throw). Exact: in the annotated 20:30 of 44496766 it starts 7 times, one per throw-in
             in docs/truth_44496766_*.md, and the taker of each is the one the owner names.
  corner     the ball at rest for N_REST ticks within CORNER_BOX m of both a goal line and a touchline after it crossed the goal line
             (a throw-in from beside the corner flag crossed the touchline: 44140446 min 55), then kicked.
  goal kick  the ball at rest in the goal area (GOAL_AREA_X m in from the goal line, |y| <= GOAL_AREA_Y) after it crossed the goal line.
  free kick  the ball at rest infield, on the ground, with a FOUL (12), OFFSIDE (11) or card (7, 8, 9: the Score tab writes the card
             instead of the foul) event within FOUL_WINDOW ticks before; one per event, the last such rest (after an offside the ball
             first rests where play stopped, then where the kick is taken), except that a penalty rest wins over the rest after the kick.
  penalty    the ball at rest on a penalty spot after a FOUL (listed, not counted: penalties_v2 handles penalties).
Checked against Sokker's own 3D viewer (window.match.setPieces, read through the owner's Chrome; rst/viewer/<id>.json, rst/test_restarts_viewer_v1.py):
every corner, throw-in, goal kick, offside, free kick and penalty of 44496718 to the tick, with the right side.
  kick-off   the ball at rest at the centre spot (listed, not counted).
A ball at rest anywhere else is not a restart: the keeper holding it (z > 0.5 m), the ball lying outside the pitch before it is placed,
or the engine stopping it dead in play (mostly rests under 10 ticks). A ball that rests twice before one kick (placed, then re-placed)
is one restart: rests of the same kind within MERGE_T ticks and MERGE_D m are merged. The taker is the player close to the resting ball
who starts a kick animation as it moves (else the nearest player); his slot gives the team (0–10 = A, 11–21 = B). A free kick's team is
the opponents of the player the FOUL / OFFSIDE event names (the fouler, the offside player); its taker is their nearest player, or None.
N_REST: the annotation pins only the goal kick at 11:10 (rest 26 ticks); any N_REST <= 26 finds it. Over 14 matches, infield rests of
15+ ticks are almost all preceded by a foul or offside, rests under 10 are almost never; 12 is the middle. See docs/restarts_v1.md.
Input M = strikes' loaded match (ball in metres, P[slot][t] = (x, y, animation), ev, v, gx)."""
import math

STILL = 0.05          # m per tick: below this the ball is at rest
N_REST = 12           # ticks at rest that make a restart
LOOKBACK = 150        # ticks to look back from a rest for the ball leaving the pitch
FOUL_WINDOW = 150     # a FOUL / OFFSIDE event this many ticks before a rest makes the rest a free kick
MERGE_T, MERGE_D = 90, 4.0
CORNER_BOX = 3.0      # m from both lines
GOAL_AREA_X, GOAL_AREA_Y = 7.0, 22.0
LINE_TOL = 0.5        # m: a ball resting further than this beyond a line is out of play (lying there before it is placed)
THROW_WAIT = 40       # ticks: a rest followed this soon by a throw animation is the ball waiting for the throw-in (a free kick can be
                      #    taken right on the touchline: 44770857 min 4, 0.2 m inside)
THROW_ANIM = 7
STOP_EVENTS = (11, 12, 7, 8, 9)   # OFFSIDE, FOUL, YELLOW, RED, YELLOW_SECOND: a card is written instead of the foul it punishes (44496718, ticks 1065 and 11255)
THROW_MERGE = 30      # ticks: the same player's animation 7 starting again this soon is the same throw
COUNTED = ('throw_ins', 'corners', 'goal_kicks', 'free_kicks')
KIND_KEY = {'throw_in': 'throw_ins', 'corner': 'corners', 'goal_kick': 'goal_kicks', 'free_kick': 'free_kicks'}


def pitch(M):
    v = M['v']
    return float(v.get('pitchheight', 102)) / 2, float(v.get('pitchwidth', 72)) / 2      # gx, gy: half length, half width


def rests(M, n=N_REST):
    """[(a, b, x, y, z)]: the ball at rest from tick a to b-1 (n+ ticks), moving again at b; (x, y, z) where it rested."""
    B, N = M['ball'], M['N']; out = []; run = 0
    for i in range(1, N):
        if math.dist(B[i][:2], B[i - 1][:2]) < STILL: run += 1; continue
        if run >= n: out.append((i - run, i, *B[i - 1]))
        run = 0
    return out


def exit_line(M, a, gx, gy):
    """How the ball last left the pitch within LOOKBACK ticks before tick a: 'touch', 'goal_line' or None. Walks back over the ball
    placed inside, then over its run outside the pitch, to the first tick of that run: a ball lying beyond both lines at a corner says
    nothing about the line it crossed, the crossing tick does."""
    B = M['ball']; lo = max(0, a - LOOKBACK)
    inside = lambda k: abs(B[k][0]) <= gx and abs(B[k][1]) <= gy
    k = a - 1
    while k >= lo and inside(k): k -= 1
    if k < lo: return None
    while k - 1 >= lo and not inside(k - 1): k -= 1
    return 'goal_line' if abs(B[k][0]) > gx else 'touch'


KICK = {1, 3, 4, 6, 8, 11, 18, 19}   # kick animations (shots 1, 3, 11; passes 4, 18, 19; 6 and 8 both)
TAKER_R, TAKER_T = 3.0, 4            # the taker is within TAKER_R m of the resting ball and starts a kick within TAKER_T ticks of it moving


def nearest_of(M, t, team):
    """The slot of the player of a team nearest the ball at tick t, or None when none is within 2 × TAKER_R (the kick came from afar)."""
    P, ball = M['P'], M['ball'][t]
    d, s = min((math.hypot(P[s][t][0] - ball[0], P[s][t][1] - ball[1]), s) for s in (range(11) if team == 'A' else range(11, 22)))
    return s if d <= 2 * TAKER_R else None


def taker(M, b):
    """The slot that takes a restart whose ball starts moving at tick b: a player close to the ball who starts a kick animation then
    (the fouled or offside player may stand just as close); without one, the nearest player."""
    P, N, ball = M['P'], M['N'], M['ball'][b - 1]
    close = sorted((math.hypot(P[s][b - 1][0] - ball[0], P[s][b - 1][1] - ball[1]), s) for s in range(22))
    for d, s in close:
        if d > TAKER_R: break
        for t in range(max(1, b - TAKER_T), min(N, b + TAKER_T + 1)):
            if P[s][t][2] in KICK and P[s][t - 1][2] != P[s][t][2]: return s
    return close[0][1]


def throw_ins(M):
    """[(t, slot)]: every start of the throw animation, the same player's repeats within THROW_MERGE ticks merged."""
    P, N = M['P'], M['N']; out = []
    for s in range(22):
        prev = None
        for t in range(N):
            a = P[s][t][2]
            if a == THROW_ANIM and prev != THROW_ANIM: out.append((t, s))
            prev = a
    out.sort(); merged = []
    for t, s in out:
        if merged and s == merged[-1][1] and t - merged[-1][0] <= THROW_MERGE: continue
        merged.append((t, s))
    return merged


def occupancy(M):
    """who(slot, t): the row name (surname) of the player in a slot at tick t, substitutions followed (as shot_analysis_v17.occupancy)."""
    v = M['v']; start = {}
    for i in range(11):
        start[i] = v.get(f'Human_namea{i}', f'A{i}'); start[11 + i] = v.get(f'Human_nameb{i}', f'B{i}')
    changes = [(t, p[0], v.get(f"Human_name{'a' if p[0] < 11 else 'b'}{p[1]}", f'bench{p[1]}')) for t, J, p in M['ev'] if J == 3]
    def who(slot, t):
        name = start[slot]
        for tt, s, n in changes:
            if s == slot and tt <= t: name = n
        return name
    return who


def restarts(M, n=N_REST):
    """Every restart, in match order: [{t, kind, slot, team, x, y, minute}]. t = the tick the ball (or the thrower) starts."""
    gx, gy = pitch(M); fouls = sorted({t for t, J, p in M['ev'] if J in STOP_EVENTS})
    offender = {t: p[0] for t, J, p in M['ev'] if J in STOP_EVENTS}  # FOUL names the fouler, OFFSIDE the offside player, a card its holder
    TI = throw_ins(M)
    out = [dict(t=t, kind='throw_in', slot=s) for t, s in TI]
    throw_at = [t for t, s in TI]
    by_event = {}                    # FOUL / OFFSIDE tick -> the last rest that follows it: one free kick (or penalty) per event
    for a, b, x, y, z in rests(M, n):
        ax, ay = abs(x), abs(y)
        if ax < 0.5 and ay < 0.5: kind = 'kick_off'
        elif z > 0.5: continue                                                                  # held by the keeper
        elif ay > gy + LINE_TOL or ax > gx + LINE_TOL: continue                                 # lying outside the pitch (a corner may sit just outside)
        elif any(b - 5 <= tt <= b + THROW_WAIT for tt in throw_at): continue                      # waiting for the throw-in (animation 7 counts it)
        elif ax >= gx - CORNER_BOX and ay >= gy - CORNER_BOX and exit_line(M, a, gx, gy) == 'goal_line': kind = 'corner'
        elif gx - GOAL_AREA_X <= ax <= gx and ay <= GOAL_AREA_Y and exit_line(M, a, gx, gy) == 'goal_line': kind = 'goal_kick'   # inside: a ball lying just beyond the line is waiting
        else:
            ev = [f for f in fouls if a - FOUL_WINDOW <= f <= a + 5]
            if not ev: continue                                                                  # the engine stopped the ball in play
            kind = 'penalty' if abs(ax - (gx - 11)) < 1.0 and ay < 1.0 else 'free_kick'
            if ev[-1] in by_event and by_event[ev[-1]]['kind'] == 'penalty': continue              # the ball resting after the penalty is not a free kick
            team = 'B' if offender[ev[-1]] < 11 else 'A'                                         # the offender's opponents take it
            by_event[ev[-1]] = dict(t=b, kind=kind, slot=nearest_of(M, b - 1, team), team=team, x=round(x, 1), y=round(y, 1), a=a); continue
        out.append(dict(t=b, kind=kind, slot=taker(M, b), x=round(x, 1), y=round(y, 1), a=a))
    out += by_event.values()
    out.sort(key=lambda r: r['t'])
    merged = []
    for r in out:
        p = merged[-1] if merged else None
        if p and p['kind'] == r['kind'] and r['kind'] != 'throw_in' and r['a'] - p['t'] <= MERGE_T and math.dist((p['x'], p['y']), (r['x'], r['y'])) <= MERGE_D:
            merged[-1] = dict(r, a=p['a']); continue
        merged.append(r)
    for r in merged:
        r.pop('a', None)
        if 'team' not in r: r['team'] = 'A' if r['slot'] < 11 else 'B'
        r['minute'] = M['minute'](r['t'])
    return merged


def counts(R):
    """{'A': {throw_ins, corners, goal_kicks, free_kicks}, 'B': {...}} from restarts()."""
    c = {T: {k: 0 for k in COUNTED} for T in 'AB'}
    for r in R:
        k = KIND_KEY.get(r['kind'])
        if k: c[r['team']][k] += 1
    return c
