import datetime as dt
import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, model_validator

from db import pool
from holdings import DEFAULT_USER_ID, scheme_label
from jobs import JobAlreadyRunning, spawn_job
from services.sips import next_due

router = APIRouter()


class SipIn(BaseModel):
    code: int
    broker: str = Field(min_length=1, max_length=40)
    amount: float = Field(gt=0)
    day: int = Field(ge=1, le=31)
    start_date: dt.date
    end_date: dt.date | None = None

    @model_validator(mode="after")
    def _dates(self):
        if self.end_date and self.end_date < self.start_date:
            raise ValueError("end date is before the start date")
        return self


def list_sips(conn, code: int | None = None) -> list[dict]:
    rows = conn.execute(
        f"""
        SELECT p.id, p.code, s.name, s.plan, p.broker, p.amount, p.day, p.start_date, p.end_date,
               count(t.id) AS instalments, coalesce(sum(t.amount), 0) AS invested, max(t.date) AS last_date
        FROM mf_sips p
        JOIN mf_schemes s ON s.code = p.code
        LEFT JOIN mf_sip_instalments i ON i.sip_id = p.id
        LEFT JOIN mf_transactions t ON t.id = i.transaction_id
        WHERE p.user_id = %s {"AND p.code = %s" if code is not None else ""}
        GROUP BY p.id, s.name, s.plan ORDER BY p.created_at
        """,
        (DEFAULT_USER_ID, code) if code is not None else (DEFAULT_USER_ID,),
    ).fetchall()
    today = dt.date.today()
    return [
        {**{k: v for k, v in r.items() if k not in ("name", "plan")}, "label": scheme_label(r),
         "next_due": next_due(r["day"], r["start_date"], r["end_date"], today - dt.timedelta(days=1))}
        for r in rows
    ]


def _apply(code: int) -> None:
    try:
        spawn_job("refresh_mf", ["--codes", str(code)], trigger="auto")
    except JobAlreadyRunning:
        pass


@router.get("/sips")
def get_sips():
    with pool.connection() as conn:
        return list_sips(conn)


@router.post("/sips", status_code=201)
def add_sip(sip: SipIn):
    with pool.connection() as conn:
        if not conn.execute("SELECT 1 FROM mf_schemes WHERE code = %s", (sip.code,)).fetchone():
            raise HTTPException(status_code=404, detail="Unknown fund")
        row = conn.execute(
            """
            INSERT INTO mf_sips (user_id, code, broker, amount, day, start_date, end_date)
            VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id
            """,
            (DEFAULT_USER_ID, sip.code, sip.broker.strip(), sip.amount, sip.day, sip.start_date, sip.end_date),
        ).fetchone()
    _apply(sip.code)
    return {"id": str(row["id"])}


@router.put("/sips/{sip_id}")
def update_sip(sip_id: uuid.UUID, sip: SipIn):
    with pool.connection() as conn:
        result = conn.execute(
            """
            UPDATE mf_sips SET code = %s, broker = %s, amount = %s, day = %s, start_date = %s, end_date = %s
            WHERE id = %s AND user_id = %s
            """,
            (sip.code, sip.broker.strip(), sip.amount, sip.day, sip.start_date, sip.end_date, str(sip_id), DEFAULT_USER_ID),
        )
        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="SIP not found")
    _apply(sip.code)
    return {"status": "updated"}


@router.delete("/sips/{sip_id}", status_code=204)
def delete_sip(sip_id: uuid.UUID):
    with pool.connection() as conn:
        result = conn.execute("DELETE FROM mf_sips WHERE id = %s AND user_id = %s", (str(sip_id), DEFAULT_USER_ID))
        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="SIP not found")
