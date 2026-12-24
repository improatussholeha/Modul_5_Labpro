"""The same two methods as the C++ DAO, six lines each -- and the same
seeded vulnerability, kept for the injection regression test only."""
from __future__ import annotations

import sqlite3

from ..domain.loan import Loan


class LoanDao:
    def __init__(self, db: sqlite3.Connection) -> None:
        self._db = db
    def next_loan_id(self) -> int:
        row = self._db.execute(
            "SELECT COALESCE(MAX(CAST(SUBSTR(loan_id, 3) AS INTEGER)), 0) "
            "FROM loans WHERE loan_id GLOB 'L-[0-9]*'"
        ).fetchone()
        return row[0] + 1
    def find_by_member(self, member_id: str) -> list[Loan]:
        # Parameterized query
        rows = self._db.execute(
            "SELECT loan_id, tag, member_id, days FROM loans WHERE member_id = ?",
            (member_id,),
        )
        return [Loan(r[0], r[1], r[2], r[3]) for r in rows]

    def find_by_equipment_state(self, state: str) -> list[Loan]:
        rows = self._db.execute(
            "SELECT l.loan_id, l.tag, l.member_id, l.days "
            "FROM loans l "
            "JOIN equipment e ON l.tag = e.tag "
            "WHERE e.state = ? "
            "ORDER BY l.loan_id ASC "
            "LIMIT 100",
            (state,),
        )
        return [Loan(r[0], r[1], r[2], r[3]) for r in rows]

    def save(self, loan: Loan) -> None:
        with self._db:
            self._db.execute(
                "INSERT INTO loans (loan_id, tag, member_id, days) "
                "VALUES (?, ?, ?, ?)",
                (loan.id, loan.tag, loan.member_id, loan.days),
            )

    def find_by_member_and_min_days(self, member_id: str, min_days: int) -> list[Loan]:
        """Return one member's loans at or above a minimum duration."""
        rows = self._db.execute(
            "SELECT loan_id, tag, member_id, days FROM loans "
            "WHERE member_id = ? AND days >= ? "
            "ORDER BY days DESC, loan_id ASC",
            (member_id, min_days),
        )
        return [Loan(r[0], r[1], r[2], r[3]) for r in rows]

    def find_by_member_vulnerable(self, member_id: str) -> list[Loan]:
        rows = self._db.execute(
           "SELECT loan_id, tag, member_id, days FROM loans WHERE member_id = ?",
           (member_id,),
        )
        return [Loan(r[0], r[1], r[2], r[3]) for r in rows]
