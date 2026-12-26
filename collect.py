import sys, os, subprocess, concurrent.futures
from fetch import root, versions


def run(name):
    env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONUTF8": "1", "PYTHONPATH": ""}
    with (root / (name + ".log")).open("wb") as log:
        rc = subprocess.run(
            [sys.executable, str(root / "trace.py"), name],
            stdout=log,
            stderr=subprocess.STDOUT,
            env=env,
        ).returncode
    print(name, rc, flush=True)
    return rc


if __name__ == "__main__":
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        codes = list(pool.map(run, sys.argv[1:] or versions))
    sys.exit(max(codes))
