from services.exposure import holding_asset, look_through


def fund_row(isin, name, kind, industry, pct):
    return {"isin": isin, "name": name, "holding_type": kind, "industry": industry, "pct_nav": pct}


PORTFOLIOS = {
    "F1": [fund_row("INE040A01034", "HDFC Bank", "equity", "Banks", 60.0),
           fund_row("INE154A01025", "ITC", "equity", "Diversified FMCG", 30.0),
           fund_row(None, "TREPS", "money_market", None, 10.0)],
    "F2": [fund_row("INE040A01034", "HDFC Bank", "equity", "Banks", 50.0),
           fund_row("INE002A01018", "Reliance", "equity", "Petroleum Products", 50.0)],
}
ITEMS = [
    {"label": "HDFC Bank", "kind": "stock", "isin": "INE040A01034", "value": 1000.0, "portfolio": None, "sector": "Financial Services", "asset_class": "equity"},
    {"label": "Fund One", "kind": "mf", "isin": None, "value": 2000.0, "portfolio": "F1", "sector": None, "asset_class": "equity"},
    {"label": "Fund Two", "kind": "mf", "isin": None, "value": 1000.0, "portfolio": "F2", "sector": None, "asset_class": "equity"},
    {"label": "Mystery Fund", "kind": "mf", "isin": None, "value": 500.0, "portfolio": None, "sector": None, "asset_class": "debt"},
]


def close(a, b):
    return abs(a - b) < 1e-6


def test_companies_combine_direct_and_fund_exposure():
    r = look_through(ITEMS, PORTFOLIOS, {"INE040A01034": "Banks"})
    top = r["companies"][0]
    assert (top["isin"], top["direct"], top["total"]) == ("INE040A01034", 1000.0, 1000.0 + 1200.0 + 500.0), top
    assert sorted((v["label"], v["value"]) for v in top["via"]) == [("Fund One", 1200.0), ("Fund Two", 500.0)], top
    assert close(top["weight_pct"], 2700.0 / 4500.0 * 100)
    assert r["by_kind"] == {"stock": 1000.0, "mf": 3500.0}, r["by_kind"]


def test_sectors_cover_equity_only_grouped_by_macro_sector_with_industries():
    r = look_through(ITEMS, PORTFOLIOS, {"INE040A01034": "Banks"})
    sectors = {x["sector"]: x for x in r["sectors"]}
    assert {k: v["value"] for k, v in sectors.items()} == {
        "Financial Services": 2700.0, "FMCG": 600.0, "Energy": 500.0}, sectors
    assert sectors["Financial Services"]["industries"] == [{"industry": "Banks", "value": 2700.0, "weight_pct": 2700.0 / 3800.0 * 100}]
    assert close(sum(x["weight_pct"] for x in r["sectors"]), 100.0)
    assert r["equity_total"] == 3800.0


def test_breakdown_lists_contributing_holdings_and_underlying_items():
    r = look_through(ITEMS, PORTFOLIOS, {"INE040A01034": "Banks"})
    fin = r["breakdown"]["sector:Financial Services"]
    assert fin["value"] == 2700.0
    assert [(h["label"], h["value"]) for h in fin["holdings"]] == [("Fund One", 1200.0), ("HDFC Bank", 1000.0), ("Fund Two", 500.0)], fin
    assert [(i["name"], i["tag"], i["value"], i["direct"]) for i in fin["items"]] == [("HDFC Bank", "Banks", 2700.0, 1000.0)], fin

    debt = r["breakdown"]["asset:debt"]
    assert [(h["label"], h["value"]) for h in debt["holdings"]] == [("Mystery Fund", 500.0), ("Fund One", 200.0)], debt
    assert [(i["name"], i["tag"], i["value"]) for i in debt["items"]] == [
        ("Mystery Fund", "Holdings not published", 500.0), ("TREPS", "Money market", 200.0)], debt

    mf = r["breakdown"]["kind:mf"]
    assert [h["label"] for h in mf["holdings"]] == ["Fund One", "Fund Two", "Mystery Fund"] and mf["items"] == []
    assert "breakdown" in r and all(k.split(":")[0] in ("asset", "sector", "cap", "kind") for k in r["breakdown"])


def test_assets_split_by_holding_type():
    assets = {a["asset"]: a["value"] for a in look_through(ITEMS, PORTFOLIOS, {})["assets"]}
    assert assets == {"equity": 3800.0, "debt": 700.0}, assets


