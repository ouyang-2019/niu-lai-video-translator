#!/usr/bin/env python3
"""Validate a rendered video with lightweight structural and temporal checks."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate a Niu Lai video render.")
    parser.add_argument("video", type=Path)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--samples", type=int, default=48)
    parser.add_argument("--allow-no-audio", action="store_true")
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
        "format=duration,size:stream=codec_type,codec_name,width,height,avg_frame_rate",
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
    streams = data.get("streams", [])
    video = next((item for item in streams if item.get("codec_type") == "video"), None)
    if not video:
        return {
            "duration": float(data.get("format", {}).get("duration", 0.0)),
            "size": int(data.get("format", {}).get("size", 0)),
            "has_video": False,
            "has_audio": any(item.get("codec_type") == "audio" for item in streams),
        }
    numerator, denominator = (video.get("avg_frame_rate") or "0/1").split("/", 1)
    fps = float(numerator) / max(float(denominator), 1.0)
    return {
        "duration": float(data.get("format", {}).get("duration", 0.0)),
        "size": int(data.get("format", {}).get("size", 0)),
        "has_video": True,
        "has_audio": any(item.get("codec_type") == "audio" for item in streams),
        "width": int(video.get("width", 0)),
        "height": int(video.get("height", 0)),
        "fps": fps,
        "video_codec": video.get("codec_name"),
    }


def sample_metrics(path: Path, sample_count: int) -> dict:
    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        return {
            "sampled_frames": 0,
            "black_frame_ratio": 1.0,
            "mean_edge_density": 0.0,
            "mean_temporal_motion": 0.0,
            "mean_color_bins": 0.0,
        }
    frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    if frame_count <= 0:
        capture.release()
        return {
            "sampled_frames": 0,
            "black_frame_ratio": 1.0,
            "mean_edge_density": 0.0,
            "mean_temporal_motion": 0.0,
            "mean_color_bins": 0.0,
        }
    indexes = np.unique(
        np.linspace(0, frame_count - 1, max(1, sample_count), dtype=np.int64)
    )
    black_frames = 0
    edge_densities = []
    motions = []
    color_bins = []
    previous = None
    sampled = 0
    for index in indexes:
        capture.set(cv2.CAP_PROP_POS_FRAMES, int(index))
        ok, frame = capture.read()
        if not ok:
            continue
        sampled += 1
        small = cv2.resize(frame, (160, 90), interpolation=cv2.INTER_AREA)
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        black_frames += int(float(gray.mean()) < 4.0)
        edges = cv2.Canny(gray, 70, 150)
        edge_densities.append(float(np.mean(edges > 0)))
        color_bins.append(
            float(
                np.unique(
                    (small.reshape(-1, 3) // 32).astype(np.uint8),
                    axis=0,
                ).shape[0]
            )
        )
        if previous is not None:
            motions.append(float(np.mean(cv2.absdiff(gray, previous))))
        previous = gray
    capture.release()
    return {
        "sampled_frames": sampled,
        "black_frame_ratio": black_frames / max(1, sampled),
        "mean_edge_density": float(np.mean(edge_densities)) if edge_densities else 0.0,
        "mean_temporal_motion": float(np.mean(motions)) if motions else 0.0,
        "mean_color_bins": float(np.mean(color_bins)) if color_bins else 0.0,
    }


def main() -> int:
    args = parse_args()
    video_path = args.video.resolve()
    if not video_path.is_file():
        raise FileNotFoundError(video_path)
    output_probe = probe(video_path)
    metrics = sample_metrics(video_path, args.samples)
    checks = {
        "decodable_video": bool(
            output_probe.get("has_video") and metrics["sampled_frames"] > 0
        ),
        "nonempty_file": output_probe.get("size", 0) > 1024,
        "black_frames_below_10_percent": metrics["black_frame_ratio"] < 0.10,
        "contains_temporal_change": metrics["mean_temporal_motion"] > 0.15,
    }
    source_probe = None
    if args.source:
        source_path = args.source.resolve()
        if not source_path.is_file():
            raise FileNotFoundError(source_path)
        source_probe = probe(source_path)
        tolerance = max(0.25, source_probe["duration"] * 0.005)
        checks["duration_matches_source"] = (
            abs(output_probe["duration"] - source_probe["duration"]) <= tolerance
        )
        if source_probe.get("has_audio") and not args.allow_no_audio:
            checks["audio_preserved"] = bool(output_probe.get("has_audio"))

    report = {
        "video": str(video_path),
        "source": str(args.source.resolve()) if args.source else None,
        "passed": all(checks.values()),
        "checks": checks,
        "output_probe": output_probe,
        "source_probe": source_probe,
        "sample_metrics": metrics,
    }
    if args.report:
        report_path = args.report.resolve()
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(
            json.dumps(report, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["passed"] else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (FileNotFoundError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(1)
