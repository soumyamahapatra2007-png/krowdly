from app.ai.counting import OccupancyCounter, crowd_level_for
from app.ai.types import LineSegment, TrackedPerson


def person(track_id: int, x: float, y: float, confidence: float = 0.9):
    return TrackedPerson(
        track_id=track_id,
        bbox=(x - 5, y - 10, x + 5, y + 10),
        confidence=confidence,
    )


def make_counter(initial_occupancy: int = 0) -> OccupancyCounter:
    return OccupancyCounter(
        entry_line=LineSegment(
            (0, 50), (200, 50), "entry", "entry", inside_side=1
        ),
        exit_line=LineSegment(
            (0, 100), (200, 100), "exit", "exit", inside_side=-1
        ),
        initial_occupancy=initial_occupancy,
    )


def test_entry_and_exit_lines_count_a_track_once():
    counter = make_counter()

    assert counter.update([person(7, 80, 40)]).occupancy == 0
    entry_update = counter.update([person(7, 80, 65)])
    assert entry_update.entry_events == 1
    assert entry_update.occupancy == 1

    # Movement around the inside area does not count the same track again.
    assert counter.update([person(7, 80, 70)]).occupancy == 1

    exit_update = counter.update([person(7, 80, 90)]).occupancy
    assert exit_update == 1
    exit_update = counter.update([person(7, 80, 110)])
    assert exit_update.exit_events == 1
    assert exit_update.occupancy == 0


def test_occupancy_never_becomes_negative_and_manual_correction_works():
    counter = make_counter()
    counter.update([person(1, 80, 90)])
    counter.update([person(1, 80, 110)])
    assert counter.occupancy == 0

    counter.apply_manual_correction(-10)
    assert counter.occupancy == 0
    counter.apply_manual_correction(4)
    assert counter.occupancy == 4
    counter.set_manual_occupancy(-3)
    assert counter.occupancy == 0


def test_confidence_and_crowd_level_are_derived_from_tracks():
    counter = make_counter()
    update = counter.update(
        [person(1, 20, 40, 0.8), person(2, 40, 40, 0.6)]
    )
    assert update.confidence_score == 0.7
    assert update.tracked_count == 2
    assert crowd_level_for(4, 10) == "Moderate"
    assert crowd_level_for(9, 10) == "Very Busy"


def test_initial_baseline_does_not_create_entry_events():
    counter = make_counter()

    initial_people = [person(1, 80, 70), person(2, 120, 80)]
    assert counter.initialize_from_people(initial_people) == 2
    assert counter.update(initial_people).occupancy == 2

    counter.update([person(1, 80, 70), person(2, 120, 80), person(3, 160, 40)])
    entry_update = counter.update(
        [person(1, 80, 70), person(2, 120, 80), person(3, 160, 65)]
    )
    assert entry_update.entry_events == 1
    assert entry_update.occupancy == 3

    exit_update = counter.update(
        [person(1, 80, 110), person(2, 120, 80), person(3, 160, 65)]
    )
    assert exit_update.exit_events == 1
    assert exit_update.occupancy == 2
