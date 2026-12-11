"""High-Density Procedural SDF ASCII + Directional Lighting + Bloom Renderer."""

import math
from typing import List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .timeline import ReelConfig, clamp_phase, lerp_color, smoothstep

SHADE_RAMP = " .:-=+*#%@"
ORNAMENT_COLORS = [
    (255, 75, 95),    # Red
    (80, 240, 145),   # Emerald
    (255, 215, 75),   # Gold
    (90, 190, 255),   # Cyan
    (255, 130, 220),  # Magenta
]


def _draw_char_grid(
    cols: int,
    rows: int,
    char_w: int,
    char_h: int,
    font_ascii: ImageFont.FreeTypeFont,
    d_base: ImageDraw.ImageDraw,
    d_glow: ImageDraw.ImageDraw,
):
    count = 0

    def put(c: int, r: int, ch: str, col: Tuple[int, int, int], bloom: bool = False) -> None:
        nonlocal count
        if ch == " " or c < 0 or r < 0 or c >= cols or r >= rows:
            return
        x, y = c * char_w, r * char_h
        d_base.text((x, y), ch, font=font_ascii, fill=col)
        if bloom:
            d_glow.text((x, y), ch, font=font_ascii, fill=col)
        count += 1

    def put_str(c: int, r: int, text: str, col: Tuple[int, int, int], bloom: bool = False) -> None:
        for i, ch in enumerate(text):
            put(c + i, r, ch, col, bloom=bloom)

    def get_count() -> int:
        return count

    return put, put_str, get_count


def draw_ascii_scene(
    w: int,
    h: int,
    t: float,
    frame_idx: int,
    cfg: ReelConfig,
    font_ascii: ImageFont.FreeTypeFont,
    font_hud: ImageFont.FreeTypeFont,
) -> Image.Image:
    base = Image.new("RGB", (w, h), (4, 6, 12))
    glow = Image.new("RGB", (w, h), (0, 0, 0))
    d_base = ImageDraw.Draw(base)
    d_glow = ImageDraw.Draw(glow)

    # High-density grid (~84 x 46 cells) for rich @heidi.ascii-style shading
    char_w = max(6, int(w / 86))
    char_h = max(10, int(char_w * 1.55))
    cols = w // char_w
    rows = h // char_h

    put, put_str, get_count = _draw_char_grid(cols, rows, char_w, char_h, font_ascii, d_base, d_glow)

    mode = cfg.theme_mode
    if mode == "grass_dog":
        _scene_grass_dog(cols, rows, t, cfg, put, put_str)
    elif mode == "aurora_fox":
        _scene_aurora_fox(cols, rows, t, cfg, put, put_str)
    elif mode == "koi_pond":
        _scene_koi_pond(cols, rows, t, cfg, put, put_str)
    else:
        _scene_christmas_cat(cols, rows, t, cfg, put, put_str)

    # Dual-pass bloom for soft neon/cozy glow
    blur_sm = glow.filter(ImageFilter.GaussianBlur(radius=max(2, w // 180)))
    blur_lg = glow.filter(ImageFilter.GaussianBlur(radius=max(6, w // 70)))
    arr = (
        np.asarray(base, dtype=np.float32)
        + np.asarray(blur_sm, dtype=np.float32) * 0.85
        + np.asarray(blur_lg, dtype=np.float32) * 0.55
    )
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

    # Telemetry HUD
    d_out = ImageDraw.Draw(out)
    hud_y = h - int(h * 0.062)
    hud_x = int(w * 0.04)
    d_out.text((hud_x, hud_y - int(w * 0.030)), cfg.handle, font=font_hud, fill=(185, 195, 220))
    stats = f"frame {frame_idx:03d}   glyphs+strokes {get_count():,}   t {t:0.2f}s"
    d_out.text((hud_x, hud_y), stats, font=font_hud, fill=(115, 130, 160))
    return out


# ---------------------------------------------------------------------------
# Scene 1: High-Density Christmas Cat & Glowing Pine Tree
# ---------------------------------------------------------------------------
def _scene_christmas_cat(cols: int, rows: int, t: float, cfg: ReelConfig, put, put_str) -> None:
    p_bg = smoothstep(0.0, 1.2, t)
    p_lights = smoothstep(0.6, 2.2, t)
    p_tree = smoothstep(1.0, 3.0, t)
    p_cat = smoothstep(1.8, 3.6, t)
    p_greet = smoothstep(4.6, 6.2, t)

    wl, wr = 4, cols - 5
    wt, wb = 3, rows - 5

    # 1. Night sky + falling snow + window frame
    if p_bg > 0.02:
        rng = np.random.default_rng(7)
        for i in range(65):
            sx = int(rng.integers(wl + 2, wr - 2))
            sy0 = int(rng.integers(wt + 2, wb - 2))
            speed = 1.6 + (i % 4) * 0.6
            sy = wt + 2 + int((sy0 + t * speed + math.sin(t + i) * 0.8) % max(1, (wb - wt - 4)))
            tw = 0.45 + 0.55 * math.sin(t * 3.0 + i)
            ch = "*" if i % 5 == 0 else ("+" if i % 3 == 0 else ".")
            col = lerp_color((35, 48, 82), (205, 225, 255), tw * p_bg)
            put(sx, sy, ch, col, bloom=(i % 7 == 0 and tw > 0.7))

        # Subtle window mullions
        fc = lerp_color((15, 20, 35), (62, 78, 118), p_bg)
        for c in range(wl, wr + 1):
            put(c, wt, "=", fc)
            put(c, wb, "=", fc)
        for r in range(wt + 1, wb):
            put(wl, r, "|", fc)
            put(wr, r, "|", fc)
            if r % 2 == 0:
                put((wl + wr) // 2, r, ":", (32, 42, 68))

    # 2. Fairy lights garland across top
    light_sources: List[Tuple[float, float, Tuple[int, int, int]]] = []
    if p_lights > 0.02:
        span = wr - wl - 4
        for c in range(wl + 2, wr - 1):
            prog = (c - (wl + 2)) / max(1, span)
            if prog <= p_lights:
                r_w = wt + 2 + int(2.8 * math.sin(prog * math.pi))
                put(c, r_w, "~", (85, 95, 120))
        for b in range(14):
            prog = (b + 0.5) / 14.0
            if prog <= p_lights:
                bc = int(wl + 2 + prog * span)
                br = wt + 3 + int(2.8 * math.sin(prog * math.pi))
                pulse = 0.6 + 0.4 * math.sin(t * 4.5 + b * 1.1)
                c_b = lerp_color((45, 45, 55), ORNAMENT_COLORS[b % len(ORNAMENT_COLORS)], pulse)
                put(bc, br, "@" if pulse > 0.8 else "*", c_b, bloom=True)
                light_sources.append((bc, br, c_b))

    # 3. High-density layered Christmas Tree on right
    tx = int(cols * 0.72)
    ty_top = int(rows * 0.24)
    ty_bot = wb - 3
    if p_tree > 0.02:
        tree_h = ty_bot - ty_top
        # Star on top
        star_pulse = 0.75 + 0.25 * math.sin(t * 5.0)
        c_star = lerp_color((200, 160, 40), (255, 245, 140), star_pulse)
        put_str(tx - 1, ty_top - 1, "\\*/", c_star, bloom=True)
        put_str(tx - 1, ty_top - 2, " * ", c_star, bloom=True)
        light_sources.append((tx, ty_top - 1, c_star))

        for r in range(ty_top, ty_bot):
            rel_y = (r - ty_top) / max(1, tree_h)
            if rel_y > p_tree:
                continue
            tier_wave = (rel_y * 4.0) % 1.0
            half_w = int(2 + rel_y * 14 + tier_wave * 2.5)
            for c in range(tx - half_w, tx + half_w + 1):
                dx = (c - tx) / max(1, half_w)
                # Ornament placement
                h_val = ((c * 37 + r * 17) % 29)
                if h_val == 0 and abs(dx) < 0.82:
                    idx = (c + r) % len(ORNAMENT_COLORS)
                    pulse = 0.55 + 0.45 * math.sin(t * 4.2 + c * 0.7 + r)
                    c_orn = lerp_color((40, 80, 50), ORNAMENT_COLORS[idx], pulse)
                    put(c, r, "O" if pulse > 0.75 else "*", c_orn, bloom=True)
                    light_sources.append((c, r, c_orn))
                else:
                    # Shaded pine needles
                    shade = 0.45 + 0.55 * (1.0 - abs(dx))
                    ch = "^" if abs(dx) < 0.25 else ("/" if c < tx else "\\")
                    if (c + r) % 4 == 0:
                        ch = "#"
                    col_pine = lerp_color((22, 75, 45), (75, 210, 115), shade * p_tree)
                    put(c, r, ch, col_pine)
        # Trunk
        for r in range(ty_bot, wb):
            put_str(tx - 2, r, "||#||", (135, 90, 55))

    # 4. High-density Procedural SDF Cat with Fur Lighting & Blinking
    cx = cols * 0.31
    cy_body = wb - 7.5
    cy_head = wb - 15.0
    is_blink = (t >= 5.0 and (t % 3.2) < 0.55) or t >= 5.3

    if p_cat > 0.02:
        for r in range(int(cy_head - 7), wb):
            if (wb - r) / 20.0 > p_cat:
                continue
            for c in range(int(cx - 14), int(cx + 15)):
                dx = (c - cx)
                dy_b = (r - cy_body) * 1.45
                dy_h = (r - cy_head) * 1.55

                in_body = (dx / 10.5) ** 2 + (dy_b / 10.5) ** 2 <= 1.0
                in_head = (dx / 8.2) ** 2 + (dy_h / 7.2) ** 2 <= 1.0
                # Pointed ears
                in_ear_l = (-8.0 <= dx <= -2.0) and (-9.5 <= dy_h <= -3.5) and (dy_h >= -9.5 + abs(dx + 5.0) * 1.3)
                in_ear_r = (2.0 <= dx <= 8.0) and (-9.5 <= dy_h <= -3.5) and (dy_h >= -9.5 + abs(dx - 5.0) * 1.3)
                # Wagging tail
                tail_x = cx - 10.5 - math.sin(t * 2.8) * 1.8
                in_tail = abs(c - (tail_x + (wb - r) * 0.3)) < 1.3 and (wb - 7 <= r <= wb - 1)

                if not (in_body or in_head or in_ear_l or in_ear_r or in_tail):
                    continue

                # Red festive bow around neck
                if in_body and abs(r - (cy_head + 4.8)) <= 0.8 and abs(dx) <= 4.5:
                    put(c, r, "#" if abs(dx) < 1.5 else "=", (255, 65, 85), bloom=True)
                    continue

                # Eyes, nose, whiskers
                if in_head and abs(r - (cy_head - 0.5)) <= 0.5 and (2.2 <= abs(dx) <= 4.0):
                    if is_blink:
                        put(c, r, "^", (255, 175, 200), bloom=True)
                    else:
                        put(c, r, "O", (255, 240, 145), bloom=True)
                    continue
                if in_head and abs(r - (cy_head + 1.2)) <= 0.5 and abs(dx) <= 0.8:
                    put(c, r, "v", (255, 145, 170))
                    continue

                # Procedural fur shading + directional lighting from tree ornaments
                dist_edge = min(
                    abs(1.0 - ((dx / 10.5) ** 2 + (dy_b / 10.5) ** 2)) if in_body else 1.0,
                    abs(1.0 - ((dx / 8.2) ** 2 + (dy_h / 7.2) ** 2)) if in_head else 1.0,
                )
                fur_idx = min(len(SHADE_RAMP) - 1, max(2, int(4 + dist_edge * 5 + ((c + r) % 2))))
                ch = SHADE_RAMP[fur_idx]
                fur_col = (175, 185, 210)
                if light_sources:
                    best = min(light_sources, key=lambda s: math.hypot(c - s[0], (r - s[1]) * 1.5))
                    d_light = math.hypot(c - best[0], (r - best[1]) * 1.5)
                    fur_col = lerp_color(fur_col, best[2], max(0.0, 1.0 - d_light / 28.0) * 0.72)
                put(c, r, ch, fur_col)

        # Whiskers
        for wy in (int(cy_head + 1), int(cy_head + 2)):
            put_str(int(cx - 11), wy, "---", (150, 160, 185))
            put_str(int(cx + 8), wy, "---", (150, 160, 185))

    if t >= 5.0:
        bob = int(round(math.sin(t * 4.0) * 0.4))
        put_str(int(cx + 10), int(cy_head - 3 + bob), cfg.speech_text, (255, 235, 155), bloom=True)

    if p_greet > 0.05:
        n1 = int(len(cfg.title_top) * p_greet)
        n2 = int(len(cfg.title_bottom) * clamp_phase(p_greet, 0.25, 1.0))
        put_str(wl + 4, wt + 6, cfg.title_top[:n1], (255, 245, 210), bloom=True)
        put_str(wl + 4, wt + 8, cfg.title_bottom[:n2], (135, 230, 255), bloom=True)


# ---------------------------------------------------------------------------
# Scene 2: Running Dog in Swaying Grassy Meadow (60fps)
# ---------------------------------------------------------------------------
def _scene_grass_dog(cols: int, rows: int, t: float, cfg: ReelConfig, put, put_str) -> None:
    p_sky = smoothstep(0.0, 1.0, t)
    p_grass = smoothstep(0.3, 1.8, t)
    p_title = smoothstep(3.5, 5.2, t)

    # 1. Warm sunset sky, sun & drifting clouds
    if p_sky > 0.02:
        sun_x, sun_y = int(cols * 0.78), int(rows * 0.20)
        for r in range(2, int(rows * 0.55)):
            for c in range(2, cols - 2):
                d_sun = math.hypot(c - sun_x, (r - sun_y) * 1.7)
                if d_sun < 5.5:
                    put(c, r, "@" if d_sun < 3.0 else "*", (255, 220, 110), bloom=True)
                elif (c + int(t * 2.5)) % 23 == 0 and r % 6 == 0 and r < rows * 0.38:
                    put_str(c, r, ".~**~.", (150, 185, 235))
                elif (c * 13 + r * 7) % 41 == 0:
                    tw = 0.5 + 0.5 * math.sin(t * 3.0 + c)
                    put(c, r, ".", lerp_color((45, 55, 90), (255, 230, 160), tw))

    # 2. Swaying grass meadow with 60fps wind waves
    horizon = int(rows * 0.56)
    if p_grass > 0.02:
        for r in range(horizon, rows - 3):
            depth = (r - horizon) / max(1, (rows - 3 - horizon))
            for c in range(2, cols - 2):
                wind = math.sin(t * 3.8 + c * 0.18 + r * 0.35)
                ch = "/" if wind > 0.25 else ("\\" if wind < -0.25 else "|")
                if (c + r) % 5 == 0:
                    ch = "," if depth < 0.4 else ";"
                g_col = lerp_color((35, 105, 55), (120, 240, 115), (0.35 + 0.65 * depth) * (0.75 + 0.25 * wind))
                # Occasional wildflowers
                if (c * 19 + r * 31) % 73 == 0:
                    put(c, r, "*", (255, 225, 110), bloom=True)
                else:
                    put(c, r, ch, g_col)

    # 3. Animated Running Dog (galloping across meadow)
    dog_x = ((t * 14.0) % (cols + 26)) - 13
    gait = math.sin(t * 11.0)
    dog_y = horizon + 3 + abs(gait) * -1.4

    for r in range(int(dog_y - 9), int(dog_y + 9)):
        for c in range(int(dog_x - 14), int(dog_x + 15)):
            dx = c - dog_x
            dy = (r - dog_y) * 1.65
            # Torso
            in_torso = (dx / 8.5) ** 2 + (dy / 4.2) ** 2 <= 1.0
            # Head + snout (facing right)
            hx, hy = dx - 7.5, dy + 3.2
            in_head = (hx / 4.2) ** 2 + (hy / 3.8) ** 2 <= 1.0
            in_snout = (9.5 <= dx <= 13.0) and (-4.2 <= dy <= -1.5)
            # Floppy ear bouncing
            ear_bounce = math.sin(t * 11.0 + 0.8) * 1.0
            in_ear = (4.5 <= dx <= 7.0) and (-6.0 + ear_bounce <= dy <= -1.0 + ear_bounce)
            # Wagging tail
            tail_wag = math.sin(t * 14.0) * 1.8
            in_tail = (-13.0 <= dx <= -7.5) and (abs(dy + 2.5 - tail_wag * 0.5) < 1.2)
            # 4 animated running legs
            leg_f1 = abs(dx - (4.5 + gait * 3.0)) < 1.1 and (2.0 <= dy <= 7.5)
            leg_f2 = abs(dx - (2.5 - gait * 3.0)) < 1.1 and (2.0 <= dy <= 7.5)
            leg_b1 = abs(dx - (-5.0 - gait * 3.2)) < 1.1 and (2.0 <= dy <= 7.5)
            leg_b2 = abs(dx - (-3.0 + gait * 3.2)) < 1.1 and (2.0 <= dy <= 7.5)

            if not (in_torso or in_head or in_snout or in_ear or in_tail or leg_f1 or leg_f2 or leg_b1 or leg_b2):
                continue

            if in_ear:
                put(c, r, "#", (165, 95, 45))
            elif in_head and abs(dx - 9.0) < 0.8 and abs(dy + 4.2) < 0.7:
                put(c, r, "o", (255, 245, 190), bloom=True)
            elif in_snout and dx >= 12.0:
                put(c, r, "@", (45, 35, 35))
            else:
                shade = 0.65 + 0.35 * math.sin(c * 0.5 + r * 0.5)
                put(c, r, "#" if (c + r) % 2 == 0 else "*", lerp_color((195, 130, 65), (255, 200, 120), shade))

    if int(t * 2) % 3 == 0:
        put_str(int(dog_x + 11), int(dog_y - 7), cfg.speech_text, (255, 240, 160), bloom=True)

    if p_title > 0.05:
        put_str(5, 5, cfg.title_top[: int(len(cfg.title_top) * p_title)], (255, 245, 210), bloom=True)
        put_str(5, 7, cfg.title_bottom[: int(len(cfg.title_bottom) * p_title)], (135, 240, 175), bloom=True)


# ---------------------------------------------------------------------------
# Scene 3 & 4: Aurora Fox & Koi Pond (for daily rotation)
# ---------------------------------------------------------------------------
def _scene_aurora_fox(cols: int, rows: int, t: float, cfg: ReelConfig, put, put_str) -> None:
    for r in range(3, int(rows * 0.62)):
        for c in range(3, cols - 3):
            wave = math.sin(c * 0.12 + t * 2.2 + math.sin(r * 0.25))
            if wave > 0.15:
                col = lerp_color((45, 220, 160), (145, 115, 255), (r / (rows * 0.62)))
                put(c, r, "~" if wave > 0.55 else ":", col, bloom=(wave > 0.65))
    # Sitting fox silhouette on snowy ridge
    fx, fy = int(cols * 0.45), int(rows * 0.72)
    for r in range(fy - 8, fy + 6):
        for c in range(fx - 9, fx + 10):
            dx, dy = c - fx, (r - fy) * 1.5
            if (dx / 6.5) ** 2 + (dy / 6.5) ** 2 <= 1.0 or (abs(dx) < 5 and -8 <= dy <= -2):
                put(c, r, "#" if (c + r) % 2 == 0 else "*", (255, 135, 65), bloom=True)
    put_str(5, 5, cfg.title_top, (150, 255, 210), bloom=True)
    put_str(5, 7, cfg.title_bottom, (200, 180, 255), bloom=True)


def _scene_koi_pond(cols: int, rows: int, t: float, cfg: ReelConfig, put, put_str) -> None:
    for r in range(4, rows - 5):
        for c in range(4, cols - 4):
            rip = math.sin(math.hypot(c - cols * 0.5, (r - rows * 0.5) * 1.5) * 0.45 - t * 3.5)
            if rip > 0.5:
                put(c, r, "~", (55, 135, 215))
    kx = cols * 0.5 + math.cos(t * 1.3) * 16
    ky = rows * 0.5 + math.sin(t * 1.3) * 8
    for r in range(int(ky - 4), int(ky + 5)):
        for c in range(int(kx - 7), int(kx + 8)):
            if ((c - kx) / 6.0) ** 2 + ((r - ky) / 2.8) ** 2 <= 1.0:
                col = (255, 115, 65) if (c + r) % 3 != 0 else (255, 245, 235)
                put(c, r, "@", col, bloom=True)
    put_str(5, 5, cfg.title_top, (140, 235, 255), bloom=True)
    put_str(5, 7, cfg.title_bottom, (255, 195, 120), bloom=True)
