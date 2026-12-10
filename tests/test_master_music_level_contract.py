from unittest import TestCase

from adventure_studio.scumm_music_master_level import (
    ReadMasterMusicLevelStep, SetMasterMusicLevelStep, master_music_commands,
)


class MasterMusicLevelContract(TestCase):
    def test_native_boundaries_and_flushed_stock_getter(self):
        resolve = lambda name: "ASGameVar_" + name
        self.assertEqual(master_music_commands(SetMasterMusicLevelStep(0), resolve),
                         ("imSetMasterVolume(0);", "soundKludge([-1]);"))
        self.assertEqual(master_music_commands(ReadMasterMusicLevelStep("Saved"), resolve),
                         ("imGetMasterVolume();", "soundKludge([-1]);", "ASGameVar_Saved = VAR_SOUNDRESULT;"))
        with self.assertRaises(ValueError):
            SetMasterMusicLevelStep(128)

    def test_dynamic_restoration_uses_existing_value_and_no_clamp(self):
        code = "\n".join(master_music_commands(SetMasterMusicLevelStep("Saved"),
                                               lambda value: "ASGameVar_" + value))
        self.assertIn("ASGameVar_Saved >= 0 && ASGameVar_Saved <= 127", code)
        self.assertIn("imSetMasterVolume(ASGameVar_Saved);", code)

    def test_existing_form_roundtrip_and_escape_preserve_read_write_order(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_music_master_level import MASTER_MUSIC_LEVEL_READ, MASTER_MUSIC_LEVEL_SET
        from adventure_studio.scumm_project import canonical_json, game_variable_names, parse_document
        from adventure_studio.studio_sequences import append_sequence_step, set_sequence_skippable
        from station_imuse_master_mix_author_fixture import PANEL, ROOM, source

        _, raw = source()
        for kind, selection, amount in ((MASTER_MUSIC_LEVEL_READ, "var:MixPrior", None),
                                         (MASTER_MUSIC_LEVEL_SET, "fixed", 0),
                                         (MASTER_MUSIC_LEVEL_SET, "var:MixPrior", None)):
            raw = append_sequence_step(raw, ROOM, PANEL, "Open", kind, None, None, selection, amount)
        raw = set_sequence_skippable(raw, f"{ROOM}|{PANEL}|Open", True)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        self.assertIn("MixPrior", game_variable_names(doc))
        [seq] = [row for row in doc.interaction_sequences
                 if (row.room, row.hotspot_id, row.verb) == (ROOM, PANEL, "Open")]
        self.assertEqual(seq.steps[-3:], (ReadMasterMusicLevelStep("MixPrior"),
                                          SetMasterMusicLevelStep(0),
                                          SetMasterMusicLevelStep("MixPrior")))
        room = next(item for item in doc.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, (seq,),
                                               doc.actors, doc.costumes, room, doc.sound_assets,
                                               inventory_rooms=doc.rooms, music_assets=doc.music_assets,
                                               state_lists=doc.state_lists, state_grids=doc.state_grids)
        normal, escape = emitted.split("case Open:", 1)[1].split("} override {", 1)
        for part in (normal, escape):
            read = part.index("imGetMasterVolume();")
            flushed = part.index("soundKludge([-1]);", read)
            saved = part.index("ASGameVar_MixPrior = VAR_SOUNDRESULT;", flushed)
            mute = part.index("imSetMasterVolume(0);", saved)
            self.assertGreater(part.index("imSetMasterVolume(ASGameVar_MixPrior);", mute), mute)