def test_overlap_between_funds_is_sum_of_common_minimum_weights():
    r = look_through(ITEMS, PORTFOLIOS, {})
    assert r["overlap"] == [{"a": "Fund One", "b": "Fund Two", "pct": 50.0}], r["overlap"]
    assert close(r["coverage_pct"], 3000.0 / 3500.0 * 100)


def test_holding_asset_mapping():
    assert [holding_asset(t, n) for t, n in [
        ("equity", "x"), ("money_market", "x"), ("debt", "x"), ("cash", "x"), ("gold", "x"),
        ("fund_unit", "Nippon India Silver ETF"), ("reit", "x"), ("weird", "x"),
        ("commodity", "Gold 995 1KG BAR"), ("fund_unit", "JPMorgan US Technology Fund"), ("fund_unit", "Some Liquid Fund"),
        ("equity", "Senco Gold Limited"), ("derivative", "Bharti Airtel Ltd."), ("futures", "Nifty")]] == [
        "equity", "debt", "debt", "cash", "gold", "silver", "other", "other",
        "gold", "equity", "debt", "equity", "equity", "equity"]


def test_equity_isin_wins_over_a_wrong_holding_type():
    assert holding_asset("commodity", "Multi Commodity Exchange of India Ltd.", "INE745G01035") == "equity"
    assert holding_asset("commodity", "Gold 995 1KG BAR", None) == "gold"


def test_holdings_of_a_silver_etf_count_as_silver_even_if_mislabelled():
    portfolios = {"S": [fund_row("INE000X01010", "Silver", "equity", None, 97.0), fund_row(None, "TREPS", "cash", None, 3.0)]}
    items = [{"label": "TATSILV", "kind": "etf", "isin": None, "value": 1000.0, "portfolio": "S", "sector": None, "asset_class": "silver"}]
    r = look_through(items, portfolios, {})
    assert {a["asset"]: a["value"] for a in r["assets"]} == {"silver": 970.0, "cash": 30.0}, r["assets"]
    assert r["companies"] == [] and r["sectors"] == [], r


def test_overseas_fund_units_are_equity_in_an_overseas_sector():
    portfolios = {"U": [fund_row("LU0159052710", "JPMorgan US Technology Fund", "fund_unit", None, 100.0)]}
    items = [{"label": "US Tech FoF", "kind": "mf", "isin": None, "value": 500.0, "portfolio": "U", "sector": None, "asset_class": "equity"}]
    r = look_through(items, portfolios, {})
    assert {a["asset"]: a["value"] for a in r["assets"]} == {"equity": 500.0}
    assert {s["sector"]: s["value"] for s in r["sectors"]} == {"Overseas": 500.0}


def test_caps_split_equity_by_amfi_category():
    caps = {"INE040A01034": "large", "INE154A01025": "large"}
    portfolios = {**PORTFOLIOS, "U": [fund_row("LU0159052710", "JPMorgan US Technology Fund", "fund_unit", None, 100.0)]}
    items = ITEMS + [
        {"label": "US Tech FoF", "kind": "mf", "isin": None, "value": 400.0, "portfolio": "U", "sector": None, "asset_class": "equity"},
        {"label": "Secret Fund", "kind": "mf", "isin": None, "value": 300.0, "portfolio": None, "sector": None, "asset_class": "equity"},
    ]
    r = look_through(items, portfolios, {}, caps)
    assert [(c["cap"], c["value"]) for c in r["caps"]] == [
        ("large", 3300.0), ("unranked", 500.0), ("overseas", 400.0), ("unpublished", 300.0)], r["caps"]
    assert close(sum(c["value"] for c in r["caps"]), r["equity_total"])
    assert close(sum(c["weight_pct"] for c in r["caps"]), 100.0)
    large = r["breakdown"]["cap:large"]
    assert [(h["label"], h["value"]) for h in large["holdings"]] == [("Fund One", 1800.0), ("HDFC Bank", 1000.0), ("Fund Two", 500.0)], large
    assert [i["name"] for i in r["breakdown"]["cap:unranked"]["items"]] == ["Reliance"]


if __name__ == "__main__":
    for name, t in list(globals().items()):
        if name.startswith("test_"):
            t()
            print(f"ok  {name}")
