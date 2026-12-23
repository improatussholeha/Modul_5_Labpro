"""Orchestration only, wired to LoanDao instead of an in-memory list --
Module 5's worked example, Step 4: two lines changed from Module 3/4's
shape, everything else identical."""
from __future__ import annotations

from ..domain.loan import Loan
from ..domain.loan_error import QuotaExceeded, UnknownMember
from ..io.loan_dao import LoanDao


class LoanService:
    def __init__(self, dao: LoanDao, roster: dict[str, int]) -> None:
        self._dao = dao
        self._roster = roster  # member_id -> max_loans
        self._next_id = dao.next_loan_id()

    def borrow(self, tag: str, member_id: str, days: int) -> Loan:
        max_loans = self._roster.get(member_id)
        if max_loans is None:
            raise UnknownMember(member_id)

        # ACTIVE loan count, read from the database on every call -- the
        # correct version of the worked example's Step 3 "known bug" (which
        # counted every loan ever inserted, including returned ones).
        active = len(self._dao.find_by_member(member_id))
        if active >= max_loans:
            raise QuotaExceeded(active, max_loans)

        loan = Loan(f"L-{self._next_id}", tag, member_id, days)
        self._next_id += 1
        self._dao.save(loan)
        return loan
