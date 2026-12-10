"""Recover editable sources from both proven SOUN containers without conversion."""
from struct import pack_into
import unittest
import importlib.util
from pathlib import Path

from adventure_studio.scumm_native_soun import (
    NativeSoundVariant, pack_native_soun, scummvm_sound_resource, unpack_linked_sound,
)
from test_scumm_native_soun import SMF, VOC_HEAD, VOC_DATA


class RecoverArchiveAudioTests(unittest.TestCase):
    def test_device_variants_return_their_byte_identical_original_files(self):
        plan = (NativeSoundVariant("adl", b"AdLib music"),
                NativeSoundVariant("rol", b"Roland music"),
                NativeSoundVariant("gmd", SMF),
                NativeSoundVariant("voc", VOC_HEAD + VOC_DATA),
                NativeSoundVariant("spk", b"PC Speaker data"))
        standalone = pack_native_soun(plan)
        linked = scummvm_sound_resource(standalone)
        self.assertNotEqual(linked, standalone)
        self.assertEqual(unpack_linked_sound(standalone), plan)
        self.assertEqual(unpack_linked_sound(linked), plan)

    def test_direct_midi_remains_separate_from_general_midi(self):
        plan = (NativeSoundVariant("midi", SMF),)
        standalone = pack_native_soun(plan)
        self.assertEqual(unpack_linked_sound(standalone), plan)
        self.assertEqual(unpack_linked_sound(scummvm_sound_resource(standalone)), plan)

    def test_device_label_does_not_override_a_standard_midi_payload(self):
        from adventure_studio.studio_export_inspection_controls import sound_source_type
        self.assertEqual(sound_source_type(NativeSoundVariant("adl", SMF)), ("AdLib (MIDI-Datei)", "mid"))
        self.assertEqual(sound_source_type(NativeSoundVariant("adl", b"native bytes")), ("AdLib", "adl"))
        self.assertEqual(sound_source_type(NativeSoundVariant("rol", b"MThd malformed")), ("Roland", "rol"))

    def test_foreign_or_invalid_payload_lengths_are_not_guessable_files(self):
        linked = scummvm_sound_resource(pack_native_soun((
            NativeSoundVariant("gmd", SMF), NativeSoundVariant("voc", VOC_HEAD + VOC_DATA))))
        invalid_device = bytearray(linked)
        pack_into(">I", invalid_device, 20, 2**31)
        invalid_audio = bytearray(linked)
        pack_into(">I", invalid_audio, linked.index(b"AUdt") + 4, len(VOC_DATA) + 1)
        for data in (linked[:-1], bytes(invalid_device), bytes(invalid_audio), b"SOUN"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                unpack_linked_sound(data)

    @unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
    def test_existing_inspector_selects_downloads_and_clears_audio_sources(self):
        import gradio as gr
        from adventure_studio.scumm_export_inspection import ExportResource
        from adventure_studio.studio_export_inspection_controls import build_export_inspection_controls

        plan = (NativeSoundVariant("gmd", SMF), NativeSoundVariant("voc", VOC_HEAD + VOC_DATA))
        known = ExportResource(3, "SOUN", 7, False, scummvm_sound_resource(pack_native_soun(plan)))
        unknown = ExportResource(3, "SOUN", 8, False, b"SOUN\0\0\0\x08")
        other = ExportResource(3, "COST", 2, False, b"COST\0\0\0\x08")
        with gr.Blocks() as app:
            build_export_inspection_controls(gr, gr.File())
        components = {item["props"].get("elem_id"): item["id"] for item in app.config["components"]}
        def binding(element, event):
            control = components[element]
            dep, = [dep for dep in app.config["dependencies"] if (control, event) in
                    [tuple(target) for target in dep["targets"]]]
            return app.fns[dep["id"]].fn

        select = binding("native-export-inspect-entry", "input")
        save = binding("native-export-sound-save", "click")
        original = binding("native-export-inspect-one", "click")
        rows = [known, unknown, other]
        self.assertEqual(select(rows, "3", "SOUN", known.key)[1]["choices"],
                         [("General MIDI", "gmd"), ("Creative Voice", "voc")])
        self.assertEqual(Path(save(rows, "3", "SOUN", known.key, "gmd")).read_bytes(), SMF)
        voc = Path(save(rows, "3", "SOUN", known.key, "voc"))
        self.assertEqual((voc.suffix, voc.read_bytes()), (".voc", VOC_HEAD + VOC_DATA))
        self.assertEqual(Path(original(rows, "3", "SOUN", known.key)).read_bytes(), known.data)
        self.assertFalse(select(rows, "3", "COST", other.key)[0]["visible"])
        self.assertIsNone(select(rows, "3", "COST", other.key)[-1])
        self.assertFalse(select(rows, "3", "SOUN", unknown.key)[2]["interactive"])
        self.assertEqual(Path(original(rows, "3", "SOUN", unknown.key)).read_bytes(), unknown.data)
        with self.assertRaisesRegex(gr.Error, "Tonquelle"):
            save(rows, "3", "COST", known.key, "voc")
