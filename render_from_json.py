#!/usr/bin/env python3
"""CLI entrypoint for cloud & headless rendering from a JSON scene payload."""

import argparse
import json
from pathlib import Path

from engine import ReelConfig, export_preview, export_video


def main() -> None:
    parser = argparse.ArgumentParser(description="Render 9:16 ASCII Reel from JSON.")
    parser.add_argument("--scene", type=str, help="Path to scene JSON file.")
    parser.add_argument("--json", type=str, help="Raw JSON string payload.")
    parser.add_argument("--out", type=str, default="output_reel.mp4", help="Output MP4 path.")
    parser.add_argument("--preview", type=str, default="", help="Optional preview PNG path.")
    args = parser.parse_args()

    if args.json:
        data = json.loads(args.json)
    elif args.scene:
        data = json.loads(Path(args.scene).read_text(encoding="utf-8"))
    else:
        raise SystemExit("Provide --scene <path> or --json <string>")

    cfg = ReelConfig(
        handle=data.get("handle", "@your.ascii"),
        filename=data.get("filename", "cloud_flow.py"),
        width=int(data.get("width", 1080)),
        height=int(data.get("height", 1920)),
        fps=int(data.get("fps", 60)),
        duration_sec=float(data.get("duration_sec", 8.0)),
        speech_text=data.get("speech_text", "Done!"),
        title_top=data.get("title_top", "Zero-Disk"),
        title_bottom=data.get("title_bottom", "Cloud Reel"),
        theme_mode=data.get("theme_mode", "ai_flow"),
        code_lines=data.get("code_lines", []),
    )

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if args.preview:
        export_preview(cfg, Path(args.preview), t_sec=min(cfg.duration_sec * 0.75, cfg.duration_sec - 0.5))
    frames = export_video(cfg, out_path)
    print(f"Rendered {frames} frames -> {out_path}")


if __name__ == "__main__":
    main()
