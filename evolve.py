"""Evolving the brains: play, keep the best, mutate, repeat."""
import json
import os
import pickle
import random
import sys
import time

import football
from brain import SIZE, random_brain

POP = 24
MATCHES = 3
SECONDS = 30.0
ELITES = 4
MUT_RATE = 0.12
MUT_SIGMA = 0.22


def new_team(rng):
    return [random_brain(rng) for _ in range(3)]


def clone(team):
    return [g[:] for g in team]


def crossover(a, b, rng):
    return [[a[i][k] if rng.random() < 0.5 else b[i][k] for k in range(SIZE)]
            for i in range(3)]


def mutate(team, rng):
    for g in team:
        for k in range(SIZE):
            if rng.random() < MUT_RATE:
                g[k] += rng.gauss(0.0, MUT_SIGMA)
    return team


LOOSE = os.environ.get("BB_LOOSE") == "1"
MIX = os.environ.get("BB_MIX") == "1"


def evaluate(team, frozen, seeds, passive=None):
    """Every team in a generation faces exactly the same opponents and the same
    kickoffs, so the ranking is about the brains, not about who got lucky."""
    score = gf = ga = 0.0
    for m, seed in enumerate(seeds):
        opp = passive if (MIX and m == 1 and passive is not None) else None
        if m % 2 == 0:
            st = football.play_match(team, opp, SECONDS, rng=random.Random(seed), loose=LOOSE)
            score += football.team_score(st, 0)
            gf += st["goals"][0]
            ga += st["goals"][1]
        else:
            st = football.play_match(opp, team, SECONDS, rng=random.Random(seed), loose=LOOSE)
            score += football.team_score(st, 1)
            gf += st["goals"][1]
            ga += st["goals"][0]
    return score / 3.0, gf / 3.0, ga / 3.0


def bench(team, rng):
    """The same test every generation: best team vs the hand-written chasers."""
    gf = ga = 0
    for m in range(2):
        seed = rng.randrange(1 << 30)
        if m % 2 == 0:
            st = football.play_match(team, None, SECONDS, rng=random.Random(seed), loose=LOOSE)
            gf += st["goals"][0]
            ga += st["goals"][1]
        else:
            st = football.play_match(None, team, SECONDS, rng=random.Random(seed), loose=LOOSE)
            gf += st["goals"][1]
            ga += st["goals"][0]
    return gf / 2, ga / 2


def main(total, chunk, seed=7, out="run1"):
    path = out + ".state"
    if os.path.exists(path):
        with open(path, "rb") as f:
            st = pickle.load(f)
        rng, pop, log = st["rng"], st["pop"], st["log"]
        best_ever, best_score, elapsed = st["best_ever"], st["best_score"], st["elapsed"]
        t0 = time.time() - elapsed
    else:
        rng = random.Random(seed)
        pop = [new_team(rng) for _ in range(POP)]
        best_ever, best_score, t0 = None, -1e9, time.time()
        log = {"seed": seed, "pop": POP, "matches_per_gen": POP * MATCHES,
               "passives": [new_team(rng) for _ in range(4)] if MIX else [],
               "seconds": SECONDS, "gens": [], "gen1": clone(pop[0])}

    passives = log.get("passives") or []
    if MIX and not passives:
        passives = [new_team(rng) for _ in range(4)]
        log["passives"] = passives
    stop = min(total, len(log["gens"]) + chunk)
    pins = {}
    for name, attr in (("BB_W_POSS", "W_POSS"), ("BB_W_CLOSE", "W_CLOSE"),
                       ("BB_W_PROG", "W_PROG"), ("BB_W_SHOT", "W_SHOT"),
                       ("BB_W_TERR", "W_TERR"), ("BB_W_GOALS_FOR", "W_GOALS_FOR"),
                       ("BB_W_GOALS_AGAINST", "W_GOALS_AGAINST")):
        v = os.environ.get(name)
        if v:
            setattr(football, attr, float(v))
            pins[attr] = float(v)
    log["weights"] = pins
    cur = os.environ.get("BB_PITCH", "")
    schedule = []
    if cur:
        for part in cur.split(","):
            w, g = part.split(":")
            schedule.append((int(g), float(w)))
    while len(log["gens"]) < stop:
        gen = len(log["gens"]) + 1
        for until, w in schedule:
            if gen <= until:
                football.PITCH_W = w
                break
        seeds = (gen * 3 + 1, gen * 3 + 2, gen * 3 + 3)
        frozen = None
        passive = passives[gen % len(passives)] if MIX else None
        scored = []
        for i, team in enumerate(pop):
            sc, gf, ga = evaluate(team, frozen, seeds, passive)
            scored.append((sc, i, gf, ga))
        scored.sort(reverse=True)
        top_score, top_i, top_gf, top_ga = scored[0]
        mean = sum(s[0] for s in scored) / POP
        bf, ba = bench(pop[top_i], rng)
        log["frozen"] = clone(pop[top_i])
        if top_score > best_score:
            best_score, best_ever = top_score, clone(pop[top_i])
        log["gens"].append({"gen": gen, "best": round(top_score, 2),
                            "mean": round(mean, 2),
                            "goals_for": round(top_gf, 2),
                            "goals_against": round(top_ga, 2),
                            "bench_for": bf, "bench_against": ba,
                            "t": round(time.time() - t0, 1)})
        print("gen %3d  best %7.2f  mean %7.2f  gf/ga %.2f/%.2f  vs chasers %.1f-%.1f  %5.1fs"
              % (gen, top_score, mean, top_gf, top_ga, bf, ba, time.time() - t0), flush=True)
        if gen in (1, 20, 40, 60, 80, 100, 125, 150, 175, 200, 250, 300, 400):
            log["snap_%d" % gen] = clone(pop[top_i])

        log.pop("frozen", None) if False else None
        with open(out + ".json", "w") as f:
            log["best"] = best_ever
            log["total_matches"] = gen * POP * MATCHES + gen * 2
            log["wall_clock"] = round(time.time() - t0, 1)
            log["genome_size"] = SIZE
            json.dump(log, f)
        with open(path, "wb") as f:
            pickle.dump({"rng": rng, "pop": pop, "log": log, "best_ever": best_ever,
                         "best_score": best_score, "elapsed": time.time() - t0}, f)

        elite = [clone(pop[s[1]]) for s in scored[:ELITES]]
        parents = [pop[s[1]] for s in scored[:max(6, POP // 3)]]
        pop = elite
        while len(pop) < POP:
            pop.append(mutate(crossover(rng.choice(parents), rng.choice(parents), rng), rng))

    log["best"] = best_ever
    log["total_matches"] = len(log["gens"]) * POP * MATCHES + len(log["gens"]) * 2
    log["wall_clock"] = round(time.time() - t0, 1)
    log["genome_size"] = SIZE
    with open(out + ".json", "w") as f:
        json.dump(log, f)
    with open(path, "wb") as f:
        pickle.dump({"rng": rng, "pop": pop, "log": log, "best_ever": best_ever,
                     "best_score": best_score, "elapsed": time.time() - t0}, f)
    print("done through gen", len(log["gens"]), "| total matches", log["total_matches"],
          "| wall clock", log["wall_clock"], "s")


if __name__ == "__main__":
    total = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    chunk = int(sys.argv[2]) if len(sys.argv) > 2 else total
    main(total, chunk, out=sys.argv[3] if len(sys.argv) > 3 else "run1")
