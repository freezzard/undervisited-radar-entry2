"""Undervisited Radar entry 2: level-led forecaster for Roblox breakout ranking.

Reads one snapshot from /input/<id>.in (or argv[1]) and writes a ranked list
of at most 10 eligible game ids (visits < 25000) to /output/<id>.out (or argv[2]).

Method: a game breaks out when its visits plus the next 30 days reach 100,000.
The forecaster scores each eligible game by its sustained level (median of the
last 7 daily counts), its log-slope over its active window (from its first
nonzero day, corrected by the platform median slope), day-over-day
consistency, favorite rate and session length; one-day spikes and late spikes
are rejected, fresh launches and very young games are penalised, and the whole
platform's drift (aggregate last-7 over first-7 daily totals) decides whether
the week is a breakout week at all: below the gate the answer is empty.
Strong candidates are counted and the list length adapts to that count.
Standard library only. Deterministic: no randomness, ties broken by id.
"""

import json
import math
import os
import statistics
import sys


GATE_DRIFT = 1.075
STRONG_BAR = 9.0
SLOPE_WEIGHT = 11.0
FLOOR_WEIGHT = 1.0
CONS_WEIGHT = 1.0
FAV_WEIGHT = 0.5
SESS_WEIGHT = 0.2
SPIKE_SHARE = 0.30
SPIKE_TAIL = 0.60
LATE_SHARE = 0.45
LATE_TAIL = 0.35
LAUNCH_LEVEL = 1500
LAUNCH_PENALTY = 0.6
YOUNG_DAYS = 7
YOUNG_PENALTY = 0.3
MAX_VISITS = 25000
MAX_PICKS = 10


def median_of(values):
    return statistics.median(values) if values else 0.0


def log_slope(active):
    span = len(active)
    if span < 2:
        return 0.0
    xs = list(range(span))
    ys = [math.log1p(v) for v in active]
    mean_x = sum(xs) / span
    mean_y = sum(ys) / span
    denom = sum((x - mean_x) ** 2 for x in xs)
    if denom == 0.0:
        return 0.0
    return sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys)) / denom


def first_active(daily):
    for i, v in enumerate(daily):
        if v > 0:
            return i
    return -1


def game_features(game, median_slope):
    daily = game["daily_visits"]
    start = first_active(daily)
    if start < 0:
        return None
    active = daily[start:]
    slope = log_slope(active) - median_slope
    head = sum(active[:3])
    tail = sum(active[-3:]) / head if head > 0 else 0.0
    total = sum(daily)
    share = (max(daily) / total) if total > 0 else 0.0
    ups = 0
    downs = 0
    for a, b in zip(active, active[1:]):
        if b > a:
            ups += 1
        if b < a:
            downs += 1
    steps = ups + downs
    consistency = ups / steps if steps > 0 else 0.0
    visits = game["visits"]
    fav_rate = (game["favorites"] / visits) if visits > 0 else 0.0
    score = FLOOR_WEIGHT * math.log1p(median_of(daily[-7:]))
    score += SLOPE_WEIGHT * slope
    score += CONS_WEIGHT * consistency
    score += FAV_WEIGHT * fav_rate
    score += SESS_WEIGHT * math.log1p(game["avg_session_min"])
    if active[0] > LAUNCH_LEVEL:
        score -= LAUNCH_PENALTY
    if game["days_since_release"] < YOUNG_DAYS:
        score -= YOUNG_PENALTY
    return {"id": game["id"], "score": score, "share": share, "tail": tail}


def load_snapshot(path):
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def platform_drift(games):
    full = True
    for g in games:
        if len(g["daily_visits"]) < 14:
            full = False
    if full is False:
        return None
    early = sum(sum(g["daily_visits"][:7]) for g in games)
    late = sum(sum(g["daily_visits"][7:]) for g in games)
    if early <= 0:
        return None
    return late / early


def median_slope(games):
    slopes = []
    for g in games:
        start = first_active(g["daily_visits"])
        if start < 0:
            continue
        slopes.append(log_slope(g["daily_visits"][start:]))
    return median_of(slopes)


def rank_games(snapshot):
    games = snapshot["games"]
    drift = platform_drift(games)
    if drift is not None and drift < GATE_DRIFT:
        return []
    med = median_slope(games)
    scored = []
    for g in games:
        if g["visits"] >= MAX_VISITS:
            continue
        feat = game_features(g, med)
        if feat is None:
            continue
        if feat["share"] > SPIKE_SHARE and feat["tail"] < SPIKE_TAIL:
            continue
        if feat["share"] > LATE_SHARE and feat["tail"] < LATE_TAIL:
            continue
        scored.append((feat["score"], feat["id"]))
    scored.sort(key=lambda pair: (-pair[0], pair[1]))
    strong = [gid for s, gid in scored if s >= STRONG_BAR]
    if len(strong) <= 3:
        limit = 2
    elif len(strong) <= 5:
        limit = 5
    else:
        limit = MAX_PICKS
    picked = [gid for s, gid in scored[:limit] if s >= STRONG_BAR]
    return picked[:limit]


def find_case(directory):
    names = sorted(os.listdir(directory))
    for name in names:
        if name.endswith(".in"):
            return os.path.join(directory, name)
    return None


def main(argv):
    if len(argv) >= 3:
        in_path = argv[1]
        out_path = argv[2]
    else:
        in_path = find_case("/input")
        if in_path is None:
            return 1
        case_id = os.path.basename(in_path)[:-3]
        out_path = os.path.join("/output", case_id + ".out")
    snapshot = load_snapshot(in_path)
    ranked = rank_games(snapshot)
    out_dir = os.path.dirname(out_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as handle:
        json.dump({"ranked": ranked}, handle)
        handle.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
