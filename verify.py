"""Compare DP against every admissible cut of small random tries."""

import itertools, random
from analyze import Node, loss, under


def enum(tree):
    yield (tree,)
    if tree.kids:
        for parts in itertools.product(*(enum(k) for k in tree.children)):
            yield tuple(itertools.chain.from_iterable(parts))


def test():
    rng = random.Random(2601)
    for _ in range(400):
        root = Node()
        for i in range(rng.randrange(1, 15)):
            h = tuple(rng.choice("abc") for _ in range(rng.randrange(5)))
            root.add(h, rng.choice("xyz"), rng.randint(1, 9))
        oracle = [(loss(c), len(c)) for c in enum(root)]
        assert (loss(root.mincut()), len(root.mincut())) == min(oracle)
        for b in range(1, len(root.fixed(8)) + 1):
            model = under(root.dp(b), b)
            assert (loss(model), len(model)) == min(p for p in oracle if p[1] <= b)
    print("400 exhaustive tree comparisons passed.")


if __name__ == "__main__":
    test()
