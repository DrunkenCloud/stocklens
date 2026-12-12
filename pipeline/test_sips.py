import datetime as dt

from pipeline.sips import allotment, due_dates, matching_entry, sip_units

D = dt.date


def test_due_dates_monthly_clamped_and_bounded():
    assert due_dates(15, D(2026, 6, 15), None, D(2026, 9, 14)) == [D(2026, 6, 15), D(2026, 7, 15), D(2026, 8, 15)]
    assert due_dates(31, D(2026, 1, 20), None, D(2026, 4, 1)) == [D(2026, 1, 31), D(2026, 2, 28), D(2026, 3, 31)]
    assert due_dates(5, D(2026, 6, 10), D(2026, 8, 31), D(2026, 12, 1)) == [D(2026, 7, 5), D(2026, 8, 5)]
    assert due_dates(5, D(2026, 12, 20), None, D(2026, 12, 12)) == []


def test_allotment_takes_first_nav_on_or_after_due():
    navs = [(D(2026, 11, 13), 186.0), (D(2026, 11, 16), 187.2), (D(2026, 11, 17), 188.0)]
    assert allotment(navs, D(2026, 11, 15)) == (D(2026, 11, 16), 187.2)
    assert allotment(navs, D(2026, 11, 13)) == (D(2026, 11, 13), 186.0)
    assert allotment(navs, D(2026, 11, 18)) is None
    assert allotment([(D(2026, 12, 30), 1.0)], D(2026, 11, 15)) is None


def test_units_after_stamp_duty_match_icici():
    assert sip_units(5000, 50.746) == 98.525
    assert sip_units(200, 187.2) == 1.068


def test_matching_entry_finds_manual_entry_near_due_date():
    entries = [
        {"id": 1, "date": D(2026, 10, 15), "amount": 200},
        {"id": 2, "date": D(2026, 11, 16), "amount": 199.99},
        {"id": 3, "date": None, "amount": 200},
    ]
    assert matching_entry(entries, D(2026, 11, 15), 200, set())["id"] == 2
    assert matching_entry(entries, D(2026, 11, 15), 200, {2}) is None
    assert matching_entry(entries, D(2026, 11, 15), 500, set()) is None


if __name__ == "__main__":
    for name, t in list(globals().items()):
        if name.startswith("test_"):
            t()
            print(f"ok  {name}")
