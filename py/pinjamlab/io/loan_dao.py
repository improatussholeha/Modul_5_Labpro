"""The same two methods as the C++ DAO, six lines each -- and the same
seeded vulnerability, kept for the injection regression test only."""
from __future__ import annotations

import sqlite3

from ..domain.loan import Loan


class LoanDao:
    def __init__(self, db: sqlite3.Connection) -> None:
        self._db = db

    def find_by_member(self, member_id: str) -> list[Loan]:
        # The ? is a BOUND PARAMETER, not string formatting. The tuple is
        # the data. Note the trailing comma -- (member_id) is not a tuple.
        rows = self._db.execute(
            "SELECT loan_id, tag, member_id, days FROM loans WHERE member_id = ?",
            (member_id,),
        )
        return [Loan(r[0], r[1], r[2], r[3]) for r in rows]

    def save(self, loan: Loan) -> None:
        with self._db:  # transaction: commit on success, rollback on exception
            self._db.execute(
                "INSERT INTO loans (loan_id, tag, member_id, days) "
                "VALUES (?, ?, ?, ?)",
                (loan.id, loan.tag, loan.member_id, loan.days),
            )

    def find_by_member_vulnerable(self, member_id: str) -> list[Loan]:
        """THE SEEDED VULNERABILITY (Lab 2.2's exploit target): member_id is
        interpolated directly into the SQL text. Never called from save(),
        find_by_member(), or service/ -- only from the injection test and
        the exploit-inputs.txt capture."""
        sql = f"SELECT loan_id, tag, member_id, days FROM loans WHERE member_id = '{member_id}'"
        rows = self._db.execute(sql)
        return [Loan(r[0], r[1], r[2], r[3]) for r in rows]
