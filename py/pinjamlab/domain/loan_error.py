"""Pure domain module: no console output, no file streams, no SQL."""


class LoanError(Exception):
    """Base for every PinjamLab loan failure."""


class UnknownMember(LoanError):
    def __init__(self, member_id: str) -> None:
        super().__init__(f"Unknown member: {member_id}")
        self.member_id = member_id


class QuotaExceeded(LoanError):
    def __init__(self, active: int, limit: int) -> None:
        super().__init__(f"Loan quota exceeded: {active} active, limit {limit}")
        self.active = active
        self.limit = limit
