class SyncTrack:
    def __init__(
        self,
        resolution: int,
        bpm_changes: list[tuple[int, float]],
        time_signatures: list[tuple[int, tuple[int, int]]],
        max_tick: int,
    ):
        """
        :type resolution: int
        :param resolution: Number of ticks per quarter note

        :type bpm_changes: list[tuple[int, float]]
        :param bpm_changes: List of (tick, bpm) tuples

        :type time_signatures: list[tuple[int, tuple[int, int]]]
        :param time_signatures: List of (tick (numerator, denominator_exponent)) tuples

        :type max_tick: int
        :param max_tick: Total length of song in ticks
        """
        self.resolution = resolution
        self.max_tick = max_tick

        # Normalize & sort BPM changes
        bpm_map = dict(bpm_changes)
        if 0 not in bpm_map:
            bpm_map[0] = 120
        self.bpm_changes = sorted(bpm_map.items())

        # Normalize & sort Time Signatures
        ts_map = dict(time_signatures)
        if 0 not in ts_map:
            ts_map[0] = (4, 2)
        self.time_signatures = sorted(ts_map.items())

    def ticks_to_seconds(self, target_tick: int) -> float:
        """
        Converts a tick position to seconds.
        :param target_tick: int
        :return: float (seconds)
        """
        total_seconds = 0.0

        for i, (tick, bpm) in enumerate(self.bpm_changes):
            if tick >= target_tick:
                break

            # Determine end of this BPM segment
            if i + 1 < len(self.bpm_changes):
                next_tick = min(self.bpm_changes[i + 1][0], target_tick)
            else:
                next_tick = target_tick

            ticks_in_segment = next_tick - tick
            seconds_per_tick = 60.0 / (bpm * self.resolution)

            total_seconds += ticks_in_segment * seconds_per_tick

        return total_seconds
    
    def get_measures(self, unit: str = 's') -> list[tuple[int|float, ...]]:
        """
        Calculates the start positions and duration of all musical measures.
        
        :param unit: The unit of time ('s' for seconds, 'tick' for ticks). Defaults to 's'.
        :type unit: str
        :return: List of (start, duration).
        :rtype: list[tuple[int|float]]
        """

        measure_start_ticks = set()
        current_measure_start_tick = 0

        for i, (ts_tick, (numerator, denom_exp)) in enumerate(self.time_signatures):
            denominator = 2 ** denom_exp

            # Quarter notes per measure
            qns_per_measure = 4 * numerator / denominator

            ticks_per_measure = int(round(qns_per_measure * self.resolution))

            # Get next ts change
            if i + 1 < len(self.time_signatures):
                segment_end_tick = self.time_signatures[i+1][0]
                if segment_end_tick >= self.max_tick:
                    raise ValueError('TS changes outlive max_tick')
            else:
                segment_end_tick = self.max_tick
            
            # Forward current tick to start of current ts change.
            current_measure_start_tick = ts_tick

            # Keep adding new measure starts until we hit the end of the segment.
            while current_measure_start_tick < segment_end_tick:
                measure_start_ticks.add(current_measure_start_tick)
                current_measure_start_tick += ticks_per_measure
            
        # Sort set by time
        measure_start_ticks = sorted(list(measure_start_ticks))
        measure_end_ticks =  measure_start_ticks[1:] + [self.max_tick]

        # Convert and return
        if unit == 'tick':
            measure_duration_ticks = [
                j - i
                for i, j in zip(measure_start_ticks,measure_end_ticks)
            ]

            return list(zip(measure_start_ticks, measure_duration_ticks)) # type: ignore
        
        elif unit == 's':
            measure_start_s = [self.ticks_to_seconds(t) for t in measure_start_ticks]
            measure_end_s = [self.ticks_to_seconds(t) for t in measure_end_ticks]
            measure_duration_s = [j - i for i, j in zip(measure_start_s, measure_end_s)]

            return list(zip(measure_start_s, measure_duration_s)) # type: ignore
        
        raise ValueError(f'Invalid unit {unit}')
