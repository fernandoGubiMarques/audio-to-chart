#!/usr/bin/env python3

import argparse
import subprocess
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed

AUDIO_EXTENSIONS = {
    ".wav", ".mp3", ".flac", ".aac", ".ogg", ".m4a",
    ".wma", ".aiff", ".aif", ".opus"
}


def parse_args():
    parser = argparse.ArgumentParser(
        description="Recursively convert audio files to a target format and sample rate."
    )
    parser.add_argument(
        "--input-dir",
        required=True,
        type=Path,
        help="Root directory to scan for audio files"
    )
    parser.add_argument(
        "--output-format",
        default='ogg',
        help="Target audio format (e.g., wav, mp3, flac)"
    )
    parser.add_argument(
        "--sample-rate",
        default=48_000,
        type=int,
        help="Target sample rate (e.g., 16000, 44100)"
    )
    parser.add_argument(
        "--channels",
        choices=(1, 2),
        type=int,
        default=None,
        help="Target number of audio channels (1=mono, 2=stereo)"
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=None,
        help="Number of parallel workers (default: CPU count)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be converted without modifying files"
    )
    return parser.parse_args()


def is_audio_file(path: Path) -> bool:
    return path.suffix.lower() in AUDIO_EXTENSIONS


def probe_audio(path: Path):
    """
    Returns (sample_rate: int, channels: int)
    """
    cmd = [
        "ffprobe",
        "-v", "error",
        "-select_streams", "a:0",
        "-show_entries", "stream=sample_rate,channels",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]

    result = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=True
    )

    lines = result.stdout.strip().splitlines()
    sample_rate = int(lines[0])
    channels = int(lines[1])

    return sample_rate, channels


def convert_one(
    src: Path,
    target_ext: str,
    sample_rate: int,
    target_channels: int | None,
    dry_run: bool
):
    try:
        src_sr, src_ch = probe_audio(src)

        if (
            src.suffix.lower() == target_ext and
            src_sr == sample_rate and
            (target_channels is None or src_ch == target_channels)
        ):
            return f"SKIP (already compliant): {src}"

        dst = src.with_suffix(target_ext)

        if dry_run:
            return f"DRY-RUN: {src} -> {dst}"

        cmd = [
            "ffmpeg",
            "-y",
            "-i", str(src),
            "-ar", str(sample_rate),
        ]

        if target_channels is not None:
            cmd.extend(["-ac", str(target_channels)])

        cmd.append(str(dst))

        subprocess.run(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True
        )

        src.unlink()
        return f"OK: {src} -> {dst}"

    except subprocess.CalledProcessError:
        return f"ERROR (ffmpeg): {src}"
    except Exception as e:
        return f"ERROR: {src}: {e}"


def main():
    args = parse_args()

    if not args.input_dir.is_dir():
        print("ERROR: input-dir must be a directory", file=sys.stderr)
        sys.exit(1)

    target_ext = "." + args.output_format.lower().lstrip(".")

    files = [
        p for p in args.input_dir.rglob("*")
        if p.is_file() and is_audio_file(p)
    ]

    if not files:
        print("No audio files found.")
        return

    with ProcessPoolExecutor(max_workers=args.workers) as executor:
        futures = [
            executor.submit(
                convert_one,
                path,
                target_ext,
                args.sample_rate,
                args.channels,
                args.dry_run
            )
            for path in files
        ]

        for future in as_completed(futures):
            print(future.result())


if __name__ == "__main__":
    main()
