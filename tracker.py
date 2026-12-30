"""follows a problem from the first report to closed, and refuses anything a quality system should refuse.

every step goes in as a new line and nothing is ever changed or deleted. each line carries a fingerprint of the one before it,
so if somebody edits an old one, everything after it stops matching.
"""
import hashlib
import json
import sqlite3
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
ORDER = ["reported", "contained", "stock decided", "cause found", "fix agreed", "fix done", "proved", "closed"]
NEXT = {a: {b} for a, b in zip(ORDER, ORDER[1:])}
NEXT["fix done"] = {"proved", "did not work"}
NEXT["did not work"] = {"fix agreed"}  # back to the drawing board
ONLY = {"stock decided": {"responsible person"}, "closed": {"responsible person"}, "fix agreed": {"responsible person", "deputy responsible person"}}
DAYS_TO_PROVE = 28  # you cannot say a fix worked the morning after
DAYS_TO_CLOSE = 60
LAZY = ("human error", "carelessness", "forgot", "staff error", "not paying attention")


class No(Exception):
    """the step was refused, and the words say why."""


class Tracker:
    def __init__(self, path=":memory:", people=None):
        self.db = sqlite3.connect(path)
        self.people = people or {}
        self.db.executescript("""
            create table if not exists problems (n integer primary key, title text not null, harm text not null check (harm in ('minor', 'major', 'critical')), place text not null);
            create table if not exists steps (id integer primary key, n integer not null references problems, step text not null, who text not null, day text not null, note text not null, before text not null, print text not null);
            create trigger if not exists no_edits before update on steps begin select raise(abort, 'steps cannot be changed'); end;
            create trigger if not exists no_deleting before delete on steps begin select raise(abort, 'steps cannot be deleted'); end;
        """)

    def steps(self, n):
        return [dict(zip(("step", "who", "day", "note"), r)) for r in self.db.execute("select step, who, day, note from steps where n = ? order by id", (n,))]

    @staticmethod
    def fingerprint(before, *parts):
        return hashlib.sha256(json.dumps([before, *parts]).encode()).hexdigest()

    def add(self, n, step, who, day, note, cause=""):
        so_far = self.steps(n)
        if who not in self.people:
            raise No(f"{who} does not work here")
        if not note.strip():
            raise No("say what happened")
        if not so_far and step != "reported":
            raise No("it has to be reported first")
        if so_far:
            last = so_far[-1]
            if step not in NEXT.get(last["step"], set()):
                raise No(f"{step} cannot come after {last['step']}")
            if day < last["day"]:
                raise No("that is earlier than the step before it")
        if step in ONLY and self.people[who] not in ONLY[step]:
            raise No(f"only the {' or '.join(sorted(ONLY[step]))} can do that")
        if step == "cause found" and any(w in (cause + " " + note).lower() for w in LAZY):
            raise No("that is not a cause. ask why it was possible to get it wrong")
        if step in ("proved", "did not work"):
            done = next(s for s in reversed(so_far) if s["step"] == "fix done")
            waited = (date.fromisoformat(day) - date.fromisoformat(done["day"])).days
            if step == "proved" and waited < DAYS_TO_PROVE:
                raise No(f"it has only been {waited} days, wait for {DAYS_TO_PROVE}")
            if step == "proved" and who == done["who"]:
                raise No("somebody else has to check it")
        if step == "closed" and who == so_far[-1]["who"]:
            raise No("the person who checked it cannot also close it")
        before = (self.db.execute("select print from steps order by id desc limit 1").fetchone() or [""])[0]
        self.db.execute("insert into steps (n, step, who, day, note, before, print) values (?, ?, ?, ?, ?, ?, ?)", (n, step, who, day, note, before, self.fingerprint(before, n, step, who, day, note)))
        self.db.commit()

    def report(self, n, title, harm, place, who, day, note):
        self.db.execute("insert into problems values (?, ?, ?, ?)", (n, title, harm, place))
        self.add(n, "reported", who, day, note)

    def untouched(self):
        """works every fingerprint out again. returns the id of the first line that does not match, or None if they all do."""
        before = ""
        for i, n, step, who, day, note, said_before, said in self.db.execute("select * from steps order by id"):
            if said_before != before or said != self.fingerprint(before, n, step, who, day, note):
                return i
            before = said
        return None

    def where_is_it(self, n, today):
        steps = self.steps(n)
        start, last = date.fromisoformat(steps[0]["day"]), steps[-1]
        closed = last["step"] == "closed"
        days = ((date.fromisoformat(last["day"]) if closed else date.fromisoformat(today)) - start).days
        return {"closed": closed, "last": last["step"], "days": days, "late": days > DAYS_TO_CLOSE, "tries": sum(s["step"] == "fix done" for s in steps)}


def load(path=HERE / "problems.json"):
    """plays all 15 problems through the tracker in the order they really happened, so every rule gets checked on every step."""
    data = json.loads(Path(path).read_text())
    t = Tracker(people=data["people"])
    everything = sorted((s["on"], p["n"], i, p, s) for p in data["problems"] for i, s in enumerate(p["steps"]))
    for day, n, i, p, s in everything:
        if i == 0:
            t.report(n, p["title"], p["harm"], p["where"], s["by"], day, s["note"])
        else:
            t.add(n, s["step"], s["by"], day, s["note"], cause=p["cause"])
    return data, t


if __name__ == "__main__":
    data, t = load()
    for p in data["problems"]:
        w = t.where_is_it(p["n"], data["today"])
        print(f"{p['n']:3} {'closed' if w['closed'] else 'open':7}{w['days']:4} days  {p['title']}" + ("  took too long" if w["late"] else "") + (f"  {p['late_because']}" if p["late_because"] else ""))
    print("nobody has touched the records" if t.untouched() is None else f"line {t.untouched()} has been changed")
