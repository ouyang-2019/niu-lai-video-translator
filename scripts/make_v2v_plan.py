#!/usr/bin/env python3
"""Create a shot-aware production V2V plan for primitive folk-CGI translation."""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")


STYLE_PROMPT = (
    "Rebuild as intentionally failed primitive folk CGI: extremely sparse "
    "large-plane geometry, readably broken proportions, stiff single-axis "
    "rigging, one to three safe local mesh intersections, crude gaze, tiny "
    "repeated diffuse maps, a visibly reused asset library, sparse backgrounds, "
    "one blunt overhead-front light, hard cheap shadows, weak filtering, and "
    "no fashionable low-poly polish."
)

NEGATIVE = [
    "flicker",
    "identity swap",
    "subject merge",
    "duplicate limbs",
    "melting anatomy",
    "texture crawl",
    "palette drift",
    "exposure pumping",
    "camera drift",
    "background mutation",
    "invented text or logos",
    "new cows or horns",
    "VHS or compression as the main effect",
]

CONTINUITY_LOCKS = [
    "identity and character count",
    "wardrobe and prop state",
    "screen direction and action phase",
    "background geometry",
    "palette and light direction",
    "shared topology, texture atlas, and asset library",
]

CONTROL_INPUTS = [
    "source video",
    "start/middle/end frames",
    "depth",
    "pose when people or animals appear",
    "optical flow",
    "masks when occlusion matters",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build a Niu Lai production V2V plan.")
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--backend",
        choices=["auto", "vace", "video-as-prompt", "diffsynth", "seedance"],
        default="auto",
    )
    parser.add_argument("--segment-seconds", type=float, default=5.0)
    parser.add_argument("--overlap-seconds", type=float, default=0.5)
    parser.add_argument("--scenes-json", type=Path)
    parser.add_argument(
        "--transfer-mode",
        choices=["method-only", "licensed-faithful"],
        default="method-only",
    )
    parser.add_argument("--title", default="Untitled Niu Lai video translation")
    parser.add_argument("--license")
    parser.add_argument("--attribution")
    return parser.parse_args()


