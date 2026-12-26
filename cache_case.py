"""Extract the actual training and validation counts in the cache example."""

from analyze import ROOT, fit, load
from collections import Counter


def extract():
    observations = load(ROOT / "data/pyparsing.jsonl.gz")[
        "core.py:980:_parseCache@987:42"
    ]
    root, cuts = fit([x for x in observations if x[0] != 2], False)
    lines = [784, 796, 847, 991, 5131, 857, 991]
    node = root
    for line in lines:
        (node,) = [child for child in node.children if f"@{line}:" in child.path[-1]]
    assert node.path[:-1] in {n.path for n in cuts["thin"]}
    result = []
    for v in [node] + node.children:
        test = Counter()
        for fold, h, t, n in observations:
            if fold == 2 and h[: len(v.path)] == v.path:
                test[t] += n
        labels = ["util.py:87:get", "util.py:110:get"]
        result.append(
            (
                v.path[-1].split("@")[-1].split(":")[0],
                v.freq[labels[0]],
                v.freq[labels[1]],
                labels.index(v.pred),
                test[labels[0]],
                test[labels[1]],
            )
        )
    return result


if __name__ == "__main__":
    for row in extract():
        print(row)
