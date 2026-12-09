"""Spell the time out in words, for the few minutes that have no quote."""

_NUM = ["twelve", "one", "two", "three", "four", "five", "six", "seven",
        "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen",
        "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty",
        "twenty-one", "twenty-two", "twenty-three", "twenty-four",
        "twenty-five", "twenty-six", "twenty-seven", "twenty-eight",
        "twenty-nine"]


def _minutes(n):
    if n == 15:
        return "quarter"
    if n == 30:
        return "half"
    word = _NUM[n]
    return word + (" minute" if n == 1 else " minutes")


def time_in_words(hour, minute):
    h12 = hour % 12
    nxt = (hour + 1) % 12
    if minute == 0:
        if hour == 0:
            return "midnight"
        if hour == 12:
            return "noon"
        return f"{_NUM[h12]} o'clock"
    if minute <= 30:
        return f"{_minutes(minute)} past {_NUM[h12]}"
    return f"{_minutes(60 - minute)} to {_NUM[nxt]}"
