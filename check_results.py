"""只读检查默认的四项实验输出。用原始 CSV 复算误差，检查重复工况是否一致。"""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

OUTPUT = Path(__file__).resolve().parent / "output"
EXPECTED = {
    "01_strategy": (2, ["force", "xy"]),
    "02_height": (6, ["height"]),
    "03_gain": (5, ["gain"]),
    "04_friction": (8, ["friction"]),
}


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def check(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--require-video",
        action="store_true",
        help="require the complete four-experiment video",
    )
    args = parser.parse_args()
    seen = {}
    for name, (count, images) in EXPECTED.items():
        root = OUTPUT / name
        settings = json.loads((root / "settings.json").read_text(encoding="utf-8"))
        rows = read_csv(root / "metrics" / "summary.csv")
        check(
            len(rows) == count == len(settings["cases"]),
            f"{name}: incorrect case count",
        )
        for row, case in zip(rows, settings["cases"]):
            path = root / row["raw_file"]
            key = tuple(
                case[k] for k in ("mode", "height_mm", "gain", "force_N", "condim")
            )
            checksum = hashlib.sha256(path.read_bytes()).hexdigest()
            check(
                seen.setdefault(key, checksum) == checksum,
                f"{path}: conflicting shared case",
            )
            a = np.loadtxt(path, delimiter=",", skiprows=1)
            check(
                a.shape == (11000, 14) and np.isfinite(a).all(), f"{path}: invalid log"
            )
            np.testing.assert_allclose(a[:, 0], np.arange(11000) * 0.001, atol=1e-10)
            b = a[2000:10000]
            np.testing.assert_allclose(b[:, 8], case["force_N"], atol=1e-8)
            sq = (b[:, 9] - b[:, 8]) ** 2
            np.testing.assert_allclose(
                np.sqrt(sq.mean()), float(row["force_rmse_N"]), atol=1e-8
            )
            xy = np.sqrt(np.mean(b[:, 10] ** 2))
            np.testing.assert_allclose(xy, float(row["xy_rmse_mm"]), atol=1e-8)
            check(
                int(row["zero_samples"]) == int(np.sum(b[:, 9] <= 0)),
                f"{path}: zero contact",
            )
        for image in images:
            with Image.open(root / "figures" / (image + ".png")) as im:
                im.verify()
        print(f"{name}: {count} records OK")
    check(len(seen) == 14, "Expected 14 distinct conditions.")
    stages = read_csv(OUTPUT / "01_strategy/metrics/stages.csv")
    for mode in ("baseline", "hybrid"):
        part = [r for r in stages if r["mode"] == mode]
        check(
            len(part) == 5 and sum(int(r["n"]) for r in part) == 8000, "Phase coverage"
        )
        np.testing.assert_allclose(
            sum(float(r["share_pct"]) for r in part), 100, atol=1e-6
        )
    check(
        len(read_csv(OUTPUT / "01_strategy/metrics/xy.csv")) == 2, "XY results missing"
    )
    zero = read_csv(OUTPUT / "03_gain/metrics/zero_force.csv")
    gains = read_csv(OUTPUT / "03_gain/metrics/summary.csv")
    check(
        len(zero) == sum(int(r["zero_samples"]) for r in gains),
        "Zero force count mismatch",
    )
    full = OUTPUT / "video/ForceCircle_All_Experiments.mp4"
    if args.require_video or full.is_file():
        check(full.is_file(), "Missing full video. Run python run.py --video")
        import imageio_ffmpeg

        check(10000 < full.stat().st_size <= 30000000, "Invalid complete video size")
        frames, duration = imageio_ffmpeg.count_frames_and_secs(str(full))
        check(frames == 1650 and abs(duration - 66) < 0.1, "Incomplete full video")
        src = imageio_ffmpeg.read_frames(str(full))
        try:
            meta = next(src)
            check(
                tuple(meta["size"]) == (1600, 900) and abs(meta["fps"] - 25) < 0.01,
                "Incorrect resolution or FPS",
            )
            check(meta["codec"] == "h264", "Expected H.264")
        finally:
            src.close()
        print(
            f"Full video: {frames} frames, {duration:.2f} s, {full.stat().st_size} bytes"
        )
    video = OUTPUT / "01_strategy/video/demo.mp4"
    if video.is_file():
        check(10000 < video.stat().st_size <= 30000000, "Invalid video size")
        import imageio_ffmpeg

        frames, duration = imageio_ffmpeg.count_frames_and_secs(str(video))
        check(frames == 325 and abs(duration - 13) < 0.1, "Incomplete video")
        print(f"Video: {frames} frames, {duration:.2f} s, {video.stat().st_size} bytes")
    print("PASS: 4 experiments, 14 distinct simulations, 5 plots.")


if __name__ == "__main__":
    try:
        main()
    except FileNotFoundError as exc:
        raise SystemExit(
            f"Missing file: {exc.filename}. First run: python run.py"
        ) from exc
