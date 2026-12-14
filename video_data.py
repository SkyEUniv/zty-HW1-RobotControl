"""读取四项标准实验，复算视频所用数值。数组下标对应毫秒。"""

import csv
from pathlib import Path
import numpy as np
from control import COLUMNS
from analyze import summary
from study import FOLDERS, plan

FPS = 25
FILENAME = "ForceCircle_All_Experiments.mp4"
FRAME_COUNT = 1650


def tick(n, f):
    """将片段内帧序号转换为原始仿真的采样点，结论画面停留在末帧。"""
    if n == "a":
        return min(f * 40, 10999)
    if n in ("b", "d"):
        return min(2000 + f * 40, 10000)
    if n == "c":
        # 0.2 倍速，每帧 8 ms。只看上升和回落两个瞬态。
        return 3900 + f * 8 if f < 138 else min(6900 + (f - 138) * 8, 8000)
    if n == "o":
        return 5100 + f * 25
    raise ValueError(n)


class Results:
    def __init__(self, root: Path):
        self.log = {}
        self.stat = {}
        # 键依次为策略首字母、升高量(mm)、导纳增益的千倍、接触维数。
        for number, folder in FOLDERS.items():
            base = root / folder
            with (base / "metrics" / "summary.csv").open(
                encoding="utf-8-sig", newline=""
            ) as src:
                rows = list(csv.DictReader(src))
            for case, row in zip(plan(number), rows, strict=True):
                key = (
                    case.mode[0],
                    int(case.height_mm),
                    round(case.gain * 1000),
                    case.condim,
                )
                if (
                    row["mode"] != case.mode
                    or float(row["force_N"]) != case.force_N
                    or float(row["gain"]) != case.gain
                    or float(row["height_mm"]) != case.height_mm
                    or int(row["condim"]) != case.condim
                ):
                    raise ValueError(
                        f"Unexpected experiment settings in {folder}. Run python run.py --video"
                    )
                path = base / "raw" / case.filename()
                with path.open(encoding="utf-8-sig") as src:
                    if src.readline().strip() != COLUMNS:
                        raise ValueError(f"Unexpected column names: {path}")
                    a = np.loadtxt(src, delimiter=",")
                if (
                    a.shape != (11000, 14)
                    or not np.isfinite(a).all()
                    or not np.allclose(
                        a[:, 0], np.arange(11000) * 0.001, rtol=0, atol=1e-9
                    )
                ):
                    raise ValueError(f"Invalid simulation trace: {path}")
                if key in self.log and not np.array_equal(self.log[key], a):
                    raise ValueError(f"Inconsistent shared trace: {path}")
                stats = summary(a)
                for field in ("force_rmse_N", "xy_rmse_mm"):
                    if abs(float(row[field]) - stats[field]) > 1e-8:
                        raise ValueError(f"Metric mismatch: {path}, {field}")
                self.log[key] = a
                self.stat[key] = stats
        if len(self.log) != 14:
            raise ValueError("The movie requires the default 14 cases.")

    def series(self, b="h", h=2, k=6, c=3):
        return self.log[b, h, k, c]

    def metrics(self, b="h", h=2, k=6, c=3):
        return self.stat[b, h, k, c]

    def reduction(self, h=2):
        return 100 * (
            1
            - self.metrics(h=h)["force_rmse_N"] / self.metrics("b", h=h)["force_rmse_N"]
        )
