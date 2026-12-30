"""proves the new fridge alarm works before anybody relies on it, and writes down what happened.

installation asks if the right thing was put in properly. operation asks if it does what it says on a bench.
performance asks if it copes with real nights. the operation and performance tests here really run, on the code in fridge.py.
the installation checks are about a machine that does not exist, so they are made up like the rest of the store.
"""
import json
from pathlib import Path

from fridge import SILENT, WAIT, alarm, average_that_counts_heat, minutes_above, night

HERE = Path(__file__).parent
FIRST_SETUP = ["Dele"]  # what went live in October. one phone

INSTALLED = [
    ("I1", "The sensor is the one we ordered", "Serial number matches the order", "Matches"),
    ("I2", "It was compared with a thermometer we trust", "Within 0.5 at 2, 5 and 8 degrees", "0.1, 0.2 and 0.1 out"),
    ("I3", "It is in the warmest part of the fridge", "Top shelf near the door, from the map made in June", "Top shelf near the door"),
    ("I4", "It carries on when the power goes", "At least 4 hours on battery", "6 hours 20 minutes"),
]


def steady(c, minutes=60):
    return [(t, c) for t in range(0, minutes + 1, 5)]


def operation():
    """each one is a name, what should happen, what did happen and if that is a pass."""
    door = steady(5, 20) + [(25, 9.1)] + [(t, 5.2) for t in range(30, 61, 5)]
    warm = steady(5, 20) + [(t, 8.1) for t in range(25, 61, 5)]
    cold = steady(5, 20) + [(t, 1.9) for t in range(25, 61, 5)]
    edge = steady(8.0)
    lost = steady(5, 20) + [(t, None) for t in range(25, 61, 5)]
    everyone = ["Dele"]
    checks = [
        ("O1", "Goes just over 8 and stays there", f"Rings after {WAIT} minutes", alarm(warm, everyone, everyone), lambda r: r["rang"] == 35 and r["why"] == "too warm"),
        ("O2", "Goes just under 2 and stays there", f"Rings after {WAIT} minutes", alarm(cold, everyone, everyone), lambda r: r["rang"] == 35 and r["why"] == "too cold"),
        ("O3", "Sits at exactly 8.0", "Stays quiet, because 8 is allowed", alarm(edge, everyone, everyone), lambda r: r["rang"] is None),
        ("O4", "Somebody opens the door for 5 minutes", "Stays quiet", alarm(door, everyone, everyone), lambda r: r["rang"] is None),
        ("O5", "The sensor stops sending", f"Rings after {SILENT} minutes with nothing", alarm(lost, everyone, everyone), lambda r: r["rang"] == 35 and r["why"] == "no reading"),
        ("O6", "Dele does not pick up", "Somebody else gets rung", alarm(warm, FIRST_SETUP, []), lambda r: len({p for _, p in r["calls"]}) > 1),
    ]
    return [{"id": i, "what": w, "should": s, "did": tell(r), "pass": ok(r), "added": "22 December, after problem 15" if i == "O6" else "Before it went live"} for i, w, s, r, ok in checks]


def tell(r):
    if r["rang"] is None:
        return "Stayed quiet"
    rung = " then ".join(p for _, p in r["calls"])
    return f"Rang at {r['rang']} minutes, {r['why']}, rang {rung}" + ("" if r["answered"] is not None else ", nobody answered")


def performance():
    good, bad = night(), night(leak=0.8)
    quiet = [alarm(night(room=room), ["Dele"], ["Dele"]) for room in (17, 19, 21, 23)]
    caught = alarm(bad, ["Dele"], ["Dele"])
    too_warm_from = next(t for t, c in bad if c > 8)
    return [
        {"id": "P1", "what": "4 ordinary nights, with the room from 17 to 23 degrees", "should": "Never rings", "did": f"Rang {sum(q['rang'] is not None for q in quiet)} times", "pass": all(q["rang"] is None for q in quiet), "added": "Before it went live"},
        {"id": "P2", "what": "The night of problem 1 played again, with the split seal", "should": "Rings, and somebody answers inside 20 minutes of it going over 8", "did": f"Went over 8 at {too_warm_from} minutes, rang at {caught['rang']} and Dele answered. It was {dict(bad)[caught['rang']]} degrees by then", "pass": caught["answered"] is not None and caught["answered"] - too_warm_from <= 20, "added": "Before it went live"},
    ], {"readings": bad, "good": good, "highest": max(c for _, c in bad), "minutes_above": minutes_above(bad), "average": round(sum(c for _, c in bad) / len(bad), 1), "average_that_counts_heat": round(average_that_counts_heat(bad), 1), "would_have_rung": caught["rang"]}


def main():
    performed, bad_night = performance()
    installed = [{"id": i, "what": w, "should": s, "did": d, "pass": True, "added": "Before it went live"} for i, w, s, d in INSTALLED]
    result = {"installed": installed, "operation": operation(), "performance": performed, "bad_night": bad_night}
    (HERE / "validation.json").write_text(json.dumps(result, indent=1))
    return result


if __name__ == "__main__":
    for part, tests in list(main().items())[:3]:
        print(part)
        for t in tests:
            print("  ", t["id"], "pass" if t["pass"] else "FAIL", t["what"], "|", t["did"])
