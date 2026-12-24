#!/usr/bin/env bash
# ==============================================================================
# PinjamLab Module 5: one command -- domain purity, a rebuilt database, the
# C++ suite, the Python suite, and the from-scratch-runner-vs-pytest check.
#
# Fails (non-zero exit) on any missing toolchain or failed step, like
# Modules 2-4 and unlike Module 1's original script.
# ==============================================================================
set -euo pipefail

cd "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p bin

CXX="${CXX:-g++}"
PY="${PY:-python}"
command -v "$CXX" >/dev/null || { echo "FATAL: no C++ compiler ($CXX) on PATH."; exit 2; }
command -v "$PY"  >/dev/null || { echo "FATAL: no Python interpreter ($PY) on PATH."; exit 2; }

echo "================================================================================"
echo " [PinjamLab M5] $("$CXX" --version | head -1)"
echo " [PinjamLab M5] $("$PY" --version 2>&1)"
echo "================================================================================"

echo ""
echo ">>> [1/5] domain/ purity check (Module 3 rule: no sqlite, no console, no files)"
if grep -rilE "sqlite|iostream|fstream|std::cout|std::cerr" cpp/include/pinjamlab/domain/ 2>/dev/null; then
    echo "FAIL: cpp domain/ must not reference SQLite or console/file I/O"
    exit 1
fi
if grep -rilE "sqlite3|print\(|open\(" py/pinjamlab/domain/ 2>/dev/null; then
    echo "FAIL: py domain/ must not reference sqlite3 or console/file I/O"
    exit 1
fi
echo "    OK"

echo ""
echo ">>> [2/5] rebuilding the database from schema.sql + sample-data.sql"
rm -f bin/verify.db
"$PY" <<'PYEOF'
import sqlite3, pathlib
conn = sqlite3.connect("bin/verify.db")
conn.execute("PRAGMA foreign_keys = ON;")
conn.executescript(pathlib.Path("sample-data/schema.sql").read_text(encoding="utf-8"))
conn.executescript(pathlib.Path("sample-data/sample-data.sql").read_text(encoding="utf-8"))
bad = conn.execute("PRAGMA foreign_key_check;").fetchall()
if bad:
    raise SystemExit(f"FAIL: foreign_key_check found {len(bad)} violation(s)")
members = conn.execute("SELECT COUNT(*) FROM members").fetchone()[0]
equipment = conn.execute("SELECT COUNT(*) FROM equipment").fetchone()[0]
loans = conn.execute("SELECT COUNT(*) FROM loans").fetchone()[0]
print(f"    {loans} loans, {members} members, {equipment} equipment rows ... OK")
conn.close()
PYEOF
rm -f bin/verify.db

echo ""
echo ">>> [3/5] Building and running the C++20 suite (-Wall -Wextra -Werror)"
for t in test_dao test_injection test_service_rules; do
    "$CXX" -std=c++20 -Wall -Wextra -Werror -Icpp/include -Icpp/tests \
   	 cpp/tests/${t}.cpp -lsqlite3 -o bin/${t}
    echo "    $t:"
    ./bin/${t} | sed 's/^/      /'
done

echo ""
echo ">>> [4/5] Running the Python 3.12 test suite (pytest)"
PYTHONPATH=py "$PY" -m pytest py/tests -q

echo ""
echo ">>> [5/5] from-scratch runner vs pytest"
echo "    same fixture-free file: pytest"
PYTHONPATH=py "$PY" -m pytest py/tests/test_runner_compat.py -q
echo "    same fixture-free file: minirunner"
PYTHONPATH=py "$PY" tools/minirunner.py py/tests/test_runner_compat.py
echo "    all files: minirunner (29 fixture-invocation failures are expected)"
set +e
PYTHONPATH=py "$PY" tools/minirunner.py \
    py/tests/test_dao.py py/tests/test_injection.py \
    py/tests/test_service_rules.py py/tests/test_runner_compat.py
MINIRUNNER_FULL_RC=$?
set -e
if [ "$MINIRUNNER_FULL_RC" -eq 0 ]; then
    echo "    NOTE: minirunner returned zero for the full suite; inspect the test inventory."
else
    echo "    Expected divergence observed: minirunner cannot inject pytest's db fixture."
fi

echo ""
echo "================================================================================"
echo " [SUCCESS] Purity check, database rebuild, C++ suite, and pytest all passed."
echo "================================================================================"
