"""Offline replication from the six distributed histograms."""

import sys, subprocess, hashlib
from pathlib import Path

root = Path(__file__).resolve().parent


def run(*args):
    subprocess.run([sys.executable, *args], cwd=root, check=True)


def validate(folders):
    for line in (root / "checksums.txt").read_text().splitlines():
        expected, path = line.split("  ")
        if path.split("/")[0] in folders:
            actual = hashlib.sha256((root / path).read_bytes()).hexdigest()
            if actual != expected:
                raise ValueError(f"unexpected content: {path}")


validate(["data"])
run("verify.py")
run("analyze.py")
run("summary.py")
run("agreement.py")
run("analyze.py", "--all-targets")
validate(["results", "all_results"])
print("All six input sets and both sets of result tables verified.")
