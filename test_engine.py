"""python -m pytest -q"""
import pandas as pd

import engine


def legs():
    """One aircraft, three flights, 40 min scheduled on the ground; the first lands 60 late."""
    rows = [("T", "c", "A", "B", 0, 100, 60, 60, "1"),
            ("T", "c", "B", "C", 140, 240, 50, 50, "2"),
            ("T", "c", "C", "D", 280, 380, 40, 40, "3")]
    return pd.DataFrame(rows, columns=["tail", "carrier", "origin", "dest", "dep", "arr", "dep_delay", "arr_delay", "flt"])


def test_delay_is_passed_down_the_chain():
    d = engine.link(legs())
    assert d.linked.tolist() == [False, True, True]
    assert d.slack.tolist()[1:] == [10, 10]  # shortest turn here is 30 of 40 scheduled
    assert d.passed_on.tolist() == [0, 50, 40]


def test_extra_minutes_help_every_later_flight():
    d = engine.link(legs())
    new, removed = engine.replay(d, [0, 10, 0])
    assert new.tolist() == [60, 40, 30]
    assert removed.tolist() == [0, 10, 10]


def test_no_extra_changes_nothing():
    d = engine.link(legs())
    assert engine.replay(d, [0, 0, 0])[0].tolist() == d.arr_delay.tolist()


def test_cut_period_does_not_chain_to_another_aircraft():
    other = legs().assign(tail="U")
    d = engine.link(pd.concat([legs(), other]))
    cut = engine.part(d, d.index != 3)  # drop the second aircraft's first leg
    assert cut.linked.tolist() == [False, True, True, False, True]
    assert engine.outcome(cut, engine.replay(cut, [0] * 5)[0])["minutes_removed"] == 0


def test_rank_matches_replay():
    d = engine.link(legs())
    top = engine.rank(d, minutes=10, min_days=1)
    assert top.turn.iloc[0] == "c|B|1>2" and top.minutes_removed.iloc[0] == 20
