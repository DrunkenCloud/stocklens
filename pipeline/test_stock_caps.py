import io
from datetime import date

import openpyxl

from pipeline.stock_caps import file_urls, parse, period_ends


def workbook(rows):
    wb = openpyxl.Workbook()
    for r in rows:
        wb.active.append(r)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_period_ends_walk_back_half_years():
    assert period_ends(date(2026, 12, 12)) == [date(2026, 6, 30), date(2025, 12, 31), date(2025, 6, 30)]
    assert period_ends(date(2027, 1, 5), 2) == [date(2026, 12, 31), date(2026, 6, 30)]


def test_file_urls_use_amfi_names():
    assert file_urls(date(2026, 6, 30))[0] == "https://portal.amfiindia.com/spages/AverageMarketCapitalization30Jun2026.xlsx"
    assert file_urls(date(2025, 12, 31))[1].endswith("/AverageMarketCapitalization31Dec2025.xlsx")


def test_parse_reads_category_by_header_and_skips_junk():
    data = workbook([
        ["Average Market Capitalization of listed companies during the six months ended 30 June 2026"],
        ["Sr. No.", "Company name", "ISIN", "BSE Symbol", "Average of All Exchanges (Rs. Cr.)", "Categorization as per SEBI Circular dated Oct 6, 2017"],
        ["=RANK(E3,$E$3:$E$9,0)", "Reliance Industries Ltd", "INE002A01018", "RELIANCE", "=AVERAGE(D3)", "Large Cap"],
        [101, "Lupin Ltd", "ine326a01037 ", "LUPIN", 1, "Mid Cap"],
        [300, "Tiny Ltd", "INE523W01017", "TINY", 0, "Small Cap"],
        [None, "Note: something", None, None, None, None],
    ])
    assert parse(data) == [
        {"isin": "INE002A01018", "name": "Reliance Industries Ltd", "cap": "large"},
        {"isin": "INE326A01037", "name": "Lupin Ltd", "cap": "mid"},
        {"isin": "INE523W01017", "name": "Tiny Ltd", "cap": "small"},
    ]


if __name__ == "__main__":
    for name, t in list(globals().items()):
        if name.startswith("test_"):
            t()
            print(f"ok  {name}")
