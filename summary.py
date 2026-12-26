"""Reported totals, sensitivity checks and site-level comparisons."""

import csv
from collections import Counter, defaultdict
from analyze import OUT, ROOT, load, fit, loss


def read(name):
    with (OUT / (name + ".csv")).open(encoding="utf8") as f:
        for r in csv.DictReader(f):
            yield {k: int(v) if v.isdigit() else v for k, v in r.items()}


def report():
    projects = list(read("projects"))
    sites = list(read("sites"))
    folds = list(read("folds"))
    for omitted in [None, "pyparsing"]:
        sel = [p for p in projects if p["project"] != omitted]
        print("omit", omitted)
        print(
            {
                k: sum(p[k] for p in sel)
                for k in "raw events tests sites poly poly_events heldout_poly unseen".split()
            }
        )
        for k in ["k0", "k1", "k2", "k4", "k8", "opt", "greedy", "thin"]:
            print(
                k,
                *[
                    sum(p[scope + k + "_" + field] for p in sel)
                    for scope in ("", "cv_")
                    for field in ("err", "leaves")
                ],
            )
    bysite = defaultdict(Counter)
    byfold = defaultdict(Counter)
    for r in folds:
        x = Counter({k: v for k, v in r.items() if k.endswith("_err")})
        bysite[r["project"], r["site"]] += x
        byfold[r["fold"]] += x
    print(
        "sites with depth gain in sample", sum(r["k8_err"] < r["k0_err"] for r in sites)
    )
    for k, j in [("k0", "k8"), ("k2", "opt"), ("k8", "thin")]:
        diff = {s: x[k + "_err"] - x[j + "_err"] for s, x in bysite.items()}
        print(
            k,
            j,
            "w/l/t",
            sum(v > 0 for v in diff.values()),
            sum(v < 0 for v in diff.values()),
            sum(v == 0 for v in diff.values()),
            "top 3",
            Counter(diff).most_common(3),
        )
        print(
            "by fold", [byfold[f][k + "_err"] - byfold[f][j + "_err"] for f in range(5)]
        )
    for name, site in [
        ("pyparsing", "_parseNoCache@857"),
        ("pyparsing", "parseImpl@4175"),
        ("sqlparse", "_group@476"),
        ("networkx", "gnp_random_graph@181"),
    ]:
        d = load(ROOT / "data" / (name + ".jsonl.gz"))
        key = next(s for s in d if site in s)
        v, cuts = fit(d[key], True)
        print(
            key,
            len(v.freq),
            sum(v.freq.values()),
            [loss(cuts[f"k{k}"]) for k in range(9)],
            "opt depths",
            Counter(len(n.path) for n in cuts["opt"]),
        )
        if "857" in key:
            branch = max(cuts["k2"], key=lambda x: x.loss)
            sub = [x for x in cuts["opt"] if x.path[:2] == branch.path]
            print(
                "branch",
                branch.path,
                branch.loss,
                sum(branch.freq.values()),
                len(sub),
                loss(sub),
            )


if __name__ == "__main__":
    report()
