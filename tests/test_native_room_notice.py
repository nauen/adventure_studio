"""One native room message is not a line spoken by an invisible actor."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable
from examples.build_station import EXAMPLE, author_project

KIND = "Raummeldung anzeigen"


class NativeRoomNoticeTest(unittest.TestCase):
    def test_positioned_and_default_messages_round_trip_without_changing_speaker(self):
        with TemporaryDirectory() as work:
            story, started = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        edited = append_sequence_step(started, "Service", "StatusPanel", "Pull", KIND,
                                      None, None, None, None, 120, 76, subtitle="RELAY READY")
        edited = append_sequence_step(edited, "Service", "StatusPanel", "Close", KIND,
                                      None, None, None, None, subtitle="RELAY READY")
        actual_story, native = parse_studio_project(canonical_studio_project(story, edited))
        self.assertEqual(story, actual_story)
        positioned = sequence_step_fields(native, "Service|StatusPanel|Pull", 0)
        default = sequence_step_fields(native, "Service|StatusPanel|Close", 0)
        self.assertEqual(positioned[0], KIND)
        self.assertEqual(positioned[5:7], (120, 76))
        self.assertEqual(default[5:7], (None, None))
        self.assertEqual(positioned[-1], "RELAY READY")
        self.assertEqual(default[-1], "RELAY READY")

        doc = parse_document(native)
        service = next(room for room in doc.rooms if room.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(service), service.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes, service,
                                             doc.sound_assets, inventory_rooms=doc.rooms,
                                             music_assets=doc.music_assets)
        panel = source.split("object StatusPanel {", 1)[1].split("object Technician {", 1)[0]
        pull, close = [panel.split(f"case {verb}:", 1)[1].split("case ", 1)[0]
                       for verb in ("Pull", "Close")]
        self.assertRegex(pull, r"printBegin\(\);\s+printAt\(120,76\);")
        self.assertNotIn("printAt(", close)
        for block in (pull, close):
            self.assertRegex(block, r'print\("RELAY READY"\);\s+waitForMessage\(\);')
            for forbidden in ("actorSay(", "egoSay(", "printEnd(", "startSound("):
                self.assertNotIn(forbidden, block)
        self.assertIn('actorSay(SpeakerTechnician,"Wir muessen die Hauptleitung pruefen.");', source)

    def test_skip_resets_the_caption_slot_and_font_plan_includes_room_text(self):
        from adventure_studio.scumm_toolchain import _voice_charset
        with TemporaryDirectory() as work:
            folder = Path(work)
            _, started = parse_studio_project(author_project(EXAMPLE.read_text(), folder))
            edited = append_sequence_step(started, "Service", "StatusPanel", "Pull", KIND,
                                          None, None, None, None, 120, 76, subtitle="Tür bereit")
            edited = set_sequence_skippable(edited, "Service|StatusPanel|Pull", True)
            doc = parse_document(edited)
            # Rendering the CHAR itself belongs to the compiler run; this
            # checks the same glyph allocator can encode a room message.
            font = folder / "test-font.ttf"
            font.touch()
            with (patch.dict("os.environ", {"ADVENTURE_STUDIO_LATIN_FONT": str(font)}),
                  patch("adventure_studio.scumm_toolchain._tool", return_value=folder / "char"),
                  patch("adventure_studio.scumm_language_package.build_language_package")):
                glyphs = _voice_charset(doc, folder, folder)
            self.assertGreaterEqual(glyphs.byte_for("ü"), 128)
            service = next(room for room in doc.rooms if room.name == "Service")
            code = inject_interaction_sequences(scummc_room_source(service), service.name,
                                               doc.interaction_sequences, doc.actors, doc.costumes, service,
                                               doc.sound_assets, voice_charset=glyphs,
                                               inventory_rooms=doc.rooms, music_assets=doc.music_assets)
        case = code.split("object StatusPanel {", 1)[1].split("case Pull:", 1)[1].split("case ", 1)[0]
        normal, skipped = case.split("} override {", 1)
        self.assertIn(f'T\\x{glyphs.byte_for("ü"):02x}r bereit', normal)
        self.assertRegex(skipped, r"stopTalking\(\);\s+printBegin\(\);")
        self.assertNotIn("printAt(", skipped)
