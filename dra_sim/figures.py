"""Phase 1 figures (SPEC §5), drawn only from the result CSVs, never re-simulated.

  python -m dra_sim.figures        results/<timing>/*.csv -> figures/*.pdf + .png

F1  safe window per n: deterrence floor C*(p), participation ceiling C_max(p),
    the window between them shaded, breaking point p_max marked.
F2  shill profit vs shill bid s (n = 2) for a few deposits, at p = 0 and p = 0.1.
F3  deadline: bidder cost K(T)/C with its minimum T* marked; safe-window width
    vs T per n with the widest-window deadline T_window marked.
F4  revenue and mean joiners vs deposit at p = 0.1 (two panels, never two y-axes).
F5  auctioneer payoff vs deposit per forfeit regime (burn / auctioneer /
    winner) for four strategies: honest, shill, censor, shill + censor.
F7  safe window for every bidder count run (n = 2..50) overlaid: does the
    window widen or shrink as n grows?
F6  robust window: p known only to lie in [0.02, p_hi]; known-p window at p_hi
    (lines) vs deposits safe across the whole interval (shaded), per n.
"""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # files only, no window
import matplotlib.pyplot as plt  # noqa: E402

from dra_sim.deadline import window_width  # noqa: E402
from dra_sim.robust import robust_window  # noqa: E402
from dra_sim.sweeps import off_grid, summarize  # noqa: E402

# Categorical slots 1-3 of the validated reference palette (dataviz skill);
# three series at most per panel, so every pair stays distinguishable for CVD.
SERIES = ["#257de0", "#f47230", "#00b894"]
# Sequential blue ramp (dataviz reference palette), light -> dark as n grows.
RAMP = ["#6aabf1", "#338ced", "#257de0", "#1b64be", "#1757ac", "#0e3d7e"]
TEXT, MUTED, GRID = "#191919", "#666666", "#e5e5e5"
plt.rcParams.update({
    "axes.edgecolor": MUTED, "axes.labelcolor": TEXT, "text.color": TEXT,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.6, "axes.spines.top": False,
    "axes.spines.right": False, "lines.linewidth": 1.5, "font.size": 9,
    "legend.frameon": False,
})


TEXT_COLUMNS = ("regime", "strategy")


def _read(path):
    """CSV rows with numbers as floats, True/False as bools, and the named
    columns (regime, strategy) as text; any other bad field raises ValueError."""
    def parse(key, x):
        if key in TEXT_COLUMNS:
            return x
        return x == "True" if x in ("True", "False") else float(x)
    with open(path, newline="") as f:
        return [{k: parse(k, v) for k, v in row.items()} for row in csv.DictReader(f)]


def _legend_below(fig, ax, ncol):
    """One shared legend under the panels, so it never covers data."""
    fig.legend(*ax.get_legend_handles_labels(), loc="outside lower center", ncol=ncol)


