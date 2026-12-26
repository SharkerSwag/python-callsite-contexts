"""Run one upstream test suite with a CPython 3.10 call-site profiler."""

import os, sys, json, gzip, dis, hashlib, inspect
from collections import Counter
from pathlib import Path
from functools import lru_cache
import pytest
from fetch import root, versions

name = sys.argv[1]
assert sys.version_info[:2] == (3, 10)
base = root / "corpus" / name
os.chdir(base)
src = base / "src" if (base / "src").is_dir() else base
sys.path.insert(0, str(src))
pkg = __import__(name)
assert Path(pkg.__file__).is_relative_to(src)
prefix = str(src / name) + os.sep
out = root / "data"
out.mkdir(exist_ok=True)
tests = {
    "networkx": [
        "networkx/classes/tests",
        "networkx/generators/tests",
        "networkx/readwrite/tests",
    ],
    "pyparsing": [
        "tests/test_unit.py",
        "tests/test_simple_unit.py",
        "tests/test_util.py",
    ],
}.get(name, ["tests"])
calls = {
    dis.opmap[s]
    for s in ("CALL_FUNCTION", "CALL_METHOD", "CALL_FUNCTION_KW", "CALL_FUNCTION_EX")
}
skip = inspect.CO_GENERATOR | inspect.CO_COROUTINE | inspect.CO_ASYNC_GENERATOR


@lru_cache(None)
def function(code):
    f = code.co_filename
    if not f.startswith(prefix) or code.co_flags & skip:
        return None
    path = f[len(prefix) :].replace("\\", "/")
    if "tests" in path.split("/") or path.split("/")[-1] in (
        "conftest.py",
        "__init_test__.py",
    ):
        return None
    return f"{path}:{code.co_firstlineno}:{code.co_name}"


@lru_cache(None)
def location(code, offset):
    fn = function(code)
    if not fn or offset < 0 or code.co_code[offset] not in calls:
        return None
    line = next(line for start, end, line in code.co_lines() if start <= offset < end)
    return f"{fn}@{line}:{offset}"


rows = Counter()
temp = Counter()
counts = Counter()


def profile(frame, event, arg):
    if event != "call":
        return
    target = function(frame.f_code)
    if not target:
        return
    f = frame.f_back
    if not f:
        return
    site = location(f.f_code, f.f_lasti)
    if not site:
        return
    ctx = []
    for _ in range(8):
        f = f.f_back
        if not f:
            break
        loc = location(f.f_code, f.f_lasti)
        if not loc:
            break
        ctx.append(loc)
    temp[site, tuple(ctx), target] += 1


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_call(item):
    temp.clear()
    prev = sys.getprofile()
    sys.setprofile(profile)
    try:
        yield
    finally:
        sys.setprofile(prev)


def pytest_pycollect_makeitem(collector, name, obj):
    if name == "TestSuite" and getattr(obj, "__module__", None) == "unittest.suite":
        return []


def pytest_runtest_logreport(report):
    if report.when == "call":
        counts[report.outcome] += 1
        if report.passed:
            group = report.nodeid.split("[", 1)[0].replace("\\", "/")
            fold = int(hashlib.sha256(group.encode()).hexdigest()[:12], 16) % 5
            for k, v in temp.items():
                rows[(fold, *k)] += v
        temp.clear()
    elif report.failed:
        counts[report.when + "_error"] += 1
    elif report.skipped:
        counts[report.when + "_skipped"] += 1


if __name__ == "__main__":
    sys.argv = ["trace.py", name]
    import random

    random.seed(0)
    if name == "networkx":
        import numpy as np

        np.random.seed(0)
    result = pytest.main(
        [
            "-o",
            "addopts=",
            "--tb=short",
            "-q",
            "--disable-warnings",
            "-W",
            "ignore::pytest.PytestCollectionWarning",
            *tests,
        ],
        plugins=[sys.modules[__name__]],
    )
    print(name, result, counts, len(rows), sum(rows.values()))
    if result not in (0, 1) or not rows:
        sys.exit(result or 2)
    meta = dict(
        project=name,
        version=versions[name],
        tests=tests,
        counts=counts,
        python=sys.version.split()[0],
        rows=len(rows),
        events=sum(rows.values()),
    )
    with gzip.GzipFile(
        filename=str(out / (name + ".jsonl.gz")), mode="wb", mtime=0
    ) as fp:
        for key, v in sorted(rows.items()):
            fp.write((json.dumps([*key, v], separators=(",", ":")) + "\n").encode())
    (out / (name + ".json")).write_text(
        json.dumps(meta, indent=2) + "\n", encoding="utf8"
    )
    sys.exit(result)
