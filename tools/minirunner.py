"""Minimal test runner."""
import importlib.util
import sys
import time
from pathlib import Path


def run_file(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    passed = failed = 0
    for name in dir(module):
        if name.startswith("test_"):
            try:
                getattr(module, name)()
                print(f"PASS: {name}")
                passed += 1
            except Exception as error:
                print(f"FAIL: {name} - {error}")
                failed += 1
    return passed, failed


if __name__ == "__main__":
    start = time.perf_counter()
    results = [run_file(Path(arg)) for arg in sys.argv[1:]]
    passed = sum(result[0] for result in results)
    failed = sum(result[1] for result in results)
    print(f"\n{passed} passed, {failed} failed")
    print(f"Time: {time.perf_counter() - start:.2f}s")
    sys.exit(0 if failed == 0 else 1)
