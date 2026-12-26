"""Optional: regenerate the vector figures. Requires matplotlib 3.10 and CJK fonts."""

from analyze import ROOT, load, fit, loss
from summary import read
from collections import Counter
import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import os

plt.rcParams.update(
    {
        "font.size": 8.6,
        "font.family": "DejaVu Sans",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#8794a1",
        "axes.linewidth": 0.55,
        "axes.labelcolor": "#263444",
        "xtick.color": "#354256",
        "ytick.color": "#354256",
        "xtick.major.size": 2.4,
        "ytick.major.size": 2.4,
        "xtick.major.width": 0.5,
        "ytick.major.width": 0.5,
        "lines.linewidth": 1.6,
        "axes.axisbelow": True,
        "svg.hashsalt": "callsites",
        "svg.fonttype": "path",
        "axes.unicode_minus": False,
    }
)
out = ROOT / "figures"
out.mkdir(exist_ok=True)
blue = "#29548c"
teal = "#007469"
orange = "#c54e24"
ink = "#172838"
gray = "#607184"
pale = "#d7dfe4"
CN = mpl.font_manager.FontProperties(
    fname=os.environ.get("CJK_FONT", "C:/Windows/Fonts/msyh.ttc"), size=8.7
)


def save(f, n):
    f.savefig(out / (n + ".svg"), metadata={"Date": None})
    plt.close(f)


def panel(f, x, title, y=0.936):
    f.text(x, y, title, fontproperties=CN, fontsize=9.5, color=ink, va="center")


def target(name, s):
    obs = load(ROOT / "data" / (name + ".jsonl.gz"))
    return fit(next(d for k, d in obs.items() if s in k), True)


def rate(a, b):
    return 100 * (1 - a / b)


def total(c):
    return sum(c.freq.values())


def case():
    v, c = target("sqlparse", "_group@476")
    g, d = target("sqlparse", "group@450")
    fig = plt.figure(figsize=(6.65, 2.73))
    panel(fig, 0.006, "(a)  调用点与匹配函数的对应关系")
    panel(fig, 0.545, "(b)  两条调用指令的误判率")
    a = fig.add_axes([0.089, 0.19, 0.378, 0.647])
    vs = sorted(v.children, key=lambda n: int(n.path[-1].split("@")[1].split(":")[0]))
    funcs = sorted(v.freq, key=lambda t: int(t.split(":")[1]))
    a.set_xticks(range(11), [t.split(":")[1] for t in funcs], fontsize=7.2, rotation=45)
    a.set_yticks(
        range(12), [n.path[-1].split("@")[1].split(":")[0] for n in vs], fontsize=7.3
    )
    a.set(xlim=(-0.58, 10.58), ylim=(11.55, -0.55))
    a.axhspan(10.5, 11.5, color="#fcf0e7")
    a.grid(color=pale, lw=0.35)
    a.set_ylabel("调用 _group 的行号", fontproperties=CN, labelpad=1)
    a.set_xlabel("匹配函数的定义行号", fontproperties=CN, labelpad=1)
    for i, n in enumerate(vs):
        for j, t in enumerate(funcs):
            if n.freq[t]:
                a.scatter(
                    j,
                    i,
                    s=n.freq[t] / 64,
                    color=orange if i == 11 else blue,
                    zorder=4,
                    lw=0,
                )
    a.get_yticklabels()[-1].set_color(orange)
    a = fig.add_axes([0.594, 0.19, 0.39, 0.647])
    a.grid(axis="y", lw=0.5, color=pale)
    for root, cuts, co, mark in [(v, c, blue, "o"), (g, d, orange, "s")]:
        y = [100 * loss(cuts["k" + str(k)]) / total(root) for k in range(9)]
        a.plot(
            range(9),
            y,
            color=co,
            marker=mark,
            ms=4,
            mec="white",
            mew=0.45,
            clip_on=False,
            zorder=3,
        )
    a.set(
        xticks=range(9), yticks=[0, 25, 50, 75, 100], ylim=(-3, 100), xlim=(-0.2, 8.25)
    )
    a.yaxis.set_major_formatter(FuncFormatter(lambda y, p: f"{y:.0f}%"))
    a.set_xlabel("保留深度 k", fontproperties=CN, labelpad=5)
    a.text(
        2.3,
        75,
        "450   func(stmt)",
        fontsize=8.6,
        color=orange,
        fontfamily="DejaVu Sans Mono",
    )
    a.text(
        2.0,
        28,
        "476   match(token)",
        fontsize=8.6,
        color=blue,
        fontfamily="DejaVu Sans Mono",
    )
    a.annotate("0%", xy=(7, 0), xytext=(7, 10), ha="center", fontsize=8.3, color=blue)
    save(fig, "dispatch")


