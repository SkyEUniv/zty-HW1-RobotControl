"""三轴接触描圆。SI 单位。模型广义坐标与电机的次序都是 y,x,z。"""

from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
import mujoco as mj

ROOT = Path(__file__).resolve().parent
DT = 0.001
START, END, STOP = 2.0, 10.0, 11.0
R = 0.09
Z0 = 0.025
KP = np.array([2400.0, 2400.0, 4000.0])
KD = np.array([120.0, 90.0, 100.0])
COLUMNS = (
    "t_s,x_ref_m,y_ref_m,x_m,y_m,z_m,z_ref_m,table_m,target_N,normal_N,error_mm,uy_N,ux_N,uz_N"
)


def model():
    tree = ET.parse(ROOT / "gantry.xml")
    table = tree.find(".//body[@name='table']")
    for t in np.linspace(0, 2 * np.pi, 72, endpoint=False):
        p = [f"{R*np.cos(a)} {R*np.sin(a)} 0.0001" for a in (t, t + 0.047)]
        ET.SubElement(
            table, "geom", type="capsule", size=".0011", fromto=" ".join(p), material="steel"
        )
    m = mj.MjModel.from_xml_string(ET.tostring(tree.getroot(), encoding="unicode"))
    assert abs(m.opt.timestep - DT) < 1e-10 and (m.nq, m.nv, m.nu) == (3, 3, 3)
    return m


def smooth(u):
    v = min(1.0, max(0.0, u))
    return v * v * (3.0 - 2.0 * v)


def path(t):
    # 五次时间标度，起止角速度和角加速度都是零。
    s = min(1.0, max(0.0, (t - START) / (END - START)))
    a = 2 * np.pi * (10 * s**3 - 15 * s**4 + 6 * s**5)
    w = 2 * np.pi * 30 * s * s * (1 - s) ** 2 / (END - START)
    x, y = R * np.cos(a), R * np.sin(a)
    return x, y, -y * w, x * w


def contact_force(m, d):
    # 仅球头和工作台参与碰撞。接触局部坐标第 0 分量为法向力。
    wrench = np.empty(6)
    f = 0.0
    for j in range(d.ncon):
        mj.mj_contactForce(m, d, j, wrench)
        f += max(0.0, wrench[0])
    return f


def simulate(m, mode, force=5.0, height_mm=2.0, gain=0.006):
    """两组都先预压，2 s 后 baseline 固定 z_ref，hybrid 继续闭环。"""
    d = mj.MjData(m)
    d.qpos[:] = [0.05, R, Z0]  # 笔偏离横梁中心 50 mm
    ref_z, filtered = Z0, 0.0
    n = round(STOP / DT)
    log = np.empty((n, len(COLUMNS.split(","))))
    for i in range(n):
        t = i * DT
        h = height_mm * 0.001 * (smooth((t - 4) / 0.30) - smooth((t - 7) / 0.30))
        d.mocap_pos[0, 2] = h
        x, y, vx, vy = path(t)
        target = force * smooth((t - 1) / 0.45) if t < END else 0.0
        if t < 1.0:
            ref_z = Z0 * (1 - smooth(t))
        elif t < END:
            if t < START or mode == "hybrid":
                # 使用上一周期实测力，避免代数环。正方向朝上，力大则抬笔。
                ref_z = np.clip(ref_z + DT * gain * (filtered - target), -0.012, 0.01)
            last_z = ref_z
        else:
            ref_z = last_z + (Z0 - last_z) * smooth((t - END) / 0.8)
        qref = np.array([y + 0.05, x, ref_z])
        vref = np.array([vy, vx, 0.0])
        # 纯平动轴，偏置项只有重力。每一轴电机直接输出牛顿。
        u = KP * (qref - d.qpos) + KD * (vref - d.qvel) + [0.0, 0.0, 0.50 * 9.81]
        d.ctrl[:] = np.clip(u, -60, 60)
        if i == 0:
            assert np.allclose(m.body("probe").mass, 0.50)
        # mj_step 后，site_xpos 与接触力对应本步求解时的状态（积分前）。
        mj.mj_step(m, d)
        f = contact_force(m, d)
        filtered += DT / (0.012 + DT) * (f - filtered)
        px, py, pz = d.site("tip").xpos
        log[i] = (
            t,
            x,
            y,
            px,
            py,
            pz,
            ref_z,
            h,
            target,
            f,
            1000 * np.hypot(x - px, y - py),
            *d.ctrl,
        )
    assert np.isfinite(log).all()
    return log


def metrics(a):
    b = a[(a[:, 0] >= START) & (a[:, 0] < END)]
    err = b[:, 9] - b[:, 8]
    return dict(
        xy_rmse_mm=np.sqrt(np.mean(b[:, 10] ** 2)),
        force_mae_N=np.mean(abs(err)),
        force_rmse_N=np.sqrt(np.mean(err**2)),
        peak_N=b[:, 9].max(),
        min_N=b[:, 9].min(),
        max_abs_u_N=abs(b[:, -3:]).max(),
    )
