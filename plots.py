"""从本次仿真结果绘图。中文字体缺失时使用英文图例。"""

import matplotlib

matplotlib.use("Agg")
from matplotlib import font_manager
import matplotlib.pyplot as plt
import numpy as np
from analyze import components, TRACE

fonts = {font.name for font in font_manager.fontManager.ttflist}
font = next(
    (
        f
        for f in [
            "Microsoft YaHei",
            "Noto Sans CJK SC",
            "Noto Sans CJK JP",
            "SimHei",
            "PingFang SC",
        ]
        if f in fonts
    ),
    None,
)
plt.rcParams.update(
    {
        "font.family": font or "DejaVu Sans",
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#90a5b5",
        "text.color": "#152c40",
        "axes.labelcolor": "#152c40",
        "xtick.color": "#354e60",
        "ytick.color": "#354e60",
        "axes.unicode_minus": False,
        "legend.frameon": False,
        "legend.fontsize": 9.5,
        "lines.linewidth": 1.7,
    }
)
ORANGE, GREEN, NAVY = "#c65a18", "#008273", "#214c73"


def tr(zh, en):
    return zh if font else en


FIXED = tr("固定参考", "Fixed Z ref.")
FEEDBACK = tr("力反馈", "Force feedback")
TIME = tr("时间 / s", "Time / s")
FORCE = tr("法向力 / N", "Normal force / N")
ERROR = tr("平面误差 / mm", "XY error / mm")


def save(fig, folder, name):
    fig.savefig(folder / name, dpi=220, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)


def decorate(ax):
    ax.set_xlim(2, 10)
    ax.set_xticks([2, 4, 6, 8, 10])
    ax.grid(axis="y", alpha=0.22)
    ax.set_axisbelow(True)
    for start in (4, 7):
        ax.axvspan(start, start + 0.3, color=NAVY, alpha=0.075, lw=0)


def pair(ax, x, y0, y1):
    ax.plot(x, y0, color=ORANGE, label=FIXED)
    ax.plot(x, y1, color=GREEN, label=FEEDBACK, ls="--")


def strategy(folder, base, hyb):
    b, a = base[TRACE], hyb[TRACE]
    t = a[:, 0]
    fig, (ax, bx) = plt.subplots(
        2, 1, figsize=(8.6, 4.35), sharex=True, layout="constrained", height_ratios=[1, 1.6]
    )
    pair(ax, t, 1000 * b[:, 6], 1000 * a[:, 6])
    ax.plot(t, 1000 * a[:, 7], color=NAVY, ls=":", label=tr("台面高度", "Table lift"))
    ax.set_ylabel(tr("高度 / mm", "Height / mm"))
    ax.margins(y=0.2)
    ax.legend(loc="lower left", ncol=3, bbox_to_anchor=(0, 1))
    bx.axhline(a[0, 8], color=NAVY, ls=":", lw=1.2)
    pair(bx, t, b[:, 9], a[:, 9])
    bx.set(ylabel=FORCE, xlabel=TIME)
    bx.margins(y=0.24)
    for axis in (ax, bx):
        decorate(axis)
    save(fig, folder, "force.png")
    fig = plt.figure(figsize=(8.6, 3.85), layout="constrained")
    grid = fig.add_gridspec(2, 2, width_ratios=[1, 1.58])
    ax = fig.add_subplot(grid[:, 0])
    bx = fig.add_subplot(grid[0, 1])
    cx = fig.add_subplot(grid[1, 1])
    ax.plot(a[:, 3] * 1000, a[:, 4] * 1000, c=GREEN, lw=3, label=FEEDBACK)
    ax.plot(
        a[:, 1] * 1000, a[:, 2] * 1000, c=NAVY, lw=1, ls="--", label=tr("参考圆", "Reference")
    )
    ax.set(
        xlabel="x / mm",
        ylabel="y / mm",
        aspect="equal",
        xticks=[-90, -45, 0, 45, 90],
        yticks=[-90, -45, 0, 45, 90],
    )
    ax.legend(loc="center")
    ax.grid(alpha=0.18)
    pair(bx, t, b[:, 10], a[:, 10])
    bx.set(ylabel=ERROR, ylim=(0, 1.2 * max(b[:, 10].max(), a[:, 10].max(), 0.001)))
    bx.legend(loc="lower right", ncol=2, bbox_to_anchor=(1, 1))
    pair(cx, t, components(base)[1], components(hyb)[1])
    cx.set(xlabel=TIME, ylabel=tr("切向误差 / mm", "Tangential error / mm"))
    for axis in (bx, cx):
        decorate(axis)
    save(fig, folder, "xy.png")