def depths():
    p = {r["project"]: r for r in read("projects")}
    f = plt.figure(figsize=(6.65, 2.86))
    panel(f, 0.003, "(a)  各项目相对无上下文模型的错误降幅")
    panel(f, 0.576, "(b)  按调用点统计预测变化")
    a = f.add_axes([0.124, 0.169, 0.398, 0.627])
    order = ["sqlparse", "pyparsing", "jinja2", "click", "markdown", "networkx"]
    a.set_yticks(
        range(6),
        ["sqlparse", "pyparsing", "Jinja2", "Click", "Markdown", "NetworkX"],
        fontsize=8.7,
    )
    a.set_ylim(5.57, -0.6)
    a.set_xlim(-4, 83)
    a.set_xticks([0, 20, 40, 60, 80], ["0", "20", "40", "60", "80%"])
    a.grid(axis="x", color=pale, lw=0.5)
    for i, key in enumerate(order):
        r = p[key]
        y = [rate(r["cv_k" + str(k) + "_err"], r["cv_k0_err"]) for k in (1, 2, 4, 8)]
        a.plot(y, [i] * 4, c=gray, lw=1.1)
        for j, (m, co) in enumerate(
            zip(["o", "s", "^", "D"], [gray, orange, blue, teal])
        ):
            a.scatter(
                y[j],
                i,
                s=20,
                marker=m,
                facecolor=co,
                edgecolor="white",
                lw=0.45,
                zorder=4,
                label="k=" + str(2**j) if not i else None,
            )
    a.legend(
        ncol=4,
        frameon=False,
        fontsize=8,
        handlelength=0.8,
        columnspacing=1.1,
        handletextpad=0.3,
        loc="lower left",
        bbox_to_anchor=(-0.19, 1.01),
        borderaxespad=0,
    )
    a.spines["left"].set_visible(False)
    a.tick_params(axis="y", length=0)
    b = f.add_axes([0.64, 0.169, 0.342, 0.627])
    rows = list(read("folds"))
    for i, (before, after) in enumerate([("k0", "k8"), ("k2", "opt"), ("k8", "thin")]):
        diff = Counter()
        for r in rows:
            diff[r["project"], r["site"]] += r[before + "_err"] - r[after + "_err"]
        counts = [
            sum(v > 0 for v in diff.values()),
            sum(v == 0 for v in diff.values()),
            sum(v < 0 for v in diff.values()),
        ]
        for j, x in enumerate(counts):
            b.barh(
                i,
                x,
                left=sum(counts[:j]),
                height=0.34,
                color=[teal, "#dfe5e9", orange][j],
            )
        b.text(
            0,
            i - 0.28,
            ["K0 → K8", "K2 → DP", "K8 → Min"][i],
            ha="left",
            va="bottom",
            color=ink,
            fontsize=8.2,
        )
        b.text(
            401,
            i - 0.28,
            " / ".join(map(str, counts)),
            ha="right",
            va="bottom",
            color=ink,
            fontsize=8.1,
        )
    b.set(ylim=(2.36, -0.75), xlim=(0, 401), yticks=[], xticks=[0, 100, 200, 300, 401])
    b.spines["left"].set_visible(False)
    for x, t, col in [
        (0.64, "改善", teal),
        (0.753, "持平", gray),
        (0.866, "退化", orange),
    ]:
        f.text(x, 0.832, "■ " + t, color=col, fontproperties=CN, fontsize=8.5)
    save(f, "depths")


