"""Write ui/data.js: every number on screen. Picks come from 1-15 Oct, results from 16-31 Oct."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

import engine
from load import load

MINUTES, BUDGETS = [5, 10, 15, 20], [0, 50, 100, 250, 500, 1000, 2000]

df = engine.link(load(), fit_days=15)
first, test = engine.part(df, df.day <= 15), engine.part(df, df.day > 15)
ap = pd.read_csv("data/airports.csv", usecols=["iata_code", "latitude_deg", "longitude_deg", "municipality"])
ap = ap.dropna(subset=["iata_code"]).drop_duplicates("iata_code").set_index("iata_code")

flights = df.origin.value_counts()
codes = [c for c in flights.index if c in ap.index]
by_airport = lambda d, v: pd.Series(v, index=d.index).groupby(d.origin).sum().reindex(codes, fill_value=0).round().astype(int)

ranks = {m: engine.rank(first, minutes=m) for m in MINUTES}
rng = np.random.default_rng(0)
eligible = first.turn.value_counts().loc[lambda s: s >= 5].index.to_numpy()
scen = {}
for m in MINUTES:
    for n in BUDGETS:
        out = {}
        def run(picks):
            extra = np.where(test.turn.isin(set(picks)), m, 0)
            new, removed = engine.replay(test, extra)
            return engine.outcome(test, new) | {"minutes_added": int(extra.sum())}, removed
        out["ranked"], removed = run(ranks[m].turn[:n])
        out["saved_by_airport"] = by_airport(test, removed).tolist()
        draws = [run(rng.choice(eligible, n, False))[0] for _ in range(20)]
        out["random"] = {k: int(round(np.mean([d[k] for d in draws]))) for k in draws[0]}
        scen[f"{m}-{n}"] = out

part_of_day = lambda t: ("night", "morning", "afternoon", "evening")[int(t % 1440) // 360]
usual = first[first.turn.notna()].groupby("turn").agg(airport=("origin", "first"), 
                                                      dep=("dep", lambda s: s.mod(1440).median()), ground=("ground", "median"))
fixes = {m: [{"airport": u.airport, "when": part_of_day(u.dep), "ground": int(u.ground),
              "late_avoided": int(r.late_avoided), "minutes_removed": int(r.minutes_removed), "days": int(r.days)}
             for r in ranks[m].head(25).itertuples() for u in [usual.loc[r.turn]]] for m in MINUTES}

# one aircraft's day from the test half: the pick that helps the most later flights
picks = set(ranks[10].turn[:500])
extra = np.where(test.turn.isin(picks), 10, 0)
new, removed = engine.replay(test, extra)
key = [test["tail"], test.day]
score = pd.DataFrame({"r": removed, "legs": 1, "x": extra / 10}).groupby(key).sum()
score = score[(score.legs.between(4, 6)) & (score.x == 1)]
tail, day = score.r.idxmax()
sel = (test["tail"] == tail) & (test.day == day)
sel_rows = list(zip(test.index[sel], test[sel].itertuples()))
stops = {}  # the story shows "Stop A, B..." so one aircraft's day cannot be traced to a carrier
for _, r in sel_rows:
    for c in (r.origin, r.dest):
        stops.setdefault(c, "Stop " + "ABCDEFGHIJ"[len(stops)])
story = [{"from": stops[r.origin], "to": stops[r.dest], "ground": None if pd.isna(r.ground) else int(r.ground),
          "extra": int(extra[i]), "late": int(r.arr_delay), "late_after": int(new[i])} for i, r in sel_rows]

late = df.arr_delay >= 15
data = {
    "meta": {"month": "October 2026", "picked_on": "1-15 October", "tested_on": "16-31 October",
             "flights": len(df), "linked_share": round(float(df.linked.mean()), 3),
             "passed_on_share": round(float(df.passed_on[late].sum() / df.arr_delay[late].sum()), 3),
             "test_flights": len(test), "test_late": int((test.arr_delay >= 15).sum())},
    "airports": [{"code": c, "city": str(ap.municipality.get(c, c)), "lat": round(float(ap.latitude_deg[c]), 3),
                  "lon": round(float(ap.longitude_deg[c]), 3), "flights": int(flights[c]), "passed_on": int(v)}
                 for c, v in zip(codes, by_airport(test, test.passed_on))],
    "minutes": MINUTES, "budgets": BUDGETS, "scenarios": scen, "fixes": fixes, "story": story,
}
Path("ui").mkdir(exist_ok=True)
Path("ui/data.js").write_text("window.DATA=" + json.dumps(data, separators=(",", ":")) + ";", encoding="utf-8")
print(json.dumps(data["meta"]), len(codes), "airports")
for k in ("10-100", "10-500", "10-1000", "20-500"):
    print(k, {x: scen[k][x] for x in ("ranked", "random")})
print(story)
