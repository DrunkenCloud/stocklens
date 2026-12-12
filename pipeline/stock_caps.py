import io
from datetime import date

import openpyxl

HOSTS = ["https://portal.amfiindia.com/spages", "https://www.amfiindia.com/Themes/Theme1/downloads"]
CAPS = {"large cap": "large", "mid cap": "mid", "small cap": "small"}


def period_ends(today: date, count: int = 3) -> list[date]:
    ends = []
    y = today.year
    while len(ends) < count:
        for d in (date(y, 12, 31), date(y, 6, 30)):
            if d <= today and len(ends) < count:
                ends.append(d)
        y -= 1
    return ends


def file_urls(end: date) -> list[str]:
    name = f"AverageMarketCapitalization{end.day}{end.strftime('%b')}{end.year}.xlsx"
    return [f"{h}/{name}" for h in HOSTS]


def parse(data: bytes) -> list[dict]:
    ws = openpyxl.load_workbook(io.BytesIO(data), read_only=True).worksheets[0]
    cols = None
    out = {}
    for row in ws.iter_rows(values_only=True):
        cells = [str(c).strip() if c is not None else "" for c in row]
        if cols is None:
            if "ISIN" in cells:
                cols = {
                    "isin": cells.index("ISIN"),
                    "name": next(i for i, c in enumerate(cells) if c.lower().startswith("company")),
                    "cap": next(i for i, c in enumerate(cells) if c.lower().startswith("categori")),
                }
            continue
        cap = CAPS.get(cells[cols["cap"]].lower()) if len(cells) > cols["cap"] else None
        isin = cells[cols["isin"]].upper()
        if cap and len(isin) == 12:
            out[isin] = {"isin": isin, "name": cells[cols["name"]], "cap": cap}
    if cols is None:
        raise ValueError("no ISIN header row in AMFI market cap file")
    return list(out.values())
