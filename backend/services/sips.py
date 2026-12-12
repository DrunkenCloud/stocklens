import calendar
import datetime as dt


def next_due(day: int, start: dt.date, end: dt.date | None, after: dt.date) -> dt.date | None:
    y, m = max(start, after).year, max(start, after).month
    for _ in range(3):
        d = dt.date(y, m, min(day, calendar.monthrange(y, m)[1]))
        if d >= start and d > after:
            return d if end is None or d <= end else None
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return None
