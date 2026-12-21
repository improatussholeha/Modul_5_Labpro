-- sample-data/schema.sql : rebuilt identically on every machine
PRAGMA foreign_keys = ON;          -- SQLite needs this per connection!

CREATE TABLE members (
    member_id TEXT PRIMARY KEY,
    name      TEXT NOT NULL,
    max_loans INTEGER NOT NULL CHECK (max_loans > 0)
);

CREATE TABLE equipment (
    tag        TEXT PRIMARY KEY,
    model      TEXT NOT NULL,
    daily_fine INTEGER NOT NULL CHECK (daily_fine >= 0),
    state      TEXT NOT NULL CHECK (state IN ('AVAILABLE','LOANED','REPAIR'))
);

CREATE TABLE loans (
    loan_id   TEXT PRIMARY KEY,
    tag       TEXT NOT NULL REFERENCES equipment(tag),
    member_id TEXT NOT NULL REFERENCES members(member_id),
    days      INTEGER NOT NULL CHECK (days > 0)
);

CREATE INDEX idx_loans_member ON loans(member_id);   -- Module 2, on disk
