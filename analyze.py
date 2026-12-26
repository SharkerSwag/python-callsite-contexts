"""Exact leaf-budget pruning and held-out evaluation. Python standard library."""

from pathlib import Path
from collections import Counter, defaultdict
import csv, itertools, gzip, json, sys
from functools import cached_property

ROOT = Path(__file__).resolve().parent
RAW = "--all-targets" in sys.argv
OUT = ROOT / ("all_results" if RAW else "results")
DEPTH = 8
END = "$"


def load(path):
    sites = defaultdict(list)
    with gzip.open(path, "rt", encoding="utf8") as fp:
        for fold, site, ctx, t, n in map(json.loads, fp):
            func = t.rsplit(":", 1)[-1]
            if not RAW and func.startswith("__") and func.endswith("__"):
                continue
            sites[site].append((fold, tuple(ctx), t, n))
    return sites


class Node:
    def __init__(self, path=()):
        self.path = path
        self.freq = Counter()
        self.kids = {}

    def add(self, ctx, t, n):
        v = self
        v.freq[t] += n
        for label in ctx + ((END,) if len(ctx) < DEPTH else ()):
            if label not in v.kids:
                v.kids[label] = Node(v.path + (label,))
            v = v.kids[label]
            v.freq[t] += n

    @cached_property
    def pred(self):
        return min(self.freq, key=lambda x: (-self.freq[x], x))

    @cached_property
    def loss(self):
        return sum(self.freq.values()) - self.freq[self.pred]

    @property
    def children(self):
        return [self.kids[k] for k in sorted(self.kids)]

    def fixed(self, k):
        if k == 0 or not self.kids:
            return (self,)
        return tuple(
            itertools.chain.from_iterable(c.fixed(k - 1) for c in self.children)
        )

    def mincut(self):
        if not self.kids or self.loss == 0:
            return (self,)
        cut = tuple(itertools.chain.from_iterable(c.mincut() for c in self.children))
        return (self,) if loss(cut) == self.loss else cut

    def dp(self, limit):
        # Each entry maps an exact leaf count to (errors, cut). Dominated
        # subplans are unnecessary for a budget upper bound. Use <=, not ==.
        tab = {1: (self.loss, (self,))}
        d = len(self.kids)
        if not d or d > limit or self.loss == 0:
            return tab
        partial = {0: (0, ())}
        for r, c in enumerate(self.children, 1):
            sub = c.dp(limit - d + 1)
            new = {}
            for b, (cost, cut) in sorted(partial.items()):
                for j, (extra, more) in sorted(sub.items()):
                    if b + j + d - r > limit:
                        continue
                    if b + j not in new or cost + extra < new[b + j][0]:
                        new[b + j] = (cost + extra, cut + more)
            partial = new
        best = self.loss
        for b, (cost, cut) in sorted(partial.items()):
            if cost < best:
                tab[b] = cost, cut
                best = cost
        return tab


def loss(cut):
    return sum(v.loss for v in cut)


def under(tab, b):
    return tab[max(i for i in tab if i <= b)][1]


def greedy(tree, b):
    def squeeze(v):
        while len(v.kids) == 1:
            v = next(iter(v.kids.values()))
        return v

    cut = [squeeze(tree)]
    while len(cut) < b:
        opts = []
        for i, v in enumerate(cut):
            cost = len(v.kids) - 1
            if cost <= 0 or len(cut) + cost > b:
                continue
            gain = v.loss - loss(v.children)
            if gain > 0:
                opts.append((-gain / cost, v.path, i))
        if not opts:
            break
        i = min(opts)[2]
        cut[i : i + 1] = [squeeze(c) for c in cut[i].children]
    return cut


def fit(train, detail):
    v = Node()
    for _, h, t, n in train:
        v.add(h, t, n)
    cuts = {"k" + str(k): v.fixed(k) for k in (range(9) if detail else (0, 1, 2, 4, 8))}
    b = len(cuts["k2"])
    tab = v.dp(max(b, 16 if detail else 1))
    cuts["opt"] = under(tab, b)
    cuts["greedy"] = greedy(v, b)
    cuts["thin"] = v.mincut()
    assert loss(cuts["thin"]) == loss(cuts["k8"])
    assert loss(cuts["opt"]) <= min(loss(cuts["k2"]), loss(cuts["greedy"]))
    if detail:
        for budget in (1, 2, 4, 8, 16):
            cuts["b" + str(budget)] = under(tab, budget)
    return v, cuts


def evaluate(v, cut, test):
    stops = set(cut)
    err = fallback = 0
    for _, h, t, n in test:
        cur = v
        for sym in h + (END,):
            if cur in stops:
                break
            if sym not in cur.kids:
                fallback += n
                break
            cur = cur.kids[sym]
        if cur.pred != t:
            err += n
    return err, fallback


def save(name, rows):
    with (OUT / (name + ".csv")).open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def analyze(path):
    name = path.name.split(".")[0]
    meta = json.loads(path.with_name(name + ".json").read_text())
    sites = load(path)
    summ = dict(
        project=name,
        tests=meta["counts"]["passed"],
        raw=meta["events"],
        events=sum(x[-1] for obs in sites.values() for x in obs),
        sites=len(sites),
    )
    poly = cv_events = unseen = 0
    per = []
    cv = []
    for site, obs in sorted(sites.items()):
        ts = set(t for _, _, t, _ in obs)
        count = sum(x[-1] for x in obs)
        if len(ts) > 1:
            poly += 1
            v, cuts = fit(obs, True)
            r = dict(project=name, site=site, events=count, targets=len(ts))
            for key, cut in cuts.items():
                r[key + "_err"] = loss(cut)
                r[key + "_leaves"] = len(cut)
            per.append(r)
        for k in range(5):
            test = [x for x in obs if x[0] == k]
            if not test:
                continue
            train = [x for x in obs if x[0] != k]
            n = sum(x[-1] for x in test)
            if not train:
                unseen += n
                continue
            if len(ts) == 1:
                continue
            cv_events += n
            v, cuts = fit(train, False)
            r = dict(
                project=name, site=site, fold=k, events=n, train_targets=len(v.freq)
            )
            for key, cut in cuts.items():
                e, back = evaluate(v, cut, test)
                r[key + "_err"] = e
                r[key + "_fallback"] = back
                r[key + "_leaves"] = len(cut)
            cv.append(r)
    summ.update(
        poly=poly,
        poly_events=sum(x["events"] for x in per),
        heldout_poly=cv_events,
        unseen=unseen,
    )
    for prefix, rows in [("", per), ("cv_", cv)]:
        for field in rows[0]:
            if field.endswith(("_err", "_leaves", "_fallback")):
                summ[prefix + field] = sum(r[field] for r in rows)
    if RAW:
        assert summ["events"] == meta["events"]
    return summ, per, cv


def main():
    OUT.mkdir(exist_ok=True)
    parts = [analyze(p) for p in sorted((ROOT / "data").glob("*.jsonl.gz"))]
    sums = [s for s, _, _ in parts]
    per = [x for _, rows, _ in parts for x in rows]
    cv = [x for _, _, rows in parts for x in rows]
    save("projects", sums)
    save("sites", per)
    save("folds", cv)
    for s in sums:
        print(
            s["project"],
            s["events"],
            s["poly"],
            *[
                s[k + "_err"]
                for k in (
                    "k0",
                    "k1",
                    "k2",
                    "k8",
                    "opt",
                    "cv_k0",
                    "cv_k2",
                    "cv_opt",
                    "cv_k8",
                )
            ],
        )


if __name__ == "__main__":
    main()
