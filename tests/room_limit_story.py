"""Deterministic linear Story fixture for the actual native room boundary."""
from adventure_studio.story import Chapter, Puzzle, Scene, Story


def room_limit_story(count: int) -> Story:
    rooms = tuple(Scene(f"Room{i:03d}", "Intro", f"Room {i}", f"Explore room {i}")
                  for i in range(1, count + 1))
    puzzles = tuple(Puzzle(f"Pass{i:03d}", f"Continue {i}", before.id, (), after.id)
                    for i, (before, after) in enumerate(zip(rooms, rooms[1:]), 1))
    return Story(chapters=(Chapter("Intro", "Exploration", "Explore the rooms"),),
                 scenes=rooms, characters=(), items=(), puzzles=puzzles,
                 starting_scene_id=rooms[0].id, final_puzzle_id=puzzles[-1].id)
