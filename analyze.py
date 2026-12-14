"""按描圆时段计算力、位置、轮廓和恢复时间指标。直接运行本文件也可复现四个实验。"""

import numpy as np
from control import START, END, R, DT, metrics

TRACE = slice(round(START / DT), round(END / DT))
PHASES = [
    ("before", START, 4.0),
    ("rising", 4.0, 4.3),
    ("raised", 4.3, 7.0),
    ("falling", 7.0, 7.3),
    ("after", 7.3, END),
]


def recovery(log, start, stop, target):
    """从升降结束至持续进入 ±5% 目标带的时间。若区间结束时仍超差则返回空值。"""
    force = log[round(start / DT) : round(stop / DT), 9]
    bad = np.flatnonzero(np.abs(force - target) > 0.05 * target)
    if not len(bad):
        return 0
    if bad[-1] == len(force) - 1:
        return None
    return round(float(bad[-1] + 1) * DT * 1000, 6)


def components(log):
    """实际位置减去目标位置，在参考圆的径向、切向投影，单位 mm。"""
    r = log[TRACE]
    ux, uy = r[:, 1] / R, r[:, 2] / R
    ex, ey = 1000 * (r[:, 3] - r[:, 1]), 1000 * (r[:, 4] - r[:, 2])
    return ex * ux + ey * uy, -ex * uy + ey * ux


def summary(log):
    b = log[TRACE]
    target = b[0, 8]
    moving = b[:, 7].max() > 0
    return dict(
        **metrics(log),
        mean_N=b[:, 9].mean(),
        max_xy_mm=b[:, 10].max(),
        at2_N=log[round(2 / DT), 9],
        at5_N=log[round(5 / DT), 9],
        tpeak_s=b[b[:, 9].argmax(), 0],
        tmin_s=b[b[:, 9].argmin(), 0],
        zero_samples=int(np.count_nonzero(b[:, 9] <= 0)),
        up_ms=recovery(log, 4.3, 7, target) if moving else None,
        down_ms=recovery(log, 7.3, END, target) if moving else None
    )


def stage_rows(mode, log):
    total = np.sum((log[TRACE, 9] - log[TRACE, 8]) ** 2)
    for name, t1, t2 in PHASES:
        s = log[round(t1 / DT) : round(t2 / DT)]
        sse = np.sum((s[:, 9] - s[:, 8]) ** 2)
        yield dict(
            mode=mode,
            phase=name,
            start_s=t1,
            end_s=t2,
            n=len(s),
            **metrics(s),
            mean_N=s[:, 9].mean(),
            sse_N2=sse,
            share_pct=100 * sse / total if total else None
        )


def xy_row(mode, log):
    r = log[TRACE]
    er, et = components(log)
    contour = 1000 * (np.hypot(r[:, 3], r[:, 4]) - R)
    total = np.sum(er**2 + et**2)
    return dict(
        mode=mode,
        xy_rmse_mm=np.sqrt(np.mean(r[:, 10] ** 2)),
        radial_projection_mm=np.sqrt(np.mean(er**2)),
        tangent_mm=np.sqrt(np.mean(et**2)),
        contour_rmse_mm=np.sqrt(np.mean(contour**2)),
        tangential_share_pct=100 * np.sum(et**2) / total if total else None,
    )


if __name__ == "__main__":
    from run import main

    main()
