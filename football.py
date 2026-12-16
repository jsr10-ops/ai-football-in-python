"""A 3v3 football pitch, in plain Python."""
import math

PITCH_W = 900.0
PITCH_H = 600.0
GOAL_HALF = 50.0
DT = 1.0 / 20.0

PLAYER_R = 13.0
BALL_R = 7.0
MAX_SPEED = 115.0
ACCEL = 520.0
BALL_FRICTION = 0.975
KICK_RANGE = 21.0
KICK_POWER = 160.0
KICK_COOLDOWN = 0.25
DECIDE_EVERY = 2
DAMP = 0.82


class Player:
    __slots__ = ("x", "y", "vx", "vy", "team", "idx",
                 "kick_cd", "dx", "dy", "kick")

    def __init__(self, team, idx):
        self.team = team
        self.idx = idx
        self.x = self.y = 0.0
        self.vx = self.vy = 0.0
        self.kick_cd = 0.0
        self.dx = self.dy = 0.0
        self.kick = 0.0


class Ball:
    __slots__ = ("x", "y", "vx", "vy", "lock")

    def __init__(self):
        self.x = self.y = 0.0
        self.vx = self.vy = 0.0
        self.lock = 0


def kickoff(players, ball, taker=0):
    """Both teams back in their own half. The taker starts with the ball."""
    for p in players:
        side = -1.0 if p.team == 0 else 1.0
        p.x = side * (120.0 if p.team == taker else 165.0)
        p.y = (p.idx - 1) * 150.0
        p.vx = p.vy = 0.0
        p.kick_cd = 0.0
        if p.team == taker and p.idx == 1:
            p.x = side * 22.0
    ball.x = ball.y = 0.0
    ball.vx = ball.vy = 0.0
    ball.lock = 0


def _inputs(p, players, ball, buf):
    """32 numbers: what this player can see, from its own point of view."""
    s = 1.0 if p.team == 0 else -1.0
    ox = p.x * s
    buf[0] = ox / PITCH_W
    buf[1] = p.y / PITCH_H
    buf[2] = p.vx * s / MAX_SPEED
    buf[3] = p.vy / MAX_SPEED
    buf[4] = (ball.x - p.x) * s / 300.0
    buf[5] = (ball.y - p.y) / 300.0
    buf[6] = ball.vx * s / KICK_POWER
    buf[7] = ball.vy / KICK_POWER
    k = 8
    for q in players:
        if q.team != p.team or q is p:
            continue
        buf[k] = (q.x - p.x) * s / 300.0
        buf[k + 1] = (q.y - p.y) / 300.0
        buf[k + 2] = q.vx * s / MAX_SPEED
        buf[k + 3] = q.vy / MAX_SPEED
        k += 4
    for q in players:
        if q.team == p.team:
            continue
        buf[k] = (q.x - p.x) * s / 300.0
        buf[k + 1] = (q.y - p.y) / 300.0
        buf[k + 2] = q.vx * s / MAX_SPEED
        buf[k + 3] = q.vy / MAX_SPEED
        k += 4
    buf[28] = (-PITCH_W / 2 - ox) / PITCH_W
    buf[29] = -p.y / PITCH_H
    buf[30] = (PITCH_W / 2 - ox) / PITCH_W
    buf[31] = -p.y / PITCH_H


def _chase(p, players, ball, buf):
    """The obvious hand-written team: everybody runs at the ball."""
    s = 1.0 if p.team == 0 else -1.0
    dx = ball.x - p.x
    dy = ball.y - p.y
    d = math.hypot(dx, dy) or 1.0
    buf[0], buf[1], buf[2] = dx / d, dy / d, 0.0
    if d < KICK_RANGE and p.kick_cd <= 0.0:
        kx, ky = s * PITCH_W / 2 - p.x, -p.y
        kd = math.hypot(kx, ky) or 1.0
        buf[0], buf[1], buf[2] = kx / kd, ky / kd, 1.0


