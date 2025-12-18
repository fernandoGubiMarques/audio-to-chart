from ..parse import MidiTokenizer
import numpy as np
from pathlib import Path
import argparse
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed


def parse_args():
    parser = argparse.ArgumentParser(
        description="Create numpy tensor from notes.mid files."
    )
    parser.add_argument(
        "--input-dir",
        required=True,
        type=Path,
        help="Root directory to scan"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show actions without creating files"
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=None,
        help="Number of parallel workers (default: CPU count)"
    )
    return parser.parse_args()


def process_file(file: Path, dry_run: bool) -> str:
    
    if dry_run:
        return f"OK (dry-run): {file}"
    
    try:
        tokeninzer = MidiTokenizer()
        array = tokeninzer.parse(file)
        array_path = file.parent / "notes.npy"
        np.save(array_path, array, False)
        return f"OK: {file}"
    except Exception as e:
        return f"ERROR: {file}: {e}"

def main():
    args = parse_args()

    if not args.input_dir.is_dir():
        print("ERROR: input-dir must be a directory", file=sys.stderr)
        sys.exit(1)

    files = list(args.input_dir.rglob("notes.mid"))

    if not files:
        print("No notes.mid files found.")
    
    with ProcessPoolExecutor(args.workers) as executor:
        futures = [
            executor.submit(process_file, file, args.dry_run)
            for file in files
        ]

        for future in as_completed(futures):
            print(future.result())


if __name__ == "__main__":
    main()