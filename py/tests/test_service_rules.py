"""The five fixed service-level rules, mirroring cpp/tests/test_service_rules.cpp
exactly so the two languages can be compared rule for rule."""
import pytest

from pinjamlab.domain.loan_error import QuotaExceeded, UnknownMember
from pinjamlab.io.loan_dao import LoanDao
from pinjamlab.service.loan_service import LoanService


def seeded_dao(db) -> LoanDao:
    db.execute("INSERT INTO members (member_id, name, max_loans) VALUES ('M-101','Ayu',2)")
    for tag in ("LP-001", "LP-002", "LP-003"):
        db.execute("INSERT INTO equipment (tag, model, daily_fine, state) "
                   "VALUES (?, 'Model', 50000, 'AVAILABLE')", (tag,))
    return LoanDao(db)


def test_rule1_a_successful_borrow_is_persisted_through_the_dao(db):
    dao = seeded_dao(db)
    svc = LoanService(dao, {"M-101": 2})

    loan = svc.borrow("LP-001", "M-101", 7)

    assert loan.tag == "LP-001"
    assert len(dao.find_by_member("M-101")) == 1  # really landed in SQLite


def test_rule2_an_unknown_member_is_refused_before_touching_the_dao(db):
    dao = seeded_dao(db)
    svc = LoanService(dao, {"M-101": 2})

    with pytest.raises(UnknownMember):
        svc.borrow("LP-001", "M-404", 7)
    assert dao.find_by_member("M-404") == []  # nothing was written


def test_rule3_quota_is_enforced_from_the_actual_row_count(db):
    dao = seeded_dao(db)
    svc = LoanService(dao, {"M-101": 2})

    svc.borrow("LP-001", "M-101", 7)
    svc.borrow("LP-002", "M-101", 7)
    with pytest.raises(QuotaExceeded):
        svc.borrow("LP-003", "M-101", 7)


def test_rule4_quota_is_read_fresh_from_the_database_on_every_call(db):
    # The correct fix for the worked example's Step 3 "known bug": a SECOND
    # LoanService instance, sharing the same database, must see the same
    # count -- because it comes from SQLite, not from an in-process cache.
    dao = seeded_dao(db)
    svc1 = LoanService(dao, {"M-101": 2})
    svc1.borrow("LP-001", "M-101", 7)
    svc1.borrow("LP-002", "M-101", 7)

    svc2 = LoanService(dao, {"M-101": 2})
    with pytest.raises(QuotaExceeded):
        svc2.borrow("LP-003", "M-101", 7)


def test_rule5_quota_exceeded_carries_the_numbers_a_handler_can_use(db):
    dao = seeded_dao(db)
    svc = LoanService(dao, {"M-101": 2})
    svc.borrow("LP-001", "M-101", 7)
    svc.borrow("LP-002", "M-101", 7)

    with pytest.raises(QuotaExceeded) as exc:
        svc.borrow("LP-003", "M-101", 7)
    assert exc.value.active == 2
    assert exc.value.limit == 2
