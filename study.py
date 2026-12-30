"""The honest test: pick turnarounds on 1-15 Oct, then score the same picks on 16-31 Oct."""
import numpy as np

import engine
from load import load

df = engine.link(load(), fit_days=15)
first, second = engine.part(df, df.day <= 15), engine.part(df, df.day > 15)
print(f"flights {len(df):,}  linked {df.linked.mean():.1%}  passed-on share of late-arrival minutes "
      f"{df.passed_on[df.arr_delay >= 15].sum() / df.arr_delay[df.arr_delay >= 15].sum():.1%}")
ranked = engine.rank(first, minutes=10)
rng = np.random.default_rng(0)
for n in (100, 500, 1000):
    for label, picks in (("ranked", ranked.turn[:n]),
                         ("random", rng.choice(first.turn.dropna().value_counts().loc[lambda s: s >= 5].index, n, False))):
        for half, d in (("1-15", first), ("16-31", second)):
            new, _ = engine.replay(d, np.where(d.turn.isin(set(picks)), 10, 0))
            o = engine.outcome(d, new)
            print(f"{n:5d} {label:6s} {half:5s} late avoided {o['late_avoided']:6,d} of {o['late_before']:,}  "
                  f"minutes {o['minutes_removed']:9,.0f}  turns used {d.turn.isin(set(picks)).sum():6,d}")
