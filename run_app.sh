#!/usr/bin/env bash
# Rebuilds pinjamlab.db from schema.sql + sample-data.sql if it is absent,
# then launches the app. Pass a mode: "cpp" (default), "py", or "gui".
#   ./run_app.sh              # C++ CLI, no-arg summary
#   ./run_app.sh py           # Python CLI, no-arg summary
#   ./run_app.sh cpp LP-001 M-103 5   # attempt a borrow
#   ./run_app.sh gui           # Tkinter GUI (Python, no extra deps)
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p bin

CXX="${CXX:-g++}"
PY="${PY:-python}"

LANG_CHOICE="cpp"
if [ "${1:-}" = "cpp" ] || [ "${1:-}" = "py" ] || [ "${1:-}" = "gui" ]; then
    LANG_CHOICE="$1"
    shift
fi

if [ "$LANG_CHOICE" = "cpp" ]; then
    "$CXX" -std=c++20 -Wall -Wextra -Werror -Icpp/include \
        cpp/app/main.cpp -lsqlite3 -o bin/pinjamlab_app
    ./bin/pinjamlab_app "$@"
elif [ "$LANG_CHOICE" = "gui" ]; then
    PYTHONPATH=py "$PY" -m pinjamlab.app.gui "$@"
else
    PYTHONPATH=py "$PY" -m pinjamlab.app.main "$@"
fi
