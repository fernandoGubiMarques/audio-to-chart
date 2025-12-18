from itertools import combinations
import numpy as np
from collections import defaultdict
from pathlib import Path
from pretty_midi import PrettyMIDI, Instrument, Note
from mido import MidiFile


class MidiTokenizer:

    TRACK_NAME = "PART GUITAR"

    def __init__(self):
        self.notes_midi = list(range(96, 101))

        self.chord_midi = []
        for i in range(2, len(self.notes_midi) + 1):
            self.chord_midi += combinations(self.notes_midi, i)

        self.token_types = (
            ["<PAD>", "<SONG_START>", "<MEASURE_START>"]
            + [(n,) for n in self.notes_midi]
            + self.chord_midi
            + ["<SONG_END>"]
        )
        self.id_to_type = {i: t for i, t in enumerate(self.token_types)}
        self.type_to_id = {t: i for i, t in enumerate(self.token_types)}

    def parse(self, path: str | Path) -> np.ndarray:

        # midi = PrettyMIDI(MidiFile(path))
        midi = PrettyMIDI(mido_object=MidiFile(path, clip=True))
        track: Instrument = self._find_instrument_track(midi)
        events = self._find_note_events(track)
        events = self._join_chords(events)
        events += self._build_additional_tokens(midi)
        events = self._encode_tokens(events)
        events = sorted(events)
        return np.asarray(events).T

    def _encode_tokens(
        self, events: list[tuple[float, tuple[int, ...], float]]
    ) -> list[tuple[float, int, float]]:
        return [
            (start, self.type_to_id[token_type], duration)
            for (start, token_type, duration) in events
        ]

    def _join_chords(
        self, note_events: dict[tuple[float, float], list[int]]
    ) -> list[tuple[float, int | tuple[int, ...], float]]:
        return [
            (start, tuple(sorted(notes)), duration)
            for (start, duration), notes in note_events.items()
        ]

    def _find_note_events(
        self, track: Instrument
    ) -> dict[tuple[float, float], list[int]]:
        # key = (start, dur), val = list midi pitches
        note_dict = defaultdict(list)
        for note in track.notes:
            note: Note
            pitch = note.pitch
            if pitch not in self.notes_midi:
                continue

            start = round(note.start, 6).item()
            duration = round(note.end - note.start, 6).item()

            note_dict[(start, duration)].append(pitch)

        return note_dict

    def _find_instrument_track(self, midi: PrettyMIDI) -> Instrument:
        for track in midi.instruments:
            if hasattr(track, "name") and track.name == self.TRACK_NAME:
                return track
        raise ValueError(f"Track '{self.TRACK_NAME}' not found")

    def _build_additional_tokens(
        self, midi: PrettyMIDI
    ) -> list[tuple[float, str, float]]:
        tokens: list[tuple[float, str, float]] = []

        tokens.append((0.0, "<SONG_START>", 0.0))
        downbeats = midi.get_downbeats()
        song_end = midi.get_end_time()

        for i, start in enumerate(downbeats):
            if i + 1 < len(downbeats):
                duration = downbeats[i + 1] - start
            else:
                duration = song_end - start
            tokens.append((start.item(), "<MEASURE_START>", duration.item()))

        tokens.append((song_end, "<SONG_END>", 0.0))
        return tokens