def budget():
    v, c = target("pyparsing", "_parseNoCache@857")
    f = plt.figure(figsize=(6.65, 2.75))
    panel(f, 0.006, "(a)  固定深度与最优剪枝的训练误差")
    panel(f, 0.563, "(b)  63 个叶节点的深度分布")
    a = f.add_axes([0.085, 0.202, 0.415, 0.624])
    b = f.add_axes([0.616, 0.202, 0.365, 0.624])
    tab = v.dp(200)
    X = list(range(1, 201))
    Y = [min(e for n, (e, _) in tab.items() if n <= x) / 10000 for x in X]
    a.step(X, Y, where="post", color=teal, lw=1.65)
    a.grid(axis="y", color=pale, lw=0.55)
    a.set(
        xlim=(0, 201),
        ylim=(8, 77),
        xticks=[0, 63, 125, 184],
        yticks=[20, 30, 40, 50, 60, 70],
    )
    a.set_ylabel("误判数（万）", fontproperties=CN, labelpad=1)
    a.set_xlabel("叶节点预算", fontproperties=CN, labelpad=3)
    for i in range(4):
        x, y = len(c["k" + str(i)]), loss(c["k" + str(i)]) / 10000
        a.scatter(
            x, y, s=29, color=orange, edgecolor="white", lw=0.5, zorder=5, clip_on=False
        )
        a.annotate(
            "K2  43.44" if i == 2 else "K" + str(i),
            (x, y),
            xytext=[(2, 7), (4, 7), (5, 0), (-6, 9)][i],
            textcoords="offset points",
            color=orange,
            fontsize=8.5,
            va="center",
        )
    a.vlines(63, Y[62], loss(c["k2"]) / 10000, ls="--", lw=1, color=gray)
    a.scatter(63, Y[62], s=25, color=teal, zorder=5)
    a.annotate("DP   31.20", (63, Y[62]), xytext=(75, 35), color=teal, fontsize=8.3)

    b.set(xlim=(0.5, 5.5), ylim=(0, 72), xticks=range(1, 6), yticks=[0, 20, 40, 60])
    b.grid(axis="y", lw=0.5, color=pale)
    b.set_ylabel("叶节点数", fontproperties=CN, labelpad=2)
    b.set_xlabel("实际读取深度", fontproperties=CN, labelpad=3)
    for i, (key, co) in enumerate([("k2", orange), ("opt", teal)]):
        counts = Counter(len(n.path) for n in c[key])
        for k, n in counts.items():
            x = k + (0.17 if i else -0.17)
            b.bar(
                x,
                n,
                width=0.31,
                color=co,
                label=("DP" if i else "K2") if k == 2 else None,
            )
            b.text(x, n + 1.5, str(n), ha="center", fontsize=8.2, color=co)
    b.legend(loc="upper right", frameon=False, handlelength=1, fontsize=8.3)
    save(f, "budget")


def cache():
    from cache_case import extract

    rows = extract()
    f = plt.figure(figsize=(6.65, 2.02))
    a = f.add_axes([0, 0, 1, 1])
    a.set_xlim(0, 478)
    a.set_ylim(145, 0)
    a.axis("off")

    def text(x, y, t, size=8.7, col=ink, ha="center", font=CN):
        a.text(
            x, y, t, ha=ha, va="center", color=col, fontproperties=font, fontsize=size
        )

    for x, y, X, Y in [
        (112, 72, 149, 72),
        (149, 42, 149, 108),
        (149, 42, 182, 42),
        (149, 108, 182, 108),
    ]:
        a.plot([x, X], [y, Y], c=gray, lw=0.95)
    for x, t in [
        (55, "相同的七层历史"),
        (246, "第八层调用行号与目标频数"),
        (379, "K8 误判"),
        (446, "合并后误判"),
    ]:
        text(x, 10, t, 9.1)
    a.plot([1, 477], [20, 20], c=pale, lw=0.65)

    def group(x, y, row, caption):
        line, n0, n1, p, _, _ = row
        text(x, y - 15, caption, 8.5)
        w = 102 * n0 / (n0 + n1)
        for left, width, num, co in [
            (x - 51, w, n0, blue),
            (x - 51 + w, 102 - w, n1, teal),
        ]:
            a.barh(y, width, left=left, height=15, color=co)
            text(left + width / 2, y, str(num), 8.7, "white", font=None)
        text(x, y + 15, "预测 " + ("U" if p == 0 else "F"), 8.4, [blue, teal][p])

    group(58, 72, rows[0], "合并节点")
    for y, row in zip([42, 108], rows[1:]):
        group(238, y, row, "core.py   L" + row[0])
        _, n0, n1, p, t0, t1 = row
        for x, err in [(379, t1 if p == 0 else t0), (446, t1)]:
            text(x, y, f"{err} / {t0 + t1}", 9.4, orange if err else teal, font=None)
    a.plot([323, 323], [25, 130], c=pale, lw=0.65)
    for x, t, col in [(7, "U   UnboundedCache", blue), (130, "F   FifoCache", teal)]:
        text(x, 137, t, 8.2, col, "left", font=None)
    text(413, 137, "误判数 / 留出事件数", 8.2, gray)
    save(f, "cache")


if __name__ == "__main__":
    case()
    depths()
    budget()
    cache()
