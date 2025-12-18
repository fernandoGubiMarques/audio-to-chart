from ..parse import MidiTokenizer
import numpy as np
from pathlib import Path
import argparse

def tokenize_midi(tokenizer: MidiTokenizer, midi_path: Path) -> np.ndarray:

    tokens = tokenizer.parse(midi_path)
    vectors = [np.asarray((tokenizer.type_to_id[type], start, duration)) for (start, type, duration) in tokens]
    array = np.stack(vectors)

    return array.T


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
    return parser.parse_args()


def main():
    args = parse_args()

    tokenizer = MidiTokenizer()

    for file in args.input_dir.rglob("notes.mid"):
        file: Path
        print(f"OK: {file}")

        if args.dry_run:
            continue

        try:
            array = tokenize_midi(tokenizer, file)
        except Exception:
            print(f"ERROR: {file}")
            continue
        
        array_path = file.parent / "notes.npy"

        np.save(array_path, array, False)


if __name__ == "__main__":
    main()