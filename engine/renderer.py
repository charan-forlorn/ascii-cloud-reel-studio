"""ASCII + Directional Lighting + Glow Bloom + Telemetry HUD Renderer."""

import math
from typing import List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .timeline import ReelConfig, clamp_phase, lerp_color

LIGHT_PALETTE = [
    (255, 85, 95),
    (80, 235, 140),
    (255, 215, 75),
    (95, 185, 255),
    (255, 130, 215),
]

CAT_IDLE = [
    r"      /\_____/\      ",
    r"     /  o   o  \     ",
    r"    ( ==  ^  == )    ",
    r"     )  \___/  (     ",
    r"    (  /#####\  )    ",
    r"   (  /|  *  |\  )   ",
    r"  (  / |     | \  )  ",
    r" (__/  |_____|  \__) ",
]

CAT_BLINK = [
    r"      /\_____/\      ",
    r"     /  ^   ^  \     ",
    r"    ( ==  ^  == )    ",
    r"     )  \___/  (     ",
    r"    (  /#####\  )    ",
    r"   (  /|  *  |\  )   ",
    r"  (  / |     | \  )  ",
    r" (__/  |_____|  \__) ",
]

LANTERN_ART = [
    "     *     ",
    "    /|\\    ",
    "   /o*o\\   ",
    "  /*o*o*\\  ",
    " /o*o*o*o\\ ",
    " --------- ",
    "    | |    ",
]


