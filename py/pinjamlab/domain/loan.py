"""Pure domain module: no console output, no file streams, no SQL."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Loan:
    id: str
    tag: str
    member_id: str
    days: int
