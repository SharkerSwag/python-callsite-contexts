"""Verify prediction-preserving pruning, including unseen-edge fallback."""

from analyze import ROOT, load, fit, evaluate, save
from collections import Counter


def exact(node):
    if not node.kids:
        return (node,)
    children = node.children
    cuts = [exact(c) for c in children]
    if all(
        len(p) == 1 and p[0] is c and c.pred == node.pred
        for c, p in zip(children, cuts)
    ):
        return (node,)
    return tuple(x for cut in cuts for x in cut)


def audit(root, thin, safe, test):
    thin = set(thin)
    safe = set(safe)
    result = Counter(dict(events=0, changed=0, extra=0, saved=0, both_wrong=0, ties=0))
    for _, history, target, n in test:
        v = root
        merged = stable = None
        for sym in history + ("$",):
            if v in thin:
                merged = v
            if v in safe:
                stable = v
            if sym not in v.kids:
                break
            v = v.kids[sym]
        old = v.pred
        assert (stable or v).pred == old
        new = (merged or v).pred
        result["events"] += n
        if new != old:
            assert v.freq[old] == v.freq[new]
            result["changed"] += n
            result["ties"] += n
            result[
                "extra" if old == target else "saved" if new == target else "both_wrong"
            ] += n
    return result


def main():
    records = []
    for p in sorted((ROOT / "data").glob("*.jsonl.gz")):
        name = p.name.split(".")[0]
        for site, obs in sorted(load(p).items()):
            if len({x[2] for x in obs}) < 2:
                continue
            for fold in range(5):
                tr = [x for x in obs if x[0] != fold]
                te = [x for x in obs if x[0] == fold]
                if not tr or not te:
                    continue
                v, cuts = fit(tr, False)
                safe = exact(v)
                stat = audit(v, cuts["thin"], safe, te)
                assert (
                    stat["extra"] - stat["saved"]
                    == evaluate(v, cuts["thin"], te)[0] - evaluate(v, cuts["k8"], te)[0]
                )
                records.append(
                    dict(
                        project=name,
                        site=site,
                        fold=fold,
                        k8=len(cuts["k8"]),
                        thin=len(cuts["thin"]),
                        exact=len(safe),
                        **stat,
                    )
                )
    save("agreement", records)
    for name in sorted(set(r["project"] for r in records)) + ["total"]:
        print(
            name,
            {
                k: sum(r[k] for r in records if r["project"] == name or name == "total")
                for k in records[0]
                if k not in ["fold", "project", "site"]
            },
        )


if __name__ == "__main__":
    main()
