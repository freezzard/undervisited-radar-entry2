# Undervisited Radar entry 2

Calibration variant for make.fun's "Undervisited Radar: Rank the Next Roblox Breakout" bounty ($500 in USDC).

https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4

A level-led forecaster: it ranks eligible games (under 25,000 visits) by sustained
level (median of the last 7 daily counts), log-slope over each game's active
window corrected by the platform median slope, day-over-day consistency,
favorite rate and session length. One-day spikes and late spikes are rejected,
fresh launches and very young games are penalised, and the platform's aggregate
drift decides whether the week is a breakout week at all.

Reads `/input/<id>.in`, writes `{"ranked": [...]}` to `/output/<id>.out`.
Python 3.13, standard library only, deterministic.
