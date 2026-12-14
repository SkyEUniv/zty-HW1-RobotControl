"""完整视频的中文排版、同步曲线、逐帧字幕和结果汇总。"""

from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import matplotlib
from video_data import tick

ROOT = Path(__file__).resolve().parent
W, H = 1600, 900
bg = "#0b1826"
box = "#12273b"
border = "#234055"
gray = "#b4c9da"
white = "#f3f8ff"
mint = "#52ebc4"
orange = "#ffae60"
blue = "#79c8ff"
yellow = "#ffdc7d"
gains = [2, 4, 6, 8, 10]
colors = ["#ff9a74", yellow, blue, "#c2a6ff", mint]


@lru_cache(None)
def font(size, b, latin):
    weight = "Bold" if b else "Regular"
    if latin:
        path = (
            Path(matplotlib.get_data_path())
            / "fonts"
            / "ttf"
            / ("DejaVuSans-Bold.ttf" if b else "DejaVuSans.ttf")
        )
    else:
        path = ROOT / "fonts" / f"CircleSC-{weight}.otf"
    return ImageFont.truetype(str(path), size)


@lru_cache(1100)
def label(s, z, col, b):
    ft = font(z, b, s.isascii())
    l, t, r, bt = ft.getbbox(s)
    temp = Image.new("RGBA", (r - l + 4, bt - t + 4))
    ImageDraw.Draw(temp).text((2 - l, 2 - t), s, font=ft, fill=col)
    return temp


def ms(value):
    return "–" if value is None else str(int(value))


