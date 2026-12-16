from struct import pack
import unittest

from adventure_studio.studio_midi_tracks import edit_midi_tracks, midi_playing_channels, midi_track_overview, read_midi


def midi(*tracks, kind=1, division=480):
    return (b"MThd\x00\x00\x00\x06" + pack(">HHH", kind, len(tracks), division)
            + b"".join(b"MTrk" + pack(">I", len(t)) + t for t in tracks))


EOT = b"\xff\x2f\x00"
TRACK_0 = b"\x81\x70\x90\x3c\x60\x78\x3c\x00\x00" + EOT
TRACK_1 = b"\x00\xff\x51\x03\x07\xa1\x20\x78\x91\x40\x60\x81\x70\x81\x40\x00\x3c" + EOT
TRACK_2 = b"\x05" + EOT


class MidiTrackPreparationTest(unittest.TestCase):
    def test_reads_running_status_and_source_ticks_without_editing(self):
        source = midi(TRACK_0, TRACK_1, TRACK_2)
        self.assertEqual(edit_midi_tracks(source), source)
        self.assertEqual(midi_track_overview(source), (
            {"index": 0, "events": 2, "channels": [1], "duration_ticks": 360},
            {"index": 1, "events": 3, "channels": [2], "duration_ticks": 420},
            {"index": 2, "events": 0, "channels": [], "duration_ticks": 5},
        ))

    def test_playing_channels_are_not_file_tracks_or_unused_programs(self):
        channel_nine = b"\x00\x99\x25\x60"
        unused_channel = b"\x00\xc2\x10\x00\x92\x30\x00"
        one_track = midi(TRACK_0[:-4] + channel_nine + unused_channel + b"\x00" + EOT, kind=0)
        self.assertEqual(midi_playing_channels(one_track), (0, 9))
        self.assertEqual(midi_playing_channels(midi(TRACK_0, TRACK_1, TRACK_0, TRACK_2)), (0, 1))
        self.assertEqual(midi_playing_channels(midi(TRACK_2, kind=0)), ())

    def test_merge_orders_later_target_initial_note_after_earlier_donor_events(self):
        source = midi(TRACK_0, TRACK_1, TRACK_2)
        out = read_midi(edit_midi_tracks(source, merge=(0, 1), strip=(2,), output_type=0))
        self.assertEqual((out.kind, out.division, len(out.tracks)), (0, 480, 1))
        events = out.tracks[0].events
        self.assertEqual([e.tick for e in events], [0, 120, 240, 360, 360, 420])
        self.assertEqual(events[3].message, b"\x90\x3c\x00")
        self.assertEqual(events[4].message, b"\x81\x40\x00")
        self.assertTrue(events[-1].end_of_track)

    def test_strip_keeps_every_byte_of_unselected_tracks_in_original_order(self):
        out = read_midi(edit_midi_tracks(midi(TRACK_0, TRACK_1, TRACK_2), strip=(1,)))
        self.assertEqual(tuple(t.payload for t in out.tracks), (TRACK_0, TRACK_2))

    def test_requires_consistent_native_structure(self):
        for source in (midi(b"\x00\x3c\x60\x00" + EOT),
                       midi(b"\x00\x90\xff\x60\x00" + EOT),
                       midi(b"\x80\x80\x80\x80\x00" + EOT),
                       midi(b"\x00" + EOT + b"\x00"),
                       midi(TRACK_0)[:-1]):
            with self.subTest(source=source), self.assertRaises(ValueError):
                read_midi(source)
        with self.assertRaisesRegex(ValueError, "gleichzeitig"):
            edit_midi_tracks(midi(TRACK_0, TRACK_1), merge=(0, 1), strip=(1,))
        with self.assertRaisesRegex(ValueError, "unabhängige"):
            edit_midi_tracks(midi(TRACK_0, TRACK_1, kind=2), merge=(0, 1))
        with self.assertRaisesRegex(ValueError, "genau eine Spur"):
            edit_midi_tracks(midi(TRACK_0, TRACK_1), output_type=0)