def draw_ascii_scene(
    w: int,
    h: int,
    t: float,
    frame_idx: int,
    cfg: ReelConfig,
    font_ascii: ImageFont.FreeTypeFont,
    font_hud: ImageFont.FreeTypeFont,
) -> Image.Image:
    base = Image.new("RGB", (w, h), (5, 7, 13))
    glow = Image.new("RGB", (w, h), (0, 0, 0))
    d_base = ImageDraw.Draw(base)
    d_glow = ImageDraw.Draw(glow)

    glyph_count = 0
    char_w = max(8, int(w * 0.0155))
    char_h = max(14, int(char_w * 1.65))
    cols = w // char_w
    rows = h // char_h

    def put_char(col: int, row: int, ch: str, color: Tuple[int, int, int], bloom: bool = False) -> None:
        nonlocal glyph_count
        if ch == " " or col < 0 or row < 0 or col >= cols or row >= rows:
            return
        x, y = col * char_w, row * char_h
        d_base.text((x, y), ch, font=font_ascii, fill=color)
        if bloom:
            d_glow.text((x, y), ch, font=font_ascii, fill=color)
        glyph_count += 1

    def put_text(col: int, row: int, text: str, color: Tuple[int, int, int], bloom: bool = False) -> None:
        for idx, ch in enumerate(text):
            put_char(col + idx, row, ch, color, bloom=bloom)

    if cfg.theme_mode == "ai_flow":
        _render_ai_flow(cols, rows, t, cfg, put_char, put_text)
    else:
        _render_midnight_cat(cols, rows, t, cfg, put_char)

    glow_blurred = glow.filter(ImageFilter.GaussianBlur(radius=max(3, w // 140)))
    arr_base = np.asarray(base, dtype=np.float32)
    arr_glow = np.asarray(glow_blurred, dtype=np.float32)
    composed = np.clip(arr_base + arr_glow * 1.15, 0, 255).astype(np.uint8)
    out = Image.fromarray(composed)

    d_out = ImageDraw.Draw(out)
    hud_y = h - int(h * 0.065)
    hud_x = int(w * 0.04)
    d_out.text((hud_x, hud_y - int(w * 0.032)), cfg.handle, font=font_hud, fill=(175, 185, 210))
    stats = f"frame {frame_idx:03d}   glyphs+strokes {glyph_count:,}   t {t:0.2f}s"
    d_out.text((hud_x, hud_y), stats, font=font_hud, fill=(115, 130, 160))
    return out


def _render_ai_flow(cols: int, rows: int, t: float, cfg: ReelConfig, put_char, put_text) -> None:
    """Tech / AI Agent Cloud Pipeline ASCII visualization."""
    p_grid = clamp_phase(t, 0.0, 1.2)
    p_nodes = clamp_phase(t, 0.8, 3.0)
    p_packets = clamp_phase(t, 2.5, 6.0)
    p_title = clamp_phase(t, 4.4, 5.8)

    # Subtle background matrix dots
    if p_grid > 0.05:
        for r in range(3, rows - 4, 3):
            for c in range(4, cols - 4, 6):
                pulse = 0.5 + 0.5 * math.sin(t * 2.0 + r * 0.3 + c * 0.2)
                col = lerp_color((14, 20, 34), (42, 60, 96), pulse * p_grid)
                put_char(c, r, ".", col)

    nodes = [
        ("SHEETS", int(cols * 0.12), int(rows * 0.32), (80, 235, 140)),
        ("GITHUB", int(cols * 0.42), int(rows * 0.32), (95, 185, 255)),
        ("CLOUD ", int(cols * 0.72), int(rows * 0.32), (255, 130, 215)),
    ]

    # Draw pipeline nodes
    if p_nodes > 0.05:
        for idx, (label, nx, ny, color) in enumerate(nodes):
            local_p = clamp_phase(p_nodes, idx * 0.25, idx * 0.25 + 0.5)
            if local_p <= 0.05:
                continue
            c_box = lerp_color((30, 40, 60), color, local_p)
            put_text(nx, ny, "+--------+", c_box, bloom=(local_p > 0.7))
            put_text(nx, ny + 1, f"| {label} |", c_box, bloom=(local_p > 0.7))
            put_text(nx, ny + 2, "+--------+", c_box, bloom=(local_p > 0.7))

    # Animated data packets between nodes
    if p_packets > 0.05:
        y_link = int(rows * 0.32) + 1
        for x0, x1 in [(int(cols * 0.28), int(cols * 0.40)), (int(cols * 0.58), int(cols * 0.70))]:
            for c in range(x0, x1):
                put_char(c, y_link, "-", (60, 80, 115))
            pos = x0 + int(((t * 6.0) % max(1, (x1 - x0))))
            put_char(pos, y_link, ">", (255, 225, 100), bloom=True)

    # Output MP4 badge below
    if t >= 3.6:
        p_out = clamp_phase(t, 3.6, 5.0)
        bx, by = int(cols * 0.34), int(rows * 0.58)
        c_out = lerp_color((30, 50, 40), (110, 245, 175), p_out)
        put_text(bx, by, "[ 60fps MP4 -> DRIVE / TG ]", c_out, bloom=True)
        put_text(bx + 4, by + 2, cfg.speech_text, (255, 235, 150), bloom=True)

    # Title overlay
    if p_title > 0.05:
        n1 = int(len(cfg.title_top) * p_title)
        n2 = int(len(cfg.title_bottom) * max(0.0, (p_title - 0.3) / 0.7))
        put_text(int(cols * 0.12), int(rows * 0.14), cfg.title_top[:n1], (255, 245, 210), bloom=True)
        put_text(int(cols * 0.12), int(rows * 0.19), cfg.title_bottom[:n2], (130, 225, 255), bloom=True)


def _render_midnight_cat(cols: int, rows: int, t: float, cfg: ReelConfig, put_char) -> None:
    """Cozy window + fairy lights + cat ASCII scene."""
    p_window = clamp_phase(t, 0.0, 1.4)
    p_lights = clamp_phase(t, 1.0, 2.8)
    p_lantern = clamp_phase(t, 2.0, 3.8)
    p_cat = clamp_phase(t, 2.6, 4.4)
    p_greet = clamp_phase(t, 4.6, 5.8)

    win_l, win_r = int(cols * 0.10), int(cols * 0.90)
    win_t, win_b = int(rows * 0.10), int(rows * 0.84)

    if p_window > 0.05:
        rng = np.random.default_rng(42)
        for i in range(int(38 * p_window)):
            sc = int(rng.integers(win_l + 2, win_r - 2))
            sr = int(rng.integers(win_t + 2, win_b - 6))
            twinkle = 0.5 + 0.5 * math.sin(t * 3.5 + i * 1.7)
            ch = "*" if twinkle > 0.72 else ("+" if twinkle > 0.4 else ".")
            put_char(sc, sr, ch, lerp_color((45, 60, 95), (210, 225, 255), twinkle * p_window), bloom=(twinkle > 0.78))

        frame_col = lerp_color((15, 20, 35), (65, 82, 120), p_window)
        for c in range(win_l, win_r + 1):
            if (c - win_l) / max(1, (win_r - win_l)) <= p_window:
                put_char(c, win_t, "=", frame_col)
                put_char(c, win_b, "=", frame_col)
        for r in range(win_t + 1, win_b):
            if (r - win_t) / max(1, (win_b - win_t)) <= p_window:
                put_char(win_l, r, "|", frame_col)
                put_char(win_r, r, "|", frame_col)

    light_sources: List[Tuple[int, int, Tuple[int, int, int]]] = []
    if p_lights > 0.05:
        span = win_r - win_l - 4
        for c in range(win_l + 2, win_r - 1):
            prog = (c - (win_l + 2)) / max(1, span)
            if prog <= p_lights:
                put_char(c, win_t + 2 + int(2.4 * math.sin(prog * math.pi)), "~", (85, 95, 115))
        for b in range(11):
            prog = (b + 0.5) / 11
            if prog <= p_lights:
                bc = int(win_l + 2 + prog * span)
                br = win_t + 3 + int(2.4 * math.sin(prog * math.pi))
                pulse = 0.65 + 0.35 * math.sin(t * 4.2 + b * 0.9)
                c_bulb = lerp_color((40, 40, 50), LIGHT_PALETTE[b % len(LIGHT_PALETTE)], pulse)
                put_char(bc, br, "o" if pulse > 0.75 else "*", c_bulb, bloom=True)
                light_sources.append((bc, br, c_bulb))

    lan_c0, lan_r0 = int(cols * 0.64), win_b - len(LANTERN_ART)
    if p_lantern > 0.05:
        for r_off, line in enumerate(LANTERN_ART[: int(len(LANTERN_ART) * p_lantern)]):
            for c_off, ch in enumerate(line):
                if ch == " ":
                    continue
                cc, rr = lan_c0 + c_off, lan_r0 + r_off
                if ch in ("*", "o"):
                    idx = (r_off * 3 + c_off) % len(LIGHT_PALETTE)
                    c_orn = lerp_color((50, 120, 70), LIGHT_PALETTE[idx], 0.7 + 0.3 * math.sin(t * 4.5 + idx))
                    put_char(cc, rr, ch, c_orn, bloom=True)
                    light_sources.append((cc, rr, c_orn))
                else:
                    put_char(cc, rr, ch, (65, 195, 115))

    cat_c0, cat_r0 = int(cols * 0.22), win_b - len(CAT_IDLE)
    cat_sprite = CAT_BLINK if t >= 5.2 else CAT_IDLE
    if p_cat > 0.05:
        for r_off, line in enumerate(cat_sprite[: int(len(cat_sprite) * p_cat)]):
            for c_off, ch in enumerate(line):
                if ch == " ":
                    continue
                cc, rr = cat_c0 + c_off, cat_r0 + r_off
                fur_col = (185, 195, 215)
                if light_sources:
                    best = min(light_sources, key=lambda s: math.hypot(cc - s[0], (rr - s[1]) * 1.4))
                    dist = math.hypot(cc - best[0], (rr - best[1]) * 1.4)
                    fur_col = lerp_color(fur_col, best[2], max(0.0, 1.0 - dist / 22.0) * 0.65)
                if ch == "#":
                    put_char(cc, rr, "#", (255, 75, 95), bloom=True)
                elif ch in ("o", "^") and r_off in (1, 2):
                    put_char(cc, rr, ch, (255, 235, 140) if ch == "o" else (255, 165, 195), bloom=(ch == "o"))
                else:
                    put_char(cc, rr, ch, fur_col)

    if t >= 5.1:
        for i, ch in enumerate(cfg.speech_text):
            put_char(cat_c0 + 18 + i, cat_r0 + 1, ch, (255, 235, 160), bloom=True)

    if p_greet > 0.05:
        for i, ch in enumerate(cfg.title_top[: int(len(cfg.title_top) * p_greet)]):
            put_char(win_l + 4 + i, win_t + 6, ch, (255, 245, 210), bloom=True)
        for i, ch in enumerate(cfg.title_bottom[: int(len(cfg.title_bottom) * max(0.0, (p_greet - 0.3) / 0.7))]):
            put_char(win_l + 4 + i, win_t + 8, ch, (140, 230, 255), bloom=True)