class Movie:
    def __init__(self, results, cache):
        self.results = results
        self.cache = cache
        self.log = results.log
        self.stat = results.stat
        self.fixed = results.metrics("b")["force_rmse_N"]
        self.feedback = results.metrics()["force_rmse_N"]
        self.pct = results.reduction()
        self.improvements = "、".join(f"{results.reduction(h):.1f}%" for h in range(3))
        self.best = min(gains, key=lambda k: results.metrics(k=k)["force_rmse_N"])
        self.up = ms(results.metrics(k=self.best)["up_ms"])
        self.down = ms(results.metrics(k=self.best)["down_ms"])
        self.plain = results.metrics(c=1)["xy_rmse_mm"]
        self.plain_fixed = results.metrics("b", c=1)["xy_rmse_mm"]
        a = results.series(k=2)
        times = a[2000:10000][a[2000:10000, 9] <= 0, 0]
        self.zero_note = f"增益为 0.002 时，描圆阶段记录到 {len(times)} 个零力采样点。"
        if len(times) == 2 and times[1] - times[0] > 0.0015:
            self.zero_note = f"增益为 0.002 时，{times[0]:.3f} s 和 {times[1]:.3f} s 各有一次零力采样，两次之间恢复了接触。"

    def frames(self):
        # 片头 4 s、四章 14/12/15/12 s、片尾 9 s。
        chapters = [
            (self.opening, 100),
            (self.scene1, 350),
            (self.scene2, 300),
            (self.scene3, 375),
            (self.scene4, 300),
            (self.closing, 225),
        ]
        try:
            for page, count in chapters:
                print(f"[Encode] {page.__name__} - {count} frames", flush=True)
                for f in range(count):
                    self.init()
                    page(f)
                    yield self.im
        finally:
            self.getcurve.cache_clear()

    def tx(self, x, y, s, z=24, col=white, b=False, align="l", limit=1600):
        p = label(s, z, col, b)
        if p.width > limit:
            p = p.resize(
                (limit, int(p.height * limit / p.width)), Image.Resampling.LANCZOS
            )
        xx = round(x - {"l": 0, "r": 1, "m": 0.5}[align] * p.width)
        assert xx >= -1 and xx + p.width <= 1602, (s, xx, p.width)
        self.im.paste(p, (xx, round(y - p.height / 2)), p)

    def rect(self, x, y, w, h, color=box, r=14):
        self.draw.rounded_rectangle((x, y, x + w - 1, y + h - 1), radius=r, fill=color)

    def line(self, x, y, X, Y, color=border, w=2):
        self.draw.line((x, y, X, Y), color, w)

    def dot(self, x, y, color, r=6):
        self.draw.ellipse((x - r, y - r, x + r, y + r), fill=color)

    def key(self, x, y, s, col, sz=23):
        self.line(x, y, x + 26, y, col, 5)
        self.tx(x + 35, y, s, sz, col, True)

    def frame(self, n, x, f, X, Y):
        with Image.open(self.cache / f"{n}{x}_{f:03}.jpg") as p:
            self.im.paste(p, (X, Y))

    def init(self):
        self.im = Image.new("RGB", (W, H), bg)
        self.draw = ImageDraw.Draw(self.im)

    def mast(self, n, title, right):
        self.rect(48, 38, 134, 62, mint, 11)
        self.tx(115, 69, "实验 0" + str(n), 29, bg, True, "m")
        self.tx(207, 68, title, 44, white, True)
        self.tx(1552, 68, right, 25, gray, False, "r")
        self.line(48, 120, 1552, 120)

    def foot(self, status, info, f, N):
        self.rect(0, 790, 1600, 110, "#11293c", 0)
        self.tx(48, 840, status, 27, mint, True, limit=250)
        self.line(310, 819, 310, 861, "#395468")
        self.tx(342, 840, info, 29, white, False, limit=1200)
        self.rect(0, 894, max(1, int(1600 * (f + 1) / N)), 6, mint, 0)

    def legend(self, start=917, y=247):
        self.key(start, y, "固定参考", orange)
        self.key(start + 170, y, "力反馈", mint)

    def clock(self, i):
        return f"仿真时间  {i/1000:05.2f} s"

    def tag(self, x, y, s, w):
        self.rect(x, y, w, 41, bg, 8)
        self.tx(x + w / 2, y + 20, s, 21, white, True, "m")

    @lru_cache(40)
    def getcurve(self, key, col, start, end, w, h, low, high, color, thick):
        # 以两倍分辨率预绘完整的毫秒曲线，显示时只裁出当前时刻之前的部分。
        a = self.log[key][start : min(end + 1, 11000), col]
        x = np.arange(len(a)) * w / (end - start)
        y = h * (high - a) / (high - low)
        assert y.min() >= -1 and y.max() <= h + 1, (key, start, y.min(), y.max())
        p = Image.new("RGBA", ((w + 6) * 2, (h + 6) * 2))
        dr = ImageDraw.Draw(p)
        pts = np.stack((2 * x + 6, 2 * y + 6), axis=1).round().astype(int)
        pts = pts[np.r_[True, np.any(pts[1:] != pts[:-1], axis=1)]]
        dr.line([tuple(v) for v in pts], fill=color, width=thick * 2, joint="curve")
        return p.resize((w + 6, h + 6), Image.Resampling.LANCZOS)

    def chart(self, x, y, w, h, start, end, yt, xt, series, i, col=9, sz=19, thick=4):
        lo, hi = yt[0], yt[-1]

        def X(j):
            return x + int(w * (j - start) / (end - start))

        def Y(v):
            return y + h - int(h * (v - lo) / (hi - lo))

        for l, r in [(4000, 4300), (7000, 7300)]:
            if start < r and l < end:
                self.rect(X(l), y, X(r) - X(l), h, "#253f55", 0)
        for v in yt:
            self.line(x, Y(v), x + w, Y(v), "#324a5f", 1)
            self.tx(x - 13, Y(v), f"{v:g}", sz, gray, False, "r")
        for v in xt:
            j = round(v * 1000)
            self.line(X(j), y + h, X(j), y + h + 5, gray, 1)
            self.tx(X(j), y + h + 23, f"{v:g}", sz, gray, False, "m")
        if col == 9:
            for j in range(x, x + w, 17):
                self.line(j, Y(5), min(j + 8, x + w), Y(5), "#d3dfec", 2)
        if i < start:
            return
        t = min(i, end, 10999)
        u = X(t)
        if i < end:
            self.line(u, y, u, y + h, "#9bb3c6", 2)
        for key, clr in series:
            p = self.getcurve(key, col, start, end, w, h, lo, hi, clr, thick)
            part = p.crop((0, 0, u - x + 4, h + 6))
            self.im.paste(part, (x - 3, y - 3), part)
            if i < end:
                self.dot(u, Y(self.log[key][t, col]), clr, 5)

    def pair(self, h=2, c=3):
        return [(("b", h, 6, c), orange), (("h", h, 6, c), mint)]

    def scene1(self, f):
        i = tick("a", f)
        end = f >= 275
        self.mast(1, "控制策略对比", "台面升高 2 mm     /     导纳增益 0.006 m/(N·s)")
        self.frame("a", 0, min(275, f), 48, 148)
        self.tag(65, 165, "力反馈组", 125)
        self.tx(49, 750, self.clock(i), 24, gray)
        self.tx(
            870,
            750,
            f"台面高度  {self.results.series()[i,7]*1000:.2f} mm",
            24,
            white,
            False,
            "r",
        )
        self.rect(896, 148, 656, 620)
        self.tx(924, 190, "法向接触力  /  N", 29, white, True)
        self.tx(1520, 190, "虚线为 5 N 目标值", 20, gray, False, "r")
        self.legend(926, 244)
        self.chart(
            965,
            298,
            544,
            278,
            0,
            11000,
            [0, 2, 4, 6, 8, 10, 12],
            [0, 2, 4, 6, 8, 10, 11],
            self.pair(),
            i,
            sz=20,
        )
        self.tx(1518, 637, "时间 / s", 19, gray, False, "r")
        self.line(924, 660, 1522, 660)
        self.tx(924, 710, "力 RMSE" if end else "当前力", 23, gray, True)
        for j, (key_, c) in enumerate(self.pair()):
            val = self.stat[key_]["force_rmse_N"] if end else self.log[key_][i, 9]
            self.tx(
                1188 + 222 * j,
                710,
                f"{val:.3f} N" if end else f"{val:.2f} N",
                32,
                c,
                True,
                "m",
            )
        if i < 2000:
            notes = ("下降与预压", "球头接近台面，两组均通过力反馈建立 5 N 预压力。")
        elif i < 4000:
            notes = (
                "开始描圆",
                "橙色组固定竖直参考高度，绿色组持续根据力误差调节高度。",
            )
        elif i < 7000:
            notes = (
                "台面上升并保持",
                "固定参考组的接触力接近 10 N，力反馈组很快回到 5 N 附近。",
            )
        elif i < 10000:
            notes = ("台面回落", "力反馈组的接触力短暂下降，随后恢复到目标值附近。")
        elif not end:
            notes = ("抬起球头", "描圆结束，退出力反馈，工具离开台面。")
        else:
            notes = (
                "实验一结果",
                f"描圆期间，力误差均方根从 {self.fixed:.3f} N 降至 {self.feedback:.3f} N，降低约 {self.pct:.1f}%。",
            )
        self.foot(*notes, f, 350)

    def scene2(self, f):
        i = tick("b", f)
        self.mast(2, "台面高度扰动", self.clock(i) + "     /     三组同步回放")
        for h in range(3):
            x = 48 + h * 509
            self.rect(x, 146, 486, 622)
            self.frame("b", h, min(200, f), x, 202)
            self.tx(
                x + 18, 174, ["台面静止", "升高 1 mm", "升高 2 mm"][h], 26, white, True
            )
            self.tx(
                x + 470,
                175,
                f"当前高度  {1000*self.results.series(h=h)[i,7]:.2f} mm",
                20,
                gray,
                False,
                "r",
            )
            self.tag(x + 13, 214, "力反馈组", 116)
            self.tx(x + 17, 527, "法向力 / N", 19, gray)
            self.tx(x + 469, 527, "时间 / s", 19, gray, False, "r")
            self.chart(
                x + 51,
                556,
                403,
                120,
                2000,
                10000,
                [2, 4, 6, 8, 10, 12],
                [2, 4, 6, 8, 10],
                self.pair(h),
                i,
                sz=17,
                thick=3,
            )
            self.tx(x + 16, 738, "力 RMSE", 20, gray, True)
            for j, (ky, c) in enumerate(self.pair(h)):
                self.tx(
                    x + 211 + 165 * j,
                    738,
                    f"{self.stat[ky]['force_rmse_N']:.3f} N",
                    24,
                    c,
                    True,
                    "m",
                )
        if f < 200:
            self.rect(0, 790, 1600, 110, "#11293c", 0)
            self.legend(48, 840)
            self.tx(
                410, 840, "三组使用相同的轨迹和增益，灰蓝色区域标出台面升降时段。", 28
            )
            self.rect(0, 894, max(1, int(1600 * (f + 1) / 300)), 6, mint, 0)
        else:
            self.rect(0, 790, 1600, 110, "#11293c", 0)
            self.legend(48, 840)
            self.tx(
                410,
                840,
                f"三种高度下，力反馈使力 RMSE 分别降低 {self.improvements}。",
                29,
            )
            self.rect(0, 894, max(1, int(1600 * (f + 1) / 300)), 6, mint, 0)

    def scene3(self, f):
        i = tick("c", f)
        self.mast(
            3,
            "导纳增益对比",
            self.clock(i) + "     /     0.2 倍速     /     台面升高 2 mm",
        )
        for j, k in enumerate([2, 10]):
            y = 146 + j * 316
            self.rect(48, y, 514, 305)
            self.frame("c", k, min(f, 275), 48, y + 62)
            self.tx(68, y + 31, "增益  " + f"{k/1000:.3f}", 26, colors[j * 4], True)
            self.tx(
                544,
                y + 31,
                f"当前力  {self.results.series(k=k)[i,9]:.2f} N",
                24,
                white,
                False,
                "r",
            )
        self.rect(584, 146, 968, 622)
        for j, t in enumerate([3900, 6900]):
            x = 604 + j * 469
            self.tx(x + 10, 184, ["台面上升", "台面回落"][j], 26, white, True)
            self.tx(x + 438, 184, "法向力 / N", 20, gray, False, "r")
            self.chart(
                x + 39,
                222,
                385,
                178,
                t,
                t + 1100,
                [0, 2, 4, 6, 8],
                np.array([4, 4.3, 4.6, 5]) + 3 * j,
                [(("h", 2, k, 3), clr) for k, clr in zip(gains, colors)],
                i,
                sz=19,
                thick=3,
            )
        self.tx(1068, 459, "仿真时间 / s", 19, gray, False, "m")
        self.line(610, 482, 1526, 482)
        for x, s in zip(
            [751, 1000, 1212, 1424],
            ["增益  [m/(N·s)]", "力 RMSE / N", "上升后恢复 / ms", "回落后恢复 / ms"],
        ):
            self.tx(x, 511, s, 21, gray, False, "m")
        for j, (k, clr) in enumerate(zip(gains, colors)):
            y = 556 + j * 45
            m = self.results.metrics(k=k)
            if j % 2 == 0:
                self.rect(607, y - 20, 922, 41, "#193349", 5)
            self.line(644, y, 677, y, clr, 5)
            for x, s in zip(
                [751, 1000, 1212, 1424],
                [
                    f"{k/1000:.3f}",
                    f"{m['force_rmse_N']:.3f}",
                    ms(m["up_ms"]),
                    ms(m["down_ms"]),
                ],
            ):
                self.tx(x, y, s, 23, clr if x == 751 else white, True, "m")
        if f < 138:
            note = (
                "上升瞬态",
                "在所测的 5 档增益中，增益越大，球头调节越快，上升时的力峰值越低。",
            )
        elif f < 275:
            note = ("回落瞬态", self.zero_note)
        else:
            note = (
                "实验三结果",
                f"在测试的 5 档中，{self.best/1000:.3f} 的力 RMSE 最小，上升和回落后的恢复时间分别为 {self.up} 和 {self.down} ms。",
            )
        self.foot(*note, f, 375)

    def scene4(self, f):
        i = tick("d", f)
        self.mast(
            4,
            "切向摩擦对照",
            self.clock(i) + "     /     台面升高 2 mm     /     增益 0.006 m/(N·s)",
        )
        for j, c in enumerate([3, 1]):
            x = 48 + j * 756
            self.rect(x, 144, 748, 625)
            self.tx(x + 17, 175, ["含切向摩擦", "仅法向接触"][j], 28, white, True)
            self.tx(
                x + 722,
                175,
                ["μ = 0.08    /    condim = 3", "condim = 1"][j],
                22,
                gray,
                False,
                "r",
            )
            self.frame("d", c, min(f, 200), x, 204)
            self.tag(x + 14, 218, "力反馈组", 120)
            self.tx(x + 23, 581, "平面跟踪误差 / mm", 21, gray)
            self.tx(x + 727, 581, "时间 / s", 18, gray, False, "r")
            self.chart(
                x + 69,
                614,
                641,
                111,
                2000,
                10000,
                [0, 0.2, 0.4],
                [2, 4, 6, 8, 10],
                self.pair(c=c),
                i,
                col=10,
                sz=18,
                thick=3,
            )
            self.rect(x + 12, 485, 724, 57, bg, 9)
            self.tx(x + 25, 513, "平面 RMSE", 21, gray, True)
            for n, (ky, clr) in enumerate(self.pair(c=c)):
                self.tx(
                    x + 314 + n * 266,
                    513,
                    ["固定参考  ", "力反馈  "][n]
                    + f"{self.stat[ky]['xy_rmse_mm']:.5f} mm",
                    21,
                    clr,
                    True,
                    "m",
                )
        if f < 200:
            note = (
                "平面误差",
                "两侧都回放力反馈组。右侧两种策略的误差曲线几乎完全重合。",
            )
        else:
            note = (
                "实验四结果",
                f"去掉切向摩擦后，固定参考和力反馈组的平面 RMSE 分别为 {self.plain_fixed:.5f} 和 {self.plain:.5f} mm。",
            )
        self.foot(*note, f, 300)

    def opening(self, f):
        self.frame("o", 0, f, 702, 75)
        mask = Image.new("L", (898, 750))
        pix = ImageDraw.Draw(mask)
        for j in range(898):
            pix.line((j, 0, j, 749), int(255 * max(0, 1 - j / 165)))
        self.im.paste(bg, (702, 75, 1600, 825), mask)
        self.line(65, 155, 139, 155, mint, 5)
        self.tx(154, 155, "MuJoCo    /    机器人控制", 30, mint, True)
        self.tx(61, 308, "三轴机器人", 83, white, True)
        self.tx(61, 428, "恒力描圆", 98, white, True)
        self.tx(67, 555, "平面位置控制与法向力反馈", 38, gray)
        self.line(67, 639, 655, 639, border, 2)
        for j, (v, t) in enumerate(
            [("90 mm", "轨迹半径"), ("5 N", "目标法向力"), ("4", "对照实验")]
        ):
            x = 68 + 220 * j
            self.tx(x, 702, v, 37, mint, True)
            self.tx(x, 761, t, 24, gray)
        self.rect(0, 894, (f + 1) * 16, 6, mint, 0)

    def closing(self, f):
        self.tx(62, 88, "实验结论", 52, white, True)
        self.tx(1537, 90, "MuJoCo     /     三轴机器人恒力描圆", 26, mint, True, "r")
        self.line(60, 155, 1540, 155)
        rows = [
            (
                "控制策略",
                f"力 RMSE 降低 {self.pct:.1f}%",
                "台面升高 2 mm 时，持续力反馈比固定参考更接近 5 N。",
            ),
            (
                "高度扰动",
                f"{self.results.metrics(h=0)['force_rmse_N']:.3f} → {self.feedback:.3f} N",
                "升高量从 0 增至 2 mm 时，力反馈组的力 RMSE 随之增加。",
            ),
            (
                "导纳增益",
                f"{self.best/1000:.3f} m/(N·s)",
                f"在测试的五档增益中，该组力 RMSE 最低，为 {self.results.metrics(k=self.best)['force_rmse_N']:.3f} N。",
            ),
            (
                "切向摩擦",
                f"{self.plain:.5f} mm",
                "仅保留法向接触时，两种策略的平面 RMSE 基本相同。",
            ),
        ]
        for j, (a, b, c) in enumerate(rows):
            y = 232 + j * 150
            self.tx(60, y, "0" + str(j + 1), 24, mint, True)
            self.tx(135, y, a, 30, white, True)
            self.tx(372, y, b, 31, mint, True)
            self.tx(779, y, c, 25, white, False, limit=758)
            self.line(60, y + 75, 1540, y + 75)
        self.tx(
            60,
            827,
            "统计区间为描圆阶段（2 ≤ t < 10 s）。各项结论仅适用于本仿真模型及所测参数范围。",
            23,
            gray,
        )
        self.rect(0, 894, max(1, int((f + 1) / 225 * 1600)), 6, mint, 0)
