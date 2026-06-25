#!/usr/bin/env python3
"""Append a still thumbnail image to the end of a video for YouTube Shorts frame selection."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}


def parse_args() -> argparse.Namespace:
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(
        description=(
            "Append a thumbnail image to the end of a video. "
            "Drop one video and one image into the input folder."
        )
    )
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=root / "input",
        help="Folder containing exactly one video and one image (default: ./input)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=root / "output",
        help="Folder where the output video is written (default: ./output)",
    )
    parser.add_argument(
        "--duration",
        type=float,
        default=0.3,
        help="How long the thumbnail stays on screen at the end, in seconds (default: 0.3)",
    )
    parser.add_argument(
        "--suffix",
        default="_with_thumbnail",
        help="Suffix added to the output filename (default: _with_thumbnail)",
    )
    return parser.parse_args()


def require_tool(name: str) -> None:
    if shutil.which(name) is None:
        raise RuntimeError(f"{name} was not found on PATH. Install ffmpeg and try again.")


def find_single_file(folder: Path, extensions: set[str], label: str) -> Path:
    matches = sorted(
        path
        for path in folder.iterdir()
        if path.is_file() and path.suffix.lower() in extensions
    )
    if not matches:
        raise FileNotFoundError(
            f"No {label} found in {folder}. "
            f"Supported extensions: {', '.join(sorted(extensions))}"
        )
    if len(matches) > 1:
        names = ", ".join(path.name for path in matches)
        raise ValueError(
            f"Expected one {label} in {folder}, found {len(matches)}: {names}"
        )
    return matches[0]


def run_command(command: list[str]) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        details = (result.stderr or result.stdout or "").strip()
        raise RuntimeError(f"Command failed: {' '.join(command)}\n{details}")
    return result


def probe_video(video_path: Path) -> dict[str, str | int]:
    command = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height,r_frame_rate,codec_name",
        "-of",
        "json",
        str(video_path),
    ]
    payload = json.loads(run_command(command).stdout)
    stream = payload["streams"][0]
    width = int(stream["width"])
    height = int(stream["height"])
    rate = stream["r_frame_rate"]
    num, den = rate.split("/")
    fps = round(int(num) / int(den))

    audio_rate = 96000
    audio_channels = 1
    audio_command = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "a:0",
        "-show_entries",
        "stream=sample_rate,channels",
        "-of",
        "json",
        str(video_path),
    ]
    audio_result = subprocess.run(
        audio_command,
        check=False,
        capture_output=True,
        text=True,
    )
    if audio_result.returncode == 0 and audio_result.stdout.strip():
        audio_payload = json.loads(audio_result.stdout)
        if audio_payload.get("streams"):
            audio_stream = audio_payload["streams"][0]
            audio_rate = int(audio_stream.get("sample_rate", audio_rate))
            audio_channels = int(audio_stream.get("channels", audio_channels))

    return {
        "width": width,
        "height": height,
        "fps": fps,
        "audio_rate": audio_rate,
        "audio_channels": audio_channels,
    }


def build_output_name(video_path: Path, suffix: str) -> str:
    return f"{video_path.stem}{suffix}{video_path.suffix.lower()}"


def append_thumbnail(
    video_path: Path,
    image_path: Path,
    output_path: Path,
    duration: float,
) -> None:
    if duration <= 0:
        raise ValueError("duration must be greater than 0")

    info = probe_video(video_path)
    width = int(info["width"])
    height = int(info["height"])
    fps = int(info["fps"])
    audio_rate = int(info["audio_rate"])
    audio_channels = int(info["audio_channels"])
    channel_layout = "mono" if audio_channels == 1 else "stereo"

    scale_filter = (
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps}"
    )
    filter_complex = (
        f"[1:v]{scale_filter}[thumb];"
        f"[0:v][thumb]concat=n=2:v=1:a=0[outv];"
        f"[0:a][2:a]concat=n=2:v=0:a=1[outa]"
    )

    command = [
        "ffmpeg",
        "-y",
        "-i",
        str(video_path),
        "-loop",
        "1",
        "-framerate",
        str(fps),
        "-t",
        str(duration),
        "-i",
        str(image_path),
        "-f",
        "lavfi",
        "-t",
        str(duration),
        "-i",
        f"anullsrc=channel_layout={channel_layout}:sample_rate={audio_rate}",
        "-filter_complex",
        filter_complex,
        "-map",
        "[outv]",
        "-map",
        "[outa]",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "18",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-movflags",
        "+faststart",
        str(output_path),
    ]
    run_command(command)


def main() -> int:
    args = parse_args()
    input_dir = args.input_dir.resolve()
    output_dir = args.output_dir.resolve()

    try:
        require_tool("ffmpeg")
        require_tool("ffprobe")

        if not input_dir.is_dir():
            raise FileNotFoundError(f"Input folder does not exist: {input_dir}")

        output_dir.mkdir(parents=True, exist_ok=True)

        video_path = find_single_file(input_dir, VIDEO_EXTENSIONS, "video")
        image_path = find_single_file(input_dir, IMAGE_EXTENSIONS, "image")
        output_path = output_dir / build_output_name(video_path, args.suffix)

        print(f"Video:   {video_path.name}")
        print(f"Image:   {image_path.name}")
        print(f"Output:  {output_path}")
        print(f"Duration: {args.duration}s thumbnail at end")

        append_thumbnail(video_path, image_path, output_path, args.duration)

        print("Done.")
        return 0
    except (FileNotFoundError, ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())