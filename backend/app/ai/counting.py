from collections.abc import Iterable

from app.ai.types import CounterUpdate, LineSegment, TrackedPerson


def crowd_level_for(occupancy: int, capacity: int) -> str:
    if capacity <= 0:
        return "Unknown"

    percentage = occupancy / capacity
    if percentage <= 0.30:
        return "Low"
    if percentage <= 0.60:
        return "Moderate"
    if percentage <= 0.85:
        return "Busy"
    return "Very Busy"


class OccupancyCounter:
    """Count unique tracked people crossing configured entry/exit lines."""

    def __init__(
        self,
        entry_line: LineSegment,
        exit_line: LineSegment,
        initial_occupancy: int = 0,
        track_memory_frames: int = 90,
        minimum_track_age_frames: int = 2,
    ):
        if initial_occupancy < 0:
            raise ValueError("initial_occupancy cannot be negative")
        if track_memory_frames < 1:
            raise ValueError("track_memory_frames must be positive")
        if minimum_track_age_frames < 1:
            raise ValueError("minimum_track_age_frames must be positive")

        self.entry_line = entry_line
        self.exit_line = exit_line
        self.occupancy = initial_occupancy
        self.track_memory_frames = track_memory_frames
        self.minimum_track_age_frames = minimum_track_age_frames
        self._previous_sides: dict[tuple[str, int], int] = {}
        self._crossed: set[tuple[str, int]] = set()
        self._last_seen: dict[int, int] = {}
        self._track_age: dict[int, int] = {}
        self._frame_index = 0

    def is_inside(self, point: tuple[float, float]) -> bool:
        """Return whether a point is on the configured business side."""
        return all(
            (side := line.side_of(point)) == 0 or side == line.inside_side
            for line in (self.entry_line, self.exit_line)
        )

    def initialize_from_people(
        self,
        people: Iterable[TrackedPerson],
    ) -> int:
        """Seed occupancy from a calibrated set of tracked people.

        This deliberately does not create entry or exit events. It records the
        people visible at startup as the baseline, while remembering the side
        of every supplied track so later crossings can be counted normally.
        """
        people_by_track = {person.track_id: person for person in people}
        self.occupancy = sum(
            1
            for person in people_by_track.values()
            if self.is_inside(person.center)
        )
        self._previous_sides.clear()
        self._crossed.clear()
        self._last_seen.clear()
        self._track_age.clear()

        for person in people_by_track.values():
            self._last_seen[person.track_id] = self._frame_index
            self._track_age[person.track_id] = 0
            self._remember_sides(person)

        return self.occupancy

    def set_manual_occupancy(self, value: int) -> int:
        self.occupancy = max(0, value)
        return self.occupancy

    def apply_manual_correction(self, delta: int) -> int:
        self.occupancy = max(0, self.occupancy + delta)
        return self.occupancy

    def update(self, people: Iterable[TrackedPerson]) -> CounterUpdate:
        people_list = list(people)
        delta = 0
        entry_events = 0
        exit_events = 0

        for person in people_list:
            self._last_seen[person.track_id] = self._frame_index
            self._track_age[person.track_id] = (
                self._track_age.get(person.track_id, 0) + 1
            )
            for line in (self.entry_line, self.exit_line):
                key = (line.name, person.track_id)
                current_side = line.side_of(person.center)
                previous_side = self._previous_sides.get(key)

                if current_side == 0:
                    continue

                if (
                    previous_side in (-1, 1)
                    and previous_side != current_side
                    and key not in self._crossed
                ):
                    crossed_into_inside = (
                        previous_side == -line.inside_side
                        and current_side == line.inside_side
                    )
                    crossed_outside = (
                        previous_side == line.inside_side
                        and current_side == -line.inside_side
                    )

                    track_is_stable = (
                        self._track_age[person.track_id]
                        >= self.minimum_track_age_frames
                    )

                    if (
                        track_is_stable
                        and line.mode == "entry"
                        and crossed_into_inside
                    ):
                        delta += 1
                        entry_events += 1
                        self._crossed.add(key)
                    elif (
                        track_is_stable
                        and line.mode == "exit"
                        and crossed_outside
                    ):
                        delta -= 1
                        exit_events += 1
                        self._crossed.add(key)

                self._previous_sides[key] = current_side

        self.occupancy = max(0, self.occupancy + delta)
        self._forget_old_tracks()
        confidence = (
            sum(max(0.0, min(1.0, person.confidence)) for person in people_list)
            / len(people_list)
            if people_list
            else 0.0
        )
        self._frame_index += 1

        return CounterUpdate(
            occupancy=self.occupancy,
            delta=delta,
            confidence_score=round(confidence, 4),
            entry_events=entry_events,
            exit_events=exit_events,
            tracked_count=len(people_list),
        )

    def _remember_sides(self, person: TrackedPerson) -> None:
        for line in (self.entry_line, self.exit_line):
            side = line.side_of(person.center)
            if side != 0:
                self._previous_sides[(line.name, person.track_id)] = side

    def _forget_old_tracks(self) -> None:
        expired_ids = {
            track_id
            for track_id, last_seen in self._last_seen.items()
            if self._frame_index - last_seen > self.track_memory_frames
        }
        if not expired_ids:
            return

        self._last_seen = {
            track_id: last_seen
            for track_id, last_seen in self._last_seen.items()
            if track_id not in expired_ids
        }
        self._previous_sides = {
            key: side
            for key, side in self._previous_sides.items()
            if key[1] not in expired_ids
        }
        self._track_age = {
            track_id: age
            for track_id, age in self._track_age.items()
            if track_id not in expired_ids
        }
        self._crossed = {
            key for key in self._crossed if key[1] not in expired_ids
        }