def height(folder, rows):
    fig, axes = plt.subplots(1, 2, figsize=(8.6, 3.12), layout="constrained")
    levels = sorted({r["height_mm"] for r in rows})
    for ax, col, lab in zip(
        axes,
        ["force_rmse_N", "xy_rmse_mm"],
        [tr("法向力 RMSE / N", "Force RMSE / N"), tr("平面 RMSE / mm", "XY RMSE / mm")],
    ):
        for i, (mode, color, name) in enumerate(
            [("baseline", ORANGE, FIXED), ("hybrid", GREEN, FEEDBACK)]
        ):
            vals = [r[col] for r in rows if r["mode"] == mode]
            bars = ax.bar(
                np.arange(len(levels)) + (i - 0.5) * 0.39, vals, 0.36, color=color, label=name
            )
            ax.bar_label(bars, fmt="%.3f", padding=2, fontsize=9)
        ax.set_xticks(range(len(levels)), [f"{h:g}" for h in levels])
        ax.set(
            xlabel=tr("台面升高量 / mm", "Table lift / mm"),
            ylabel=lab,
            ylim=(0, 1.4 * max(r[col] for r in rows)),
        )
        ax.grid(axis="y", alpha=0.2)
        ax.set_axisbelow(True)
        ax.legend(ncol=2, loc="upper center")
    save(fig, folder, "height.png")


def gain(folder, rows, logs):
    fig, axes = plt.subplots(1, 2, figsize=(8.6, 3.5), layout="constrained")
    target = rows[0]["force_N"]
    for ax, start in zip(axes, [4, 7]):
        ax.axhspan(0.95 * target, 1.05 * target, color=GREEN, alpha=0.1)
        ax.axhline(target, c=NAVY, lw=0.9, ls="--")
        ax.axvline(start + 0.3, c=NAVY, ls=":", lw=1.2)
        for i, (r, log) in enumerate(zip(rows, logs)):
            color = [ORANGE, "#926439", GREEN, "#4982c1", "#493a84"][i % 5]
            sel = (log[:, 0] >= start - 0.04) & (log[:, 0] <= start + 1)
            t, f = log[sel, 0], log[sel, 9]
            ax.plot(t, f, color=color, label=f"{r['gain']:.3f}", lw=1.45)
            ax.scatter(t[f <= 0], f[f <= 0], s=16, color=color, zorder=5)
        ax.set(xlabel=TIME, ylabel=FORCE, xlim=(start - 0.04, start + 1))
        ax.grid(axis="y", alpha=0.2)
        ax.margins(y=0.11)
        if start == 4:
            ax.legend(loc="upper right", title="Kf", fontsize=9)
    save(fig, folder, "gain.png")


def friction(folder, rows, logs):
    fig, axes = plt.subplots(1, 2, figsize=(8.6, 3.25), layout="constrained", sharey=True)
    for ax, condim, title in zip(
        axes,
        [3, 1],
        [tr("含切向摩擦", "Frictional contact"), tr("仅法向接触", "Normal contact only")],
    ):
        b, a = [
            log[TRACE]
            for r, log in zip(rows, logs)
            if r["condim"] == condim and r["height_mm"] == 2
        ]
        pair(ax, b[:, 0], b[:, 10], a[:, 10])
        ax.set(xlabel=TIME, title=title)
        decorate(ax)
        ax.legend(loc="upper center", ncol=2)
    axes[0].set_ylabel(ERROR)
    axes[0].set_ylim(0, 1.35 * max(log[TRACE, 10].max() for log in logs))
    save(fig, folder, "friction.png")
