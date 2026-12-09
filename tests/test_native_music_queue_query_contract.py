"""Normal authoring contract for distinct v6 music queue observations."""
from importlib.util import find_spec
from unittest import TestCase, skipUnless

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.scumm_music_queue import CLEAR_MUSIC_QUEUE_KIND
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable
import test_native_queued_music as fixture

KEY = fixture.KEY
KIND = "Musikvormerkung als Spielwert speichern"
QUERIES = (
    ("Anzahl der Vormerkungen", "PendingCount", 0),
    ("Auslösendes Stück der ersten Vormerkung", "NextScore", 1),
    ("Marke der ersten Vormerkung", "NextMarker", 2),
)


class MusicQueueQueryContract(TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.NativeQueuedMusicContract.setUpClass()
        cls.raw = fixture.NativeQueuedMusicContract.raw

    def test_exact_native_answers_are_stored_instead_of_coercing_to_boolean(self):
        raw = self.raw
        for label, destination, _ in QUERIES:
            raw = append_sequence_step(raw, *KEY, KIND, label, None, "var:" + destination, None)
        raw = set_sequence_skippable(raw, "|".join(KEY), True)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        for i, (label, destination, _) in enumerate(QUERIES):
            self.assertEqual(sequence_step_fields(raw, "|".join(KEY), i)[:4],
                             (KIND, label, None, "var:" + destination))
        room = next(x for x in doc.rooms if x.name == KEY[0])
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes, room,
                                             inventory_rooms=doc.rooms, music_assets=doc.music_assets)
        case = source.split("case Pull:", 1)[1].split("case Push:", 1)[0]
        normal, override = case.split("} override {", 1)
        for text in (normal, override):
            after = 0
            for _, destination, opcode in QUERIES:
                command = text.index(f"imQueryQueue({opcode});", after)
                flush = text.index("soundKludge([-1]);", command)
                result = text.index(f"ASGameVar_{destination} = VAR_SOUNDRESULT;", flush)
                self.assertLess(command, flush)
                self.assertLess(flush, result)
                after = result

    def test_no_unknown_operation_can_fall_back_to_the_count(self):
        with self.assertRaisesRegex(ValueError, "Musikvormerkung|Musikabfrage"):
            append_sequence_step(self.raw, *KEY, KIND, "Nicht vorhanden", None, "var:PendingCount", None)

    def test_skip_replays_pending_cancellation_before_the_observation(self):
        raw = append_sequence_step(self.raw, *KEY, CLEAR_MUSIC_QUEUE_KIND, None, None, None, None)
        raw = append_sequence_step(raw, *KEY, KIND, QUERIES[0][0], None, "var:PendingCount", None)
        raw = set_sequence_skippable(raw, "|".join(KEY), True)
        doc = parse_document(raw)
        room = next(x for x in doc.rooms if x.name == KEY[0])
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes, room,
                                             inventory_rooms=doc.rooms, music_assets=doc.music_assets)
        case = source.split("case Pull:", 1)[1].split("case Push:", 1)[0]
        for branch in case.split("} override {", 1):
            self.assertLess(branch.index("imClearQueue()"), branch.index("imQueryQueue(0)"))
            self.assertEqual(branch.count("imQueryQueue(0)"), 1)

    @skipUnless(find_spec("gradio"), "Studio dependencies unavailable")
    def test_regular_form_has_three_information_choices_and_preserves_selection(self):
        from adventure_studio.studio_gradio import make_app

        app = make_app()
        ids = {x["props"].get("elem_id"): x["id"] for x in app.config["components"]}
        choice = QUERIES[2][0]
        raw = append_sequence_step(self.raw, *KEY, KIND, choice, None, "var:NextMarker", None)

        def as_form(name, *args):
            dep, = [d for d in app.config["dependencies"]
                    if getattr(app.fns[d["id"]].fn, "__name__", "") == name]
            fn = app.fns[dep["id"]].fn
            return dict(zip(dep["outputs"], fn(*args), strict=True))

        form = as_form("native_action_labels", KIND, raw, KEY[0])
        self.assertEqual(form[ids["native-action-actor"]]["label"], "Welche Vormerkungsinformation?")
        self.assertTrue(form[ids["native-action-target"]]["visible"])
        self.assertFalse(form[ids["native-action-amount"]]["visible"])
        form = as_form("native_step_update", raw, "|".join(KEY), 0)
        source = form[ids["native-action-actor"]]
        self.assertEqual(source["choices"], [(label, label) for label, _, _ in QUERIES])
        self.assertEqual(source["value"], choice)
        self.assertEqual(form[ids["native-action-target"]]["value"], "var:NextMarker")
