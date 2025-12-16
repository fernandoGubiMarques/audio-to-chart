from ..parse import MidiTokenizer
import numpy as np
from pathlib import Path

def song_to_array(tokenizer: MidiTokenizer, midi_path: str|Path) -> np.ndarray:

    tokens = tokenizer.parse(midi_path)
    vectors = [np.asarray((tokenizer.type_to_id[type], start, duration)) for (start, type, duration) in tokens]
    array = np.stack(vectors)

    return array.T