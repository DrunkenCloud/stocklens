import datetime as dt

from pipeline.db import connect
from pipeline.sips import allotment, due_dates, matching_entry, sip_units


def run(today: dt.date | None = None) -> tuple[int, int, int]:
    today = today or dt.date.today()
    added = matched = waiting = 0
    with connect() as conn:
        sips = conn.execute(
            "SELECT id, user_id, code, broker, amount::float, day, start_date, end_date FROM mf_sips ORDER BY created_at"
        ).fetchall()
        for sip_id, user_id, code, broker, amount, day, start, end in sips:
            done = {r[0] for r in conn.execute("SELECT due FROM mf_sip_instalments WHERE sip_id = %s", (sip_id,))}
            pending = [d for d in due_dates(day, start, end, today) if d not in done]
            if not pending:
                continue
            navs = [(d, float(n)) for d, n in conn.execute(
                "SELECT date, nav FROM mf_nav WHERE code = %s AND date >= %s ORDER BY date", (code, pending[0])
            )]
            entries = [
                {"id": i, "date": d, "amount": a} for i, d, a in conn.execute(
                    "SELECT id, date, amount FROM mf_transactions WHERE user_id = %s AND code = %s AND broker = %s AND kind = 'buy' ORDER BY date",
                    (user_id, code, broker),
                )
            ]
            taken = {r[0] for r in conn.execute(
                "SELECT transaction_id FROM mf_sip_instalments WHERE transaction_id IS NOT NULL"
            )}
            for due in pending:
                existing = matching_entry(entries, due, amount, taken)
                if existing:
                    tx_id = existing["id"]
                    taken.add(tx_id)
                    matched += 1
                    print(f"{code} {broker} {due}: matched an entry already there")
                else:
                    hit = allotment(navs, due)
                    if hit is None:
                        waiting += 1
                        print(f"{code} {broker} {due}: waiting for NAV")
                        continue
                    nav_date, nav = hit
                    (tx_id,) = conn.execute(
                        """
                        INSERT INTO mf_transactions (user_id, code, broker, kind, units, amount, date, note)
                        VALUES (%s, %s, %s, 'buy', %s, %s, %s, %s) RETURNING id
                        """,
                        (user_id, code, broker, sip_units(amount, nav), amount, nav_date, f"SIP instalment due {due:%d %b %Y}"),
                    ).fetchone()
                    added += 1
                    print(f"{code} {broker} {due}: added {sip_units(amount, nav)} units at NAV {nav} ({nav_date})")
                conn.execute("INSERT INTO mf_sip_instalments (sip_id, due, transaction_id) VALUES (%s, %s, %s)", (sip_id, due, tx_id))
            conn.commit()
    return added, matched, waiting


def main() -> None:
    added, matched, waiting = run()
    print(f"SIPs: {added} added, {matched} matched to existing entries, {waiting} waiting for NAV")


if __name__ == "__main__":
    main()
