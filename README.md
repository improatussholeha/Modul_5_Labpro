# PinjamLab Module 5 — Database, Unit Testing & Version Control

Part of **Laboratorium Pemrograman II** (`25MP7716G014`), S1 Informatika,
Universitas Muhammadiyah Surabaya. Extends the same repository as Modules 1-4.

## Unit verification table

| Unit / test file | Language | Concept verified | Outcome |
|---|---|---|---|
| `cpp/tests/test_dao.cpp` | C++20 | `save()`/`findByMember()` round-trip, empty result, FK rejects unknown member/tag, `CHECK(days>0)`, transactional rollback leaves no partial row | **6 passed** |
| `cpp/tests/test_injection.cpp` | C++20 | the seeded vulnerability IS exploitable; the parameterized method is not; normal use and a `DROP TABLE` payload are both unaffected | **4 passed** |
| `cpp/tests/test_service_rules.cpp` | C++20 | successful borrow persisted; unknown member refused before the DAO is touched; quota read fresh from the database, not cached; `QuotaExceeded` carries its numbers | **5 passed** |
| `py/tests/test_dao.py`, `test_injection.py`, `test_service_rules.py` | Python 3.12 | the same 15 behaviours, one pytest function per C++ `TEST_CASE`, using the `db` fixture in `conftest.py` | **15 passed** |
| `py/tests/test_runner_compat.py` | Python 3.12 | the same round-trip/injection behaviours, written with **no fixture** so `tools/minirunner.py` can also execute it | **3 passed** |

## One command

```bash
./run_tests.sh      # purity check, DB rebuild, C++ suite, pytest, runner comparison
./run_app.sh         # C++ CLI: rebuilds pinjamlab.db if absent, prints the roster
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

## Why the from-scratch runner and pytest do *not* both report 18/0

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

## The SQLite amalgamation

`third_party/sqlite3/{sqlite3.c,sqlite3.h}` is the public-domain amalgamation
(v3.50.4), vendored directly rather than requiring a system package, so a
clean clone builds with nothing but a C++ compiler. It is precompiled once
into `bin/sqlite3.o` (`-std=c17 -x c -O2 -DSQLITE_THREADSAFE=0
-DSQLITE_OMIT_LOAD_EXTENSION`, ~40s) and every test/app binary links that
object instead of recompiling the ~9MB source each time.

## Verified

- **Environment:** Windows 11 · g++ (GCC) 15.2.0 · Python 3.12.9 · pytest 8.3.4
- **Date:** 2026-09-15
- **Result:** 15 C++ tests + 18 Python tests pass; no warnings under
  `-Wall -Wextra -Werror`; `PRAGMA foreign_key_check` reports zero violations
  on the committed seed data; the exploit capture matches
  `sample-data/exploit-inputs.txt` byte for byte on rerun.

## Directory structure

```
Module5/
├── run_tests.sh              # purity check, DB rebuild, C++ suite, pytest, runner comparison
├── run_app.sh                 # rebuilds pinjamlab.db if absent, then launches the CLI
├── .gitignore                 # *.db, build artifacts, __pycache__, .env
├── .env.example                # PINJAMLAB_DB_PATH, key name only, no value
├── third_party/sqlite3/        # vendored amalgamation, public domain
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

`docs/PREDICTION.md`, `capstone-report.pdf`, and `test_my_rules.py` are
**deliberately absent**: they are the bring-your-own deliverables each
student supplies for Lab 1 (a prediction committed *before* running the
tests) and the Analysis Assignment, following the same pattern as
Modules 1-4's omitted `my-catalog.csv`, `PREDICTION.md`, and
`test_my_rules.py`.