def play_match(brains_a, brains_b, seconds=45.0, snapshot=None, rng=None, loose=False):
    """Play one match. brains_* is a list of 3 genomes, or None for the chasers."""
    from brain import think

    players = [Player(0, 0), Player(0, 1), Player(0, 2),
               Player(1, 0), Player(1, 1), Player(1, 2)]
    ball = Ball()
    kickoff(players, ball, 0)
    if rng is not None:
        for p in players:
            p.y += rng.uniform(-40.0, 40.0)
        ball.x += rng.uniform(-30.0, 30.0)
        ball.y += rng.uniform(-60.0, 60.0)
    if loose and rng is not None:
        ball.x = rng.uniform(-260.0, 260.0)
        ball.y = rng.uniform(-230.0, 230.0)
        ball.vx = rng.uniform(-130.0, 130.0)
        ball.vy = rng.uniform(-130.0, 130.0)

    brains = {0: brains_a, 1: brains_b}
    buf = [0.0] * 32
    steps = int(seconds / DT)
    goals = [0, 0]
    poss = [0, 0]
    territory = [0.0, 0.0]
    closeness = [0.0, 0.0]
    progress = [0.0, 0.0]
    kicks = [0, 0]
    shots = [0, 0]
    touches = [0, 0]
    touch = None

    for t in range(steps):
        if t % DECIDE_EVERY == 0:
            for p in players:
                b = brains[p.team]
                if b is None:
                    _chase(p, players, ball, buf)
                    p.dx, p.dy, p.kick = buf[0], buf[1], buf[2]
                else:
                    _inputs(p, players, ball, buf)
                    o = think(b[p.idx], buf)
                    p.dx, p.dy, p.kick = o[0], o[1], o[2]

        order = players if t % 2 == 0 else players[3:] + players[:3]

        for p in order:
            p.vx = p.vx * DAMP + p.dx * ACCEL * DT
            p.vy = p.vy * DAMP + p.dy * ACCEL * DT
            sp = math.hypot(p.vx, p.vy)
            if sp > MAX_SPEED:
                p.vx *= MAX_SPEED / sp
                p.vy *= MAX_SPEED / sp
            p.x += p.vx * DT
            p.y += p.vy * DT
            if p.x < -PITCH_W / 2 + PLAYER_R:
                p.x, p.vx = -PITCH_W / 2 + PLAYER_R, 0.0
            elif p.x > PITCH_W / 2 - PLAYER_R:
                p.x, p.vx = PITCH_W / 2 - PLAYER_R, 0.0
            if p.y < -PITCH_H / 2 + PLAYER_R:
                p.y, p.vy = -PITCH_H / 2 + PLAYER_R, 0.0
            elif p.y > PITCH_H / 2 - PLAYER_R:
                p.y, p.vy = PITCH_H / 2 - PLAYER_R, 0.0
            if p.kick_cd > 0.0:
                p.kick_cd -= DT

        if ball.lock > 0:
            ball.lock -= 1
        ball.x += ball.vx * DT
        ball.y += ball.vy * DT
        ball.vx *= BALL_FRICTION
        ball.vy *= BALL_FRICTION

        if ball.y < -PITCH_H / 2 + BALL_R:
            ball.y, ball.vy = -PITCH_H / 2 + BALL_R, -ball.vy * 0.6
        elif ball.y > PITCH_H / 2 - BALL_R:
            ball.y, ball.vy = PITCH_H / 2 - BALL_R, -ball.vy * 0.6

        for p in order:
            dx = ball.x - p.x
            dy = ball.y - p.y
            d = math.hypot(dx, dy)
            if d < PLAYER_R + BALL_R and ball.lock == 0:
                if d < 0.001:
                    dx, dy, d = 1.0, 0.0, 1.0
                nx, ny = dx / d, dy / d
                ball.x = p.x + nx * (PLAYER_R + BALL_R)
                ball.y = p.y + ny * (PLAYER_R + BALL_R)
                touch = p.team
                touches[p.team] += 1
                if p.kick > 0.25 and p.kick_cd <= 0.0:
                    ball.vx = nx * 60.0 + p.dx * KICK_POWER * p.kick
                    ball.vy = ny * 60.0 + p.dy * KICK_POWER * p.kick
                    p.kick_cd = KICK_COOLDOWN
                    kicks[p.team] += 1
                    if p.x * (1.0 if p.team == 0 else -1.0) > 0.0 and ball.vx * (1.0 if p.team == 0 else -1.0) > 0.0 and abs(ball.vy) < abs(ball.vx) * 0.8:
                        shots[p.team] += 1
                    ball.lock = 3
                else:
                    ball.vx += nx * 30.0
                    ball.vy += ny * 30.0

        for i in range(6):
            a = players[i]
            for j in range(i + 1, 6):
                b = players[j]
                dx = b.x - a.x
                dy = b.y - a.y
                d = math.hypot(dx, dy)
                if 0.001 < d < PLAYER_R * 2:
                    push = (PLAYER_R * 2 - d) * 0.5
                    nx, ny = dx / d, dy / d
                    a.x -= nx * push
                    a.y -= ny * push
                    b.x += nx * push
                    b.y += ny * push

        if ball.x < -PITCH_W / 2 + BALL_R and abs(ball.y) < GOAL_HALF:
            goals[1] += 1
            kickoff(players, ball, 1)
        elif ball.x > PITCH_W / 2 - BALL_R and abs(ball.y) < GOAL_HALF:
            goals[0] += 1
            kickoff(players, ball, 0)
        elif ball.x < -PITCH_W / 2 + BALL_R:
            ball.x, ball.vx = -PITCH_W / 2 + BALL_R, -ball.vx * 0.6
        elif ball.x > PITCH_W / 2 - BALL_R:
            ball.x, ball.vx = PITCH_W / 2 - BALL_R, -ball.vx * 0.6

        if touch is not None:
            poss[touch] += 1
        near = [1e9, 1e9]
        for p in players:
            d = math.hypot(ball.x - p.x, ball.y - p.y)
            if d < near[p.team]:
                near[p.team] = d
        closeness[0] += 1.0 - min(1.0, near[0] / 300.0)
        closeness[1] += 1.0 - min(1.0, near[1] / 300.0)
        for team in (0, 1):
            s = 1.0 if team == 0 else -1.0
            territory[team] += (ball.x * s + PITCH_W / 2) / PITCH_W
            v = ball.vx * s
            if v > 0.0:
                progress[team] += v / KICK_POWER

        if snapshot is not None and t % 3 == 0:
            snapshot.append((t, [(p.x, p.y, p.team) for p in players],
                             ball.x, ball.y, goals[0], goals[1]))

    return {"goals": goals, "poss": poss, "territory": territory,
            "closeness": closeness, "progress": progress,
            "kicks": kicks, "shots": shots, "touches": touches, "steps": steps}


W_GOALS_FOR = 500.0
W_GOALS_AGAINST = 150.0
W_POSS = 0.05
W_CLOSE = 0.01
W_PROG = 0.02
W_SHOT = 20.0
W_TOUCH = 0.0
W_TERR = 20.0


def team_score(stats, team):
    """What the pitch says about one team's match."""
    other = 1 - team
    gf, ga = stats["goals"][team], stats["goals"][other]
    return (W_GOALS_FOR * gf - W_GOALS_AGAINST * ga
            + W_POSS * stats["poss"][team]
            + W_CLOSE * stats["closeness"][team]
            + W_PROG * stats["progress"][team]
            + W_SHOT * stats["shots"][team]
            + W_TOUCH * stats["touches"][team]
            + W_TERR * stats["territory"][team] / stats["steps"])
