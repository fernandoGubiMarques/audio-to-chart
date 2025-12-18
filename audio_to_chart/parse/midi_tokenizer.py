from typing import Iterable, Sequence
from mido import MidiFile, MidiTrack
from .sync_track import SyncTrack
from itertools import combinations
import numpy as np
import math
from collections import defaultdict
from pathlib import Path

TS_Value = tuple[int, int]
BPM_Event = tuple[int, float]
TS_Event = tuple[int, TS_Value]

class MidiTokenizer:

    TRACK_NAME = 'PART GUITAR'

    def __init__(self):
        note_letters = ["G", "R", "Y", "B", "O"]
        notes_midi = list(range(96, 101))

        chord_letters = []
        for i in range(2, len(note_letters) + 1):
            chord_letters += [''.join(k) for k in combinations(note_letters, i)]

        note_types = [f"NOTE_{k}" for k in note_letters]
        chord_types = [f"CHORD_{k}" for k in chord_letters]
        self.types = ["PAD", "MEASURE_START"] + note_types + chord_types + ["SONG_START", "SONG_END"]
        
        self.id_to_type = {i: t for i, t in enumerate(self.types)}
        self.type_to_id = {t: i for i, t in enumerate(self.types)}

        self.midi_to_note_letter = {m: n for m, n in zip(notes_midi, note_letters)}

        chord_midi = []
        for i in range(2, len(note_letters) + 1):
            chord_midi += combinations(notes_midi, i)

        self.midi_to_chord_letters = {m: c for m, c in zip(chord_midi, chord_letters)}


    def parse(self, path: str|Path):

        midi = MidiFile(path, clip=True)
        sync_track: SyncTrack = self._build_sync_track(midi)
        track: MidiTrack = self._find_instrument_track(midi)
        events = self._find_note_events(track)
        events = self._join_chords(events)
        events = self._add_additional_tokens(events, sync_track)
        events = self._convert_to_seconds(events, sync_track)

        return  sorted(events)
    


    def _add_additional_tokens(self, events: list[tuple[int, str, int]], sync_track: SyncTrack) -> list[tuple[int, str, int]]:
        measure_tokens = [(start, 'MEASURE_START', duration) for start, duration in sync_track.get_measures('tick')]
        end_token = [(sync_track.max_tick, 'SONG_END', 0)]
        return events + measure_tokens + end_token # type: ignore


    def _convert_to_seconds(self, events: list[tuple[int, str, int]], sync_track: SyncTrack) -> list[tuple[float, str, float]]:
        converted = []
        for event in events:
            start, token_type, duration = event
            start_s = sync_track.ticks_to_seconds(start)
            end = start + duration
            end_s = sync_track.ticks_to_seconds(end)
            duration_s = end_s - start_s
            converted.append((start_s, token_type, duration_s))
        
        return converted
    
    
    def _join_chords(self, note_events: dict[int, list[tuple[int, int]]]) -> list[tuple[int, str, int]]:
        tokens_by_tick = []

        for tick, event_list in note_events.items():
            first_duration = event_list[0][1]
            is_chord = len(event_list) > 1 and all(e[1] == first_duration for e in event_list)
            
            if not is_chord:
                for note in event_list:
                    midi_code, duration = note
                    note_token = 'NOTE_' + self.midi_to_note_letter[midi_code]
                    tokens_by_tick.append((tick, note_token, duration))
                continue

            chord_notes = tuple(n[0] for n in event_list)
            chord_token = 'CHORD_' + self.midi_to_chord_letters[chord_notes]
            tokens_by_tick.append((tick, chord_token, first_duration))

        return tokens_by_tick
    
    
    def _find_note_events(self, track: MidiTrack) -> dict[int, list[tuple[int, int]]]:
        """Returns a dict where the key is the time in ticks and the value is a list of
        note events, represented by a tuple with the midi value and the duration in ticks"""

        active_notes = defaultdict(list) # key = note(midi), val = list of start times
        notes_by_tick = defaultdict(list) # key = tick, val = list of tuples
        current_tick = 0

        for msg in track:
            current_tick += msg.time

            if (msg.type == 'note_on') and (msg.note in self.midi_to_note_letter.keys()):
                active_notes[msg.note].append(current_tick)
            
            elif (msg.type == 'note_off') and (msg.note in self.midi_to_note_letter.keys()):
                start_tick = active_notes[msg.note].pop(0)
                duration = current_tick - start_tick
                notes_by_tick[start_tick].append((msg.note, duration))
        
        return notes_by_tick


    def _build_sync_track(self, midi: MidiFile) -> SyncTrack:
        bpm_events: list[BPM_Event] = []
        ts_events: list[TS_Event] = []
        max_ticks = 0
        
        us_per_min = 60_000_000

        for track in midi.tracks:
            current_tick = 0
            for msg in track:
                current_tick += msg.time

                if msg.type == 'set_tempo':
                    bpm = us_per_min / msg.tempo
                    bpm_events.append((current_tick, bpm))

                elif msg.type == 'time_signature':
                    ts_tuple = (msg.numerator, int(round(math.log2(msg.denominator))))
                    ts_events.append((current_tick, ts_tuple))

                elif msg.type == 'end_of_track':
                    max_ticks = max(max_ticks, current_tick)
        
        return SyncTrack(midi.ticks_per_beat, bpm_events, ts_events, max_ticks)
    

    def _find_instrument_track(self, midi: MidiFile) -> MidiTrack:
        for track in midi.tracks:
            if hasattr(track, 'name') and track.name == self.TRACK_NAME:
                return track
        raise ValueError(f"Track '{self.TRACK_NAME}' not found")
