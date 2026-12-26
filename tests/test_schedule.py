"""These need PostgreSQL running. They use its mock data and reset it."""
from concurrent.futures import ThreadPoolExecutor

import psycopg
import pytest

from app import pg


@pytest.fixture(autouse=True)
def fresh():
    pg.reset()


def test_database_refuses_double_booking():
    with pytest.raises(psycopg.errors.UniqueViolation), pg.connect() as db:
        db.execute("UPDATE schedule SET technician_id=1, slot_id='S1' WHERE visit_id=2")


def test_full_slot_returns_none_and_keeps_old_slot():
    assert "S2" not in pg.open_slots()
    assert pg.book(10, "S2") is None
    assert pg.get_visit(10)["slot_id"] == "S4"


def test_two_calls_racing_for_the_last_place():
    # S3 has one free technician. Only one of these two visits may get it.
    with ThreadPoolExecutor(2) as pool:
        got = list(pool.map(lambda v: pg.book(v, "S3"), [1, 5]))
    assert sorted(x is not None for x in got) == [False, True]


def test_waiting_list_order_and_do_not_call():
    assert pg.next_waiting("S3")["name"] == "Kavya"      # priority first
    pg.set_do_not_call(11)
    assert pg.next_waiting("S3")["name"] == "Lokesh"     # then the longest wait that fits
    assert pg.next_waiting("S2")["name"] == "Nikhil"     # only Nikhil can come at any time
