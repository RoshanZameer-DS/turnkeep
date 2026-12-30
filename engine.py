"""Knock-on delay: chain each aircraft's flights, then replay them with extra ground minutes.

Leg fields: tail, carrier, origin, dest, day, dep, arr (scheduled, minutes from 1 Oct 00:00, local),
dep_delay, arr_delay (minutes, early = negative), flt (flight number, used only to spot a repeating turn).
"""
import numpy as np
import pandas as pd

MAX_GROUND = 6 * 60  # a longer stop is an overnight or spare aircraft, not a turnaround


def link(df, min_turn_q=0.10, fit_days=None):
    """Order legs per aircraft and add the previous leg, the shortest workable turn and the passed-on delay."""
    df = df.sort_values(["tail", "dep"], kind="stable").reset_index(drop=True)
    p = df.shift(1)
    ground = df.dep - p.arr
    df["linked"] = (df["tail"] == p["tail"]) & (df.origin == p.dest) & ground.between(0, MAX_GROUND)
    df["ground"] = ground.where(df.linked)
    # shortest workable turn: a low percentile of the turns actually achieved at that airport by that carrier
    actual = (df.ground + df.dep_delay - p.arr_delay).where(df.linked)
    if fit_days:  # learn the floor from the picking period only, so the test period stays unseen
        actual = actual.where(df.day <= fit_days)
    floor = actual[actual > 0].groupby([df.carrier, df.origin]).quantile(min_turn_q)
    m = pd.Series(floor.reindex(pd.MultiIndex.from_frame(df[["carrier", "origin"]])).to_numpy(), index=df.index)
    df["slack"] = (df.ground - m.fillna(30)).clip(lower=0)
    late_in = (p.arr_delay - df.slack).where(df.linked).clip(lower=0).fillna(0)
    df["passed_on"] = np.minimum(late_in, df.dep_delay.clip(lower=0))
    df["turn"] = (df.carrier + "|" + df.origin + "|" + p.flt.astype(str) + ">" + df.flt.astype(str)).where(df.linked)
    return df


def part(df, keep):
    """A period cut out of a linked table. Each aircraft's first leg in it has no leg before it."""
    d = df[keep].reset_index(drop=True)
    start = d["tail"] != d["tail"].shift()
    d.loc[start, "linked"] = False
    d.loc[start, "passed_on"] = 0.0
    d.loc[start, "turn"] = None
    return d


def replay(df, extra):
    """Arrival delays if each leg got `extra[i]` more scheduled ground minutes before it.

    Only the passed-on part of a delay can be removed; the rest of the delay stays as it happened.
    """
    linked = df.linked.to_numpy()
    arr = df.arr_delay.to_numpy(float)
    slack = df.slack.to_numpy(float)
    passed = df.passed_on.to_numpy(float)
    extra = np.asarray(extra, float)
    new = arr.copy()
    removed = np.zeros(len(df))
    for i in np.flatnonzero(linked):
        if passed[i] <= 0:
            continue
        still = min(passed[i], max(0.0, new[i - 1] - slack[i] - extra[i]))
        removed[i] = passed[i] - still
        new[i] = arr[i] - removed[i]
    return new, removed


def outcome(df, new):
    """What changed: late arrivals (15+ min) avoided and delay minutes removed."""
    old = df.arr_delay.to_numpy(float)
    return {"late_before": int((old >= 15).sum()), "late_avoided": int(((old >= 15) & (new < 15)).sum()),
            "minutes_removed": float((np.clip(old, 0, None) - np.clip(new, 0, None)).sum())}


def rank(df, minutes=10, min_days=5):
    """Score every repeating turnaround: delay removed across the period if it alone got `minutes` more."""
    linked = df.linked.to_numpy()
    arr = df.arr_delay.to_numpy(float)
    slack, passed, turn = df.slack.to_numpy(float), df.passed_on.to_numpy(float), df.turn.to_numpy()
    seen = df.turn.value_counts()
    keep = set(seen[seen >= min_days].index)
    score = {}
    for i in np.flatnonzero(linked & (passed > 0)):
        if turn[i] not in keep:
            continue
        j, prev_new, first = i, arr[i - 1], True
        saved = late = 0.0
        while j < len(df) and linked[j] and passed[j] > 0:
            still = min(passed[j], max(0.0, prev_new - slack[j] - (minutes if first else 0)))
            cut = passed[j] - still
            if cut <= 0:
                break
            prev_new = arr[j] - cut
            saved += max(arr[j], 0) - max(prev_new, 0)
            late += arr[j] >= 15 > prev_new
            j, first = j + 1, False
        s = score.setdefault(turn[i], [0.0, 0])
        s[0] += saved
        s[1] += int(late)
    out = pd.DataFrame([(k, v[0], v[1], int(seen[k])) for k, v in score.items()],
                       columns=["turn", "minutes_removed", "late_avoided", "days"])
    return out.sort_values(["late_avoided", "minutes_removed"], ascending=False, ignore_index=True)
