"""Load the literature-clock quote file and pick a quote for a given minute."""

import csv
import random
import re
from dataclasses import dataclass
from pathlib import Path

from .fill import fill, load_csv


@dataclass
class Quote:
    time: str          # "HH:MM"
    phrase: str        # the words in the quote that state the time
    text: str          # full quote; "\n" marks a line break
    title: str
    author: str
    sfw: bool


_BR = re.compile(r"<br\s*/?>", re.IGNORECASE)


class QuoteBook:
    def __init__(self, csv_path, kid_safe=True, avoid_authors=(), fill_gaps=True):
        self.avoid = {a.lower() for a in avoid_authors}
        self.by_minute = {}
        path = Path(csv_path)
        if not path.exists():
            raise FileNotFoundError(
                f"Quote file not found at {path}. Run install.sh, or download "
                "litclock_annotated.csv into the data/ folder."
            )
        rows = load_csv(path)
        if kid_safe and fill_gaps:
            # Kid-safe quotes, plus fillers for minutes that have none: a
            # not-kid-safe quote for that minute first, else a kid-safe one
            # borrowed from the other half of the day (see fill.py).
            rows, _ = fill(rows)
        elif kid_safe:
            rows = [r for r in rows if r["sfw"]]
        for r in rows:
            q = Quote(time=r["time"], phrase=r["phrase"], text=r["text"],
                      title=r["title"], author=r["author"], sfw=r["sfw"])
            self.by_minute.setdefault(q.time, []).append(q)
        self._last = {}

    def coverage(self):
        return len(self.by_minute)

    def pick(self, hhmm):
        """Return a random quote for HH:MM, avoiding an immediate repeat, or None."""
        options = self.by_minute.get(hhmm)
        if not options:
            return None
        # Authors in avoid_authors only appear when nobody else has this minute.
        preferred = [q for q in options if q.author.lower() not in self.avoid]
        options = preferred or options
        if len(options) > 1 and hhmm in self._last:
            options = [q for q in options if q is not self._last[hhmm]] or options
        q = random.choice(options)
        self._last[hhmm] = q
        return q
