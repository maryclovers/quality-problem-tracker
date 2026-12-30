"""the fridge, its thermometer and its alarm. the alarm is the part that would be real, and the fridge is there to test it on.

the fridge warms up the way anything cold does in a warm room (Newton's law of cooling). a good seal keeps the motor winning,
a split one lets it lose slowly.
"""
import math

LOW, HIGH = 2.0, 8.0
EVERY = 5         # minutes between readings
WAIT = 10         # minutes out of range before it rings, so that opening the door does not set it off
SILENT = 15       # minutes with no reading before it rings anyway
RING_FOR = 10     # minutes before it gives up on one person and tries the next


def night(room=21.0, start=4.5, leak=0.0, hours=11, leak_from=1.0, motor=9.2, loss=0.45):
    """one reading every 5 minutes. loss is how fast heat gets in for each degree of difference, leak is the split seal on top of that."""
    temperature, readings = start, []
    for i in range(int(hours * 60 / EVERY) + 1):
        t = i * EVERY
        readings.append((t, round(temperature, 1)))
        getting_in = loss + (leak if t >= leak_from * 60 else 0)
        cooling = min(motor, max(0, loss * (room - start) + 4 * (temperature - start)))  # works harder as it warms up, until it has nothing left
        temperature += (getting_in * (room - temperature) - cooling) * EVERY / 60
    return readings


def minutes_above(readings, limit=HIGH):
    return sum(EVERY for _, c in readings if c is not None and c > limit)


def average_that_counts_heat(readings, energy=83.144):
    """mean kinetic temperature. medicines spoil faster and faster as they warm up, so one hot hour hurts more than two mild ones
    and an ordinary average hides that. energy is the usual 83.144 kJ per mole. it does not decide anything here. the maker does."""
    kelvin = [c + 273.15 for _, c in readings if c is not None]
    r = 0.008314472
    return (energy / r) / -math.log(sum(math.exp(-energy / (r * k)) for k in kelvin) / len(kelvin)) - 273.15


def alarm(readings, people, answers=()):
    """reads the log and says when it rang, why, who it rang and when somebody answered."""
    calls, out_since, last_seen, reason = [], None, 0, None
    for t, c in readings:
        if c is None:
            if t - last_seen >= SILENT:
                reason = "no reading"
        else:
            last_seen = t
            if LOW <= c <= HIGH:
                out_since = None
            else:
                out_since = t if out_since is None else out_since
                if t - out_since >= WAIT:
                    reason = "too warm" if c > HIGH else "too cold"
        if reason:
            for i, person in enumerate(people):
                rang = t + i * RING_FOR
                calls.append((rang, person))
                if person in answers:
                    return {"rang": t, "why": reason, "calls": calls, "answered": rang}
            return {"rang": t, "why": reason, "calls": calls, "answered": None}
    return {"rang": None, "why": "", "calls": [], "answered": None}
