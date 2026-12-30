"""builds page/index.html from the problems, the tracker and the alarm tests, so the page cannot say anything they do not."""
import json
from pathlib import Path

import validate
from tracker import No, Tracker, load

HERE = Path(__file__).parent


def refusals():
    """tries five things a quality system should never allow, on the real tracker, and keeps what it said."""
    people = {"Ruth": "responsible person", "Priya": "quality officer", "Tom": "warehouse"}
    path = [("contained", "Tom", "2026-09-07"), ("stock decided", "Ruth", "2026-09-09"), ("cause found", "Priya", "2026-09-18"), ("fix agreed", "Ruth", "2026-09-19"), ("fix done", "Tom", "2026-10-02"), ("proved", "Priya", "2026-11-09")]
    tries = [
        ("Close it the same morning", "reported", "closed", "Ruth", "2026-09-07", "It is cold again now"),
        ("Let the warehouse say the stock is fine", "contained", "stock decided", "Tom", "2026-09-08", "It feels cold to me"),
        ("Blame Tom", "stock decided", "cause found", "Priya", "2026-09-18", "Human error"),
        ("Say it is fixed after 3 days", "fix done", "proved", "Priya", "2026-10-05", "No problems so far"),
        ("Rewrite what happened", "proved", None, None, None, None),
    ]
    out = []
    for name, reach, step, who, day, note in tries:
        t = Tracker(people=people)
        t.report(1, "Fridge", "major", "Fridge 2", "Tom", "2026-09-07", "Too warm")
        for s, b, d in path:
            if t.steps(1)[-1]["step"] == reach:
                break
            t.add(1, s, b, d, "The seal had split")
        try:
            if step:
                t.add(1, step, who, day, note)
            else:
                t.db.execute("update steps set note = 'nothing happened'")
        except (No, Exception) as problem:
            words = str(problem)
        else:
            raise AssertionError(f"{name} was allowed")
        out.append([name, " ".join(w[0].upper() + w[1:] for w in words.split(". ")).replace("cause Ask", "cause. Ask") + "."])
    return out


def main():
    data, t = load()
    tests = validate.main()
    for p in data["problems"]:
        p |= t.where_is_it(p["n"], data["today"])
    closed = [p for p in data["problems"] if p["closed"]]
    page = (HERE / "page/template.html").read_text()
    page = page.replace("%%DATA%%", json.dumps({"problems": data["problems"], "people": data["people"], "change": data["change"], "tests": tests, "refusals": refusals()}, ensure_ascii=False).replace("</", "<\\/"))
    for name, value in {"CLOSED": len(closed), "OPEN": len(data["problems"]) - len(closed), "LATE": sum(p["late"] for p in closed), "HIGH": tests["bad_night"]["highest"]}.items():
        page = page.replace(f"%%{name}%%", str(value))
    assert "%%" not in page
    (HERE / "page/index.html").write_text(page)


if __name__ == "__main__":
    main()
