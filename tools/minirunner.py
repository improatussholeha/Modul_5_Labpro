"""A minimal test runner. Run: python -m tools.minirunner py/tests/test_runner_compat.py

Thirty lines, no fixtures, no parameterization, no discovery, no reporting.
obj() below calls a test function with NO ARGUMENTS -- there is no fixture
system here to supply one. That is why this runner can only ever agree with
pytest on files that take no fixture: py/tests/test_runner_compat.py builds
its own database inline in each test body for exactly that reason, and is
the one file `run_tests.sh` feeds to both runners for the agreement check.

Point this at test_dao.py, test_injection.py or test_service_rules.py instead
and every test ERRORs with "missing 1 required positional argument: 'db'" --
verified, not hypothetical. That gap is Lab 2.3's actual finding: pytest's
fixture injection is a feature this from-scratch runner has no room to
reimplement in thirty lines, and "state precisely what you gave up" is the
honest way to report a runner that cannot do everything its replacement does.
"""
import importlib.util
import sys
import time
import traceback
from pathlib import Path


def run_file(path: Path) -> tuple[int, int]:
    spec = importlib.util.spec_from_file_location(path.stem, path)   # 1. load
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    passed = failed = 0
    for name, obj in vars(module).items():                           # 2. look
        if not (name.startswith("test_") and callable(obj)):         # 3. select
            continue
        try:
            obj()                                                    # 4. run
            passed += 1
            print(f"PASS  {path.name}::{name}")
        except AssertionError as e:
            failed += 1
            print(f"FAIL  {path.name}::{name}\n      {e}")
        except Exception:                 # an error is not the same as a failure
            failed += 1
            print(f"ERROR {path.name}::{name}")
            traceback.print_exc()
    return passed, failed


if __name__ == "__main__":
    t0 = time.perf_counter()
    totals = [run_file(Path(a)) for a in sys.argv[1:]]
    p, f = sum(x[0] for x in totals), sum(x[1] for x in totals)
    print(f"\n{p} passed, {f} failed in {time.perf_counter() - t0:.2f}s")
    sys.exit(0 if f == 0 else 1)
