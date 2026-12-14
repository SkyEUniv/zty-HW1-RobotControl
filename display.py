"""回放求解结果。彩色轨迹按球头实测位置绘制，不改变仿真。"""

import time
import numpy as np
import mujoco as mj
from control import START, END, STOP, DT, metrics


def pose(m, d, row):
    d.qpos[:] = row[4] + 0.05, row[3], row[5]
    d.mocap_pos[0, 2] = row[7]
    d.time = row[0]
    mj.mj_forward(m, d)


def camera(cam):
    cam.distance = 0.88
    cam.lookat[:] = [0, 0, 0.062]
    cam.azimuth = 112
    cam.elevation = -41


def trace(scene, a, i):
    start = round(START / DT)
    end = min(i, round(END / DT))
    z = a[i, 7] + 0.0005
    for j in range(start, end, 30):
        k = min(j + 30, end)
        if scene.ngeom >= scene.maxgeom:
            break
        if min(a[j, 9], a[k, 9]) < 0.01:
            continue
        p, q = np.array([*a[j, 3:5], z]), np.array([*a[k, 3:5], z])
        if np.linalg.norm(p - q) < 1e-9:
            continue
        g = scene.geoms[scene.ngeom]
        mj.mjv_initGeom(
            g,
            mj.mjtGeom.mjGEOM_CAPSULE,
            np.zeros(3),
            p,
            np.eye(3).ravel(),
            np.array([0.005, 0.53, 0.42, 1.0], dtype=np.float32),
        )
        mj.mjv_connector(g, mj.mjtGeom.mjGEOM_CAPSULE, 0.0022, p, q)
        scene.ngeom += 1


def replay(m, a):
    import mujoco.viewer as viewer

    d = mj.MjData(m)
    pose(m, d, a[0])
    with viewer.launch_passive(m, d, show_left_ui=False, show_right_ui=False) as v:
        with v.lock():
            camera(v.cam)
        start = time.monotonic()
        while v.is_running():
            i = min(int((time.monotonic() - start) / DT), len(a) - 1)
            with v.lock():
                pose(m, d, a[i])
                v.user_scn.ngeom = 0
                trace(v.user_scn, a, i)
            v.sync()
            if i == len(a) - 1:
                break
            time.sleep(0.012)


def record(m, b, a, out):
    import imageio_ffmpeg as ff
    from PIL import Image, ImageDraw, ImageFont
    from matplotlib import get_data_path
    from pathlib import Path

    def font(n, bold=False):
        return ImageFont.truetype(
            str(
                Path(get_data_path())
                / "fonts/ttf"
                / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")
            ),
            n,
        )

    small, regular, strong, large = font(18), font(22), font(23, True), font(32, True)
    white, gray, green, amber = "#f5f9fc", "#afc3d3", "#53e4bd", "#ffb465"
    d = mj.MjData(m)
    cam = mj.MjvCamera()
    camera(cam)
    fps = 25
    writer = ff.write_frames(
        str(out / "demo.mp4"),
        (1280, 720),
        fps=fps,
        codec="libx264",
        quality=None,
        output_params=["-crf", "19", "-preset", "fast", "-movflags", "+faststart"],
    )
    writer.send(None)
    top = np.ceil(max(b[:, 9].max(), a[:, 9].max())) + 1

    def points(r):
        return [
            (int(878 + 350 * row[0] / STOP), int(450 - 180 * row[9] / top)) for row in r[::10]
        ]

    p1, p2 = points(b), points(a)
    bm, am = metrics(b), metrics(a)
    try:
        with mj.Renderer(m, height=640, width=816) as render:
            for frame in range(round(STOP * fps) + fps * 2):
                i = min(round(frame / fps / DT), len(a) - 1)
                t = a[i, 0]
                pose(m, d, a[i])
                render.update_scene(d, camera=cam)
                trace(render.scene, a, i)
                im = Image.new("RGB", (1280, 720), "#102337")
                im.paste(Image.fromarray(render.render()), (0, 80))
                dr = ImageDraw.Draw(im)

                def label(x, y, s, f=regular, c=white):
                    dr.text((x, y), s, font=f, fill=c)

                label(30, 19, "Constant-force circle tracing", large)
                label(638, 27, "MuJoCo    /    XYZ gantry", regular, gray)
                label(1110, 23, f"{t:05.2f} s", strong, green)
                stage = (
                    "Approach"
                    if t < 1
                    else (
                        "Preload"
                        if t < 2
                        else (
                            "Trace circle"
                            if t < 4
                            else (
                                "Table rising"
                                if t < 4.3
                                else (
                                    "Raised table"
                                    if t < 7
                                    else (
                                        "Table falling"
                                        if t < 7.3
                                        else "Trace circle" if t < 10 else "Retract"
                                    )
                                )
                            )
                        )
                    )
                )
                label(850, 100, stage, large)
                label(850, 155, f"Table lift    {a[i,7]*1000:.2f} mm", regular, gray)
                label(850, 218, "Normal force  /  N", strong)
                for val in (0, a[2500, 8], top):
                    y = int(450 - 180 * val / top)
                    dr.line((878, y, 1228, y), fill="#466076", width=1)
                    label(840, y - 11, f"{val:g}", small, gray)
                for s in (0, 4, 7, 11):
                    x = int(878 + 350 * s / STOP)
                    dr.line((x, 270, x, 450), fill="#355269", width=1)
                    label(x - 6, 458, str(s), small, gray)
                label(1252, 458, "s", small, gray)
                for pts, col in [(p1, amber), (p2, green)]:
                    n = i // 10 + 1
                    if n > 1:
                        dr.line(pts[:n], fill=col, width=3)
                    x, y = pts[n - 1]
                    dr.ellipse((x - 5, y - 5, x + 5, y + 5), fill=col)
                label(850, 498, "Fixed Z ref.", regular, amber)
                label(850, 536, "Force feedback", regular, green)
                for y, r, c in [(498, b, amber), (536, a, green)]:
                    label(1122, y, f"{r[i,9]:5.2f} N", strong, c)
                dr.line((850, 588, 1244, 588), fill="#466076", width=2)
                if t < 10:
                    label(850, 611, f"Target force     {a[i,8]:.2f} N", regular)
                    label(850, 652, f"XY error           {a[i,10]:.3f} mm", regular)
                else:
                    label(850, 607, "Force RMSE   /   2–10 s", regular, gray)
                    label(
                        850,
                        648,
                        f"{bm['force_rmse_N']:.3f}  →  {am['force_rmse_N']:.3f} N",
                        strong,
                        green,
                    )
                writer.send(np.ascontiguousarray(im).tobytes())
    finally:
        writer.close()
    file = out / "demo.mp4"
    if not file.exists() or file.stat().st_size < 10000:
        raise RuntimeError("MP4 encoding failed")
    print(file, round(file.stat().st_size / 1e6, 2), "MB")
