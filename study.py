"""四项实验的工况、复用策略和分类存储。每次运行只在内存中复用相同的仿真。"""

import csv
from dataclasses import dataclass, asdict
import json
from pathlib import Path
import platform
import numpy as np
import mujoco as mj
from control import DT, START, END, STOP, COLUMNS, R, KP, KD, model, simulate
from analyze import summary, stage_rows, xy_row
import plots

FOLDERS = {1: "01_strategy", 2: "02_height", 3: "03_gain", 4: "04_friction"}
MODES = ("baseline", "hybrid")
HEIGHTS = (0.0, 1.0, 2.0)
GAINS = (0.002, 0.004, 0.006, 0.008, 0.010)


@dataclass(frozen=True)
class Case:
    mode: str
    height_mm: float = 2.0
    gain: float = 0.006
    force_N: float = 5.0
    condim: int = 3

    def filename(self):
        contact = "friction" if self.condim == 3 else "normal"
        return f"{self.mode}_h{self.height_mm:g}_k{self.gain:g}_{contact}.csv"


def plan(number, force=5.0, height=2.0, gain=0.006):
    """实验四包含有摩擦与仅法向接触两侧，便于单独运行和配对。"""
    if number == 1:
        return [Case(m, height, gain, force) for m in MODES]
    if number == 2:
        return [Case(m, h, gain, force) for h in HEIGHTS for m in MODES]
    if number == 3:
        return [Case("hybrid", height, k, force) for k in GAINS]
    if number == 4:
        return [Case(m, h, gain, force, c) for c in (3, 1) for h in (0.0, 2.0) for m in MODES]
    raise ValueError(number)


class SimulationBank:
    def __init__(self):
        self.models = {}
        self.logs = {}

    def get(self, case):
        if case.condim not in self.models:
            robot = model()
            for name in ("surface", "ball"):
                robot.geom_condim[robot.geom(name).id] = case.condim
            self.models[case.condim] = robot
        if case not in self.logs:
            self.logs[case] = simulate(
                self.models[case.condim], case.mode, case.force_N, case.height_mm, case.gain
            )
        return self.logs[case]


def csv_table(path, rows):
    rows = list(rows)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def run_experiment(bank, root: Path, number, cases):
    folder = root / FOLDERS[number]
    raw, stats, figs = [folder / sub for sub in ("raw", "metrics", "figures")]
    for path in (raw, stats, figs):
        path.mkdir(parents=True, exist_ok=True)
    logs = []
    rows = []
    print(f"[{number}] {folder}", flush=True)
    for case in cases:
        log = bank.get(case)
        logs.append(log)
        np.savetxt(
            raw / case.filename(), log, delimiter=",", fmt="%.9f", header=COLUMNS, comments=""
        )
        row = dict(**asdict(case), **summary(log), raw_file="raw/" + case.filename())
        rows.append(row)
        print(
            f"  {case.filename()}  force RMSE={row['force_rmse_N']:.4f} N  XY RMSE={row['xy_rmse_mm']:.4f} mm"
        )
    csv_table(stats / "summary.csv", rows)
    if number == 1:
        csv_table(
            stats / "stages.csv", (r for c, a in zip(cases, logs) for r in stage_rows(c.mode, a))
        )
        csv_table(stats / "xy.csv", (xy_row(c.mode, a) for c, a in zip(cases, logs)))
        plots.strategy(figs, *logs)
    elif number == 2:
        plots.height(figs, rows)
    elif number == 3:
        plots.gain(figs, rows, logs)
        zeros = [
            dict(gain=c.gain, time_s=t)
            for c, a in zip(cases, logs)
            for t in a[(a[:, 0] >= START) & (a[:, 0] < END) & (a[:, 9] <= 0), 0]
        ]
        with (stats / "zero_force.csv").open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["gain", "time_s"])
            w.writeheader()
            w.writerows(zeros)
    else:
        plots.friction(figs, rows, logs)
    settings = dict(
        experiment=number,
        python=platform.python_version(),
        mujoco=mj.__version__,
        numpy=np.__version__,
        dt_s=DT,
        duration_s=STOP,
        window_s=[START, END],
        radius_m=R,
        axis_order=["y", "x", "z"],
        kp=KP.tolist(),
        kd=KD.tolist(),
        cases=[asdict(c) for c in cases],
    )
    (folder / "settings.json").write_text(json.dumps(settings, indent=2), encoding="utf-8")
    return logs
