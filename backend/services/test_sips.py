import datetime as dt

from services.sips import next_due

D = dt.date


def test_next_due():
    assert next_due(15, D(2026, 6, 15), None, D(2026, 12, 12)) == D(2026, 12, 15)
    assert next_due(15, D(2026, 6, 15), None, D(2026, 12, 15)) == D(2027, 1, 15)
    assert next_due(31, D(2026, 1, 1), None, D(2027, 2, 1)) == D(2027, 2, 28)
    assert next_due(5, D(2027, 3, 1), None, D(2026, 12, 12)) == D(2027, 3, 5)
    assert next_due(15, D(2026, 6, 15), D(2026, 12, 1), D(2026, 12, 12)) is None


if __name__ == "__main__":
    for name, t in list(globals().items()):
        if name.startswith("test_"):
            t()
            print(f"ok  {name}")
