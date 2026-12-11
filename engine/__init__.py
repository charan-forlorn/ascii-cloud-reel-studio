"""Modular 9:16 Split-Screen ASCII Creative Coding Reel Engine."""

from .timeline import ReelConfig, clamp_phase, lerp_color
from .renderer import draw_ascii_scene
from .code_pane import draw_code_pane
from .exporter import export_video, export_preview

__all__ = [
    "ReelConfig",
    "clamp_phase",
    "lerp_color",
    "draw_ascii_scene",
    "draw_code_pane",
    "export_video",
    "export_preview",
]
