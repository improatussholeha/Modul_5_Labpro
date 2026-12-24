"""One behaviour per test, each with its own fresh database (conftest.py)."""
import sqlite3

import pytest

from pinjamlab.domain.loan import Loan
from pinjamlab.io.loan_dao import LoanDao


def test_find_by_member_returns_only_that_members_loans(db):
    db.execute("INSERT INTO members (member_id, name, max_loans) VALUES ('M-101','Ayu',2)")
    db.execute("INSERT INTO equipment (tag, model, daily_fine, state) "
               "VALUES ('LP-001','ThinkPad',50000,'AVAILABLE')")
    db.execute("INSERT INTO members (member_id, name, max_loans) VALUES ('M-102','Budi',2)")
    db.execute("INSERT INTO equipment (tag, model, daily_fine, state) "
               "VALUES ('PR-014','Epson',35000,'AVAILABLE')")
    dao = LoanDao(db)

    dao.save(Loan("L-001", "LP-001", "M-101", 7))     # arrange
    dao.save(Loan("L-002", "PR-014", "M-102", 3))

    found = dao.find_by_member("M-101")               # act

    assert len(found) == 1                            # assert
    assert found[0].id == "L-001"


def test_find_by_member_with_no_loans_returns_empty(db):
    db.execute("INSERT INTO members (member_id, name, max_loans) VALUES ('M-101','Ayu',2)")
    assert LoanDao(db).find_by_member("M-101") == []


def test_fk_constraint_rejects_a_loan_for_a_nonexistent_member(db):
    db.execute("INSERT INTO equipment (tag, model, daily_fine, state) "
               "VALUES ('LP-001','ThinkPad',50000,'AVAILABLE')")
    dao = LoanDao(db)
    with pytest.raises(sqlite3.IntegrityError):
        dao.save(Loan("L-001", "LP-001", "GHOST", 7))


def test_fk_constraint_rejects_a_loan_for_a_nonexistent_tag(db):
    db.execute("INSERT INTO members (member_id, name, max_loans) VALUES ('M-101','Ayu',2)")
    dao = LoanDao(db)
    with pytest.raises(sqlite3.IntegrityError):
        dao.save(Loan("L-001", "GHOST-TAG", "M-101", 7))


def test_check_constraint_rejects_a_non_positive_duration(db):
    db.execute("INSERT INTO members (member_id, name, max_loans) VALUES ('M-101','Ayu',2)")
    db.execute("INSERT INTO equipment (tag, model, daily_fine, state) "
               "VALUES ('LP-001','ThinkPad',50000,'AVAILABLE')")
    dao = LoanDao(db)
    with pytest.raises(sqlite3.IntegrityError):
        dao.save(Loan("L-001", "LP-001", "M-101", 0))


def test_save_is_transactional_a_failed_insert_leaves_no_partial_row(db):
    db.execute("INSERT INTO members (member_id, name, max_loans) VALUES ('M-101','Ayu',2)")
    db.execute("INSERT INTO equipment (tag, model, daily_fine, state) "
               "VALUES ('LP-001','ThinkPad',50000,'AVAILABLE')")
    dao = LoanDao(db)
    with pytest.raises(sqlite3.IntegrityError):
        dao.save(Loan("L-001", "LP-001", "M-101", -3))
    assert dao.find_by_member("M-101") == []  # the rollback actually ran
def test_find_by_equipment_state_returns_only_matching_loans(db):
    db.execute("INSERT INTO members (member_id, name, max_loans) "
               "VALUES ('M-101','Ayu',3)")
    db.execute("INSERT INTO equipment (tag, model, daily_fine, state) "
               "VALUES ('LP-001','ThinkPad',50000,'LOANED')")
    db.execute("INSERT INTO equipment (tag, model, daily_fine, state) "
               "VALUES ('LP-002','Dell',45000,'AVAILABLE')")

    dao = LoanDao(db)
    dao.save(Loan("L-001", "LP-001", "M-101", 7))
    dao.save(Loan("L-002", "LP-002", "M-101", 3))

    found = dao.find_by_equipment_state("LOANED")

    assert len(found) == 1
    assert found[0].id == "L-001"


def test_find_by_equipment_state_returns_empty_when_no_match(db):
    dao = LoanDao(db)

    assert dao.find_by_equipment_state("REPAIR") == []


def test_find_by_equipment_state_treats_input_as_data(db):
    db.execute("INSERT INTO members (member_id, name, max_loans) "
               "VALUES ('M-101','Ayu',2)")
    db.execute("INSERT INTO equipment (tag, model, daily_fine, state) "
               "VALUES ('LP-001','ThinkPad',50000,'LOANED')")

    dao = LoanDao(db)
    dao.save(Loan("L-001", "LP-001", "M-101", 7))

    assert dao.find_by_equipment_state("LOANED' OR '1'='1") == []