class StationCueContractTest(unittest.TestCase):
    def test_builds_authored_motion_free_tones_for_native_music_check(self):
        from studio_midi_track_fixture import NOTES, TICKS, station_track_source

        raw = station_track_source()
        expected = [(TICKS[key], note) for key, note in NOTES.items()]
        original = read_midi(raw)
        self.assertEqual(len(original.tracks), 3)
        notes = lambda tracks: [(e.tick, e.message[1]) for t in tracks for e in t.events
                                if e.message[0] >> 4 == 9]
        self.assertEqual(notes(original.tracks), expected)
        edited = read_midi(edit_midi_tracks(raw, merge=(0, 1), strip=(2,), output_type=0))
        self.assertEqual(notes(edited.tracks), expected[:2])
        tempos = [e for e in edited.tracks[0].events if e.message.startswith(b"\xff\x51")]
        self.assertEqual([(e.tick, e.message) for e in tempos], [(0, b"\xff\x51\x03\x07\xa1\x20")])


class MidiPreparedVariantTest(unittest.TestCase):
    def test_exact_variant_is_adoptable_only_for_the_reviewed_selection(self):
        from pathlib import Path
        from shutil import rmtree
        from tempfile import TemporaryDirectory
        from adventure_studio.studio_midi_tracks_controls import (
            checked_midi_for_import, inspect_midi_source, preview_midi_edit,
        )
        with TemporaryDirectory() as work:
            source = Path(work) / "music.mid"
            initial = midi(TRACK_0, TRACK_1, TRACK_2)
            source.write_bytes(initial)
            _, rows, event_report = inspect_midi_source(source)
            report, output, ticket = preview_midi_edit(source, ["2"], ["0", "1"], "0")
            try:
                self.assertIn("MIDI-Typ 0", report)
                self.assertEqual(len(rows), 3)
                self.assertIn("       240  90 3c 60", Path(event_report).read_text())
                self.assertEqual(checked_midi_for_import(source, ["2"], ["0", "1"], "0", ticket), output)
                with self.assertRaisesRegex(ValueError, "Spurauswahl"):
                    checked_midi_for_import(source, [], ["0", "1"], "0", ticket)
                Path(output).write_bytes(b"not the preview")
                with self.assertRaisesRegex(ValueError, "nicht mehr unverändert"):
                    checked_midi_for_import(source, ["2"], ["0", "1"], "0", ticket)
                self.assertEqual(source.read_bytes(), initial)
            finally:
                rmtree(Path(output).parent)
                rmtree(Path(event_report).parent)


class StationCuePcmTest(unittest.TestCase):
    def test_requires_both_markers_at_native_timing_and_rejects_removed_cue(self):
        from math import pi, sin
        from struct import pack
        from check_station_midi_prepared_audio import verify_edited_midi_markers
        from studio_midi_track_fixture import CAPTURE_HZ

        rate = 8000
        def pcm(include_removed=False, first_at=0.25, second_at=1.0):
            samples = bytearray()
            for index in range(rate * 3):
                now = index / rate
                angle = 2 * pi * now
                left = int(4000 * sin(CAPTURE_HZ["first"] * angle)) if first_at <= now < first_at+0.6 else 0
                right = int(4000 * sin(CAPTURE_HZ["second"] * angle)) if second_at <= now < second_at+0.6 else 0
                if include_removed and 1.75 <= now < 2.35:
                    left += int(4500 * sin(CAPTURE_HZ["removed"] * angle))
                samples.extend(pack("<hh", left, right))
            return bytes(samples)
        good = verify_edited_midi_markers(pcm(), rate)
        self.assertAlmostEqual(good["second"] - good["first"], 0.75)
        with self.assertRaisesRegex(AssertionError, "cues only"):
            verify_edited_midi_markers(pcm(include_removed=True), rate)
        with self.assertRaisesRegex(AssertionError, "between cues"):
            verify_edited_midi_markers(pcm(second_at=1.6), rate)