def _save(fig, out_dir, name):
    out_dir.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(out_dir / f"{name}.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)


def f1_safe_window(rows, out_dir, label):
    windows, p_max = summarize(rows)
    ns = sorted({int(r["n"]) for r in rows})
    fig, axes = plt.subplots(1, len(ns), figsize=(3.2 * len(ns), 3), sharey=True, squeeze=False,
                             layout="constrained")
    nan = float("nan")
    for ax, n in zip(axes[0], ns):
        ps = sorted(p for (m, p) in windows if m == n)
        floor = [nan if windows[(n, p)]["C_star"] is None else windows[(n, p)]["C_star"] for p in ps]
        ceiling = [nan if windows[(n, p)]["C_max"] is None else windows[(n, p)]["C_max"] for p in ps]
        ax.fill_between(ps, floor, ceiling, where=[not windows[(n, p)]["empty"] for p in ps],
                        color=SERIES[2], alpha=0.25, linewidth=0, label="safe window")
        ax.plot(ps, floor, color=SERIES[0], label="floor C* (deters shill)")
        # a floor point with no neighbour draws no line, so give it a dot
        alone = [i for i, c in enumerate(floor) if c == c
                 and all(not (0 <= j < len(floor)) or floor[j] != floor[j] for j in (i - 1, i + 1))]
        ax.plot([ps[i] for i in alone], [floor[i] for i in alone], "o", color=SERIES[0], markersize=4)
        ax.plot(ps, ceiling, color=SERIES[1], label="ceiling C_max (keeps bidders)")
        if p_max[n] is not None:
            ax.axvline(p_max[n], color=MUTED, linestyle="--", linewidth=1)
            ax.annotate(f"p_max = {p_max[n]:g}", (p_max[n], 1.0), xytext=(4, -10),
                        textcoords="offset points", color=MUTED)
        ax.set_title(f"n = {n}")
        ax.set_xlabel("reveal failure rate p")
    axes[0][0].set_ylabel("deposit C")
    _legend_below(fig, axes[0][0], ncol=3)
    fig.suptitle(f"Safe deposit window ({label} participation)")
    _save(fig, out_dir, f"f1_{label}")


def f2_shill_curves(rows, out_dir, label):
    ps = sorted({r["p"] for r in rows})
    assert len({r["C"] for r in rows}) <= len(SERIES), "F2 shows at most three deposits"
    fig, axes = plt.subplots(1, len(ps), figsize=(3.4 * len(ps), 3), sharey=True, squeeze=False,
                             layout="constrained")
    for ax, p in zip(axes[0], ps):
        ax.axhline(0, color=MUTED, linewidth=0.8)
        for color, C in zip(SERIES, sorted({r["C"] for r in rows})):
            pts = [r for r in rows if r["p"] == p and r["C"] == C]
            ax.plot([r["s"] for r in pts], [r["profit"] for r in pts], color=color, label=f"C = {C:g}")
        ax.set_title(f"p = {p:g}")
        ax.set_xlabel("shill bid s")
    axes[0][0].set_ylabel("expected shill profit")
    _legend_below(fig, axes[0][0], ncol=3)
    fig.suptitle(f"Shill profit, n = {int(rows[0]['n'])} ({label} participation)")
    _save(fig, out_dir, f"f2_{label}")


def f4_revenue_and_joiners(rows, out_dir, label, p=0.1):
    """Solid where the shill is deterred; dashed where it still pays, so those
    numbers hold only if bidders trusted the auctioneer not to shill (SPEC §2.6)."""
    fig, (rev_ax, join_ax) = plt.subplots(1, 2, figsize=(7, 3), layout="constrained")
    if not any(abs(r["p"] - p) < 1e-9 for r in rows):
        raise ValueError(f"p = {p} is not in the results grid")
    nan = float("nan")
    for color, n in zip(SERIES, sorted({int(r["n"]) for r in rows})):
        pts = sorted((r for r in rows if r["n"] == n and abs(r["p"] - p) < 1e-9), key=lambda r: r["C"])
        Cs = [r["C"] for r in pts]
        for ax, key in ((rev_ax, "revenue"), (join_ax, "mean_joiners")):
            # dashed underneath everywhere, solid drawn over the deterred stretch
            ax.plot(Cs, [r[key] for r in pts], color=color, linestyle="--")
            ax.plot(Cs, [r[key] if r["deterred"] else nan for r in pts], color=color,
                    label=f"n = {n}")
    rev_ax.plot([], [], color=MUTED, label="solid: shill deterred")
    rev_ax.plot([], [], color=MUTED, linestyle="--", label="dashed: shill pays (if bidders trusted)")
    rev_ax.set(xlabel="deposit C", ylabel="expected revenue")
    join_ax.set(xlabel="deposit C", ylabel="expected joiners")
    _legend_below(fig, rev_ax, ncol=3)
    fig.suptitle(f"Revenue and participation at p = {p:g} ({label} participation)")
    _save(fig, out_dir, f"f4_{label}")


def f3_deadline(cost_rows, rows, out_dir, label):
    fig, (cost_ax, width_ax) = plt.subplots(1, 2, figsize=(7, 3), layout="constrained")
    T = [r["T"] for r in cost_rows]
    K = [r["K_per_C"] for r in cost_rows]
    T_star = T[K.index(min(K))]  # numeric minimum of K on the fine grid
    cost_ax.plot(T, K, color=SERIES[0])
    cost_ax.axvline(T_star, color=MUTED, linestyle="--", linewidth=1)
    cost_ax.annotate(f"T* = {T_star:.2f}", (T_star, max(K)), xytext=(4, -10),
                     textcoords="offset points", color=MUTED)
    cost_ax.set(xlabel="deadline T", ylabel="bidder cost K(T) / C",
                title="forfeit risk + lock-up cost")

    Cs = sorted({r["C"] for r in rows})
    widths = window_width(rows, C_step=Cs[1] - Cs[0])
    for color, n in zip(SERIES, sorted({int(r["n"]) for r in rows})):
        Ts = sorted(t for (m, t) in widths if m == n)
        w = [widths[(n, t)] for t in Ts]
        width_ax.plot(Ts, w, color=color, label=f"n = {n}")
        if max(w) > 0:
            best = Ts[w.index(max(w))]
            width_ax.plot([best], [max(w)], "o", color=color, markersize=5)
    width_ax.axvline(T_star, color=MUTED, linestyle="--", linewidth=1)
    width_ax.set(xlabel="deadline T", ylabel="safe window width",
                 title="dots: widest-window deadline T_window")
    _legend_below(fig, width_ax, ncol=3)
    fig.suptitle(f"Deadline tradeoff ({label} participation)")
    _save(fig, out_dir, f"f3_{label}")


def f6_robust(rows, out_dir, label, p_lo=0.02):
    """The band spans the smallest to largest robust deposit; Phase 1 data has
    no unsafe holes inside it (checked), so the band is the robust set."""
    windows, _ = summarize(rows)
    ns = sorted({int(r["n"]) for r in rows})
    fig, axes = plt.subplots(1, len(ns), figsize=(3.2 * len(ns), 3), sharey=True, squeeze=False,
                             layout="constrained")
    nan = float("nan")
    for ax, n in zip(axes[0], ns):
        p_his = sorted(p for (m, p) in windows if m == n and p >= p_lo - 1e-9)
        robust = [robust_window(rows, n, p_lo, p_hi) for p_hi in p_his]
        ax.fill_between(p_his, [min(c) if c else nan for c in robust],
                        [max(c) if c else nan for c in robust], where=[bool(c) for c in robust],
                        color=SERIES[2], alpha=0.35, linewidth=0,
                        label=f"robust window (p anywhere in [{p_lo:g}, p_hi])")
        for key, color, name in (("C_star", SERIES[0], "floor"), ("C_max", SERIES[1], "ceiling")):
            ys = [nan if windows[(n, p)][key] is None else windows[(n, p)][key] for p in p_his]
            ax.plot(p_his, ys, color=color, linestyle="--", label=f"known-p {name} at p_hi")
        ax.set_title(f"n = {n}")
        ax.set_xlabel("upper end of failure-rate interval p_hi")
    axes[0][0].set_ylabel("deposit C")
    _legend_below(fig, axes[0][0], ncol=3)
    fig.suptitle(f"Robust vs known-p window ({label} participation)")
    _save(fig, out_dir, f"f6_{label}")


def f5_forfeit_regimes(csv_path, out_dir):
    """One panel per regime: if any line rises above 'honest', the auctioneer
    gains by cheating; if it keeps rising with C, the deposit feeds the attack."""
    rows = _read(csv_path)
    regimes = list(dict.fromkeys(r["regime"] for r in rows))
    strategies = list(dict.fromkeys(r["strategy"] for r in rows))
    fig, axes = plt.subplots(1, len(regimes), figsize=(3.2 * len(regimes), 3), sharey=True,
                             squeeze=False, layout="constrained")
    for ax, regime in zip(axes[0], regimes):
        cheats = [s for s in strategies if s != "honest"]
        assert len(cheats) <= len(SERIES), "F5 has colors for three cheating strategies"
        styles = [(s, dict(color=c)) for s, c in zip(cheats, SERIES)]
        # honest last, as a dashed baseline, so it stays visible where a cheat ties it
        styles.append(("honest", dict(color=MUTED, linestyle="--")))
        for strategy, style in styles:
            pts = sorted((r for r in rows if r["regime"] == regime and r["strategy"] == strategy),
                         key=lambda r: r["C"])
            ax.plot([r["C"] for r in pts], [r["payoff"] for r in pts], label=strategy, **style)
        ax.set_title(f"forfeits: {regime}")
        ax.set_xlabel("deposit C")
    axes[0][0].set_ylabel("auctioneer payoff")
    _legend_below(fig, axes[0][0], ncol=4)
    fig.suptitle("Auctioneer payoff by strategy and forfeit regime (n = 3, p = 0.1, everyone joins)")
    _save(fig, Path(out_dir), "f5_forfeit_regimes")


def _p_max_label(windows, p_max, n):
    if off_grid(windows, n):
        return "C* above C grid"
    return f"p_max = {p_max[n]:g}" if p_max[n] is not None else "p_max: never closes"


def f7_bidder_count(results_dir, out_dir, label):
    """Returns the bidder counts drawn (base sweep plus results_dir/large_n)."""
    results_dir = Path(results_dir)
    rows = _read(results_dir / "phase1.csv")
    if (results_dir / "large_n" / "phase1.csv").exists():
        rows += _read(results_dir / "large_n" / "phase1.csv")
    windows, p_max = summarize(rows)
    ns = sorted({int(r["n"]) for r in rows})
    if len(ns) > len(RAMP):
        raise ValueError(f"F7 has shades for {len(RAMP)} bidder counts, got {ns}")
    fig, ax = plt.subplots(figsize=(6, 3.5), layout="constrained")
    nan = float("nan")
    for color, n in zip(RAMP[-len(ns):], ns):  # darkest shades, largest n darkest
        ps = sorted(p for (m, p) in windows if m == n)
        for key, style in (("C_max", "-"), ("C_star", "--")):
            ys = [nan if windows[(n, p)][key] is None else windows[(n, p)][key] for p in ps]
            ax.plot(ps, ys, color=color, linestyle=style,
                    label=f"n = {n} ({_p_max_label(windows, p_max, n)})"
                    if key == "C_max" else None)
    ax.plot([], [], color=MUTED, label="solid: ceiling C_max")
    ax.plot([], [], color=MUTED, linestyle="--", label="dashed: floor C*")
    ax.set(xlabel="reveal failure rate p", ylabel="deposit C")
    fig.legend(loc="outside right center")
    fig.suptitle(f"Safe window by number of bidders ({label} participation)")
    _save(fig, Path(out_dir), f"f7_{label}")
    return ns


def make_figures(results_dir, out_dir, label):
    results_dir, out_dir = Path(results_dir), Path(out_dir)
    rows = _read(results_dir / "phase1.csv")  # base n only; large n lives in large_n/
    f1_safe_window(rows, out_dir, label)
    f2_shill_curves(_read(results_dir / "f2_curves.csv"), out_dir, label)
    f3_deadline(_read(results_dir / "deadline_cost.csv"), _read(results_dir / "deadline.csv"),
                out_dir, label)
    f4_revenue_and_joiners(rows, out_dir, label)
    f6_robust(rows, out_dir, label)
    f7_bidder_count(results_dir, out_dir, label)


if __name__ == "__main__":
    for timing in ("interim", "ex_ante"):
        make_figures(f"results/{timing}", "figures", timing)
    if Path("results/f5_payoffs.csv").exists():  # written by --phase 2
        f5_forfeit_regimes("results/f5_payoffs.csv", "figures")
