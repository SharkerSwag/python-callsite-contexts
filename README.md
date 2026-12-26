# Calling context and Python target prediction

Six upstream test workloads, a CPython 3.10 event collector, per-site suffix-tree pruning, and grouped five-fold evaluation. This repository contains **aggregated observations**, code, and figures. No upstream source copies, test argument values, or local paths are needed for offline replay.

## Replay the paper tables

From the repository root on CPython 3.10 or later, run

    python reproduce.py

This uses only the standard library and the checked-in data. It checks the input digests, compares pruning with exhaustive enumeration on 400 small trees, recomputes both sets of CSVs and compares them with checksums.txt. Run on a fresh checkout because the command overwrites generated CSVs. The reference system was Windows x64 and CPython 3.10.6.

- results/projects.csv contains project totals. Fields without cv_ describe the full-data fit. The cv_ fields sum over the five held-out folds.
- results/sites.csv has one row per site with at least two observed targets in the full trace.
- results/folds.csv gives the held-out comparisons. A row represents one polymorphic site and one fold with both training and test events, even if its training data contain a single target.
- all_results/ repeats the analysis with dunder targets included. The main analysis drops target names beginning **and** ending with two underscores.
- python summary.py prints pooled and leave-pyparsing-out totals, per-site win/loss counts, per-fold differences and code-level examples.
- python agreement.py generates results/agreement.csv. It checks every held-out prediction of the label-preserving cut (exact) against K8, including fallback. It also separates the prediction changes under thin into added errors, corrections, and cases where both choices were incorrect.
- figures/ contains the vector originals. To redraw them, install matplotlib 3.10.8 and run python figures.py. Set CJK_FONT to a path to a Chinese font if Microsoft YaHei is unavailable. The horizontal panels in the budget figure use full-data fits.

## What is measured

Each line in data/PROJECT.jsonl.gz is a JSON array [fold, site, history, target, count]. Function IDs use module-relative path, first line and code name. A site appends @line:bytecode_offset. The history starts with the nearest caller of the function containing the site and stops after eight steps or at an instrumentation boundary. The terminal marker $ is added during analysis. The profile counts transitions into observed project Python frames at call opcodes. Native bridges may generate callbacks. A target is a code location, so two closures with the same body are combined. See trace.py for all exclusions.

Fold IDs are the first 12 hex digits of SHA-256 of the pytest node ID before the first left bracket, interpreted in base 16 and reduced modulo 5. Counts include passed call phases, including non-strict XPASS. The unseen column counts events across *all* sites whose site had no training event. poly_events minus heldout_poly is the corresponding count restricted to polymorphic sites. All reported held-out error rates use heldout_poly.

K0 through K8 group by the latest k positions. opt uses an exact per-site leaf budget equal to K2's training leaves. greedy takes only positive immediate improvements per added leaf, walking single-child chains for free. thin is the smallest cut with K8 training loss. b1 to b16 are fixed per-site budget fits. A leaf predicts its majority target, ties broken by the target string. Missing edges back off to the deepest node reached. Leaf totals in cross-validation add across models, not bytes or elapsed time.

## Recollect from upstream tests (optional, separate checkout)

Use a fresh environment with CPython 3.10 on Windows. Use a short ASCII project path because the upstream NetworkX Latin-1 test serializes process arguments. Commands below use PowerShell.

    python -m venv .venv
    .venv/Scripts/python -m pip install -r requirements.txt
    .venv/Scripts/python fetch.py
    .venv/Scripts/python collect.py
    .venv/Scripts/python analyze.py
    .venv/Scripts/python summary.py
    .venv/Scripts/python analyze.py --all-targets

The download step uses PyPI version metadata and checks the SHA-256 of each source distribution. Test collection runs upstream code. It takes several minutes and writes data and local logs. For one project use e.g. python collect.py sqlparse. Recollection may differ with OS, dependency availability, random test inputs, garbage collection, and interpreter version. The hashes apply to replay of the distributed snapshot. Do not run reproduce.py to validate a fresh collection.

| Upstream source and test suite | Scope |
|---|---|
| [Click 8.1.8](https://pypi.org/project/click/8.1.8/) | tests |
| [Jinja2 3.1.6](https://pypi.org/project/Jinja2/3.1.6/) | tests |
| [Markdown 3.7](https://pypi.org/project/Markdown/3.7/) | tests |
| [NetworkX 3.4.2](https://pypi.org/project/networkx/3.4.2/) | classes, generators, readwrite test directories |
| [pyparsing 3.2.3](https://pypi.org/project/pyparsing/3.2.3/) | test_unit, test_simple_unit, test_util |
| [sqlparse 0.5.3](https://pypi.org/project/sqlparse/0.5.3/) | tests |

Source references in the case studies use these exact distributions, e.g. sqlparse/engine/grouping.py lines 450, 474 and 476, pyparsing/core.py lines 853, 857 and 4175, and networkx/generators/random_graphs.py line 181. All upstream software and tests remain subject to their own licenses.
