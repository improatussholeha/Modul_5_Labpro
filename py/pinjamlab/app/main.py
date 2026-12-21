"""PinjamLab Module 5: the same tiny CLI as cpp/app/main.cpp, over the same
on-disk database. No args -> print every member's active/limit; three args
(tag memberId days) -> attempt a borrow through LoanService. The database
path comes from PINJAMLAB_DB_PATH, defaulting to pinjamlab.db (see
.env.example). Run: PYTHONPATH=py python -m pinjamlab.app.main
"""
from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path

from ..domain.loan_error import LoanError
from ..io.loan_dao import LoanDao
from ..service.loan_service import LoanService

ROOT = Path(__file__).resolve().parents[3]


def _load_roster(db: sqlite3.Connection) -> dict[str, int]:
    rows = db.execute("SELECT member_id, max_loans FROM members")
    return {member_id: max_loans for member_id, max_loans in rows}


def _print_summary(db: sqlite3.Connection) -> None:
    rows = db.execute(
        "SELECT m.member_id, m.name, m.max_loans, COUNT(l.loan_id) "
        "FROM members m LEFT JOIN loans l ON l.member_id = m.member_id "
        "GROUP BY m.member_id ORDER BY m.member_id"
    )
    print("member_id  name                 active/limit")
    for member_id, name, max_loans, active in rows:
        print(f"{member_id}  {name}  {active}/{max_loans}")


def main(argv: list[str]) -> int:
    db_path = os.environ.get("PINJAMLAB_DB_PATH", "pinjamlab.db")
    is_new = not Path(db_path).exists()
    db = sqlite3.connect(db_path)
    db.execute("PRAGMA foreign_keys = ON;")
    if is_new:
        db.executescript((ROOT / "sample-data" / "schema.sql").read_text(encoding="utf-8"))
        db.executescript((ROOT / "sample-data" / "sample-data.sql").read_text(encoding="utf-8"))
        print(f"Built {db_path} from schema.sql + sample-data.sql")

    if len(argv) == 0:
        _print_summary(db)
        db.close()
        return 0

    if len(argv) != 3:
        print(f"usage: python -m pinjamlab.app.main [tag memberId days]", file=sys.stderr)
        db.close()
        return 2

    tag, member_id, days = argv[0], argv[1], int(argv[2])
    service = LoanService(LoanDao(db), _load_roster(db))
    try:
        loan = service.borrow(tag, member_id, days)
        print(f"OK: {loan.id} -- {loan.tag} to {loan.member_id} for {loan.days} day(s)")
        db.close()
        return 0
    except LoanError as e:
        print(f"REFUSED: {e}")
        db.close()
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
