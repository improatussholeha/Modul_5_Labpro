# PinjamLab Module 5 — Database, Unit Testing & Version Control

Part of **Laboratorium Pemrograman II** (`25MP7716G014`), S1 Informatika,
Universitas Muhammadiyah Surabaya. Extends the same repository as Modules 1-4.

## Unit verification table

| Unit / test file | Language | Concept verified | Outcome |
|---|---|---|---|
| `cpp/tests/test_dao.cpp` | C++20 | DAO round-trip, constraints, transaction rollback, equipment state, original member/minimum-duration query, and ID generation | **20 passed** |
| `cpp/tests/test_injection.cpp` | C++20 | SQL injection protection, normal queries, and schema-destroying payload | **4 passed** |
| `cpp/tests/test_service_rules.cpp` | C++20 | Five loan service business rules | **5 passed** |
| Python test suite | Python 3.12 | DAO, injection, service rules, custom query, ID generation, and runner compatibility | **32 passed** |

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
./run_app.sh cpp LP-004 M-109 5
```

On Windows, use WSL or another compatible Unix-like shell.

## One command

```bash
./run_tests.sh                     # purity check, DB rebuild, C++ suite, pytest, runner comparison
./run_app.sh                       # C++ CLI: rebuilds pinjamlab.db if absent, prints the roster
./run_app.sh cpp LP-004 M-109 5    # C++ CLI: successful example borrow on a fresh seed DB
```

`run_tests.sh` **exits non-zero when a toolchain is missing or a step
fails**, like Modules 2-4 and unlike Module 1's original script.

## SQL-injection regression evidence

The vulnerable implementation is preserved in Git history before commit
`d0b96c2` (the original source is visible at `f73ba73`). Current C++ and
Python implementations use a bound parameter (`?` plus `bindText` / a tuple),
so the crafted member ID `M-101' OR '1'='1` is treated as ordinary data and
matches zero members. The normal input `M-101` still returns its two seeded
loans. The reproduced before/after output for both languages is recorded in
`sample-data/exploit-inputs.txt` and explained in `docs/LAB2_EVIDENCE.md`.

The method names `findByMemberVulnerable()` and
`find_by_member_vulnerable()` are retained for regression-test continuity;
their current implementations are parameterized and are not vulnerable.
The current `tools/cpp/exploit_demo.cpp` demonstrates only the protected
behavior. It does not reintroduce the historical vulnerable SQL.

## Why minirunner and pytest report different test totals

`tools/minirunner.py` calls every `test_*` function it finds with **zero
arguments** — it has no fixture system to inject one. `test_dao.py`,
`test_injection.py`, and `test_service_rules.py` take the `db` pytest fixture
from `conftest.py`. When all test files are passed to minirunner, those
functions raise `TypeError` because no `db` argument is supplied. The runner
prints these invocation failures as `FAIL`; they are not failed assertions in
the DAO.

`test_runner_compat.py` is fixture-free: each test creates its own in-memory
database. Both runners execute that same file and agree — `3 passed, 0
failed`. Across the complete Python test suite, pytest injects `db` and
reports `32 passed`; minirunner reports `3 passed, 29 failed` due to missing
fixture injection. The first divergence is a test whose signature requires
`db`. This is the actual capability gap, not a bug in the DAO.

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
- **Date:** 2026-12-24
- **Result:** 29 C++ tests and 32 Python tests passed in the WSL environment.
- **Additional evidence:** see `docs/LAB2_EVIDENCE.md` and `docs/CAPSTONE_ANALYSIS_DRAFT.md`.

## Directory structure

```
Module5/
├── run_tests.sh              # purity check, DB rebuild, C++ suite, pytest, runner comparison
├── run_app.sh                 # rebuilds pinjamlab.db if absent, then launches the CLI
├── .gitignore                 # *.db, build artifacts, __pycache__, .env
├── .env.example                # PINJAMLAB_DB_PATH, key name only, no value
├── docs/PREDICTION.md         # Lab 1 prediction
├── docs/REFLECTION_TALKTALK.md # Lab 1 incident reflection
├── docs/LAB2_EVIDENCE.md      # Lab 2 implementation and test evidence
├── docs/CAPSTONE_ANALYSIS_DRAFT.md # A1-A5 analysis draft
├── docs/DEMO_SCRIPT.md        # Lab 3 demo outline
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
│   └── cpp/exploit_demo.cpp    # demonstrates the current fixed DAO behavior
└── sample-data/
    ├── schema.sql               # tables, keys, checks, the index
    ├── sample-data.sql          # fixed, committed: 30 loans, 12 members, 18 equipment
    └── exploit-inputs.txt       # real captured output, committed as evidence
```

`docs/PREDICTION.md` is included in this repository. It contains the
Lab 1 prediction prepared before running the tests. Keep this file as
part of the project history and compare its predictions with the actual
test results in the analysis assignment.
