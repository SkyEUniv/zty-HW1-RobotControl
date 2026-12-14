"""IDE 中直接运行本文件即可重跑四个标准实验并导出完整视频。"""

from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import imageio_ffmpeg as ffmpeg
from video_data import FILENAME, FPS, FRAME_COUNT, Results
from video_render import render_shots


def encode(movie, path):
    """以原始 RGB 帧喂给依赖包自带的 FFmpeg，文件名可包含空格和中文。"""
    args = [
        ffmpeg.get_ffmpeg_exe(),
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1600x900",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-crf",
        "16",
        "-preset",
        "veryfast",
        "-threads",
        "6",
        "-maxrate",
        "2950k",
        "-bufsize",
        "4800k",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "-an",
        str(path),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:
        try:
            for frame in movie.frames():
                proc.stdin.write(frame.tobytes())
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("FFmpeg failed to encode the MP4.")
        except BaseException:
            if proc.poll() is None:
                proc.terminate()
            raise


def verify(path):
    if not 10000 < path.stat().st_size <= 30_000_000:
        raise ValueError("Invalid video size or larger than 30 MB.")
    count, seconds = ffmpeg.count_frames_and_secs(str(path))
    if count != FRAME_COUNT or abs(seconds - FRAME_COUNT / FPS) > 0.1:
        raise ValueError(f"Incomplete video: {count} frames, {seconds:.2f} s")
    return count, seconds


def export(root):
    from video_pages import Movie

    results = Results(root)
    ffmpeg.get_ffmpeg_exe()
    target = root / "video" / FILENAME
    target.parent.mkdir(parents=True, exist_ok=True)
    # 缓存和临时成片放在目标所在卷，完整性检查成功后再替换旧版。
    with TemporaryDirectory(prefix="work_", dir=target.parent) as tmp:
        cache = Path(tmp)
        render_shots(results, cache)
        path = cache / "render.mp4"
        encode(Movie(results, cache), path)
        count, seconds = verify(path)
        path.replace(target)
    print(
        f"Full video: {target} ({count} frames, {seconds:.2f} s, {target.stat().st_size/1e6:.2f} MB)",
        flush=True,
    )
    return target


if __name__ == "__main__":
    import sys

    if sys.argv[1:] == ["--from-output"]:
        from control import ROOT

        export(ROOT / "output")
    elif len(sys.argv) == 1:
        from run import main

        main(["--video"])
    else:
        raise SystemExit("Usage: python export_video.py [--from-output]")
