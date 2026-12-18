from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from adventure_studio.studio_cutscene_view import cutscene_tracks
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import sequence_choices, sequence_step_fields
from examples.build_station import EXAMPLE, author_project


class CutsceneViewTests(TestCase):
    def test_existing_station_selection_resolves_original_indices_and_gate_boundaries(self):
        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        selection, = (value for _, value in sequence_choices(raw)
                      if value.startswith("Airlock|EvacuationPanel|Push"))
        tracks = {x.label: x.cards for x in cutscene_tracks(raw, selection)}
        self.assertTrue({"Kamera", "Figuren", "Ton und Musik", "Ablauf"} <= set(tracks))
        cards = {card.timing.step_index: card for track in tracks.values() for card in track}
        self.assertEqual(sorted(cards), list(range(len(cards))))
        walk = cards[3]
        self.assertEqual(sequence_step_fields(raw, selection, walk.timing.step_index)[5:7], (504, 132))
        signal = cards[1]
        self.assertEqual((signal.timing.epoch, signal.timing.offset), (walk.timing.epoch, walk.timing.offset))
        arrival = cards[6]
        self.assertEqual((arrival.timing.duration, arrival.timing.waits_for), (None, "wait_actor"))
        self.assertTrue(arrival.label)
        self.assertEqual(cutscene_tracks(raw, "Airlock|EvacuationPanel|missing"), ())
