"""用项目自己的 MJCF 和实测关节状态重建各个镜头。无需桌面录屏。"""

import mujoco as mj
from PIL import Image
from control import model
from display import pose, camera, trace
from video_data import tick

# 镜头代号、画幅、运动帧数和对照组。o 是片头，a 至 d 为四个实验。
SHOTS = {
    "o": (898, 750, 100, [0]),
    "a": (824, 570, 276, [0]),
    "b": (486, 298, 201, [0, 1, 2]),
    "c": (514, 242, 276, [2, 10]),
    "d": (748, 350, 201, [3, 1]),
}


def render_shots(results, cache):
    shot = 0
    for n, (w, h, count, groups) in SHOTS.items():
        for x in groups:
            shot += 1
            print(f"[Render {shot}/9] {n}{x} - {count} frames", flush=True)
            m = model()
            m.vis.quality.shadowsize = 1024
            m.vis.quality.offsamples = 2
            if n == "d" and x == 1:
                for name in ("surface", "ball"):
                    m.geom_condim[m.geom(name).id] = 1
            d = mj.MjData(m)
            cam = mj.MjvCamera()
            camera(cam)
            if n == "b":
                a = results.series(h=x)
            elif n == "c":
                a = results.series(k=x)
            elif n == "d":
                a = results.series(c=x)
            else:
                a = results.series()
            with mj.Renderer(m, height=h, width=w) as rend:
                for f in range(count):
                    i = tick(n, f)
                    pose(m, d, a[i])
                    if n == "o":
                        cam.azimuth = 63 + 48 * f / 100
                        cam.distance = 0.88 - 0.075 * f / 100
                    if n == "a":
                        cam.distance = 0.79
                    if n == "b":
                        cam.distance = 0.76
                        cam.azimuth = 95
                    if n == "c":
                        cam.distance = 0.175
                        cam.elevation = -23
                        cam.azimuth = 112
                        cam.lookat[:] = [a[i, 3], a[i, 4], 0.021]
                    if n == "d":
                        cam.distance = 0.655
                        cam.azimuth = 90
                        cam.elevation = -63
                        cam.lookat[:] = [0, 0, 0.021]
                    rend.update_scene(d, camera=cam)
                    trace(rend.scene, a, i)
                    im = Image.fromarray(rend.render())
                    im.save(cache / f"{n}{x}_{f:03}.jpg", quality=96, subsampling=0)
