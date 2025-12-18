#!/usr/bin/env python3

import argparse
import subprocess
import sys
import re
from pathlib import Path
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed


def parse_args():
    parser = argparse.ArgumentParser(
        description="Merge matching audio files into a single file per subdirectory."
    )
    parser.add_argument(
        "--input-dir",
        required=True,
        type=Path,
        help="Root directory to scan"
    )
    parser.add_argument(
        "--match",
        required=True,
        help="Regular expression to match filenames"
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Output filename to create in each subdirectory"
    )
    parser.add_argument(
        "--sample-rate",
        type=int,
        default=None,
        help="Target sample rate for merged output"
    )
    parser.add_argument(
        "--erase-source",
        action="store_true",
        help="Delete source files after successful merge"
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
        help="Show actions without modifying files"
    )
    return parser.parse_args()


def build_ffmpeg_command(sources, output_path, sample_rate):
    cmd = ["ffmpeg", "-y"]

    for src in sources:
        cmd.extend(["-i", str(src)])

    filter_complex = f"amix=inputs={len(sources)}:dropout_transition=0"
    cmd.extend(["-filter_complex", filter_complex])

    if sample_rate is not None:
        cmd.extend(["-ar", str(sample_rate)])

    cmd.append(str(output_path))
    return cmd


def merge_directory(
    directory: Path,
    files,
    output_name,
    sample_rate,
    erase_source,
    dry_run
):
    
    try:
        output_path = directory / output_name

        if output_path.exists():
            return f"SKIP (output exists): {output_path}"

        if len(files) < 2:
            return f"SKIP (only one match): {directory}"

        if dry_run:
            return f"DRY-RUN: merge {len(files)} files -> {output_path}"

        cmd = build_ffmpeg_command(
            sources=sorted(files),
            output_path=output_path,
            sample_rate=sample_rate
        )

        subprocess.run(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True
        )

        if erase_source:
            for f in files:
                f.unlink()

        return f"OK: merged {len(files)} files -> {output_path}"

    except subprocess.CalledProcessError:
        return f"ERROR (ffmpeg): {directory}"
    except Exception as e:
        return f"ERROR: {directory}: {e}"


def main():
    args = parse_args()

    if not args.input_dir.is_dir():
        print("ERROR: input-dir must be a directory", file=sys.stderr)
        sys.exit(1)

    pattern = re.compile(args.match)
    matches_by_dir = defaultdict(list)

    for path in args.input_dir.rglob("*"):
        if path.is_file() and pattern.match(path.name):
            matches_by_dir[path.parent].append(path)

    if not matches_by_dir:
        print("No matching files found.")
        return

    with ProcessPoolExecutor(max_workers=args.workers) as executor:
        futures = [
            executor.submit(
                merge_directory,
                directory,
                files,
                args.output,
                args.sample_rate,
                args.erase_source,
                args.dry_run
            )
            for directory, files in matches_by_dir.items()
        ]

        for future in as_completed(futures):
            print(future.result())


if __name__ == "__main__":
    main()
