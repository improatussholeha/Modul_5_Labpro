"""Fixture-free by design: every test below builds its OWN database inline,
takes no parameters, and calls no pytest API. This is deliberate -- it is
the one file in this suite that minirunner.py can ALSO execute, because
minirunner has no fixture system (importlib.import_module + vars() finds
names and calls them with zero arguments; it cannot inject a `db` argument
the way pytest's fixture resolution does).

Every OTHER file in this suite (test_dao.py, test_injection.py,
test_service_rules.py) uses the `db` pytest fixture from conftest.py and
therefore CANNOT run under minirunner -- calling `test_xxx()` with no
arguments raises TypeError, which minirunner correctly reports as ERROR,
not FAIL. That asymmetry is real and is Lab 2.3's actual finding: pytest
resolving fixtures automatically is exactly the "runtime can see itself"
feature a from-scratch runner does not have room to reimplement in thirty
lines. Run BOTH commands below and compare:

    pytest py/tests/test_runner_compat.py -v
    python -m tools.minirunner py/tests/test_runner_compat.py
"""
import sqlite3
from pathlib import Path

from pinjamlab.domain.loan import Loan
from pinjamlab.io.loan_dao import LoanDao

SCHEMA = (Path(__file__).resolve().parents[2] / "sample-data" / "schema.sql").read_text(encoding="utf-8")


def _fresh_dao() -> LoanDao:
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA)
    conn.execute("INSERT INTO members (member_id, name, max_loans) VALUES ('M-101','Ayu',2)")
    conn.execute("INSERT INTO equipment (tag, model, daily_fine, state) "
                 "VALUES ('LP-001','ThinkPad',50000,'AVAILABLE')")
    return LoanDao(conn)


def test_save_then_find_by_member_round_trips():
    dao = _fresh_dao()
    dao.save(Loan("L-001", "LP-001", "M-101", 7))
    found = dao.find_by_member("M-101")
    assert len(found) == 1
    assert found[0].id == "L-001"


def test_find_by_member_with_no_loans_is_empty():
    dao = _fresh_dao()
    assert dao.find_by_member("M-101") == []


def test_injection_string_matches_nobody():
    dao = _fresh_dao()
    dao.save(Loan("L-001", "LP-001", "M-101", 7))
    assert dao.find_by_member("M-101' OR '1'='1") == []
