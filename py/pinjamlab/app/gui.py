"""PinjamLab Module 5 GUI: a Tkinter front end over the same LoanService /
LoanDao used by cpp/app/main.cpp and app/main.py, and the same on-disk
database (PINJAMLAB_DB_PATH, default pinjamlab.db -- rebuilt from
schema.sql + sample-data.sql on first run, exactly like the CLI).

Run: PYTHONPATH=py python -m pinjamlab.app.gui
"""
from __future__ import annotations

import os
import sqlite3
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from ..domain.loan_error import LoanError
from ..io.loan_dao import LoanDao
from ..service.loan_service import LoanService

ROOT = Path(__file__).resolve().parents[3]


def _open_db() -> sqlite3.Connection:
    db_path = os.environ.get("PINJAMLAB_DB_PATH", "pinjamlab.db")
    is_new = not Path(db_path).exists()
    db = sqlite3.connect(db_path)
    db.execute("PRAGMA foreign_keys = ON;")
    if is_new:
        db.executescript((ROOT / "sample-data" / "schema.sql").read_text(encoding="utf-8"))
        db.executescript((ROOT / "sample-data" / "sample-data.sql").read_text(encoding="utf-8"))
    return db


def _load_roster(db: sqlite3.Connection) -> dict[str, int]:
    rows = db.execute("SELECT member_id, max_loans FROM members")
    return {member_id: max_loans for member_id, max_loans in rows}


def _next_free_loan_number(db: sqlite3.Connection) -> int:
    """LoanService always starts its in-memory counter at L-1, which only
    works for a single run against a fresh database (see README's next_id
    note). The GUI is long-lived and reopens an existing database, so it
    seeds the counter from the highest L-N already on disk instead."""
    max_n = 0
    for (loan_id,) in db.execute("SELECT loan_id FROM loans WHERE loan_id GLOB 'L-[0-9]*'"):
        max_n = max(max_n, int(loan_id.split("-", 1)[1]))
    return max_n + 1


