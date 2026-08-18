#!/usr/bin/env python3
"""Render a deterministic, temporally stable primitive-CGI video preview."""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create a stable 2.5D triangular primitive-CGI preview."
    )
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--metadata", type=Path)
    parser.add_argument("--width", type=int, default=480)
    parser.add_argument("--fps", type=float, default=12.0)
    parser.add_argument("--cell-size", type=int, default=18)
    parser.add_argument("--palette-levels", type=int, default=5)
    parser.add_argument("--depth-smoothing", type=float, default=0.82)
    parser.add_argument("--geometry-hold", type=int, default=2)
    parser.add_argument("--seed", type=int, default=731)
    parser.add_argument("--start", type=float, default=0.0)
    parser.add_argument("--duration", type=float)
    parser.add_argument("--max-frames", type=int)
    parser.add_argument("--no-audio", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def require_tool(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise RuntimeError(f"Required executable not found on PATH: {name}")
    return path


def probe(path: Path) -> dict:
    ffprobe = require_tool("ffprobe")
    command = [
        ffprobe,
        "-v",
        "error",
        "-show_entries",
        "format=duration:stream=index,codec_type,width,height,r_frame_rate",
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
        (stream for stream in data.get("streams", []) if stream.get("codec_type") == "video"),
        None,
    )
    if not video:
        raise RuntimeError("Input has no video stream.")
    return {
        "duration": float(data.get("format", {}).get("duration", 0.0)),
        "width": int(video.get("width", 0)),
        "height": int(video.get("height", 0)),
        "has_audio": any(
            stream.get("codec_type") == "audio" for stream in data.get("streams", [])
        ),
    }


def even(value: int) -> int:
    return value if value % 2 == 0 else value - 1


def make_grid(width: int, height: int, cell: int, seed: int) -> tuple[np.ndarray, list]:
    rng = np.random.default_rng(seed)
    columns = math.ceil(width / cell) + 2
    rows = math.ceil(height / cell) + 2
    points = np.zeros((rows, columns, 2), dtype=np.float32)
    for row in range(rows):
        for column in range(columns):
            x = (column - 1) * cell
            y = (row - 1) * cell
            if 0 < column < columns - 1:
                x += rng.uniform(-cell * 0.17, cell * 0.17)
            if 0 < row < rows - 1:
                y += rng.uniform(-cell * 0.17, cell * 0.17)
            points[row, column] = (x, y)

    triangles = []
    for row in range(rows - 1):
        for column in range(columns - 1):
            a = (row, column)
            b = (row, column + 1)
            c = (row + 1, column)
            d = (row + 1, column + 1)
            if (row + column) % 2:
                triangles.extend(((a, b, c), (b, d, c)))
            else:
                triangles.extend(((a, b, d), (a, d, c)))
    return points, triangles


def sample_depth(gray: np.ndarray, x: float, y: float) -> float:
    height, width = gray.shape
    px = min(width - 1, max(0, int(round(x))))
    py = min(height - 1, max(0, int(round(y))))
    return float(gray[py, px])


def deform_grid(
    base: np.ndarray,
    depth: np.ndarray,
    frame_number: int,
    cell: int,
) -> np.ndarray:
    points = base.copy()
    rows, columns, _ = points.shape
    for row in range(rows):
        for column in range(columns):
            x, y = base[row, column]
            z = sample_depth(depth, x, y) - 0.5
            phase = frame_number * 0.035 + row * 0.41 + column * 0.27
            points[row, column, 0] += z * cell * 0.42 + math.sin(phase) * cell * 0.025
            points[row, column, 1] -= z * cell * 0.30 + math.cos(phase * 0.7) * cell * 0.02
    return points


def triangle_color(
    frame: np.ndarray,
    polygon: np.ndarray,
    levels: int,
    light: np.ndarray,
) -> tuple[int, int, int]:
    center = polygon.mean(axis=0)
    height, width = frame.shape[:2]
    x = min(width - 1, max(0, int(round(center[0]))))
    y = min(height - 1, max(0, int(round(center[1]))))
    source = frame[y, x].astype(np.float32)

    e1 = polygon[1] - polygon[0]
    e2 = polygon[2] - polygon[0]
    signed_area = float(e1[0] * e2[1] - e1[1] * e2[0])
    normal = np.array(
        [e1[1] - e2[1], e2[0] - e1[0], max(1.0, abs(signed_area) / 180.0)],
        dtype=np.float32,
    )
    normal /= max(np.linalg.norm(normal), 1e-6)
    shade = 0.66 + 0.34 * max(0.0, float(np.dot(normal, light)))

    step = 255.0 / max(1, levels - 1)
    quantized = np.round(source / step) * step
    color = (quantized * 0.78 + source * 0.22) * shade

    checker = ((x // 48) + (y // 48)) % 3
    if checker == 1:
        color *= np.array([0.96, 1.02, 1.00], dtype=np.float32)
    elif checker == 2:
        color *= np.array([1.03, 0.98, 0.95], dtype=np.float32)
    return tuple(int(value) for value in np.clip(color, 0, 255))


def render_frame(
    frame: np.ndarray,
    base_grid: np.ndarray,
    triangles: list,
    previous_depth: np.ndarray | None,
    previous_gray: np.ndarray | None,
    frame_number: int,
    args: argparse.Namespace,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    gray = cv2.GaussianBlur(gray, (0, 0), 5.0)
    scene_delta = (
        float(np.mean(np.abs(gray - previous_gray))) if previous_gray is not None else 1.0
    )
    if previous_depth is None or scene_delta > 0.22:
        depth = gray
    else:
        alpha = min(0.98, max(0.0, args.depth_smoothing))
        depth = previous_depth * alpha + gray * (1.0 - alpha)

    geometry_frame = frame_number // max(1, args.geometry_hold)
    grid = deform_grid(base_grid, depth, geometry_frame, args.cell_size)
    output = np.zeros_like(frame)
    light = np.array([-0.28, -0.36, 0.89], dtype=np.float32)
    light /= np.linalg.norm(light)

    for triangle in triangles:
        polygon = np.array([grid[index] for index in triangle], dtype=np.float32)
        if (
            polygon[:, 0].max() < 0
            or polygon[:, 1].max() < 0
            or polygon[:, 0].min() >= frame.shape[1]
            or polygon[:, 1].min() >= frame.shape[0]
        ):
            continue
        color = triangle_color(frame, polygon, args.palette_levels, light)
        cv2.fillConvexPoly(output, np.round(polygon).astype(np.int32), color, cv2.LINE_AA)

    output = cv2.convertScaleAbs(output, alpha=1.04, beta=-2)
    return output, depth, gray


def mux_audio(video_path: Path, source: Path, output: Path, start: float, duration: float | None) -> None:
    ffmpeg = require_tool("ffmpeg")
    command = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(video_path)]
    if start > 0:
        command.extend(["-ss", f"{start:.6f}"])
    command.extend(["-i", str(source), "-map", "0:v:0", "-map", "1:a:0?"])
    command.extend(["-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest"])
    if duration is not None:
        command.extend(["-t", f"{duration:.6f}"])
    command.append(str(output))
    subprocess.run(command, check=True)


def main() -> int:
    args = parse_args()
    input_path = args.input.resolve()
    output_path = args.output.resolve()
    if not input_path.is_file():
        raise FileNotFoundError(input_path)
    if args.width < 64 or args.fps <= 0 or args.cell_size < 4:
        raise ValueError("width, fps, or cell size is outside a useful range")

    source = probe(input_path)
    target_width = even(args.width)
    target_height = even(round(target_width * source["height"] / source["width"]))
    available = max(0.0, source["duration"] - max(0.0, args.start))
    requested_duration = available if args.duration is None else min(available, args.duration)
    expected_frames = math.ceil(requested_duration * args.fps)
    if args.max_frames is not None:
        expected_frames = min(expected_frames, args.max_frames)

    metadata = {
        "mode": "procedural-preview",
        "input": str(input_path),
        "output": str(output_path),
        "start_seconds": args.start,
        "duration_seconds": requested_duration,
        "width": target_width,
        "height": target_height,
        "fps": args.fps,
        "expected_frames": expected_frames,
        "audio_requested": not args.no_audio,
        "limitations": [
            "2.5D screen-space triangular reconstruction; anatomy and rigs are not generatively rebuilt.",
            "Object-aware mesh clipping and identity-aware topology are not guaranteed.",
        ],
    }
    if args.dry_run:
        print(json.dumps(metadata, ensure_ascii=False, indent=2))
        return 0

    ffmpeg = require_tool("ffmpeg")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    capture = cv2.VideoCapture(str(input_path))
    capture.set(cv2.CAP_PROP_POS_MSEC, max(0.0, args.start) * 1000.0)
    source_fps = capture.get(cv2.CAP_PROP_FPS) or args.fps
    source_step = source_fps / args.fps
    base_grid, triangles = make_grid(target_width, target_height, args.cell_size, args.seed)

    with tempfile.TemporaryDirectory(prefix="niu-lai-preview-") as temporary:
        silent_path = Path(temporary) / "silent.mp4"
        encode = [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "bgr24",
            "-s",
            f"{target_width}x{target_height}",
            "-r",
            str(args.fps),
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "19",
            "-pix_fmt",
            "yuv420p",
            str(silent_path),
        ]
        process = subprocess.Popen(encode, stdin=subprocess.PIPE)
        previous_depth = None
        previous_gray = None
        frame_number = 0
        next_source_frame = 0.0
        read_number = 0
        try:
            while frame_number < expected_frames:
                ok, source_frame = capture.read()
                if not ok:
                    break
                if read_number + 1e-6 < next_source_frame:
                    read_number += 1
                    continue
                resized = cv2.resize(
                    source_frame,
                    (target_width, target_height),
                    interpolation=cv2.INTER_AREA,
                )
                rendered, previous_depth, previous_gray = render_frame(
                    resized,
                    base_grid,
                    triangles,
                    previous_depth,
                    previous_gray,
                    frame_number,
                    args,
                )
                assert process.stdin is not None
                process.stdin.write(rendered.tobytes())
                frame_number += 1
                next_source_frame += source_step
                read_number += 1
        finally:
            capture.release()
            if process.stdin:
                process.stdin.close()
            return_code = process.wait()
        if return_code != 0:
            raise RuntimeError(f"FFmpeg encoder failed with exit code {return_code}")
        if frame_number == 0:
            raise RuntimeError("No frames were rendered.")

        rendered_duration = frame_number / args.fps
        if not args.no_audio and source["has_audio"]:
            mux_audio(silent_path, input_path, output_path, args.start, rendered_duration)
        else:
            shutil.copy2(silent_path, output_path)

    metadata["rendered_frames"] = frame_number
    metadata["rendered_duration_seconds"] = frame_number / args.fps
    metadata["output_bytes"] = output_path.stat().st_size
    if args.metadata:
        metadata_path = args.metadata.resolve()
        metadata_path.parent.mkdir(parents=True, exist_ok=True)
        metadata_path.write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    print(json.dumps(metadata, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (FileNotFoundError, RuntimeError, ValueError, subprocess.CalledProcessError) as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(1)
