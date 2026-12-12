"""Gap-filling rules shared by the web and Elecrow builds.

rows: list of dicts with time, phrase, text, title, author, sfw.
Returns the kid-safe rows plus fillers for empty minutes:
  1. a not-kid-safe quote for that exact minute, if any;
  2. else a kid-safe quote from the same clock time in the other half of the
     day, if nothing in it says which half (am/pm, morning, night...).
"""
import re

DAYPART = re.compile(r"\b(a\.?\s?m\b\.?|p\.?\s?m\b\.?|morning|afternoon|evening|night|tonight|"
                     r"midnight|noon|midday|dawn|dusk|sunrise|sunset|breakfast|lunch|dinner|supper)",
                     re.I)
TWENTYFOUR = re.compile(r"\b(0\d|1[3-9]|2[0-3])[:.h]?[0-5]\d\b|\bhundred hours\b|\bhours\b", re.I)


def ambiguous(q):
    return not DAYPART.search(q["text"]) and not TWENTYFOUR.search(q["phrase"])


def fill(rows):
    safe = [r for r in rows if r["sfw"]]
    have = {r["time"] for r in safe}
    out, report = list(safe), []
    for h in range(24):
        for m in range(60):
            t = f"{h:02d}:{m:02d}"
            if t in have:
                continue
            adult = [r for r in rows if r["time"] == t and not r["sfw"]]
            if adult:
                out += adult
                report.append((t, "not kid-safe", len(adult)))
                continue
            o = f"{(h + 12) % 24:02d}:{m:02d}"
            borrowed = [dict(r, time=t) for r in safe if r["time"] == o and ambiguous(r)]
            if borrowed:
                out += borrowed
                report.append((t, "borrowed from " + o, len(borrowed)))
            else:
                report.append((t, "none (time in words)", 0))
    out.sort(key=lambda r: r["time"])
    return out, report


def load_csv(path):
    import csv
    br = re.compile(r"<br\s*/?>", re.I)
    rows = []
    with open(path, encoding="utf-8") as fh:
        for r in csv.reader(fh, delimiter="|", quoting=csv.QUOTE_NONE):
            if len(r) < 5:
                continue
            rows.append({"time": r[0].strip(), "phrase": r[1].strip(),
                         "text": br.sub("\n", r[2]).strip(), "title": r[3].strip(),
                         "author": r[4].strip(),
                         "sfw": not (len(r) > 5 and r[5].strip().lower() == "nsfw")})
    return rows
