import calendar
import datetime as dt
from bisect import bisect_left

STAMP_DUTY = 0.00005


def due_dates(day: int, start: dt.date, end: dt.date | None, today: dt.date) -> list[dt.date]:
    last = min(today, end) if end else today
    out = []
    y, m = start.year, start.month
    while True:
        d = dt.date(y, m, min(day, calendar.monthrange(y, m)[1]))
        if d > last:
            return out
        if d >= start:
            out.append(d)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def allotment(navs: list[tuple[dt.date, float]], due: dt.date, max_wait: int = 10) -> tuple[dt.date, float] | None:
    i = bisect_left(navs, (due,))
    if i < len(navs) and (navs[i][0] - due).days <= max_wait:
        return navs[i]
    return None


def sip_units(amount: float, nav: float) -> float:
    return round(amount * (1 - STAMP_DUTY) / nav, 3)


def matching_entry(entries: list[dict], due: dt.date, amount: float, taken: set) -> dict | None:
    for e in entries:
        if e["id"] in taken or e["date"] is None:
            continue
        if -3 <= (e["date"] - due).days <= 7 and abs(float(e["amount"]) - amount) <= max(1.0, amount * 0.01):
            return e
    return None
