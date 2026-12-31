# Medicines Quality Tracker

**The medicines fridge was too warm all night.**

**[Click through it](https://maryclovers.github.io/quality-tracker/)**

Tom comes in at ten to seven, the screen says 13.6, and there are 212 packs in there that should have been between 2 and 8. What happens next is not one decision, it is about seven, and different people have to make them.

So I built the thing that keeps track. It follows a problem from "I found this" to "it is fixed and here is how we know", with somebody's name and a date on every step.

The store is made up, and so are the 15 problems. I wrote them from the kind of thing that goes wrong in a medicines store, a box to the wrong pharmacy, a controlled drug that will not add up, two people sharing a login.

## What it will not let you do

This is the bit I like. You cannot

- close something the same morning you found it
- decide the stock is safe unless you are the responsible person
- write "human error" as the cause. It asks why it was possible to get it wrong
- say your fix worked after 3 days, or be the one who checks your own fix
- go back and change what somebody wrote. Every line carries a fingerprint of the line before, so if one is edited the rest stop matching

## Where the 15 are now

10 are closed and 5 are open. 2 of the closed ones took more than the 60 days I set. One of those is number 7, the same box sent twice. The first fix was to tell everybody to be careful, and a month later it happened again, so it had to go round a second time and get fixed in the computer.

There is a difference between fixing the problem and stopping it coming back. A new seal fixes this fridge. It does nothing for the next one that breaks on a Sunday night, which is why that problem also asks for a new alarm.

## The alarm, and what I missed

The change to the alarm is written up the proper way, what could go wrong, who said yes, and three sets of tests before anybody relies on it. Is the right thing installed (IQ), does it do what it should (OQ), and does it cope with real nights (PQ). For the last one I played the bad night again. It goes over 8 at 21:25 and the alarm rings at 21:35.

All of it passed and then it failed anyway. In the story, Dele's phone is on silent, it rings at ten past two and there is nobody after him. I tested that the alarm rings and I never tested what happens when nobody picks up. It is test O6 now and it still fails, because the fix is not in yet.

## The two averages

The ordinary average of that night is 12.1 degrees. Heat damage speeds up as things get warmer, so there is another one that counts the hot hours more, mean kinetic temperature, and that says 12.5. It is useful for talking to the maker. It does not decide anything by itself, the maker does, and one of the six would not say yes, so 18 packs got destroyed.

## What this is not

It is not a system you could use tomorrow. There is no login, so it believes whatever name you give it, and the 4 installation checks are about a sensor that does not exist. Nobody who runs a real store has looked at it yet either.

## Run it

```bash
pip install pytest
python tracker.py        # where all 15 are
python validate.py       # runs the alarm tests
python build_page.py     # makes the web page
python -m pytest
```

`tracker.py` has the rules and uses SQLite, which comes with Python. `fridge.py` has the fridge and its alarm. `write_problems.py` has the story.

Written by Clovers Akitoye. The steps follow what the EU guidelines on [Good Distribution Practice](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:52013XC1123(01)) ask for, deviations written down and looked into, and actions that are checked to see if they worked.
