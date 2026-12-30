import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from fridge import alarm, average_that_counts_heat, minutes_above, night
from tracker import No, Tracker, load
from validate import main

PEOPLE = {"Ruth": "responsible person", "Priya": "quality officer", "Tom": "warehouse", "Grace": "deputy responsible person"}


@pytest.fixture
def t():
    t = Tracker(people=PEOPLE)
    t.report(1, "Fridge", "major", "Fridge 2", "Tom", "2026-09-01", "Too warm")
    return t


def upto(t, step):
    path = [("contained", "Tom", "2026-09-01"), ("stock decided", "Ruth", "2026-09-02"), ("cause found", "Priya", "2026-09-05"), ("fix agreed", "Ruth", "2026-09-06"), ("fix done", "Tom", "2026-09-10"), ("proved", "Priya", "2026-10-20")]
    for name, who, day in path:
        t.add(1, name, who, day, "The seal had split")
        if name == step:
            return


def test_a_step_cannot_be_skipped(t):
    with pytest.raises(No, match="cannot come after"):
        t.add(1, "closed", "Ruth", "2026-09-02", "All fine")


def test_only_the_responsible_person_decides_about_stock(t):
    upto(t, "contained")
    with pytest.raises(No, match="responsible person"):
        t.add(1, "stock decided", "Priya", "2026-09-02", "Looks fine")


def test_human_error_is_not_a_cause(t):
    upto(t, "stock decided")
    with pytest.raises(No, match="ask why"):
        t.add(1, "cause found", "Priya", "2026-09-05", "Human error")


def test_you_cannot_prove_a_fix_the_next_day(t):
    upto(t, "fix done")
    with pytest.raises(No, match="wait for 28"):
        t.add(1, "proved", "Priya", "2026-09-11", "Seems good")


def test_the_person_who_fixed_it_does_not_mark_it(t):
    upto(t, "fix done")
    with pytest.raises(No, match="somebody else"):
        t.add(1, "proved", "Tom", "2026-10-20", "Seems good")


def test_a_fix_that_failed_goes_back(t):
    upto(t, "fix done")
    t.add(1, "did not work", "Priya", "2026-09-12", "It happened again")
    with pytest.raises(No):
        t.add(1, "closed", "Ruth", "2026-09-13", "Close it anyway")
    t.add(1, "fix agreed", "Ruth", "2026-09-13", "A better fix")


def test_nothing_can_be_rewritten(t):
    with pytest.raises(sqlite3.DatabaseError, match="cannot be changed"):
        t.db.execute("update steps set note = 'nothing happened'")
    with pytest.raises(sqlite3.DatabaseError, match="cannot be deleted"):
        t.db.execute("delete from steps")


def test_it_notices_if_somebody_gets_round_that(t):
    upto(t, "proved")
    assert t.untouched() is None
    t.db.execute("drop trigger no_edits")
    t.db.execute("update steps set note = 'nothing happened' where id = 3")
    assert t.untouched() == 3


def test_all_15_follow_the_rules_and_every_late_one_has_a_reason():
    data, t = load()
    assert len(data["problems"]) == 15 and t.untouched() is None
    for p in data["problems"]:
        w = t.where_is_it(p["n"], data["today"])
        assert w["closed"] or p["late_because"] or w["days"] <= 60


def test_the_warm_average_is_never_below_the_ordinary_one():
    log = night(leak=0.8)
    assert average_that_counts_heat(log) > sum(c for _, c in log) / len(log)
    assert average_that_counts_heat([(0, 5.0), (5, 5.0)]) == pytest.approx(5.0)


def test_the_story_matches_the_log():
    data, _ = load()
    note = data["problems"][0]["steps"][2]["note"]
    log = night(leak=0.8)
    h, m = divmod(minutes_above(log), 60)
    assert f"{h} hours and {m} minutes" in note and f"{max(c for _, c in log)}" in note


def test_everything_passed_except_the_one_nobody_thought_of():
    r = main()
    assert [t["id"] for t in r["installed"] + r["operation"] + r["performance"] if not t["pass"]] == ["O6"]


def test_with_two_phones_the_second_one_rings():
    log = night(leak=0.8)
    r = alarm(log, ["Dele", "Ruth"], ["Ruth"])
    assert r["answered"] == r["rang"] + 10
