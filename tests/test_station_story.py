"""ST01: author the actual station game, not a separate geometry fixture."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_actor_talk_bindings, inject_interaction_sequences
from adventure_studio.scumm_project import (
    ObjectStateStep, SetGameVariableStep, SoundEffectStep, WalkActorStep, export_document, parse_document,
)
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project


class StationStoryTests(unittest.TestCase):
    def test_alarm_starts_independent_masked_walks_without_waiting_and_allows_acknowledgement(self):
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            saved = author_project(EXAMPLE.read_text(encoding="utf-8"), directory)
            story, native = parse_studio_project(saved)
            composed = compose_story_project(story, native)
            self.assertEqual(canonical_studio_project(story, composed), saved)
            document = parse_document(composed)
            self.assertEqual([r.name for r in document.rooms], ["Control", "Service", "Reactor", "Airlock"])
            self.assertTrue(all(r.authored_background for r in document.rooms))
            service = next(r for r in document.rooms if r.name == "Service")
            self.assertEqual((service.geometry.room_width, service.geometry.room_height), (320, 200))
            # Adjacent physical controls permit acknowledgement before the
            # two independently scheduled walks finish, even with Ego's
            # ordinary native approach before Push.
            alarm_panel = next(h for h in service.hotspots if h.id == "AlarmPanel")
            status_panel = next(h for h in service.hotspots if h.id == "StatusPanel")
            self.assertEqual((alarm_panel.x, alarm_panel.y, alarm_panel.width), (40, 40, 16))
            self.assertEqual((status_panel.x, status_panel.y, status_panel.width), (56, 40, 16))
            # The linked Story editor must own this position, not a second
            # native override that makes a subsequent author edit impossible.
            from adventure_studio.studio_service import accept_proposal, item_position
            from adventure_studio.studio_gradio import prepare_native_story_position
            self.assertEqual(item_position(story, "StatusPanel"), (56, 40))
            proposal = prepare_native_story_position(story, composed, "Service",
                                                     "StatusPanel", 72, 40)
            edited_story = accept_proposal(story, proposal)
            edited_save = canonical_studio_project(edited_story, composed)
            reopened_story, reopened_native = parse_studio_project(edited_save)
            self.assertEqual(item_position(reopened_story, "StatusPanel"), (72, 40))
            reopened = parse_document(compose_story_project(reopened_story, reopened_native))
            from dataclasses import replace
            expected_service = replace(service, hotspots=tuple(
                replace(h, x=72, y=40) if h.id == "StatusPanel" else h
                for h in service.hotspots))
            self.assertEqual(reopened, replace(document, rooms=tuple(
                expected_service if r.name == "Service" else r for r in document.rooms)))
            actors = {a.id: a for a in document.actors if a.room == "Service"}
            self.assertEqual(set(actors), {"SpeakerTechnician", "SpeakerRobot"})
            self.assertNotEqual(actors["SpeakerTechnician"].costume, actors["SpeakerRobot"].costume)
            self.assertEqual([(a.x, a.y, a.initial_zclip) for a in
                              (actors["SpeakerTechnician"], actors["SpeakerRobot"])],
                             [(32, 85, 1), (288, 135, 1)])
            self.assertEqual(len(service.zplanes), 1)
            self.assertEqual([box.mask for box in service.walkboxes], [1])
            mask = service.zplanes[0].pixels
            for y in (54, 84, 104, 134):
                self.assertEqual(mask[y * 320 + 160], 1)
                self.assertEqual(mask[y * 320 + 96], 0)
            alarm = next(s for s in document.interaction_sequences
                         if (s.room, s.hotspot_id, s.verb) == ("Service", "AlarmPanel", "Push"))
            self.assertEqual((alarm.condition_variable, alarm.condition_state), ("Alarm", 0))
            self.assertEqual(alarm.steps, (
                SetGameVariableStep("Alarm", 1), ObjectStateStep("AlarmPanel", 0),
                SoundEffectStep("StationSiren", "start"),
                WalkActorStep("SpeakerTechnician", 264, 85),
                WalkActorStep("SpeakerRobot", 56, 135),
            ))
            acknowledgement = next(s for s in document.interaction_sequences
                         if (s.room, s.hotspot_id, s.verb) == ("Service", "StatusPanel", "Push"))
            self.assertEqual((acknowledgement.condition_variable, acknowledgement.condition_state),
                             ("Alarm", 1))
            self.assertEqual(acknowledgement.steps,
                             (SetGameVariableStep("AlarmAcknowledged", 1), ObjectStateStep("StatusPanel", 0)))
            source = inject_actor_talk_bindings(scummc_room_source(service), "Service", document.actors)
            source = inject_interaction_sequences(source, service.name, document.interaction_sequences,
                                                  document.actors, document.costumes, service,
                                                  document.sound_assets)
            alarm_code = source.split("object AlarmPanel {", 1)[1].split("    object ", 1)[0]
            actions = ("if(ASGameVar_Alarm != 0) return;", "ASGameVar_Alarm = 1;",
                       "setObjectState(AlarmPanel,0);", "startSound(StationSiren);",
                       "walkActorTo(SpeakerTechnician, 264, 85);",
                       "walkActorTo(SpeakerRobot, 56, 135);")
            positions = [alarm_code.index(action) for action in actions]
            self.assertEqual(positions, sorted(positions))
            self.assertNotIn("waitForActor", alarm_code)
            self.assertNotIn("delaySeconds", alarm_code)
            status = source.split("object StatusPanel {", 1)[1].split("    object ", 1)[0]
            self.assertIn("if(ASGameVar_Alarm != 1) return;", status)
            self.assertIn("ASGameVar_AlarmAcknowledged = 1;", status)
            self.assertIn("setObjectState(StatusPanel,0);", status)
            self.assertEqual({(s.id, s.room) for s in document.sound_assets},
                             {("StationSiren", "Service"), ("EvacuationSignal", "Airlock")})
            export_document(document, directory / "resources")
            self.assertTrue((directory / "resources" / "ServiceZ01.bmp").is_file())
            self.assertTrue((directory / "resources" / "Service.box").is_file())
            self.assertEqual((directory / "resources" / "StationSiren.voc").read_bytes(),
                             (directory / "station-siren.voc").read_bytes())

    def test_station_ending_caption_uses_authored_npc_palette_and_excludes_launch_marker(self):
        from PIL import Image, ImageDraw
        from types import SimpleNamespace
        from adventure_studio.scumm_station_probe import station_ending_caption_ink

        # Actual Airlock palette index 15 from run 46963693236.
        room = SimpleNamespace(palette=((0, 0, 0),) * 15 + ((117, 130, 149),))
        with TemporaryDirectory() as directory:
            frame = Path(directory) / "caption.png"
            image = Image.new("RGB", (1024, 768), (90, 88, 106))
            draw = ImageDraw.Draw(image)
            draw.rectangle((490, 250, 500, 260), fill=(115, 129, 148))
            image.save(frame)
            baseline = station_ending_caption_ink(frame, room, set())
            # Genuine changed glyph ink extends below the old Y344 crop.
            draw.rectangle((520, 350, 559, 353), fill=(115, 129, 148))
            draw.rectangle((752, 280, 783, 311), fill=(115, 129, 148))
            draw.rectangle((500, 400, 559, 420), fill=(115, 129, 148))
            draw.rectangle((600, 270, 619, 279), fill=(0, 0, 0))
            image.save(frame)
            self.assertEqual(station_ending_caption_ink(frame, room, baseline),
                             {(x, y) for x in range(520, 560) for y in range(350, 354)})

    def test_launch_marker_requires_visible_majority_and_proven_caption_occlusion(self):
        from PIL import Image, ImageDraw
        from adventure_studio.scumm_station_probe import (
            launch_marker_observation, launch_marker_visible, LAUNCH_REGION,
        )

        # Geometry of the real 46968475873 launch-consequence frame 013:
        # M = revealed launch artwork, g = glyph, s = outline, E = Ego.
        rows = (
            "EEEEMMMMMMMMMMMM",
            "EEEMMMMMMMMMMMMM",
            "MMMMMMMMMMMMMMMM",
            "MMMMMMMMMMMMMMMM",
            "MMMMMMMMMMMMMMMM",
            "MMMMMMMMMMMMMMMM",
            "sMMsssssssssMsss",
            "sMMsgssgssgsMsgg",
            "ssssgssgssgsMsgg",
            "gggggssgssgsMsgs",
            "ggggsssgssgsMsgs",
            "ggggsMsgsggsMsgs",
            "gssgsMsggggsMsgs",
            "sssssMssssssMsss",
            "MMMMMMMMMMMMMMMM",
            "MMMMMMMMMMMMMMMM",
        )
        image = Image.new("RGB", (1024, 768), (90, 88, 106))
        draw = ImageDraw.Draw(image)
        colors = {"M": (205, 52, 213), "g": (115, 129, 148),
                  "s": (65, 129, 189), "E": (238, 28, 49)}
        left, top, right, bottom = LAUNCH_REGION
        glyphs = set()
        for row, values in enumerate(rows):
            for col, value in enumerate(values):
                x, y = left + 2 * col, top + 2 * row
                draw.rectangle((x, y, x + 1, y + 1), fill=colors[value])
                if value == "g":
                    glyphs.update((x + dx, y + dy) for dx in range(2) for dy in range(2))
        # A continuing glyph at the edge can account for its local outline.
        glyphs.update((x, y) for x in range(left - 2, left)
                      for y in range(top + 12, top + 28))
        result = launch_marker_observation(image, glyphs, (70, 130, 190))
        self.assertEqual(result["launched"], 544)
        self.assertEqual(result["launched_component"], 544)
        self.assertTrue(launch_marker_visible(result))
        self.assertFalse(launch_marker_visible(
            launch_marker_observation(image, set(), (70, 130, 190))))
        # Unrelated blue/gray patches cannot be counted without new glyphs.
        self.assertFalse(launch_marker_visible(
            launch_marker_observation(image, {(left - 20, top)}, (70, 130, 190))))
        draw.rectangle((left + 12, top + 4, left + 15, top + 7), fill=(57, 222, 90))
        self.assertFalse(launch_marker_visible(
            launch_marker_observation(image, glyphs, (70, 130, 190))))
        draw.rectangle((left, top, right - 1, bottom - 1), fill=(205, 52, 213))
        self.assertTrue(launch_marker_visible(
            launch_marker_observation(image, set(), (70, 130, 190))))
        # No amount of nearby caption evidence replaces a visible majority.
        draw.rectangle((left, top, right - 1, bottom - 1), fill=(115, 129, 148))
        self.assertFalse(launch_marker_visible(launch_marker_observation(
            image, {(x, y) for x in range(left, right) for y in range(top, bottom)},
            (70, 130, 190))))

    def test_fast_color_measure_preserves_exact_pixel_count_and_center(self):
        from PIL import Image, ImageDraw
        from adventure_studio.scumm_station_probe import _measure
        image = Image.new("RGB", (1024, 768), (82, 105, 123))
        draw = ImageDraw.Draw(image)
        draw.rectangle((748, 412, 787, 443), fill=(82, 194, 222))
        draw.point((304, 414), fill=(82, 194, 222))
        self.assertEqual(_measure(image, (192, 400, 832, 454), (85, 195, 220)),
                         (1281, 176.75))
        self.assertEqual(_measure(image, (192, 184, 832, 230), (85, 195, 220)),
                         (0, None))

    def test_alarm_panel_state_requires_exposed_indicator_and_removed_cover(self):
        from adventure_studio.scumm_station_probe import panel_active
        # Real screenshot had 644 red pixels and no green cover; Ego
        # obscured the remaining part of the 32x32 indicator.
        frame = {"panels": {"alarm": 644}, "panel_covers": {"alarm": 0}}
        self.assertTrue(panel_active(frame, "alarm"))
        self.assertFalse(panel_active({"panels": {"alarm": 644},
                                      "panel_covers": {"alarm": 100}}, "alarm"))
        self.assertFalse(panel_active({"panels": {"alarm": 8},
                                      "panel_covers": {"alarm": 0}}, "alarm"))

    def test_cooling_state_requires_exposed_indicator_and_removed_cover(self):
        from adventure_studio.scumm_station_probe import repair_state

        # Measured in the actual 46657196579 cooling-active frame:
        # Ego/cursor obscure part of the 32x32 cooling indicator.
        frame = {"room_pixel": (49, 84, 74),
                 "repair": {"open": 240, "closed": 0,
                            "cooling_on": 696, "cooling_cover": 0}}
        self.assertTrue(repair_state(frame, powered=True, cooled=True))
        self.assertFalse(repair_state(frame, powered=True, cooled=False))
        for changes in ({"cooling_on": 511}, {"cooling_cover": 100},
                        {"open": 0}, {"closed": 100}):
            with self.subTest(changes=changes):
                self.assertFalse(repair_state(
                    {**frame, "repair": {**frame["repair"], **changes}},
                    powered=True, cooled=True))
        self.assertFalse(repair_state({**frame, "room_pixel": (80, 105, 125)},
                                      powered=True, cooled=True))
        before = {**frame, "repair": {"open": 220, "closed": 0,
                                      "cooling_on": 0, "cooling_cover": 784}}
        self.assertTrue(repair_state(before, powered=True, cooled=False))
        self.assertFalse(repair_state(before, powered=True, cooled=True))

    def test_motion_probe_rejects_serial_walks_mask_leaks_and_late_acknowledgement(self):
        from copy import deepcopy
        from adventure_studio.scumm_station_probe import verify_motion

        # Synthetic observations exercise only the evaluator; they do not
        # substitute for the real ScummVM evidence from the daily replay.
        def frame(tech, robot, ack=False):
            return {"actors": {"technician": (1000, tech) if tech is not None else (0, None),
                               "robot": (1000, robot) if robot is not None else (0, None)},
                    "panels": {"status": 1024 if ack else 0},
                    "panel_covers": {"status": 0 if ack else 784}, "bulkhead": [500, 500],
                    "masked_ink": {"technician": 0, "robot": 0}}

        trace = [frame(32, 288), frame(64, 256), frame(None, None, True),
                 frame(220, 100, True), frame(264, 56, True)]
        evidence = verify_motion(trace, 2)
        self.assertTrue(evidence["native_walks_overlapped"])
        self.assertEqual(evidence["native_player_input_during_actor_motion"], ["technician", "robot"])
        for invalid, index in (
                (trace, 4),
                ([frame(32, 288), frame(64, 288), frame(None, 288, True),
                  frame(220, 288, True), frame(264, 288, True), frame(264, 256, True),
                  frame(264, None, True), frame(264, 100, True), frame(264, 56, True)], 2),
        ):
            with self.assertRaises(ValueError):
                verify_motion(invalid, index)
        leaked = deepcopy(trace)
        leaked[2]["masked_ink"]["robot"] = 120
        with self.assertRaises(ValueError):
            verify_motion(leaked, 2)
        missing = deepcopy(trace)
        missing[2]["bulkhead"] = [0, 0]
        with self.assertRaises(ValueError):
            verify_motion(missing, 2)


    def test_repair_requires_relay_and_tool_and_coolant_is_guarded_before_consumption(self):
        from adventure_studio.studio_sequences import set_sequence_condition

        with TemporaryDirectory() as temporary:
            saved = author_project(EXAMPLE.read_text(encoding="utf-8"), Path(temporary))
        story, native = parse_studio_project(saved)
        composed = compose_story_project(story, native)
        self.assertEqual(canonical_studio_project(story, composed), saved)
        document = parse_document(composed)
        rooms = {r.name: r for r in document.rooms}
        for item, origin in (("Tool", "Control"), ("Relay", "Service"), ("Coolant", "Reactor")):
            self.assertEqual([r.name for r in document.rooms for h in r.hotspots
                              if h.id == item and h.pickup], [origin])
        reactor = rooms["Reactor"]
        repair = next(r for r in reactor.use_rules if r.target_id == "DoorLocalRepairPower")
        self.assertEqual((repair.item_id, repair.requires_inventory, repair.consume_item, repair.open_target),
                         ("Service::Relay", ("Control::Tool",), True, True))
        cooling = next(r for r in reactor.use_rules if r.target_id == "CoolingPanel")
        self.assertEqual((cooling.item_id, cooling.consume_item), ("Coolant", True))
        sequence = next(s for s in document.interaction_sequences if s.hotspot_id == "CoolingPanel")
        self.assertEqual((sequence.condition_variable, sequence.condition_state), ("MainPower", 1))
        self.assertEqual(sequence.steps, (SetGameVariableStep("Cooling", 1), ObjectStateStep("CoolingPanel", 0)))
        source = inject_interaction_sequences(scummc_room_source(reactor), reactor.name,
                                              document.interaction_sequences, document.actors,
                                              document.costumes, reactor)
        repair_code = source.split("object DoorLocalRepairPower {", 1)[1].split("    object ", 1)[0]
        self.assertIn("if(objB == Service::Relay && getObjectOwner(Service::Relay) == VAR_EGO && getObjectOwner(Control::Tool) == VAR_EGO)", repair_code)
        self.assertIn("setObjectOwner(Service::Relay, 0);", repair_code)
        self.assertNotIn("setObjectOwner(Control::Tool", repair_code)
        self.assertIn("ASGameVar_MainPower = 1;", repair_code)
        cooling_code = source.split("object CoolingPanel {", 1)[1].split("    object ", 1)[0]
        guard = cooling_code.index("if(!(ASGameVar_MainPower == 1)) return;")
        ownership = cooling_code.index("if(objB == Coolant && getObjectOwner(Coolant) == VAR_EGO)")
        speech = cooling_code.index("egoSay(", ownership)
        consumption = cooling_code.index("setObjectOwner(Coolant, 0);")
        power = cooling_code.index("ASGameVar_Cooling = 1;")
        self.assertTrue(guard < ownership < speech < consumption < power)
        self.assertEqual(cooling_code.count("case Use:"), 1)
        # Guard removal and editing are regular persisted Studio operations.
        identity = "Reactor|CoolingPanel|Use|var:MainPower|1"
        cleared = set_sequence_condition(composed, identity, None, None)
        cleared_source = inject_interaction_sequences(scummc_room_source(reactor), reactor.name,
                        parse_document(cleared).interaction_sequences, document.actors, document.costumes, reactor)
        self.assertNotIn("if(!(ASGameVar_MainPower == 1)) return;", cleared_source)
        with self.assertRaises(ValueError):
            set_sequence_condition(composed, identity, "Missing", 2)
        combined = set_sequence_condition(composed, identity, "var:MainPower", 1,
                                          second_target="DoorLocalRepairPower", second_value=2, join="and")
        combined_document = parse_document(combined)
        combined_source = inject_interaction_sequences(scummc_room_source(reactor), reactor.name,
                            combined_document.interaction_sequences, document.actors, document.costumes, reactor)
        combined_code = combined_source.split("object CoolingPanel {", 1)[1].split("    object ", 1)[0]
        self.assertIn("if(!((ASGameVar_MainPower == 1) && (getObjectState(DoorLocalRepairPower) == 2))) return;", combined_code)
        self.assertLess(combined_code.index("if(!("), combined_code.index("setObjectOwner(Coolant, 0);"))
        from adventure_studio.studio_sequences import duplicate_sequence_variant
        # A second branch is valid only if it cannot match alongside MainPower == 1.
        with self.assertRaisesRegex(ValueError, "overlapping conditions"):
            duplicate_sequence_variant(composed, identity, "var:MainPower", 1, operator=">=")


    def test_native_timed_window_has_retry_and_success_without_blocking_verb(self):
        from dataclasses import replace
        from adventure_studio.scumm_project import TimedObjectStateStep, canonical_json
        from adventure_studio.studio_sequences import sequence_step_fields, replace_sequence_step
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences

        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            saved = author_project(EXAMPLE.read_text(encoding="utf-8"), directory)
            story, native = parse_studio_project(saved)
            composed = compose_story_project(story, native)
            self.assertEqual(canonical_studio_project(story, composed), saved)
            document = parse_document(composed)
            airlock = next(r for r in document.rooms if r.name == "Airlock")
            window = next(h for h in airlock.hotspots if h.id == "WindowPanel")
            self.assertIsNotNone(window.open_sprite_pixels)
            self.assertEqual(airlock.palette[window.open_sprite_pixels[0]], (240, 160, 35))
            self.assertEqual(airlock.palette[airlock.pixels[window.y * airlock.geometry.room_width + window.x]], (235, 30, 55))
            export_document(document, directory / "resources")
            self.assertTrue((directory / "resources" / "WindowPanelOpen.bmp").is_file())
            timer = next(s for s in document.interaction_sequences if s.hotspot_id == "WindowPanel")
            self.assertEqual((timer.condition_variable, timer.condition_state), ("AirlockOpened", 0))
            self.assertEqual(timer.steps, (TimedObjectStateStep("WindowPanel", 12, 2, 0),))
            opener = next(s for s in document.interaction_sequences if s.hotspot_id == "HatchPanel")
            self.assertEqual((opener.condition_hotspot_id, opener.condition_state), ("WindowPanel", 2))
            self.assertEqual(opener.steps, (SetGameVariableStep("AirlockOpened", 1),
                                            ObjectStateStep("WindowPanel", 1), ObjectStateStep("HatchPanel", 0)))
            entry = next(s for s in document.interaction_sequences if s.hotspot_id == "Door3" and s.verb == "WalkTo")
            self.assertEqual((entry.condition_variable, entry.condition_state, entry.condition_second_target,
                              entry.condition_second_value, entry.condition_join),
                             ("MainPower", 1, "var:Cooling", 1, "and"))
            source = inject_interaction_sequences(scummc_room_source(airlock), airlock.name,
                                                  document.interaction_sequences, document.actors,
                                                  document.costumes, airlock)
            script = source.split("local script ASWindowTimer0() {", 1)[1].split("    }", 1)[0]
            self.assertLess(script.index("delaySeconds(12);"), script.index("getObjectState(WindowPanel) == 2"))
            self.assertIn("setObjectState(WindowPanel,0);", script)
            start = source.split("object WindowPanel {", 1)[1].split("    object ", 1)[0]
            self.assertIn("if(ASGameVar_AirlockOpened != 0) return;", start)
            self.assertIn("if(getObjectState(WindowPanel) == 2) return;", start)
            self.assertIn("setObjectState(WindowPanel,2);", start)
            self.assertIn("ASWindowTimer0();", start)
            self.assertNotIn("delaySeconds", start)
            self.assertIn("if(getObjectState(WindowPanel) == 2) setObjectState(WindowPanel,0);",
                          source.split("local script entry() {", 1)[1])
            identity = "Airlock|WindowPanel|Push|var:AirlockOpened|0"
            fields = sequence_step_fields(composed, identity, 0)
            self.assertEqual(fields[:8], ("Objekt-Zeitfenster starten", None, None, "WindowPanel", 12, 2, 0, "S"))
            for step in (TimedObjectStateStep("WindowPanel", 0, 2, 0),
                         TimedObjectStateStep("WindowPanel", 12, 2, 2),
                         TimedObjectStateStep("Missing", 12, 2, 0),
                         TimedObjectStateStep("HatchPanel", 12, 2, 0)):
                with self.assertRaises(ValueError):
                    canonical_json(replace(document, interaction_sequences=tuple(
                        replace(s, steps=(step,)) if s == timer else s for s in document.interaction_sequences)))
            with self.assertRaises(ValueError):
                canonical_json(replace(document, interaction_sequences=tuple(
                    replace(s, skippable=True) if s == timer else s for s in document.interaction_sequences)))
            with self.assertRaises(ValueError):
                canonical_json(replace(document, interaction_sequences=tuple(
                    replace(s, steps=(SetGameVariableStep("AirlockOpened", 0), *s.steps))
                    if s == timer else s for s in document.interaction_sequences)))


    def test_native_timed_window_roundtrips_beyond_the_old_ten_minute_limit(self):
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.studio_sequences import replace_sequence_step, sequence_step_fields

        with TemporaryDirectory() as temporary:
            saved = author_project(EXAMPLE.read_text(encoding="utf-8"), Path(temporary))
        story, native = parse_studio_project(saved)
        identity = "Airlock|WindowPanel|Push|var:AirlockOpened|0"
        for seconds in (601, 32767):
            with self.subTest(seconds=seconds):
                modified = replace_sequence_step(native, identity, 0, "Objekt-Zeitfenster starten",
                                                 None, None, "WindowPanel", seconds, 2, 0)
                reopened_story, reopened_native = parse_studio_project(
                    canonical_studio_project(story, modified))
                self.assertEqual(reopened_story, story)
                self.assertEqual(sequence_step_fields(reopened_native, identity, 0)[4], seconds)
                document = parse_document(compose_story_project(reopened_story, reopened_native))
                room = next(room for room in document.rooms if room.name == "Airlock")
                source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                                      document.interaction_sequences, document.actors,
                                                      document.costumes, room)
                self.assertIn(f"delaySeconds({seconds});", source)
        with self.assertRaisesRegex(ValueError, "32767"):
            replace_sequence_step(native, identity, 0, "Objekt-Zeitfenster starten",
                                  None, None, "WindowPanel", 32768, 2, 0)

    def test_window_active_marker_dominates_observed_red_ego_shoe(self):
        from PIL import Image, ImageDraw
        from adventure_studio.scumm_station_probe import (
            window_color_observation, window_indicators_visible)
        image = Image.new("RGB", (1024, 768), (90, 88, 106))
        draw = ImageDraw.Draw(image)
        draw.rectangle((272, 280, 303, 311), fill=(246, 161, 32))
        draw.rectangle((272, 280, 278, 283), fill=(238, 28, 49))
        draw.rectangle((690, 282, 717, 309), fill=(57, 222, 90))
        counts, components = window_color_observation(image)
        self.assertEqual((counts["active"], counts["expired"]), (996, 28))
        self.assertEqual(components["active"], 996)
        self.assertTrue(window_indicators_visible(counts, "active", components=components))
        self.assertFalse(window_indicators_visible(counts, "expired", components=components))
        self.assertFalse(window_indicators_visible(counts, "idle", components=components))
        draw.rectangle((272, 280, 279, 284), fill=(238, 28, 49))
        counts, components = window_color_observation(image)
        self.assertFalse(window_indicators_visible(counts, "active", components=components))

    def test_window_idle_marker_dominates_observed_red_foreground_after_success(self):
        from PIL import Image, ImageDraw
        from adventure_studio.scumm_station_probe import (
            window_color_observation, window_indicators_visible)
        image = Image.new("RGB", (1024, 768), (90, 88, 106))
        draw = ImageDraw.Draw(image)
        draw.rectangle((272, 280, 303, 311), fill=(90, 60, 32))
        draw.rectangle((274, 282, 301, 309), fill=(57, 222, 90))
        draw.rectangle((300, 284, 303, 287), fill=(238, 28, 49))
        draw.rectangle((300, 286, 301, 287), fill=(57, 222, 90))
        draw.rectangle((688, 280, 719, 311), fill=(24, 202, 123))
        counts, components = window_color_observation(image)
        self.assertEqual((counts["idle"], counts["expired"]), (780, 12))
        self.assertTrue(window_indicators_visible(counts, "idle", True, components))
        self.assertFalse(window_indicators_visible(counts, "idle", False, components))
        self.assertFalse(window_indicators_visible(counts, "expired", True, components))
        draw.rectangle((296, 284, 303, 291), fill=(238, 28, 49))
        counts, components = window_color_observation(image)
        self.assertFalse(window_indicators_visible(counts, "idle", True, components))

    def test_window_idle_marker_uses_authored_center_not_competing_border(self):
        from PIL import Image, ImageDraw
        from adventure_studio.scumm_station_probe import (
            window_color_observation, window_indicators_visible)
        image = Image.new("RGB", (1024, 768), (90, 88, 106))
        draw = ImageDraw.Draw(image)
        draw.rectangle((272, 280, 303, 311), fill=(90, 60, 32))
        draw.rectangle((274, 282, 301, 309), fill=(57, 222, 90))
        # Actual frame from 46948063904: 52 red pixels on the brown
        # border, only four inside the green 28x28 center.
        draw.rectangle((278, 280, 301, 281), fill=(238, 28, 49))
        draw.rectangle((300, 282, 303, 283), fill=(238, 28, 49))
        draw.rectangle((688, 280, 719, 311), fill=(24, 202, 123))
        counts, components = window_color_observation(image)
        self.assertEqual((counts["idle"], counts["expired"]), (780, 56))
        self.assertTrue(window_indicators_visible(counts, "idle", True, components))
        self.assertFalse(window_indicators_visible(counts, "active", True, components))
        self.assertFalse(window_indicators_visible(counts, "expired", True, components))
        self.assertFalse(window_indicators_visible(counts, "idle", False, components))
        # Similar total green area, but a competing patch in the actual
        # center cannot be disguised by green foreground on the border.
        draw.rectangle((272, 280, 303, 311), fill=(238, 28, 49))
        draw.rectangle((272, 280, 303, 303), fill=(57, 222, 90))
        draw.rectangle((272, 304, 283, 304), fill=(57, 222, 90))
        counts, components = window_color_observation(image)
        self.assertEqual(counts["idle"], 780)
        self.assertFalse(window_indicators_visible(counts, "idle", True, components))

    def test_window_idle_distinguishes_connected_foreground_from_internal_conflict(self):
        from PIL import Image, ImageDraw
        from adventure_studio.scumm_station_probe import (
            window_color_observation, window_indicators_visible)

        image = Image.new("RGB", (1024, 768), (90, 88, 106))
        draw = ImageDraw.Draw(image)
        draw.rectangle((272, 280, 303, 311), fill=(90, 60, 32))
        draw.rectangle((274, 282, 301, 309), fill=(57, 222, 90))
        draw.rectangle((274, 280, 291, 285), fill=(238, 28, 49))
        draw.rectangle((292, 282, 295, 285), fill=(0, 0, 0))
        draw.rectangle((688, 280, 719, 311), fill=(24, 202, 123))
        counts, components = window_color_observation(image)
        self.assertEqual(counts["idle"], 696)
        self.assertFalse(window_indicators_visible(counts, "idle", True, components))
        # The same interior pixels are now demonstrably attached to a
        # multicolored Actor silhouette outside the authored marker.
        draw.rectangle((278, 270, 287, 279), fill=(0, 0, 0))
        draw.rectangle((288, 270, 297, 279), fill=(238, 28, 49))
        counts, components = window_color_observation(image)
        self.assertTrue(window_indicators_visible(counts, "idle", True, components))
        self.assertFalse(window_indicators_visible(counts, "active", True, components))
        self.assertFalse(window_indicators_visible(counts, "expired", True, components))
        self.assertFalse(window_indicators_visible(counts, "idle", False, components))
        # A detached competing patch cannot be explained by that foreground.
        draw.rectangle((294, 302, 299, 307), fill=(238, 28, 49))
        counts, components = window_color_observation(image)
        self.assertFalse(window_indicators_visible(counts, "idle", True, components))

    def test_closed_hatch_requires_connected_foreground_not_internal_open_color(self):
        from PIL import Image, ImageDraw
        from adventure_studio.scumm_station_probe import (
            window_color_observation, window_indicators_visible)

        image = Image.new("RGB", (1024, 768), (90, 88, 106))
        draw = ImageDraw.Draw(image)
        draw.rectangle((272, 280, 303, 311), fill=(90, 60, 32))
        draw.rectangle((274, 282, 301, 309), fill=(57, 222, 90))
        draw.rectangle((688, 280, 719, 311), fill=(90, 60, 32))
        draw.rectangle((690, 282, 717, 309), fill=(57, 222, 90))
        # Foreground crossing the upper-right edge of the closed hatch,
        # including a patch of the actual open-state palette color.
        draw.rectangle((706, 280, 719, 289), fill=(0, 0, 0))
        draw.rectangle((710, 284, 713, 287), fill=(24, 202, 123))
        counts, components = window_color_observation(image)
        self.assertEqual(counts["hatch_open"], 16)
        self.assertFalse(window_indicators_visible(counts, "idle", False, components))
        draw.rectangle((710, 272, 717, 279), fill=(0, 0, 0))
        counts, components = window_color_observation(image)
        self.assertTrue(window_indicators_visible(counts, "idle", False, components))
        self.assertFalse(window_indicators_visible(counts, "idle", True, components))
        # An additional detached open-colored patch must still fail closed.
        draw.rectangle((692, 300, 695, 303), fill=(24, 202, 123))
        counts, components = window_color_observation(image)
        self.assertFalse(window_indicators_visible(counts, "idle", False, components))

    def test_window_indicator_distinguishes_disconnected_ego_pixels_from_open_hatch(self):
        from PIL import Image, ImageDraw
        from adventure_studio.scumm_station_probe import (
            window_color_observation, window_indicators_visible)
        image = Image.new("RGB", (1024, 768), (90, 88, 106))
        draw = ImageDraw.Draw(image)
        draw.rectangle((274, 282, 301, 309), fill=(57, 222, 90))
        draw.rectangle((690, 282, 707, 309), fill=(57, 222, 90))
        draw.rectangle((710, 282, 713, 283), fill=(24, 202, 123))
        draw.rectangle((716, 300, 717, 301), fill=(24, 202, 123))
        counts, components = window_color_observation(image)
        self.assertEqual(counts["hatch_open"], 12)
        self.assertEqual(components["hatch_open"], 8)
        self.assertTrue(window_indicators_visible(counts, "idle", components=components))
        draw.rectangle((710, 282, 715, 285), fill=(24, 202, 123))
        counts, components = window_color_observation(image)
        self.assertFalse(window_indicators_visible(counts, "idle", components=components))

    def test_window_indicator_requires_new_state_and_absent_old_state_with_occlusion(self):
        from adventure_studio.scumm_station_probe import window_indicators_visible
        # Actual final screenshot from run 46667396418: the timer expired,
        # but the cursor/Ego occluded 300 of the 1024 red pixels.
        counts = {"idle": 0, "active": 0, "expired": 724,
                  "hatch_closed": 784, "hatch_open": 0}
        self.assertTrue(window_indicators_visible(counts, "expired"))
        self.assertFalse(window_indicators_visible(counts, "active"))
        self.assertFalse(window_indicators_visible({**counts, "expired": 511}, "expired"))
        self.assertFalse(window_indicators_visible({**counts, "active": 40}, "expired"))
        active = {**counts, "expired": 0, "active": 724}
        self.assertTrue(window_indicators_visible(active, "active"))
        opened = {**counts, "expired": 0, "idle": 784,
                  "hatch_closed": 0, "hatch_open": 696}
        self.assertTrue(window_indicators_visible(opened, "idle", opened=True))
        self.assertFalse(window_indicators_visible({**opened, "hatch_closed": 40},
                                                   "idle", opened=True))

    def test_evacuation_signal_is_measured_next_to_pilot_not_remote_ego(self):
        from PIL import Image, ImageDraw
        from adventure_studio.scumm_station_probe import evacuation_observation

        image = Image.new("RGB", (1024, 768), (90, 88, 106))
        draw = ImageDraw.Draw(image)
        # Native standing Pilot: large purple body and right-hand sleeve.
        draw.rectangle((386, 406, 413, 437), fill=(180, 110, 240))
        draw.rectangle((414, 410, 423, 433), fill=(180, 110, 240))
        # Actual false positive: remote yellow Ego fragments.
        draw.rectangle((298, 388, 301, 389), fill=(250, 185, 45))
        draw.rectangle((322, 420, 325, 421), fill=(250, 185, 45))
        self.assertEqual(evacuation_observation(image)["signal_pixels"], 0)
        # Signal pose replaces the sleeve with the authored 10x28 marker.
        draw.rectangle((414, 410, 423, 433), fill=(90, 88, 106))
        draw.rectangle((414, 392, 423, 419), fill=(250, 185, 45))
        self.assertEqual(evacuation_observation(image)["signal_pixels"], 280)

    def test_evacuation_ready_panel_requires_connected_majority_and_no_old_cover(self):
        from PIL import Image, ImageDraw
        from adventure_studio.scumm_station_probe import (
            evacuation_observation, evacuation_panel_ready)

        image = Image.new("RGB", (1024, 768), (90, 88, 106))
        draw = ImageDraw.Draw(image)
        # Native final frame: the bulkhead obscures the middle/right
        # columns and Ego obscures the top left. The surviving ready
        # artwork is a connected 548-pixel patch plus 32 pixels at right.
        draw.rectangle((560, 280, 577, 311), fill=(41, 173, 90))
        draw.rectangle((560, 280, 567, 281), fill=(238, 28, 49))
        draw.rectangle((560, 282, 565, 283), fill=(238, 28, 49))
        draw.rectangle((590, 280, 591, 295), fill=(41, 173, 90))
        observed = evacuation_observation(image)
        self.assertEqual(observed["panel_ready"], 580)
        self.assertEqual(observed["panel_ready_component"], 548)
        self.assertTrue(evacuation_panel_ready(observed))
        draw.rectangle((580, 294, 583, 297), fill=(57, 222, 90))
        self.assertFalse(evacuation_panel_ready(evacuation_observation(image)))
        # Equally many matching pixels fragmented across the region do
        # not prove that the authored ready-state rectangle is revealed.
        draw.rectangle((560, 280, 591, 311), fill=(90, 88, 106))
        for y in range(280, 312, 2):
            draw.line((560, y, 591, y), fill=(41, 173, 90))
        draw.rectangle((560, 281, 563, 283), fill=(41, 173, 90))
        self.assertFalse(evacuation_panel_ready(evacuation_observation(image)))

    def test_evacuation_audio_waits_for_decay_but_rejects_continuous_sound_or_state_loss(self):
        from unittest.mock import patch
        from adventure_studio.scumm_station_probe import wait_for_evacuation_quiet

        def run(peaks, invalid_frame=None):
            trace = []
            captures = []
            def capture(label):
                captures.append(label)
                return {"pcm_offset": len(captures) * 8192,
                        "ready": len(captures) != invalid_frame}
            values = iter(peaks)
            with patch("adventure_studio.scumm_station_probe.time.sleep") as sleep:
                result = wait_for_evacuation_quiet(
                    capture, lambda start, end: next(values),
                    lambda frame: frame["ready"], "normal", 0.19, trace)
            self.assertEqual(sleep.call_count, len(trace))
            return result, trace

        result, trace = run([0.75, 0.34, 0.20])
        self.assertEqual(result, 0.20)
        self.assertEqual([entry["peak"] for entry in trace], [0.75, 0.34, 0.20])
        with self.assertRaisesRegex(RuntimeError, "audio did not settle"):
            run([0.75] * 6)
        with self.assertRaisesRegex(RuntimeError, "final state changed"):
            run([0.75, 0.20], invalid_frame=3)

    def test_evacuation_camera_evaluator_requires_measured_wall_colors(self):
        from PIL import Image, ImageDraw
        from adventure_studio.scumm_station_probe import evacuation_camera

        # Synthetic pixels exercise only the evaluator, never substitute for
        # an actual native frame. The camera moves from 160 through 320 to 480.
        for center in (160, 240, 320, 400, 480):
            image = Image.new("RGB", (1024, 768), (0, 0, 0))
            draw = ImageDraw.Draw(image)
            boundary = 192 + 2 * (480 - center)
            if boundary > 192:
                draw.rectangle((192, 224, boundary - 1, 224), fill=(90, 90, 105))
            if boundary < 832:
                draw.rectangle((boundary, 224, 831, 224), fill=(55, 95, 135))
            self.assertEqual(evacuation_camera(image), center)
        self.assertIsNone(evacuation_camera(Image.new("RGB", (1024, 768), (80, 105, 125))))

        # The real checkpoint-ready frame from 46664193178 has 316 left
        # wall samples and four foreground stripe samples at world X194.
        # Those pixels do not move the camera by four world pixels.
        for center in (160, 240, 320, 400, 480):
            image = Image.new("RGB", (1024, 768), (0, 0, 0))
            draw = ImageDraw.Draw(image)
            boundary = 192 + 2 * (480 - center)
            if boundary > 192:
                draw.rectangle((192, 224, boundary - 1, 224), fill=(90, 88, 106))
            if boundary < 832:
                draw.rectangle((boundary, 224, 831, 224), fill=(55, 95, 135))
            draw.rectangle((580, 224, 587, 224), fill=(65, 72, 74))
            self.assertEqual(evacuation_camera(image), center)
        # A foreground object at the actual boundary cannot establish an
        # exact position. No guessed camera coordinate may pass a gate.
        ambiguous = Image.new("RGB", (1024, 768), (0, 0, 0))
        draw = ImageDraw.Draw(ambiguous)
        draw.rectangle((192, 224, 511, 224), fill=(90, 90, 105))
        draw.rectangle((512, 224, 831, 224), fill=(55, 95, 135))
        draw.rectangle((508, 224, 515, 224), fill=(65, 72, 74))
        self.assertIsNone(evacuation_camera(ambiguous))
        draw.rectangle((192, 224, 193, 224), fill=(55, 95, 135))
        self.assertIsNone(evacuation_camera(ambiguous))

    def test_evacuation_has_real_camera_animation_audio_and_identical_skip_commit(self):
        from adventure_studio.scumm_project import (
            AnimateActorStep, DelayStep, FollowActorCameraStep, MusicCueStep,
            PanCameraStep, WaitActorStep, WaitCameraStep, FaceActorStep,
        )
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            saved = author_project(EXAMPLE.read_text(encoding="utf-8"), directory)
            story, native = parse_studio_project(saved)
            composed = compose_story_project(story, native)
            self.assertEqual(canonical_studio_project(story, composed), saved)
            document = parse_document(composed)
            airlock = next(r for r in document.rooms if r.name == "Airlock")
            self.assertEqual(airlock.geometry.room_width, 640)
            self.assertEqual(airlock.music_id, "EvacuationTheme")
            self.assertEqual([(c.operation, c.x) for c in airlock.camera_cues], [("set", 160)])
            pilot = next(a for a in document.actors if a.id == "SpeakerPilot")
            self.assertEqual((pilot.room, pilot.x, pilot.y), ("Airlock", 104, 132))
            costume = next(c for c in document.costumes if c.name == pilot.costume)
            self.assertEqual(len(costume.frames), 3)
            self.assertNotEqual(costume.frames[0].pixels, costume.frames[1].pixels)
            self.assertNotEqual(costume.frames[0].pixels, costume.frames[2].pixels)
            sequence = next(s for s in document.interaction_sequences if s.hotspot_id == "EvacuationPanel")
            self.assertTrue(sequence.skippable)
            self.assertEqual((sequence.condition_variable, sequence.condition_state,
                              sequence.condition_second_target, sequence.condition_second_value),
                             ("AirlockOpened", 1, "var:EvacuationReady", 0))
            self.assertEqual(sequence.steps, (
                MusicCueStep("stop"), SoundEffectStep("EvacuationSignal", "start"),
                FollowActorCameraStep("SpeakerPilot"), WalkActorStep("SpeakerPilot", 504, 132),
                DelayStep(3), SoundEffectStep("EvacuationSignal", "stop"),
                WaitActorStep("SpeakerPilot"), PanCameraStep(480), WaitCameraStep(),
                AnimateActorStep("SpeakerPilot", "gesture"), MusicCueStep("start"), DelayStep(6),
                WalkActorStep("SpeakerPilot", 216, 132), WaitActorStep("SpeakerPilot"),
                FaceActorStep("SpeakerPilot", "W"), AnimateActorStep("SpeakerPilot", "stand"),
                PanCameraStep(160), WaitCameraStep(),
                MusicCueStep("stop"), SetGameVariableStep("EvacuationReady", 1),
                ObjectStateStep("EvacuationPanel", 0),
            ))
            source = inject_interaction_sequences(scummc_room_source(airlock), airlock.name,
                                                  document.interaction_sequences, document.actors,
                                                  document.costumes, airlock, document.sound_assets)
            code = source.split("object EvacuationPanel {", 1)[1]
            code = code.split("case Push:", 1)[1]
            normal, override = code.split("} override {", 1)
            self.assertIn("if(!((ASGameVar_AirlockOpened == 1) && (ASGameVar_EvacuationReady == 0))) return;", normal)
            self.assertIn("cutscene(0)", normal)
            self.assertIn("cameraFollowActor(SpeakerPilot);", normal)
            self.assertIn("walkActorTo(SpeakerPilot, 504, 132);", normal)
            self.assertIn("panCameraTo(480);", normal)
            self.assertIn("animateActor(SpeakerPilot,24);", normal)
            self.assertIn("startMusic(EvacuationTheme);", normal)
            self.assertIn("startSound(EvacuationSignal);", normal)
            for effect in ("ASGameVar_EvacuationReady = 1;", "setObjectState(EvacuationPanel,0);",
                           "panCameraTo(160);", "stopMusic();", "stopSound(EvacuationSignal);",
                           "animateActor(SpeakerPilot,12);"):
                self.assertIn(effect, normal)
                self.assertIn(effect, override)
            self.assertIn("putActorAt(SpeakerPilot, 216, 132, Airlock);", override)
            self.assertNotIn("animateActor(SpeakerPilot,24);", override)
            self.assertLess(override.index("putActorAt(SpeakerPilot, 216, 132, Airlock);"),
                            override.index("animateActor(SpeakerPilot,12);"))
            self.assertIn("if(VAR_OVERRIDE)", override)
            export_document(document, directory / "resources")
            self.assertEqual((directory / "resources" / "EvacuationSignal.voc").read_bytes(),
                             (directory / "evacuation-signal.voc").read_bytes())
            self.assertEqual(next(m.midi for m in document.music_assets if m.id == "EvacuationTheme"),
                             (directory / "evacuation-theme.mid").read_bytes())


    def test_station_ending_requires_evacuation_and_exports_real_shutdown(self):
        import json
        from adventure_studio.scumm_project import EndGameStep, VoiceLineStep
        from adventure_studio.studio_sequences import append_selected_sequence_step, sequence_choices
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            saved = author_project(EXAMPLE.read_text(encoding="utf-8"), directory)
            story, native = parse_studio_project(saved)
            composed = compose_story_project(story, native)
            self.assertEqual(canonical_studio_project(story, composed), saved)
            document = parse_document(composed)
            endings = [s for s in document.interaction_sequences if isinstance(s.steps[-1], EndGameStep)]
            self.assertEqual(len(endings), 1)
            ending = endings[0]
            self.assertEqual((ending.room, ending.hotspot_id, ending.verb), ("Airlock", "LaunchPanel", "Push"))
            self.assertEqual((ending.condition_variable, ending.condition_state,
                              ending.condition_second_target, ending.condition_second_value, ending.condition_join),
                             ("EvacuationReady", 1, "var:AirlockOpened", 1, "and"))
            self.assertEqual(ending.steps, (SetGameVariableStep("Evacuated", 1),
                                            ObjectStateStep("LaunchPanel", 0),
                                            VoiceLineStep(None, "Station 7 wurde erfolgreich evakuiert.", "SpeakerPilot"),
                                            EndGameStep()))
            airlock = next(r for r in document.rooms if r.name == "Airlock")
            target = next(h for h in airlock.hotspots if h.id == "LaunchPanel")
            self.assertFalse(target.pickup)
            self.assertEqual((target.x, target.y), (280, 48))
            self.assertEqual(airlock.palette[airlock.pixels[target.y * airlock.geometry.room_width + target.x]],
                             (205, 55, 210))
            for room in document.rooms:
                source = inject_interaction_sequences(scummc_room_source(room), room.name,
                         document.interaction_sequences, document.actors, document.costumes, room,
                         document.sound_assets)
                if room.name != "Airlock":
                    self.assertNotIn("shutdown();", source)
                    continue
                self.assertEqual(source.count("shutdown();"), 1)
                code = source.split("object LaunchPanel {", 1)[1].split("    object ", 1)[0]
                actions = ("if(!((ASGameVar_EvacuationReady == 1) && (ASGameVar_AirlockOpened == 1))) return;",
                           "ASGameVar_Evacuated = 1;", "setObjectState(LaunchPanel,0);",
                           'actorSay(SpeakerPilot,"Station 7 wurde erfolgreich evakuiert.")',
                           "waitForMessage();", "shutdown();")
                positions = [code.index(action) for action in actions]
                self.assertEqual(positions, sorted(positions))
                self.assertNotIn("setObjectOwner(", code)
            export_document(document, directory / "resources")
            manifest = json.loads((directory / "resources" / "game-goal.json").read_text())
            self.assertEqual(manifest["condition"], "end_game")
            self.assertEqual(len(manifest["endings"]), 1)
            self.assertEqual(manifest["endings"][0]["hotspot_id"], "LaunchPanel")
            self.assertEqual(manifest["endings"][0]["condition_variable"], "EvacuationReady")
            self.assertNotIn("fixture_probe_rgb", manifest)
            identity = next(value for _, value in sequence_choices(composed)
                            if value.startswith("Airlock|LaunchPanel|Push|"))
            with self.assertRaises(ValueError):
                append_selected_sequence_step(composed, identity, "Warten", None, None, None, 1)


if __name__ == "__main__":
    unittest.main()