def test_equipment_accepts_available_state(db):
    # Arrange
    tag = "LP-101"

    # Act
    db.execute(
        "INSERT INTO equipment (tag, model, daily_fine, state) "
        "VALUES (?, 'ThinkPad', 50000, ?)",
        (tag, "AVAILABLE"),
    )

    # Assert
    result = db.execute(
        "SELECT state FROM equipment WHERE tag = ?", (tag,)
    ).fetchone()
    assert result is not None
    assert result[0] == "AVAILABLE"


def test_equipment_accepts_loaned_state(db):
    # Arrange
    tag = "LP-102"

    # Act
    db.execute(
        "INSERT INTO equipment (tag, model, daily_fine, state) "
        "VALUES (?, 'Dell', 45000, ?)",
        (tag, "LOANED"),
    )

    # Assert
    result = db.execute(
        "SELECT state FROM equipment WHERE tag = ?", (tag,)
    ).fetchone()
    assert result is not None
    assert result[0] == "LOANED"


def test_equipment_accepts_repair_state(db):
    # Arrange
    tag = "LP-103"

    # Act
    db.execute(
        "INSERT INTO equipment (tag, model, daily_fine, state) "
        "VALUES (?, 'Asus', 40000, ?)",
        (tag, "REPAIR"),
    )

    # Assert
    result = db.execute(
        "SELECT state FROM equipment WHERE tag = ?", (tag,)
    ).fetchone()
    assert result is not None
    assert result[0] == "REPAIR"


def test_equipment_rejects_invalid_state(db):
    with pytest.raises(sqlite3.IntegrityError):
        db.execute(
            "INSERT INTO equipment (tag, model, daily_fine, state) "
            "VALUES ('LP-104','Acer',35000,'BROKEN')"
        )
        
def test_find_by_equipment_state_returns_loans_ordered_by_loan_id(db):
    # Arrange
    db.execute(
        "INSERT INTO members (member_id, name, max_loans) "
        "VALUES ('M-101', 'Ayu', 3)"
    )
    db.execute(
        "INSERT INTO equipment (tag, model, daily_fine, state) "
        "VALUES ('LP-001', 'ThinkPad', 50000, 'LOANED')"
    )

    dao = LoanDao(db)

    # Simpan data dengan urutan ID yang tidak berurutan
    dao.save(Loan("L-003", "LP-001", "M-101", 7))
    dao.save(Loan("L-001", "LP-001", "M-101", 5))
    dao.save(Loan("L-002", "LP-001", "M-101", 3))

    # Act
    found = dao.find_by_equipment_state("LOANED")

    # Assert
    assert len(found) == 3
    assert [loan.id for loan in found] == ["L-001", "L-002", "L-003"]


# Lab 1.3: original query tests (concrete values and manually calculated results).
def _seed_min_days_case(db):
    db.execute("INSERT INTO members (member_id, name, max_loans) VALUES ('M-101','Ayu',3)")
    db.execute("INSERT INTO equipment (tag, model, daily_fine, state) "
               "VALUES ('LP-001','ThinkPad',50000,'LOANED')")
    dao = LoanDao(db)
    dao.save(Loan("L-012", "LP-001", "M-101", 7))
    dao.save(Loan("L-024", "LP-001", "M-101", 13))
    return dao


def test_find_by_member_and_min_days_threshold_10_returns_one_13_day_loan(db):
    dao = _seed_min_days_case(db)
    found = dao.find_by_member_and_min_days("M-101", 10)
    assert [(loan.id, loan.days) for loan in found] == [("L-024", 13)]


def test_find_by_member_and_min_days_threshold_7_returns_two_ordered_loans(db):
    dao = _seed_min_days_case(db)
    found = dao.find_by_member_and_min_days("M-101", 7)
    assert [(loan.id, loan.days) for loan in found] == [("L-024", 13), ("L-012", 7)]


def test_find_by_member_and_min_days_threshold_14_returns_empty(db):
    dao = _seed_min_days_case(db)
    assert dao.find_by_member_and_min_days("M-101", 14) == []


# Lab 1.4: three additional tests for the next-loan-ID rule.
def _seed_next_id_references(db):
    db.execute("INSERT INTO members (member_id, name, max_loans) VALUES ('M-101','Ayu',5)")
    db.execute("INSERT INTO equipment (tag, model, daily_fine, state) "
               "VALUES ('LP-001','ThinkPad',50000,'AVAILABLE')")


def test_next_loan_id_is_1_when_there_are_no_loans(db):
    assert LoanDao(db).next_loan_id() == 1


def test_next_loan_id_is_4_after_l001_to_l003(db):
    _seed_next_id_references(db)
    dao = LoanDao(db)
    for loan_id, days in [("L-001", 1), ("L-002", 2), ("L-003", 3)]:
        dao.save(Loan(loan_id, "LP-001", "M-101", days))
    assert dao.next_loan_id() == 4


def test_next_loan_id_is_101_when_maximum_existing_id_is_l100(db):
    _seed_next_id_references(db)
    dao = LoanDao(db)
    dao.save(Loan("L-009", "LP-001", "M-101", 1))
    dao.save(Loan("L-100", "LP-001", "M-101", 2))
    assert dao.next_loan_id() == 101
