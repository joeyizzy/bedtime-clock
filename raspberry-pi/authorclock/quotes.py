"""Load the literature-clock quote file and pick a quote for a given minute."""

import csv
import random
import re
from dataclasses import dataclass
from pathlib import Path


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
    def __init__(self, csv_path, kid_safe=True, avoid_authors=()):
        self.avoid = {a.lower() for a in avoid_authors}
        self.by_minute = {}
        path = Path(csv_path)
        if not path.exists():
            raise FileNotFoundError(
                f"Quote file not found at {path}. Run install.sh, or download "
                "litclock_annotated.csv into the data/ folder."
            )
        with path.open(encoding="utf-8") as fh:
            for row in csv.reader(fh, delimiter="|", quoting=csv.QUOTE_NONE):
                if len(row) < 5:
                    continue
                sfw = (row[5].strip().lower() != "nsfw") if len(row) > 5 else True
                if kid_safe and not sfw:
                    continue
                q = Quote(
                    time=row[0].strip(),
                    phrase=row[1].strip(),
                    text=_BR.sub("\n", row[2]).strip(),
                    title=row[3].strip(),
                    author=row[4].strip(),
                    sfw=sfw,
                )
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
