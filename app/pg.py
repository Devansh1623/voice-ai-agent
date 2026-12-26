"""PostgreSQL: customers, visits, calls and the schedule."""
import json
from datetime import date, datetime, timedelta, timezone

import psycopg
from psycopg.rows import dict_row

from app.config import POSTGRES_URL, ROOT


def connect():
    return psycopg.connect(POSTGRES_URL, row_factory=dict_row, connect_timeout=5)


def tomorrow() -> date:
    return date.today() + timedelta(days=1)


def reset():
    """Create the tables again and load the mock data."""
    seed = json.loads((ROOT / "data/seed.json").read_text(encoding="utf-8"))
    day = tomorrow()
    with connect() as db:
        db.execute((ROOT / "db/schema.sql").read_text(encoding="utf-8"))
        cur = db.cursor()
        cur.executemany("INSERT INTO slots VALUES (%s,%s)", seed["slots"])
        cur.executemany("INSERT INTO technicians VALUES (%s,%s)", seed["technicians"])
        cur.executemany("INSERT INTO customers VALUES (%s,%s,%s,%s)", seed["customers"])
        for v in seed["visits"]:
            cur.execute("INSERT INTO visits (id,customer_id,appliance,visit_date) VALUES (%s,%s,%s,%s)",
                        (v["id"], v["customer"], v["appliance"], day))
            cur.execute("INSERT INTO schedule VALUES (%s,%s,%s,%s)",
                        (v["id"], v["technician"], day, v["slot"]))
        cur.execute("ALTER TABLE visits ALTER COLUMN id RESTART WITH 101")
        for w in seed["waiting_list"]:
            added = datetime.now(timezone.utc) - timedelta(hours=w["hours_waiting"])
            cur.execute("INSERT INTO waiting_list VALUES (%s,%s,%s,%s,%s,%s)",
                        (w["id"], w["customer"], w["appliance"], w["preferred_slot"], w["priority"], added))


def slot_labels() -> dict[str, str]:
    with connect() as db:
        return {r["id"]: r["label"] for r in db.execute("SELECT * FROM slots ORDER BY id")}


def visits_to_call() -> list[int]:
    with connect() as db:
        rows = db.execute("SELECT id FROM visits WHERE visit_date=%s AND status='booked' ORDER BY id", (tomorrow(),))
        return [r["id"] for r in rows]


def get_visit(visit_id: int) -> dict:
    with connect() as db:
        return db.execute(
            """SELECT v.id, v.appliance, v.status, c.id AS customer_id, c.name, c.language, c.do_not_call,
                      sc.slot_id, sc.technician_id
               FROM visits v JOIN customers c ON c.id = v.customer_id
               LEFT JOIN schedule sc ON sc.visit_id = v.id WHERE v.id=%s""", (visit_id,)).fetchone()


def save_response(visit_id: int, attempt: int, outcome: str, raw: str | None):
    with connect() as db:
        db.execute("INSERT INTO call_responses (visit_id,attempt,outcome,raw_input) VALUES (%s,%s,%s,%s)",
                   (visit_id, attempt, outcome, raw))


def open_slots(for_visit: int | None = None) -> list[str]:
    """Slots with a free technician. A visit's own slot counts as open for that visit."""
    with connect() as db:
        rows = db.execute(
            """SELECT s.id FROM slots s CROSS JOIN technicians t
               LEFT JOIN schedule sc ON sc.slot_id=s.id AND sc.technician_id=t.id AND sc.visit_date=%s
               WHERE sc.visit_id IS NULL OR sc.visit_id = %s
               GROUP BY s.id ORDER BY s.id""", (tomorrow(), for_visit))
        return [r["id"] for r in rows]


def set_status(visit_id: int, status: str, problem=None, landmark=None):
    with connect() as db:
        db.execute("""UPDATE visits SET status=%s, problem=COALESCE(%s,problem),
                      landmark=COALESCE(%s,landmark) WHERE id=%s""", (status, problem, landmark, visit_id))


def release(visit_id: int, status: str):
    """Free the technician slot and record why, in one transaction."""
    with connect() as db:
        db.execute("DELETE FROM schedule WHERE visit_id=%s", (visit_id,))
        db.execute("UPDATE visits SET status=%s WHERE id=%s", (status, visit_id))


def book(visit_id: int, slot_id: str) -> int | None:
    """Put a visit in a slot with any free technician. Returns the technician, or None if full.

    We do not check first and then write: another call could take the slot in between.
    We write, and let the UNIQUE rule refuse a clash. Moving a visit keeps its old slot
    until the new one is secured.
    """
    with connect() as db:
        techs = [r["id"] for r in db.execute("SELECT id FROM technicians ORDER BY id")]
        for tech in techs:
            try:
                with db.transaction():
                    db.execute(
                        """INSERT INTO schedule VALUES (%s,%s,%s,%s)
                           ON CONFLICT (visit_id) DO UPDATE
                           SET technician_id=EXCLUDED.technician_id, slot_id=EXCLUDED.slot_id""",
                        (visit_id, tech, tomorrow(), slot_id))
                return tech
            except psycopg.errors.UniqueViolation:
                continue
    return None


def set_do_not_call(customer_id: int):
    with connect() as db:
        db.execute("UPDATE customers SET do_not_call=TRUE WHERE id=%s", (customer_id,))


def next_waiting(slot_id: str) -> dict | None:
    """Best waiting customer for a slot: highest priority, then longest wait."""
    with connect() as db:
        return db.execute(
            """SELECT w.*, c.name FROM waiting_list w JOIN customers c ON c.id=w.customer_id
               WHERE w.status='waiting' AND NOT c.do_not_call
                 AND (w.preferred_slot IS NULL OR w.preferred_slot=%s)
               ORDER BY w.priority DESC, w.added_at LIMIT 1""", (slot_id,)).fetchone()


def offer_to_waiting(entry: dict, slot_id: str) -> int | None:
    """Create a provisional visit for a waiting customer. Returns its id, or None if the slot is gone."""
    with connect() as db:
        visit_id = db.execute(
            "INSERT INTO visits (customer_id,appliance,visit_date,status) VALUES (%s,%s,%s,'provisional') RETURNING id",
            (entry["customer_id"], entry["appliance"], tomorrow())).fetchone()["id"]
    if book(visit_id, slot_id) is None:
        with connect() as db:
            db.execute("DELETE FROM visits WHERE id=%s", (visit_id,))
        return None
    with connect() as db:
        db.execute("UPDATE waiting_list SET status='offered' WHERE id=%s", (entry["id"],))
    return visit_id


def schedule_rows() -> list[dict]:
    with connect() as db:
        return db.execute((ROOT / "db/schedule_by_technician.sql").read_text(encoding="utf-8")).fetchall()
