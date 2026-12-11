"""Cross-platform font loader and FFmpeg raw-pipe video exporter."""

import os
import platform
import subprocess
from pathlib import Path
from typing import Dict, List

from PIL import Image, ImageFont

from .code_pane import draw_code_pane
from .renderer import draw_ascii_scene
from .timeline import ReelConfig


def find_monospace_font(bold: bool = False) -> str:
    system = platform.system()
    candidates: List[str] = []
    if system == "Windows":
        win_fonts = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
        names = ["consolab.ttf", "CascadiaMono.ttf"] if bold else ["consola.ttf", "CascadiaMono.ttf"]
        candidates.extend(str(win_fonts / n) for n in names)
    elif system == "Darwin":
        candidates.append("/System/Library/Fonts/Menlo.ttc")
    else:
        candidates.extend(
            [
                "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
                "/usr/share/fonts/truetype/remy-style-packs/RobotoMono-Bold.ttf",
            ]
            if bold
            else [
                "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
                "/usr/share/fonts/truetype/remy-style-packs/CourierPrime-Regular.ttf",
            ]
        )
    for path in candidates:
        if os.path.exists(path):
            return path
    return ""


def load_fonts(width: int) -> Dict[str, ImageFont.FreeTypeFont | ImageFont.ImageFont]:
    def _load(size: int, bold: bool = False):
        p = find_monospace_font(bold=bold)
        if p:
            try:
                return ImageFont.truetype(p, size=size)
            except OSError:
                pass
        return ImageFont.load_default()

    return {
        "ascii": _load(max(11, int(width * 0.019)), bold=True),
        "hud": _load(max(11, int(width * 0.018)), bold=False),
        "code": _load(max(11, int(width * 0.017)), bold=False),
        "ui": _load(max(11, int(width * 0.018)), bold=True),
    }


def compose_frame(t: float, frame_idx: int, cfg: ReelConfig, fonts: dict) -> Image.Image:
    top_h = int(cfg.height * 0.58)
    bot_h = cfg.height - top_h
    top_img = draw_ascii_scene(cfg.width, top_h, t, frame_idx, cfg, fonts["ascii"], fonts["hud"])
    bot_img = draw_code_pane(cfg.width, bot_h, t, cfg, fonts["code"], fonts["ui"])
    canvas = Image.new("RGB", (cfg.width, cfg.height), (0, 0, 0))
    canvas.paste(top_img, (0, 0))
    canvas.paste(bot_img, (0, top_h))
    return canvas


def export_preview(cfg: ReelConfig, out_path: Path, t_sec: float = 5.5) -> None:
    fonts = load_fonts(cfg.width)
    img = compose_frame(t_sec, int(t_sec * cfg.fps), cfg, fonts)
    img.save(out_path)


def export_video(cfg: ReelConfig, out_path: Path) -> int:
    fonts = load_fonts(cfg.width)
    total_frames = int(cfg.duration_sec * cfg.fps)
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{cfg.width}x{cfg.height}",
        "-pix_fmt", "rgb24", "-r", str(cfg.fps),
        "-i", "-",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-preset", "fast", "-crf", "20",
        str(out_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    for f in range(total_frames):
        frame = compose_frame(f / cfg.fps, f, cfg, fonts)
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        err = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        raise RuntimeError(f"FFmpeg failed ({ret}): {err}")
    return total_frames
