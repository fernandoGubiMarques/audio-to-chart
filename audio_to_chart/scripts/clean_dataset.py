import argparse
from pathlib import Path
import sys
import re

def parse_args():
    parser = argparse.ArgumentParser(
        description="Remove all matching files."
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
        "--dry-run",
        action="store_true",
        help="Show actions without modifying files"
    )
    return parser.parse_args()


def main():
    args = parse_args()

    if not args.input_dir.is_dir():
        print("ERROR: input-dir must be a directory", file=sys.stderr)
        sys.exit(1)

    pattern = re.compile(args.match)
    matches: list[Path] = [path for path in args.input_dir.rglob("*") if path.is_file() and pattern.match(path.name)]

    if len(matches) == 0:
        print("No files found")
        sys.exit(0)
    
    for path in matches:
        print(f"OK: {path}")

        if args.dry_run:
            continue
        
        path.unlink()


if __name__ == "__main__":
    main()