class PinjamLabGUI(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("PinjamLab -- Lab Equipment Loans")
        self.geometry("860x560")
        self.minsize(700, 480)

        self.db = _open_db()

        self._build_widgets()
        self.refresh()

    # -- layout -----------------------------------------------------
    def _build_widgets(self) -> None:
        tables = ttk.Frame(self, padding=8)
        tables.pack(fill="both", expand=True)
        tables.columnconfigure(0, weight=2)
        tables.columnconfigure(1, weight=2)
        tables.rowconfigure(1, weight=1)

        ttk.Label(tables, text="Members (active/limit)").grid(row=0, column=0, sticky="w")
        self.members_tree = ttk.Treeview(
            tables, columns=("id", "name", "active"), show="headings", height=10
        )
        for col, text, width in (("id", "Member", 80), ("name", "Name", 140), ("active", "Active/Limit", 90)):
            self.members_tree.heading(col, text=text)
            self.members_tree.column(col, width=width, anchor="w")
        self.members_tree.grid(row=1, column=0, sticky="nsew", padx=(0, 4))

        ttk.Label(tables, text="Equipment").grid(row=0, column=1, sticky="w")
        self.equipment_tree = ttk.Treeview(
            tables, columns=("tag", "model", "state"), show="headings", height=10
        )
        for col, text, width in (("tag", "Tag", 70), ("model", "Model", 130), ("state", "State", 90)):
            self.equipment_tree.heading(col, text=text)
            self.equipment_tree.column(col, width=width, anchor="w")
        self.equipment_tree.grid(row=1, column=1, sticky="nsew", padx=(4, 0))

        ttk.Label(tables, text="Loans").grid(row=2, column=0, columnspan=2, sticky="w", pady=(8, 0))
        self.loans_tree = ttk.Treeview(
            tables, columns=("id", "tag", "member", "days"), show="headings", height=8
        )
        for col, text, width in (
            ("id", "Loan", 70), ("tag", "Tag", 70), ("member", "Member", 80), ("days", "Days", 60),
        ):
            self.loans_tree.heading(col, text=text)
            self.loans_tree.column(col, width=width, anchor="w")
        self.loans_tree.grid(row=3, column=0, columnspan=2, sticky="nsew")
        tables.rowconfigure(3, weight=1)

        form = ttk.LabelFrame(self, text="Borrow", padding=8)
        form.pack(fill="x", padx=8, pady=(0, 8))

        ttk.Label(form, text="Equipment tag:").grid(row=0, column=0, sticky="w")
        self.tag_var = tk.StringVar()
        self.tag_combo = ttk.Combobox(form, textvariable=self.tag_var, width=12, state="readonly")
        self.tag_combo.grid(row=0, column=1, padx=(4, 16))

        ttk.Label(form, text="Member ID:").grid(row=0, column=2, sticky="w")
        self.member_var = tk.StringVar()
        self.member_combo = ttk.Combobox(form, textvariable=self.member_var, width=12, state="readonly")
        self.member_combo.grid(row=0, column=3, padx=(4, 16))

        ttk.Label(form, text="Days:").grid(row=0, column=4, sticky="w")
        self.days_var = tk.StringVar(value="3")
        ttk.Spinbox(form, from_=1, to=90, textvariable=self.days_var, width=5).grid(row=0, column=5, padx=(4, 16))

        ttk.Button(form, text="Borrow", command=self.on_borrow).grid(row=0, column=6, padx=(0, 8))
        ttk.Button(form, text="Refresh", command=self.refresh).grid(row=0, column=7)

        self.status_var = tk.StringVar(value="Ready.")
        ttk.Label(self, textvariable=self.status_var, relief="sunken", anchor="w", padding=(6, 2)).pack(
            fill="x", side="bottom"
        )

    # -- data ---------------------------------------------------------
    def refresh(self) -> None:
        self.members_tree.delete(*self.members_tree.get_children())
        rows = self.db.execute(
            "SELECT m.member_id, m.name, m.max_loans, COUNT(l.loan_id) "
            "FROM members m LEFT JOIN loans l ON l.member_id = m.member_id "
            "GROUP BY m.member_id ORDER BY m.member_id"
        )
        member_ids = []
        for member_id, name, max_loans, active in rows:
            self.members_tree.insert("", "end", values=(member_id, name, f"{active}/{max_loans}"))
            member_ids.append(member_id)

        self.equipment_tree.delete(*self.equipment_tree.get_children())
        tags = []
        for tag, model, state in self.db.execute("SELECT tag, model, state FROM equipment ORDER BY tag"):
            self.equipment_tree.insert("", "end", values=(tag, model, state))
            tags.append(tag)

        self.loans_tree.delete(*self.loans_tree.get_children())
        for loan_id, tag, member_id, days in self.db.execute(
            "SELECT loan_id, tag, member_id, days FROM loans ORDER BY loan_id"
        ):
            self.loans_tree.insert("", "end", values=(loan_id, tag, member_id, days))

        self.tag_combo["values"] = tags
        self.member_combo["values"] = member_ids
        if tags and not self.tag_var.get():
            self.tag_var.set(tags[0])
        if member_ids and not self.member_var.get():
            self.member_var.set(member_ids[0])

    def on_borrow(self) -> None:
        tag = self.tag_var.get().strip()
        member_id = self.member_var.get().strip()
        days_text = self.days_var.get().strip()

        if not tag or not member_id:
            messagebox.showwarning("PinjamLab", "Pick an equipment tag and a member.")
            return
        try:
            days = int(days_text)
            if days <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("PinjamLab", "Days must be a positive whole number.")
            return

        service = LoanService(LoanDao(self.db), _load_roster(self.db))
        service._next_id = _next_free_loan_number(self.db)
        try:
            loan = service.borrow(tag, member_id, days)
        except LoanError as e:
            self.status_var.set(f"REFUSED: {e}")
            messagebox.showerror("Borrow refused", str(e))
            return

        self.status_var.set(f"OK: {loan.id} -- {loan.tag} to {loan.member_id} for {loan.days} day(s)")
        self.refresh()

    def destroy(self) -> None:
        self.db.close()
        super().destroy()


def main() -> int:
    app = PinjamLabGUI()
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
