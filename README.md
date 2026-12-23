# PinjamLab Module 5 — Database, Unit Testing & Version Control

Part of **Laboratorium Pemrograman II** (`25MP7716G014`), S1 Informatika,
Universitas Muhammadiyah Surabaya. Extends the same repository as Modules 1-4.

## Unit verification table

| Unit / test file | Language | Concept verified | Outcome |
|---|---|---|---|
| `cpp/tests/test_dao.cpp` | C++20 | DAO round-trip, empty result, foreign key, CHECK constraint, transaction rollback, equipment state, and query ordering | **14 passed** |
| `cpp/tests/test_injection.cpp` | C++20 | SQL injection protection, normal queries, and schema-destroying payload | **4 passed** |
| `cpp/tests/test_service_rules.cpp` | C++20 | Five loan service business rules | **5 passed** |
| Python test suite | Python 3.12 | DAO, injection, service rules, and runner compatibility | **26 passed** |

## Setup from a clean clone

Requirements:
- C++ compiler with C++20 support (`g++`).
- Python 3.12 or compatible version.
- Python virtual environment support (`venv`).

Create and activate a virtual environment, then install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r py/requirements.txt
```

Run the test suite and applications from the repository root:

```bash
./run_tests.sh
./run_app.sh
./run_app.sh py LP-001 M-103 5
```

On Windows, use WSL or another compatible Unix-like shell.

## One command

```bash
./run_tests.sh      # purity check, DB rebuild, C++ suite, pytest, runner comparison
./run_app.sh        # C++ CLI: rebuilds pinjamlab.db if absent, prints the roster
./run_app.sh py LP-001 M-103 5   # Python CLI: attempt a borrow
```

`run_tests.sh` **exits non-zero when a toolchain is missing or a step
fails**, like Modules 2-4 and unlike Module 1's original script.

## The seeded SQL-injection vulnerability

`LoanDao::findByMemberVulnerable()` (C++) and `find_by_member_vulnerable()`
(Python) build their query by concatenating `memberId` straight into the SQL
text. Neither is called from `save()`, `findByMember()`, or anywhere in
`service/` — only from the injection tests and from
`tools/cpp/exploit_demo.cpp`, which produced the real, committed capture in
`sample-data/exploit-inputs.txt`:

```
query("M-101") -> 2 rows (that member's own loans)
query("M-101' OR '1'='1") -> 30 rows  <-- ALL loans in the table, every member's data
```

against the fixed method, the same crafted string matches zero rows, because
no member is literally named `M-101' OR '1'='1`. The fix is a bound
parameter (`?` + `bindText`/a tuple), never a smarter string-escaping
function — escaping is a blocklist, and blocklists miss cases; a parameter
is never parsed as SQL at all.

## Why minirunner and pytest report different test totals

`tools/minirunner.py` calls every `test_*` function it finds with **zero
arguments** — it has no fixture system to inject one. `test_dao.py`,
`test_injection.py`, and `test_service_rules.py` all take a `db` pytest
fixture (`conftest.py`), so minirunner fails every one of their tests with
`TypeError: ...() missing 1 required positional argument: 'db'` — verified,
not hypothetical (`ERROR`, not `FAIL`, since that's a bug in the *caller*,
not a failed assertion).

`test_runner_compat.py` is the one file written to need nothing pytest
supplies: each test opens its own in-memory database inline. Both runners
execute it and agree — `3 passed, 0 failed`, on the same file, every time.
That gap between "the one file both runners can run" and "the whole suite"
is the actual finding: pytest's automatic fixture resolution is a real
capability, not a formality, and a thirty-line runner has no room to
reimplement it. `run_tests.sh` step 5 reports both counts side by side
rather than forcing a false match.

## The seed data has a *pre-existing* quota violation, on purpose

`sample-data/sample-data.sql`'s 30 loans were generated directly with SQL
`INSERT`s, never through `LoanService::borrow()`, so several members
(`M-102`, `M-104`, `M-106`, `M-107`, `M-111`) already sit at or over their
`max_loans` in the seed itself — visible in `./run_app.sh`'s summary as e.g.
`M-102  Budi Santoso  3/2`. This is left as-is rather than hand-edited to
look clean: it is exactly the shape of legacy data imported before a
business rule existed, and it is *why* Rule 4 (`test_service_rules.cpp`/`.py`)
insists the quota check re-reads `COUNT(*)` from the database on every call
instead of trusting an in-memory counter that was never told about those
rows.

## SQLite dependency

The project uses the system SQLite library and headers rather than a
vendored SQLite amalgamation. The C++ build links against SQLite using
`-lsqlite3`.

On Ubuntu or WSL Ubuntu, install the development package if it is missing:

```bash
sudo apt update
sudo apt install g++ libsqlite3-dev python3 python3-venv
```

## Verified

- **Environment:** WSL Ubuntu 24.04
- **Compiler:** g++ 13.3.0
- **Python:** 3.12.3
- **pytest:** 9.2.0
- **Date:** 2026-12-23
- **Result:** 23 C++ tests and 26 Python tests passed in the verified
  environment.

## Directory structure

```
Module5/
├── run_tests.sh              # purity check, DB rebuild, C++ suite, pytest, runner comparison
├── run_app.sh                 # rebuilds pinjamlab.db if absent, then launches the CLI
├── .gitignore                 # *.db, build artifacts, __pycache__, .env
├── .env.example                # PINJAMLAB_DB_PATH, key name only, no value
├── docs/PREDICTION.md         # Lab 1 prediction
├── cpp/
│   ├── include/pinjamlab/
│   │   ├── domain/{loan.hpp, loan_error.hpp}       # no database driver, no console
│   │   ├── io/{db.hpp, stmt.hpp, loan_dao.hpp}     # RAII Db/Stmt, parameterized DAO
│   │   └── service/loan_service.hpp                 # quota rule, wired to LoanDao
│   ├── app/main.cpp            # CLI: roster summary, or a single borrow
│   └── tests/{test_dao.cpp, test_injection.cpp, test_service_rules.cpp, mini_catch.hpp}
├── py/
│   ├── pinjamlab/
│   │   ├── domain/{loan.py, loan_error.py}
│   │   ├── io/loan_dao.py
│   │   ├── service/loan_service.py
│   │   └── app/main.py         # the same CLI, in Python
│   ├── requirements.txt
│   └── tests/{conftest.py, test_dao.py, test_injection.py, test_service_rules.py, test_runner_compat.py}
├── tools/
│   ├── minirunner.py           # the ~30-line from-scratch test runner
│   └── cpp/exploit_demo.cpp    # produced sample-data/exploit-inputs.txt
└── sample-data/
    ├── schema.sql               # tables, keys, checks, the index
    ├── sample-data.sql          # fixed, committed: 30 loans, 12 members, 18 equipment
    └── exploit-inputs.txt       # real captured output, committed as evidence
```

`docs/PREDICTION.md` is included in this repository. It contains the
Lab 1 prediction prepared before running the tests. Keep this file as
part of the project history and compare its predictions with the actual
test results in the analysis assignment.
