"""The regression test for the seeded exploit -- the one worth copying into
every project. It tests that a repaired vulnerability STAYS repaired."""
from pinjamlab.domain.loan import Loan
from pinjamlab.io.loan_dao import LoanDao


def seed(db) -> LoanDao:
    db.execute("INSERT INTO members (member_id, name, max_loans) VALUES ('M-101','Ayu',2)")
    db.execute("INSERT INTO members (member_id, name, max_loans) VALUES ('M-102','Budi',2)")
    db.execute("INSERT INTO equipment (tag, model, daily_fine, state) "
               "VALUES ('LP-001','ThinkPad',50000,'AVAILABLE')")
    dao = LoanDao(db)
    dao.save(Loan("L-001", "LP-001", "M-101", 7))
    dao.save(Loan("L-002", "LP-001", "M-102", 3))
    return dao


def test_the_vulnerable_method_is_exploitable_proves_the_attack_is_real(db):
    dao = seed(db)
    leaked = dao.find_by_member_vulnerable("M-101' OR '1'='1")
    assert len(leaked) == 2  # every loan in the table, not just M-101's


def test_find_by_member_is_not_vulnerable_to_injection(db):
    dao = seed(db)
    assert dao.find_by_member("M-101' OR '1'='1") == []


def test_find_by_member_still_returns_the_real_members_loans_normally(db):
    dao = seed(db)
    assert len(dao.find_by_member("M-101")) == 1
    assert len(dao.find_by_member("M-102")) == 1


def test_a_schema_destroying_payload_is_also_inert(db):
    dao = seed(db)
    assert dao.find_by_member("'; DROP TABLE loans; --") == []
    assert len(dao.find_by_member("M-101")) == 1  # table is still there
