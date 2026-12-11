"""Timeline, configuration, and easing utilities."""

from dataclasses import dataclass, field
from typing import List, Tuple


@dataclass
class ReelConfig:
    handle: str = "@your.ascii"
    filename: str = "scene.py"
    width: int = 1080
    height: int = 1920
    fps: int = 60
    duration_sec: float = 8.0
    speech_text: str = "mew!"
    title_top: str = "AI Agent"
    title_bottom: str = "Cloud Flow"
    theme_mode: str = "ai_flow"  # "ai_flow" | "midnight_cat"
    code_lines: List[List[str]] = field(default_factory=list)


def clamp_phase(t: float, start: float, end: float) -> float:
    if end <= start:
        return 1.0 if t >= start else 0.0
    return max(0.0, min(1.0, (t - start) / (end - start)))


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
