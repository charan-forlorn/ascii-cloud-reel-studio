"""Timeline, configuration, and easing utilities."""

from dataclasses import dataclass, field
from typing import List, Tuple


@dataclass
class ReelConfig:
    handle: str = "@charan.ascii"
    filename: str = "catlights.py"
    width: int = 720
    height: int = 1280
    fps: int = 60
    duration_sec: float = 8.0
    speech_text: str = "mew!"
    title_top: str = "Merry"
    title_bottom: str = "Christmas"
    theme_mode: str = "christmas_cat"  # christmas_cat | grass_dog | aurora_fox | koi_pond
    code_lines: List[List[str]] = field(default_factory=list)


def clamp_phase(t: float, start: float, end: float) -> float:
    if end <= start:
        return 1.0 if t >= start else 0.0
    return max(0.0, min(1.0, (t - start) / (end - start)))


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = clamp_phase(x, edge0, edge1)
    return t * t * (3.0 - 2.0 * t)


def lerp_color(
    c1: Tuple[int, int, int],
    c2: Tuple[int, int, int],
    t: float,
) -> Tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )
