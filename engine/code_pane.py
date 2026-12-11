"""Synchronized dark-themed Code Editor Pane (Bottom Viewport)."""

from typing import List, Tuple
from PIL import Image, ImageDraw, ImageFont

from .timeline import ReelConfig

DEFAULT_CODE_LINES: List[Tuple[str, str]] = [
    ("import numpy as np", "kw"),
    ("from engine import timeline, renderer, exporter", "kw"),
    ("", "plain"),
    ("def dispatch_cloud_render(scene_json):", "fn"),
    ('    """Triggered from Google Sheets -> GitHub Actions."""', "str"),
    ("    cfg = ReelConfig(**scene_json)", "plain"),
    ("    for frame_idx in range(cfg.total_frames):", "kw"),
    ("        t = frame_idx / cfg.fps", "plain"),
    ("        top = renderer.draw_ascii_scene(t, frame_idx, cfg)", "plain"),
    ("        bot = code_pane.draw_code_pane(t, cfg)", "plain"),
    ("        pipe.write(compose(top, bot).tobytes())", "plain"),
    ("    return upload_zero_disk(output_mp4)", "kw"),
]

SYNTAX_COLORS = {
    "kw": (198, 120, 221),
    "fn": (97, 175, 239),
    "str": (152, 195, 121),
    "plain": (171, 178, 191),
}


def draw_code_pane(
    w: int,
    h: int,
    t: float,
    cfg: ReelConfig,
    font_code: ImageFont.FreeTypeFont,
    font_ui: ImageFont.FreeTypeFont,
) -> Image.Image:
    pane = Image.new("RGB", (w, h), (13, 16, 23))
    d = ImageDraw.Draw(pane)

    header_h = max(34, int(h * 0.10))
    d.rectangle([(0, 0), (w, header_h)], fill=(20, 24, 34))
    d.line([(0, 0), (w, 0)], fill=(45, 52, 70), width=2)

    dot_r = max(4, w // 130)
    dot_y = header_h // 2
    for idx, col in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        cx = int(w * 0.04) + idx * (dot_r * 3 + 4)
        d.ellipse([(cx - dot_r, dot_y - dot_r), (cx + dot_r, dot_y + dot_r)], fill=col)

    d.text((int(w * 0.14), dot_y - int(header_h * 0.25)), cfg.filename, font=font_ui, fill=(210, 218, 235))
    status_text = f"running • {cfg.fps} fps"
    pulse_dot = (80, 235, 140) if int(t * 2) % 2 == 0 else (50, 170, 100)
    status_x = w - int(w * 0.28)
    d.ellipse([(status_x - 14, dot_y - 4), (status_x - 6, dot_y + 4)], fill=pulse_dot)
    d.text((status_x, dot_y - int(header_h * 0.25)), status_text, font=font_ui, fill=(130, 225, 165))

    lines = [tuple(x) for x in cfg.code_lines] if cfg.code_lines else DEFAULT_CODE_LINES
    progress = min(0.999, max(0.0, t / max(0.1, cfg.duration_sec)))
    active_line = int(progress * len(lines))

    line_h = max(18, int((h - header_h) / 14.5))
    visible_lines = max(1, (h - header_h - 16) // line_h)
    scroll_offset = max(0, min(max(0, len(lines) - visible_lines), active_line - visible_lines // 2))

    y = header_h + 12
    for idx in range(scroll_offset, min(len(lines), scroll_offset + visible_lines)):
        text, kind = lines[idx][0], lines[idx][1] if len(lines[idx]) > 1 else "plain"
        if idx == active_line:
            d.rectangle([(0, y - 2), (w, y + line_h - 2)], fill=(30, 38, 54))
            d.rectangle([(0, y - 2), (4, y + line_h - 2)], fill=(97, 175, 239))

        ln_col = (135, 150, 180) if idx == active_line else (68, 76, 95)
        d.text((int(w * 0.03), y), f"{idx + 1:2d}", font=font_code, fill=ln_col)
        d.text((int(w * 0.095), y), text, font=font_code, fill=SYNTAX_COLORS.get(kind, SYNTAX_COLORS["plain"]))
        y += line_h

    return pane