def probe(path: Path) -> dict:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise RuntimeError("ffprobe is required but was not found on PATH")
    command = [
        ffprobe,
        "-v",
        "error",
        "-show_entries",
        "format=duration:stream=codec_type,width,height,avg_frame_rate",
        "-of",
        "json",
        str(path),
    ]
    result = subprocess.run(
        command,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    data = json.loads(result.stdout)
    video = next(
        (item for item in data.get("streams", []) if item.get("codec_type") == "video"),
        None,
    )
    if not video:
        raise RuntimeError("Input has no video stream")
    numerator, denominator = (video.get("avg_frame_rate") or "0/1").split("/", 1)
    return {
        "duration": float(data.get("format", {}).get("duration", 0.0)),
        "width": int(video.get("width", 0)),
        "height": int(video.get("height", 0)),
        "fps": float(numerator) / max(float(denominator), 1.0),
    }


def fixed_shots(duration: float) -> list[dict]:
    return [
        {
            "shot_id": "PROVISIONAL_001",
            "start": 0.0,
            "end": duration,
            "duration": duration,
            "frames": {},
            "frame_times": {},
            "sample_frames": [],
        }
    ]


def load_shots(path: Path | None, duration: float) -> tuple[list[dict], bool]:
    if path is None:
        return fixed_shots(duration), False
    data = json.loads(path.resolve().read_text(encoding="utf-8"))
    shots = data.get("scenes")
    if not isinstance(shots, list) or not shots:
        raise ValueError("scenes JSON must contain a non-empty 'scenes' array")
    normalized = []
    previous_end = 0.0
    for number, item in enumerate(shots, 1):
        start = max(0.0, float(item["start"]))
        end = min(duration, float(item["end"]))
        if end <= start:
            raise ValueError(f"shot {number} has a non-positive duration")
        if start + 0.002 < previous_end:
            raise ValueError(f"shot {number} overlaps the previous shot")
        normalized.append(
            {
                "shot_id": item.get("shot_id") or f"SHOT_{number:03d}",
                "start": start,
                "end": end,
                "duration": end - start,
                "frames": item.get("frames", {}),
                "frame_times": item.get("frame_times", {}),
                "sample_frames": item.get("sample_frames", []),
            }
        )
        previous_end = end
    return normalized, True


def split_shot(shot: dict, segment_seconds: float, overlap_seconds: float) -> list[dict]:
    start = float(shot["start"])
    shot_end = float(shot["end"])
    parts = []
    part = 1
    while start < shot_end - 1e-6:
        end = min(start + segment_seconds, shot_end)
        parts.append(
            {
                "shot_id": shot["shot_id"],
                "shot_part": part,
                "start": round(start, 6),
                "end": round(end, 6),
                "frames": shot.get("frames", {}),
                "frame_times": shot.get("frame_times", {}),
                "sample_frames": shot.get("sample_frames", []),
            }
        )
        if end >= shot_end - 1e-6:
            break
        start = end - overlap_seconds
        part += 1
    return parts


def selected_backend(name: str) -> str | None:
    return None if name == "auto" else name


def main() -> int:
    args = parse_args()
    input_path = args.input.resolve()
    output_path = args.output.resolve()
    if not input_path.is_file():
        raise FileNotFoundError(input_path)
    if args.segment_seconds <= 0:
        raise ValueError("--segment-seconds must be positive")
    if args.overlap_seconds < 0 or args.overlap_seconds >= args.segment_seconds:
        raise ValueError("--overlap-seconds must be >= 0 and smaller than segment size")

    media = probe(input_path)
    shots, real_cuts = load_shots(args.scenes_json, media["duration"])
    raw_segments = []
    for shot in shots:
        raw_segments.extend(
            split_shot(shot, args.segment_seconds, args.overlap_seconds)
        )

    segments = []
    previous_shot = None
    for number, item in enumerate(raw_segments, 1):
        start = item["start"]
        end = item["end"]
        overlap = (
            args.overlap_seconds
            if previous_shot == item["shot_id"] and item["shot_part"] > 1
            else 0.0
        )
        segments.append(
            {
                "segment_id": f"SEG_{number:04d}",
                "shot_id": item["shot_id"],
                "shot_part": item["shot_part"],
                "source_range": {
                    "start": start,
                    "middle": round((start + end) / 2.0, 6),
                    "end": end,
                },
                "duration": round(end - start, 6),
                "boundary_kind": "real-shot" if real_cuts else "provisional-window",
                "overlap_in_seconds": overlap,
                "scene_frames": {
                    "frames": item["frames"],
                    "frame_times": item["frame_times"],
                    "samples": item["sample_frames"],
                },
                "continuity_locks": CONTINUITY_LOCKS,
                "control_inputs": CONTROL_INPUTS,
                "prompt": STYLE_PROMPT,
                "negative": NEGATIVE,
                "status": "planned",
            }
        )
        previous_shot = item["shot_id"]

    plan = {
        "schema_version": "1.1",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "project": {
            "title": args.title,
            "intent": "video-to-video primitive folk CGI",
            "transfer_mode": args.transfer_mode,
        },
        "source": {
            "path": str(input_path),
            "duration_seconds": media["duration"],
            "width": media["width"],
            "height": media["height"],
            "fps": media["fps"],
            "license": args.license,
            "attribution": args.attribution,
        },
        "backend": {
            "requested": args.backend,
            "selected": selected_backend(args.backend),
            "selection_rule": (
                "Prefer VACE or DiffSynth for structural V2V; Video-As-Prompt for "
                "semantic motion transfer; do not download checkpoints or spend "
                "credits silently."
            ),
        },
        "style_bible": {
            "preset": "primitive_folk_cgi_video",
            "identity_lock": "high",
            "anchor_lock": "strict",
            "polygon_budget": "extremely_low",
            "pose_quality": "stiff_failed_rig",
            "collision_quality": "visible_local_clipping",
            "texture_repetition": "obvious",
            "asset_reuse": "heavy",
            "lighting": "naive_single_light",
            "temporal_consistency": "strict",
        },
        "segmentation": {
            "target_segment_seconds": args.segment_seconds,
            "overlap_seconds": args.overlap_seconds,
            "stride_seconds": args.segment_seconds - args.overlap_seconds,
            "real_cut_evidence_loaded": real_cuts,
            "must_snap_to_real_cuts": True,
            "shot_count": len(shots),
        },
        "segments": segments,
        "stitch": {
            "method": "real-cut concat or overlap crossfade after flow and color QC",
            "restore_source_timing": True,
            "remux_authorized_audio": True,
        },
        "review": {
            "completeness": "plan-ready" if real_cuts else "provisional",
            "render_verified": False,
            "rights_review_required": not bool(args.license),
        },
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(plan, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    summary = {
        "output": str(output_path),
        "segments": len(segments),
        "shots": len(shots),
        "duration_seconds": media["duration"],
        "max_segment_seconds": max(
            (item["duration"] for item in segments),
            default=0.0,
        ),
        "real_cut_evidence_loaded": real_cuts,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (
        FileNotFoundError,
        RuntimeError,
        ValueError,
        json.JSONDecodeError,
        subprocess.CalledProcessError,
    ) as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(1)
