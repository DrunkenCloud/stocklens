CREATE TABLE stock_caps (
    isin  TEXT PRIMARY KEY,
    name  TEXT NOT NULL,
    cap   TEXT NOT NULL CHECK (cap IN ('large', 'mid', 'small')),
    as_of DATE NOT NULL
);
