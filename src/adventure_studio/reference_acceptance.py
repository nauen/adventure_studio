"""Check that each reference replay finished against unchanged linked resources.

This verifies reports emitted by the actual native probes. It is not a
replacement for running them, and does not synthesize gameplay evidence.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile, BadZipFile


LINKED_FILES = ("tentacle.000", "tentacle.001", "game-goal.json")
RUN_CONTEXT_FIELDS = ("GITHUB_SHA", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT",
                      "GITHUB_JOB", "ADVENTURE_STUDIO_SCUMMC_REVISION")


def run_context() -> dict[str, str]:
    # Local invocations have no CI identity. In GitHub Actions the checkout,
    # attempt and upstream revision must agree with the recorded build.
    return {key: os.environ[key] for key in RUN_CONTEXT_FIELDS if key in os.environ}


def linked_digests(game: Path) -> dict[str, str]:
    result = {}
    for name in LINKED_FILES:
        path = game / name
        if not path.is_file() or path.stat().st_size == 0:
            raise ValueError(f"Missing linked resource: {name}")
        result[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def _read_report(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(f"Missing or invalid evidence: {path.name}") from error
    if not isinstance(data, dict):
        raise ValueError(f"Invalid evidence object: {path.name}")
    return data


def record_linked_game(game: Path, evidence: Path) -> None:
    # A failed new record must not leave the previous build identity usable.
    linked = evidence / "linked-before.json"
    context = evidence / "run-context.json"
    (evidence / "reference-report.json").unlink(missing_ok=True)
    linked.unlink(missing_ok=True)
    context.unlink(missing_ok=True)
    digests = linked_digests(game)
    evidence.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(prefix=".reference-record-", dir=evidence) as temporary:
            staged = Path(temporary)
            (staged / linked.name).write_text(
                json.dumps(digests, sort_keys=True, indent=2) + "\n", encoding="utf-8")
            (staged / context.name).write_text(
                json.dumps(run_context(), sort_keys=True, indent=2) + "\n", encoding="utf-8")
            os.replace(staged / context.name, context)
            # Publish the required resource record last. A verifier cannot
            # accept the new context alone after an interrupted publication.
            os.replace(staged / linked.name, linked)
    except OSError:
        linked.unlink(missing_ok=True)
        context.unlink(missing_ok=True)
        raise


def _require(report: dict, fields: tuple[str, ...], label: str) -> None:
    missing = [field for field in fields if report.get(field) is not True]
    if missing:
        raise ValueError(f"{label}: missing successful checks: {', '.join(missing)}")


def _verify_lighthouse_visual_authoring(browser: dict, project) -> None:
    """Check persisted visual edits separately from native gameplay evidence."""
    from .scumm_assets import CameraCue
    from .scumm_project import (
        DelayStep, MoveObjectStep, PanCameraStep, ScreenFadeStep, TransferActorZClipStep,
        WalkActorStep, WaitActorStep)

    _require(browser, ("actor_placement_edited_and_reopened", "ego_start_edited_and_reopened",
                       "visual_camera_cue_plan_reopened", "visual_camera_cue_plan_exported",
                       "visual_box_links_reopened", "visual_box_links_exported",
                       "harbor_visual_walk_exported", "visual_transfer_exported",
                       "visual_object_move_exported", "visual_camera_pan_exported"),
             "Lighthouse visual authoring")
    for field, expected in (
            ("actor_visual_placement", [168, 130]),
            ("harbor_visual_ego_start", [68, 100]),
            ("harbor_ego_start", [68, 100]),
            ("visual_camera_cue_plan", "set:160;follow_ego"),
            ("visual_box_links", "1-2"),
            ("harbor_visual_walk_target", [144, 130]),
            ("visual_transfer", ["MachineRoom", 200, 120, 1]),
            ("visual_object_move", ["LanternRoom", "LampCover", 208, 112]),
            ("visual_camera_pan", 460)):
        # Strict JSON comparison also distinguishes true/1 and 460.0/460.
        if json.dumps(browser.get(field)) != json.dumps(expected):
            raise ValueError(f"Lighthouse visual authoring mismatch: {field}")

    harbor = next((room for room in project.rooms if room.name == "Harbor"), None)
    npc = next((actor for actor in project.actors if actor.id == "SpeakerHarborMaster"), None)
    if (npc is None or (npc.room, npc.x, npc.y, npc.direction) != ("Harbor", 168, 130, "W")
            or npc.talk_hotspot != "HarborMaster"
            or harbor is None or (harbor.ego_start_x, harbor.ego_start_y) != (68, 100)
            or harbor.demo_walk_to_x is not None
            or harbor.camera_cues != (CameraCue("set", 160), CameraCue("follow_ego"))
            or len(harbor.walkboxes) != 2
            or harbor.walkboxes[1].corners != ((616, 80), (639, 80), (639, 145), (616, 145))
            or harbor.box_routes != ((0, None, None), (None, 1, 2), (None, 1, 2))):
        raise ValueError("Lighthouse visual authoring differs from exported placement, camera or BOXM")

    lamp_move = MoveObjectStep("LampCover", 208, 112)
    lamp_fade = next((seq for seq in project.interaction_sequences
                      if (seq.room, seq.hotspot_id, seq.verb) == ("LanternRoom", "LightSwitch", "Pull")), None)
    if lamp_fade and any(isinstance(step, ScreenFadeStep) for step in lamp_fade.steps):
        _require(browser, ("visual_fade_authored", "visual_fade_reopened", "visual_fade_exported"),
                 "Lighthouse fade")
        lamp_steps = (ScreenFadeStep("out", 129), DelayStep(4), lamp_move, ScreenFadeStep("in", 128))
        if not lamp_fade.skippable:
            raise ValueError("Lighthouse fade is not skippable")
    else:
        lamp_steps = (lamp_move,)
        if any(browser.get(key) for key in ("visual_fade_authored", "visual_fade_reopened", "visual_fade_exported")):
            raise ValueError("Lighthouse Browser fade is not in the native project")

    for room, target, verb, steps in (
            ("Harbor", "HarborNote", "Push",
             (WalkActorStep("SpeakerHarborMaster", 144, 130), WaitActorStep("SpeakerHarborMaster"))),
            ("Harbor", "HarborNote", "Pull",
             (TransferActorZClipStep("SpeakerHarborMaster", "MachineRoom", 200, 120, 1),)),
            ("LanternRoom", "LightSwitch", "Pull", lamp_steps),
            ("Harbor", "HarborNote", "Close", (PanCameraStep(460),))):
        variants = [sequence for sequence in project.interaction_sequences
                    if (sequence.room, sequence.hotspot_id, sequence.verb) == (room, target, verb)]
        if (len(variants) != 1 or variants[0].steps != steps
                or variants[0].condition_state is not None):
            raise ValueError(f"Lighthouse visual authoring differs from exported action: {room}/{target}/{verb}")


def _verify_lighthouse(game: Path, evidence: Path, after: dict) -> dict:
    browser = _read_report(evidence / "browser-report.json")
    if browser.get("browser_run_context") != run_context():
        raise ValueError("Lighthouse browser CI identity mismatch: browser_run_context")
    _require(browser, ("passed", "edited_and_saved", "reopened_and_synced",
                       "real_browser_native_export", "perspective_edited_and_reopened",
                       "walkbox_edited_and_reopened", "machine_visual_zplane_created_and_reopened",
                       "visual_arrival_edited_and_reopened", "power_consumption_edited_and_reopened",
                       "light_guards_edited_and_reopened",
                       "recipe_edited_and_synced", "recipe_edited_and_reopened"),
             "Lighthouse browser")
    expected = {name: after[name] for name in ("tentacle.000", "tentacle.001")}
    if browser.get("linked_sha256") != expected:
        raise ValueError("Incomplete or changed Lighthouse browser resource digests")
    archive = evidence / "adventure.zip"
    required = {*LINKED_FILES, "project.json", "story.json", "README.txt"}
    try:
        archive_digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        if browser.get("native_zip_sha256") != archive_digest:
            raise ValueError("Lighthouse downloaded ZIP changed")
        with ZipFile(archive) as bundle:
            if len(bundle.namelist()) != len(required) or set(bundle.namelist()) != required:
                raise ValueError("Lighthouse native ZIP has unexpected entries")
            for name in required:
                payload = bundle.read(name)
                if not payload or (game / name).read_bytes() != payload:
                    raise ValueError(f"Lighthouse extracted file differs from ZIP: {name}")
        edited = (evidence / "edited.studio.json").read_bytes()
        reopened = (evidence / "reopened.studio.json").read_bytes()
        if not edited or reopened != edited:
            raise ValueError("Lighthouse reopened Studio project differs from saved edit")
    except (OSError, BadZipFile) as error:
        raise ValueError("Missing or invalid Lighthouse browser export evidence") from error
    from .studio_project import parse_studio_project

    try:
        saved_story, saved_native = parse_studio_project(edited.decode("utf-8"))
    except (UnicodeError, ValueError) as error:
        raise ValueError("Lighthouse saved Studio project is invalid") from error
    if (saved_story.encode("utf-8") != (game / "story.json").read_bytes()
            or saved_native.encode("utf-8") != (game / "project.json").read_bytes()):
        raise ValueError("Lighthouse saved Studio project differs from exported Story or native project")
    # Both visual edits must identify the exact exported corners. The fixed
    # fixture change is intentional: an unchanged left edge must fail.
    from .scumm_project import parse_document

    visual_edits = browser.get("workshop_visual_corner_edits")
    intended = [[1, 40, 80], [4, 40, 145]]
    if (not isinstance(visual_edits, list) or len(visual_edits) != 2
            or any(not isinstance(edit, list) or len(edit) != 3
                   or any(type(value) is not int for value in edit) for edit in visual_edits)
            or visual_edits != intended):
        raise ValueError("Lighthouse visual walkbox corner edits missing or invalid")
    try:
        project = parse_document((game / "project.json").read_text(encoding="utf-8"))
        workshop = next(room for room in project.rooms if room.name == "Workshop")
        box, = workshop.walkboxes
    except (ValueError, StopIteration, OSError) as error:
        raise ValueError("Lighthouse visual walkbox export missing or invalid") from error
    if (box.corners != ((40, 80), (296, 80), (296, 145), (40, 145))
            or type(browser.get("workshop_boundary_x")) is not int
            or browser["workshop_boundary_x"] != min(x for x, _ in box.corners)):
        raise ValueError("Lighthouse visual walkbox edits differ from exported geometry")

    _verify_lighthouse_visual_authoring(browser, project)

    # LH02: the edited Story and the native recipe must both contain
    # the exact Browser change, not simply agree with an old fixture.
    from .story_document import parse_story_document
    from .scumm_assets import CombineRule

    recipe_story = parse_story_document(saved_story)
    authored = next((recipe for recipe in recipe_story.recipes if recipe.id == "RepairFuse"), None)
    if (authored is None or authored.title != "Sicherung erfolgreich repariert."
            or authored.ingredients != ("BrokenFuse", "Wire")
            or authored.result_item_id != "RepairedFuse"):
        raise ValueError("Lighthouse recipe differs from the browser-edited Story")
    edited_recipe = CombineRule("BrokenFuse", "Wire", "RepairedFuse", authored.title)
    recipe_rules = [rule for rule in workshop.combine_rules if rule.result_id == authored.result_item_id]
    if recipe_rules != [edited_recipe]:
        raise ValueError("Lighthouse recipe differs from the browser-edited native rule")

    # LH03: the same Studio project must support both explicit consumption
    # states. Only the consuming version is linked and played.
    from .studio_sequences import author_use_consumption

    power = next((rule for rule in workshop.use_rules
                  if rule.target_id == "DoorLocalRestorePower"), None)
    if (power is None or power.item_id != "RepairedFuse" or not power.consume_item
            or not power.open_target or power.destination_room is not None):
        raise ValueError("Lighthouse power consumption rule differs from exported puzzle")
    try:
        kept_story, kept_native = parse_studio_project(
            (evidence / "fuse-kept.studio.json").read_text(encoding="utf-8"))
        expected_kept = author_use_consumption(
            saved_native, "Workshop", "DoorLocalRestorePower", False)
    except (OSError, UnicodeError, ValueError) as error:
        raise ValueError("Missing or invalid Lighthouse consumption edit evidence") from error
    if kept_story != saved_story or kept_native != expected_kept:
        raise ValueError("Lighthouse consumption edit differs beyond the fuse rule")

    # LH04: both cross-room guards must be edited in Chrome, persisted,
    # and restored before linking the actual game. Do not accept a wrong
    # state or an additional unconditional variant even if a replay ends.
    from .scumm_project import EndGameStep, ObjectStateStep, VoiceLineStep
    from .studio_sequences import set_sequence_condition

    intermediate = saved_native
    for room, target, verb, reference, state, steps in (
            ("LanternRoom", "LightSwitch", "Push", "Workshop::DoorLocalRestorePower", 2,
             (ObjectStateStep("LampCover", 0),)),
            ("Harbor", "HarborMaster", "TalkTo", "LanternRoom::LampCover", 0,
             (VoiceLineStep(None, "Das Leuchtfeuer brennt wieder!", "SpeakerHarborMaster"), EndGameStep()))):
        variants = [sequence for sequence in project.interaction_sequences
                    if (sequence.room, sequence.hotspot_id, sequence.verb) == (room, target, verb)]
        if (len(variants) != 1 or variants[0].condition_hotspot_id != reference
                or variants[0].condition_state != state or variants[0].condition_second_target is not None
                or variants[0].steps != steps):
            raise ValueError(f"Lighthouse light guard differs from exported interaction: {room}/{target}")
        identity = f"{room}|{target}|{verb}|{reference}|{state}"
        intermediate = set_sequence_condition(intermediate, identity, reference, 1)
    try:
        guard_story, guard_native = parse_studio_project(
            (evidence / "light-guards-edited.studio.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as error:
        raise ValueError("Missing or invalid Lighthouse light guard evidence") from error
    if guard_story != saved_story or guard_native != intermediate:
        raise ValueError("Lighthouse light guard edit differs beyond the two intended states")

    # Growth in native frames alone does not distinguish the original
    # curve from the lower anchor actually edited in Chrome.
    from .scumm_assets import ScaleCurve

    visual_scal_y2 = browser.get("visual_scal_y2")
    lantern = next((room for room in project.rooms if room.name == "LanternRoom"), None)
    if (type(visual_scal_y2) is not int or visual_scal_y2 != 150
            or browser.get("visual_scal_exported") is not True
            or lantern is None or lantern.scale_curves != (ScaleCurve(1, 80, 70, 255, visual_scal_y2),)
            or not lantern.walkboxes or lantern.walkboxes[0].scale_slot != 1):
        raise ValueError("Lighthouse visual perspective differs from exported SCAL or walkbox binding")

    visual_arrival = browser.get("workshop_visual_arrival")
    harbor_door = next((h for r in project.rooms if r.name == "Harbor"
                        for h in r.hotspots if h.id == "Door"), None)
    if (not isinstance(visual_arrival, list) or len(visual_arrival) != 2
            or any(type(v) is not int for v in visual_arrival)
            or visual_arrival != [104, 120]
            or type(browser.get("workshop_arrival_x")) is not int
            or browser["workshop_arrival_x"] != visual_arrival[0]
            or harbor_door is None or harbor_door.exit_destination != "Workshop"
            or harbor_door.arrival_position != tuple(visual_arrival)):
        raise ValueError("Lighthouse visual arrival differs from exported exit")

    # Require the actual new ZP01 pixels and BOXD assignment in the same
    # browser-exported project used for the native visibility replay.
    expected_mask = bytes(int(152 <= x <= 215 and 24 <= y <= 142)
                          for y in range(200) for x in range(320))
    try:
        machine = next(room for room in project.rooms if room.name == "MachineRoom")
        plane, = machine.zplanes
        machine_box, = machine.walkboxes
    except (StopIteration, ValueError) as error:
        raise ValueError("Lighthouse visual Z-plane export missing or invalid") from error
    mask_digest = hashlib.sha256(plane.pixels).hexdigest()
    if (plane.index != 1 or machine_box.mask != 1 or plane.pixels != expected_mask
            or browser.get("machine_visual_zplane_sha256") != mask_digest):
        raise ValueError("Lighthouse visual Z-plane differs from exported mask or assignment")

    gameplay = _read_report(evidence / "gameplay" / "dialogue-report.json")
    # A fresh outer record must not validate a stale native gameplay report.
    for field in ("native_linked_before_sha256", "native_linked_after_sha256"):
        if gameplay.get(field) != after:
            raise ValueError(f"Lighthouse gameplay resource identity mismatch: {field}")
    project_digest = hashlib.sha256(saved_native.encode("utf-8")).hexdigest()
    for field in ("native_project_before_sha256", "native_project_after_sha256"):
        if gameplay.get(field) != project_digest:
            raise ValueError(f"Lighthouse gameplay measurement project identity mismatch: {field}")
    if gameplay.get("native_run_context") != run_context():
        raise ValueError("Lighthouse gameplay CI identity mismatch: native_run_context")

    _require(gameplay, ("passed", "native_game_ended", "native_loaded_continued_to_end",
                        "native_save_created", "native_saved_room_power_inventory_restored"),
             "Lighthouse native gameplay")
    # Require the actual positive and negative gameplay gates, not just
    # a successful final exit or the aggregate passed flag.
    _require(gameplay, ("locked_before_reward", "wrong_item_preserved", "door_opened",
                        "workshop_arrived", "returned_with_open_door_and_key"),
             "LH01 key and access")
    _require(gameplay, ("wrong_recipe_preserved", "recipe_combined",
                        "returned_with_repaired_fuse", "optional_note_preserved"),
             "LH02 inventory recipe")
    _require(gameplay, ("wrong_fuse_preserved", "fuse_consumed_power_restored",
                        "power_state_persisted"), "LH03 power")
    _require(gameplay, ("light_blocked_without_power", "prelight_dialogue_finished",
                        "light_enabled_with_power", "light_state_persisted",
                        "different_npc_caption_after_light", "uninterrupted_native_game_ended",
                        "free_passages_and_return"), "LH04 light and ending")
    _require(gameplay, ("loaded_open_door_restored", "loaded_light_rolled_back",
                        "loaded_light_switch_usable"), "LH05 restored checkpoint")
    # LH01 requires the authored Actor, not the former Story hotspot.
    for field in ("actor_pixels", "bound_actor_pixels_at_click",
                  "bound_actor_pixels_after_return"):
        count = gameplay.get(field)
        if type(count) is not int or count < 1200:
            raise ValueError(f"Lighthouse native NPC evidence missing or invalid: {field}")
    for field in ("legacy_npc_pixels_before", "legacy_click_reward_peak",
                  "legacy_npc_pixels_after_return"):
        count = gameplay.get(field)
        if type(count) is not int or not 0 <= count < 10:
            raise ValueError(f"Lighthouse legacy NPC evidence missing or invalid: {field}")

    for field in ("reward_start_scene_pixels", "reward_start_inventory_pixels",
                  "reward_pretalk_scene_pixels", "reward_pretalk_inventory_pixels",
                  "reward_scene_pixels", "repeated_reward_scene_pixels"):
        count = gameplay.get(field)
        if type(count) is not int or not 0 <= count < 10:
            raise ValueError(f"Lighthouse hidden reward evidence missing or invalid: {field}")

    for field in ("repeated_reward_caption_ink", "repeated_reward_dismissed_ink"):
        count = gameplay.get(field)
        if (type(count) is not int or count < 0
                or (count < 40 if field == "repeated_reward_caption_ink" else count >= 10)):
            raise ValueError(f"Lighthouse repeat dialogue evidence missing or invalid: {field}")

    reward = gameplay.get("reward_inventory_pixels")
    repeated = gameplay.get("repeated_inventory_pixels")
    if type(reward) is not int or reward < 40 or type(repeated) is not int or repeated != reward:
        raise ValueError("LH01 repeated dialogue did not preserve the original reward")
    for field in ("uninterrupted_native_ending_exit_code", "loaded_native_ending_exit_code"):
        code = gameplay.get(field)
        if type(code) is not int or code != 0:
            raise ValueError(f"Lighthouse native ending failed: {field}")

    # Both original manual slots must still be present in the same native
    # save directory after the complete game. Neither may be the autosave.
    import re

    def checkpoint_path(name, label):
        if not isinstance(name, str):
            raise ValueError(f"Missing Lighthouse {label} save path")
        relative = Path(name)
        if (relative.is_absolute() or len(relative.parts) != 2
                or not relative.parts[0].startswith("lighthouse-saves-")
                or not re.fullmatch(r"tentacle\.s(?:0[1-9]|[1-9][0-9])", relative.name)):
            raise ValueError(f"Invalid Lighthouse {label} save path")
        path = gameplay_dir / relative
        if not path.resolve().is_relative_to(gameplay_dir):
            raise ValueError(f"Lighthouse {label} save path escapes evidence")
        return path

    gameplay_dir = (evidence / "gameplay").resolve()
    slot = checkpoint_path(gameplay.get("native_save_slot"), "repair")
    recipe_slot = checkpoint_path(gameplay.get("recipe_checkpoint_slot"), "recipe")
    if slot.parent != recipe_slot.parent or slot.resolve() == recipe_slot.resolve():
        raise ValueError("Lighthouse recipe and repair save must use distinct slots in one directory")
    try:
        save_bytes = slot.read_bytes()
    except OSError as error:
        raise ValueError("Missing Lighthouse native save artifact") from error
    save_digest = hashlib.sha256(save_bytes).hexdigest()
    if not save_bytes or gameplay.get("native_save_sha256") != save_digest:
        raise ValueError("Lighthouse retained native save differs from replay checkpoint")
    # LH02 must replay both authored click orders from the exact same
    # native checkpoint, not merely assert a successful combination.
    if recipe_slot.exists() and slot.samefile(recipe_slot):
        raise ValueError("Lighthouse recipe and repair save refer to the same file")
    try:
        recipe_bytes = recipe_slot.read_bytes()
    except OSError as error:
        raise ValueError("Missing Lighthouse recipe checkpoint") from error
    recipe_digest = hashlib.sha256(recipe_bytes).hexdigest()
    if (not recipe_bytes or recipe_digest == save_digest
            or gameplay.get("recipe_checkpoint_sha256") != recipe_digest):
        raise ValueError("Lighthouse recipe checkpoint digest mismatch")

    def inventory_counts(values):
        return (isinstance(values, list) and len(values) == 5
                and all(type(value) is int and value >= 0 for value in values))

    before = gameplay.get("recipe_checkpoint_inventory")
    loaded = gameplay.get("recipe_loaded_inventory")
    if (not inventory_counts(before) or not inventory_counts(loaded)
            or loaded != before or min(before[:2]) < 40 or before[2] >= 10
            or before[3] != reward or before[4] < 40):
        raise ValueError("Lighthouse recipe checkpoint inventory not restored")
    # LH01: require the actual door state and both retained items at
    # every transition, not just successful action flags.
    door_states = gameplay.get("native_door_state_pixels")
    if (not isinstance(door_states, dict)
            or set(door_states) != {"locked", "note-picked", "wrong-item", "opened"}):
        raise ValueError("Lighthouse door state measurements missing or unexpected")
    for frame, counts in door_states.items():
        if (not isinstance(counts, list) or len(counts) != 4
                or any(type(count) is not int or count < 0 for count in counts)):
            raise ValueError(f"Lighthouse door state measurements invalid: {frame}")
        closed, opened, key_count, note_count = counts
        if (opened < 40 or closed >= 10 if frame == "opened"
                else closed < 40 or opened >= 10):
            raise ValueError(f"Lighthouse door state mismatch: {frame}")
        if (max(key_count, note_count) >= 10 if frame == "locked"
                else [key_count, note_count] != before[3:]):
            raise ValueError(f"Lighthouse door state inventory mismatch: {frame}")

    for action in ("wrong_fuse", "wrong_recipe"):
        initial = gameplay.get(f"{action}_before_inventory")
        final = gameplay.get(f"{action}_after_inventory")
        if not inventory_counts(initial) or not inventory_counts(final) or initial != final:
            raise ValueError(f"Lighthouse {action} inventory changed or missing")
        if action == "wrong_fuse":
            if max(initial[:3]) >= 10 or initial[3:] != before[3:]:
                raise ValueError("Lighthouse wrong_fuse inventory differs from pre-recipe state")
        elif initial != before:
            raise ValueError("Lighthouse wrong_recipe inventory differs from saved checkpoint")

    orders = [[edited_recipe.first_id, edited_recipe.second_id],
              [edited_recipe.second_id, edited_recipe.first_id]]
    replays = gameplay.get("recipe_replays")
    if not isinstance(replays, list) or len(replays) != 2:
        raise ValueError("Lighthouse recipe requires both click orders")
    for replay, order in zip(replays, orders):
        if not isinstance(replay, dict) or replay.get("order") != order:
            raise ValueError("Lighthouse recipe order mismatch")
        inventory = replay.get("inventory")
        if (not inventory_counts(inventory) or max(inventory[:2]) >= 10
                or inventory[2] < 40 or inventory[3:] != before[3:]):
            raise ValueError("Lighthouse recipe result or unrelated inventory mismatch")
        slots = replay.get("result_slot_pixels")
        if (not isinstance(slots, list) or len(slots) != 8
                or any(type(count) is not int or count < 0 for count in slots)
                or sum(slots) != inventory[2] or max(slots) < 40
                or sum(count >= 10 for count in slots) != 1):
            raise ValueError("Lighthouse recipe must have exactly one visible result icon")
    if replays[0]["inventory"] != replays[1]["inventory"]:
        raise ValueError("Lighthouse recipe orders produced different inventory")

    # LH03: establish the transition at the actual use interaction and
    # after leaving/reentering Workshop, independently of the later save.
    for phase in ("before", "restored", "persisted"):
        field = f"power_{phase}_inventory"
        counts = gameplay.get(field)
        if (not inventory_counts(counts) or max(counts[:2]) >= 10
                or counts[3:] != before[3:]
                or (counts[2] != replays[1]["inventory"][2] if phase == "before"
                    else counts[2] >= 10)):
            raise ValueError(f"LH03 selective fuse consumption mismatch: {field}")
        field = f"power_{phase}_workshop_pixels"
        counts = gameplay.get(field)
        if (not inventory_counts(counts) or max(counts[:3]) >= 10
                or (counts[3] < 40 or counts[4] >= 10 if phase == "before"
                    else counts[3] >= 10 or counts[4] < 40)):
            raise ValueError(f"LH03 workshop power transition mismatch: {field}")

    # LH04 and LH05: negative switch attempt, positive transition,
    # room persistence, and rollback/retry from the pre-light checkpoint.
    # A still-unlit frame while Ego is walking is not evidence that the
    # native Push guard has been reached. Use the same exported target and
    # positional tolerance as the replay, rejecting missing or invalid data.
    switch = next((h for h in lantern.hotspots if h.id == "LightSwitch"), None)
    switch_approach = gameplay.get("native_lamp_blocked_ego_position")
    if (switch is None or not isinstance(switch_approach, list)
            or len(switch_approach) != 2
            or any(type(value) not in (int, float) for value in switch_approach)
            or not abs(switch_approach[0] - switch.x) <= 10
            or not abs(switch_approach[1] - switch.y) <= 8):
        raise ValueError("Lighthouse native switch approach missing or invalid")
    expected_lamp_states = {
        "lamp-before": False, "lamp-blocked": False,
        "lamp-before-switch": False, "lamp-lit": True,
        "lamp-persisted": True, "loaded-lamp-unlit": False,
        "loaded-lamp-lit": True,
    }
    lamp_states = gameplay.get("native_lamp_state_pixels")
    if not isinstance(lamp_states, dict) or set(lamp_states) != set(expected_lamp_states):
        raise ValueError("Lighthouse native lamp measurements missing or unexpected")
    for frame, lit in expected_lamp_states.items():
        counts = lamp_states[frame]
        if (not isinstance(counts, list) or len(counts) != 2
                or any(type(count) is not int or count < 0 for count in counts)
                or counts[int(lit)] < 40 or counts[int(not lit)] >= 10):
            raise ValueError(f"Lighthouse native lamp state mismatch: {frame}")

    # LH05: measure the actual saved/reloaded state, not just completion.
    # Inventory counts use the same order as the LH02 recipe checkpoint.
    saved_inventory = gameplay.get("native_saved_inventory")
    restored_inventory = gameplay.get("native_loaded_inventory")
    dialogue_inventory = gameplay.get("native_loaded_dialogue_inventory")
    for counts in (saved_inventory, restored_inventory, dialogue_inventory):
        if (not inventory_counts(counts) or max(counts[:3]) >= 10
                or counts[3:] != before[3:]):
            raise ValueError("LH05 saved or restored inventory mismatch")
    for field in ("native_saved_workshop_pixels", "native_loaded_workshop_pixels"):
        counts = gameplay.get(field)
        if not inventory_counts(counts) or max(counts[:4]) >= 10 or counts[4] < 40:
            raise ValueError(f"LH05 consumed objects or workshop power mismatch: {field}")
    prelight_inventory = gameplay.get("native_prelight_inventory")
    expected_prelight_frames = {"original-caption", "original-dismissed", "loaded-caption"}
    if not isinstance(prelight_inventory, dict) or set(prelight_inventory) != expected_prelight_frames:
        raise ValueError("LH04/LH05 prelight inventory measurements missing or unexpected")
    for frame, counts in prelight_inventory.items():
        if (not inventory_counts(counts) or max(counts[:2]) >= 10
                or counts[3:] != before[3:]
                or (counts[2] != replays[1]["inventory"][2] if frame.startswith("original-")
                    else counts[2] >= 10)):
            raise ValueError(f"LH04/LH05 prelight inventory mismatch: {frame}")

    ending_inventory = gameplay.get("native_ending_inventory")
    expected_ending_frames = {"uninterrupted-ready", "uninterrupted-caption",
                              "loaded-ready", "loaded-caption"}
    if not isinstance(ending_inventory, dict) or set(ending_inventory) != expected_ending_frames:
        raise ValueError("LH04/LH05 ending inventory measurements missing or unexpected")
    for frame, counts in ending_inventory.items():
        if (not inventory_counts(counts) or max(counts[:3]) >= 10
                or counts[3:] != before[3:]):
            raise ValueError(f"LH04/LH05 ending inventory mismatch: {frame}")

    # LH04/LH05: derive the overlap from component measurements and
    # require the same caption size wherever that frame is compared.
    comparisons = gameplay.get("native_caption_comparisons")
    phases = ("prelight_reload", "uninterrupted_ending", "loaded_ending", "ending_reload")
    if not isinstance(comparisons, dict) or set(comparisons) != set(phases):
        raise ValueError("Lighthouse native caption comparisons missing or unexpected")
    for phase in phases:
        counts = comparisons[phase]
        if (not isinstance(counts, list) or len(counts) != 3
                or any(type(count) is not int or count < 0 for count in counts)
                or min(counts[:2]) < 40 or counts[2] > min(counts[:2])):
            raise ValueError(f"Lighthouse native caption measurements invalid: {phase}")

    original, _, _ = comparisons["prelight_reload"]
    first_size = comparisons["uninterrupted_ending"][1]
    loaded_size = comparisons["loaded_ending"][1]
    if (comparisons["uninterrupted_ending"][0] != original
            or comparisons["loaded_ending"][0] != original
            or comparisons["ending_reload"][:2] != [first_size, loaded_size]
            or type(gameplay.get("npc_caption_ink_before")) is not int
            or gameplay["npc_caption_ink_before"] != original
            or type(gameplay.get("npc_caption_ink_after")) is not int
            or gameplay["npc_caption_ink_after"] != loaded_size):
        raise ValueError("Lighthouse native caption measurements contradict each other")
    for phase in ("uninterrupted_ending", "loaded_ending"):
        first, second, common = comparisons[phase]
        if second >= first * 0.85 or first + second - 2 * common < 40:
            raise ValueError(f"LH04 native success caption did not differ: {phase}")

    def caption_overlap(phase, field):
        first, second, common = comparisons[phase]
        measured = common / (first + second - common)
        reported = gameplay.get(field)
        if type(reported) not in (int, float) or measured < 0.85 or reported != measured:
            raise ValueError(f"LH05 native caption overlap mismatch: {field}")
        return measured

    prelight_overlap = caption_overlap("prelight_reload", "native_loaded_prelight_caption_overlap")
    ending_overlap = caption_overlap("ending_reload", "native_ending_caption_overlap")

    if "workspace_fuse_position_exported" in browser:
        fuse_position = browser["workspace_fuse_position_exported"]
        marker = gameplay.get("native_workspace_background_marker")
        if (fuse_position != [48, 100] or gameplay.get("native_workspace_fuse_position") != fuse_position
                or browser.get("workspace_background_marker_exported") != [39, 197, 173]
                or not isinstance(marker, list) or len(marker) != 3
                or any(type(channel) is not int or abs(channel - expected) > 8
                       for channel, expected in zip(marker, (39, 197, 173)))):
            raise ValueError("LH06 fuse position or background mismatch in the browser-linked game")

    expected_x = browser.get("workshop_arrival_x")
    observed_x = gameplay.get("native_workshop_arrival_x")
    if (type(expected_x) is not int or type(observed_x) not in (int, float)
            or not abs(observed_x - expected_x) <= 10):
        raise ValueError(f"Lighthouse native workshop arrival mismatch: expected {expected_x}, observed {observed_x}")
    expected_y = visual_arrival[1]
    observed_y = gameplay.get("native_workshop_arrival_y")
    if type(observed_y) not in (int, float) or not abs(observed_y - expected_y) <= 8:
        raise ValueError(f"Lighthouse native workshop arrival Y mismatch: expected {expected_y}, observed {observed_y}")
    boundary_x = browser.get("workshop_boundary_x")
    observed_boundary = gameplay.get("native_workshop_boundary_x")
    if (type(boundary_x) is not int or type(observed_boundary) not in (int, float)
            or not abs(observed_boundary - boundary_x) <= 8):
        raise ValueError(f"Lighthouse native workshop boundary mismatch: expected {boundary_x}, observed {observed_boundary}")
    foreground = gameplay.get("native_machine_foreground_pixels")
    if (not isinstance(foreground, list) or len(foreground) != 3
            or any(type(count) is not int or count < 0 for count in foreground)
            or foreground[0] < 100 or foreground[1] > 10 or foreground[2] < 100):
        raise ValueError("Lighthouse native foreground visibility transition missing or invalid")
    perspective = gameplay.get("native_lantern_perspective_pixels")
    if (not isinstance(perspective, list) or len(perspective) != 4
            or any(type(count) is not int or count < 300 for count in perspective)):
        raise ValueError("Lighthouse native perspective measurements missing or invalid")
    from .scumm_authored_scal_probe import verify_authored_scal_growth

    try:
        verify_authored_scal_growth(tuple(perspective[:3]))
    except RuntimeError as error:
        raise ValueError("Lighthouse native perspective growth missing") from error
    if (perspective[3] * 4 < perspective[0] * 3
            or perspective[3] * 4 > perspective[0] * 5
            or perspective[3] >= perspective[2]):
        raise ValueError("Lighthouse native perspective did not return to the smaller silhouette")
    exit_code = gameplay.get("native_ending_exit_code")
    if type(exit_code) is not int or exit_code != 0:
        raise ValueError("Lighthouse native ending mismatch")
    fade = gameplay.get("native_lantern_fade")
    if browser.get("visual_fade_exported"):
        if not isinstance(fade, dict) or set(fade) != {"normal", "escape"}:
            raise ValueError("Lighthouse fade requires both native replays")
        for mode, observed in fade.items():
            keys = ("covered_s", "clear_s", "escape_s" if mode == "escape" else "partial_s")
            if not isinstance(observed, dict) or any(type(observed.get(key)) not in (int, float) for key in keys):
                raise ValueError(f"Lighthouse fade timing missing: {mode}")
            lantern = next(room for room in project.rooms if room.name == "LanternRoom")
            if observed.get("fill_rgb") != list(lantern.palette[0]):
                raise ValueError(f"Lighthouse fade fill differs from palette index zero: {mode}")
            covered, clear, middle = (observed[key] for key in keys)
            if not 0 <= covered <= middle < clear or (
                    mode == "escape" and (middle - covered > 0.8 or clear - middle > 2.0)
                    or mode == "normal" and (middle - covered < 2.5 or observed.get("escape_s") is not None)):
                raise ValueError(f"Lighthouse fade sequence invalid: {mode}")
            for field, hidden in (("lamp_before", 1), ("lamp_after", 0)):
                counts = observed.get(field)
                if (not isinstance(counts, list) or len(counts) != 2 or any(type(x) is not int for x in counts)
                        or not 0 <= counts[hidden] < 10 or counts[1 - hidden] < 40):
                    raise ValueError(f"Lighthouse fade lamp position invalid: {mode}/{field}")
    return {**({"native_lantern_fade": fade} if fade is not None else {}),
            "native_zip_sha256": archive_digest,
            "workshop_arrival_x": expected_x, "native_workshop_arrival_x": observed_x,
            "workshop_arrival_y": expected_y, "native_workshop_arrival_y": observed_y,
            "workshop_visual_arrival": visual_arrival,
            "workshop_boundary_x": boundary_x, "native_workshop_boundary_x": observed_boundary,
            "workshop_visual_corner_edits": visual_edits,
            "machine_visual_zplane_sha256": mask_digest,
            "native_machine_foreground_pixels": foreground,
            "visual_scal_y2": visual_scal_y2,
            "native_lantern_perspective_pixels": perspective,
            "native_lamp_blocked_ego_position": switch_approach,
            "native_save_slot": str(slot.relative_to(gameplay_dir)),
            "native_recipe_checkpoint_slot": str(recipe_slot.relative_to(gameplay_dir)),
            "native_save_sha256": save_digest,
            "native_loaded_inventory": restored_inventory,
            "native_loaded_prelight_caption_overlap": prelight_overlap,
            "native_ending_caption_overlap": ending_overlap,
            "power_consumes_repaired_fuse": True,
            "light_guards_verified": True,
            "recipe_edit_verified": True,
            "visual_authoring_export_verified": True,
            "native_recipe_orders": orders,
            "native_recipe_checkpoint_sha256": recipe_digest,
            "verified_lighthouse_requirements": ["LH01", "LH02", "LH03", "LH04", "LH05"],
            "same_browser_export_played_to_both_ending_replays": True}


def verify_reference(reference: str, game: Path, evidence: Path) -> dict:
    context = _read_report(evidence / "run-context.json")
    if context != run_context():
        raise ValueError("Reference evidence belongs to a different build or CI attempt")
    before = _read_report(evidence / "linked-before.json")
    after = linked_digests(game)
    if before != after:
        raise ValueError("Linked resources changed since compilation")
    verified = []
    extra = {}
    if reference == "lighthouse":
        extra = _verify_lighthouse(game, evidence, after)
        verified.append("gameplay")
    elif reference == "professor":
        for order in ("archive-first", "witness-first"):
            report = _read_report(evidence / order / "dialogue-report.json")
            _require(report, ("passed", "native_both_endings_from_same_checkpoint",
                              "loaded_witness_knowledge_restored",
                              "loaded_archive_knowledge_restored"), order)
            if report.get("professor_hint_order") != order:
                raise ValueError(f"Expected Professor replay order: {order}")
            verified.append(order)
    elif reference == "station":
        report = _read_report(evidence / "station-report.json")
        _require(report, ("passed", "native_checkpoint_unchanged",
                          "native_loaded_alarm_inventory_power_cooling",
                          "native_loaded_timeout_and_retry_succeeded",
                          "native_evacuation_normal_and_escape_same_state",
                          "native_both_paths_reached_ending_from_pre_window_checkpoint",
                          "native_both_endings_same_visible_consequence"), reference)
        verified.append(reference)
    else:
        raise ValueError(f"Unknown reference: {reference}")
    return {"reference": reference, "verified_replays": verified,
            "linked_sha256": after, "run_context": context, **extra}


def main() -> int:
    if len(sys.argv) != 5 or sys.argv[1] not in ("record", "verify"):
        raise SystemExit("Usage: python -m adventure_studio.reference_acceptance record|verify lighthouse|professor|station GAME EVIDENCE")
    operation, reference = sys.argv[1:3]
    if reference not in ("lighthouse", "professor", "station"):
        raise ValueError(f"Unknown reference: {reference}")
    game, evidence = map(Path, sys.argv[3:5])
    if operation == "record":
        record_linked_game(game, evidence)
    else:
        target = evidence / "reference-report.json"
        # A failed retry must not leave the previous successful report
        # visible under the canonical acceptance filename.
        target.unlink(missing_ok=True)
        result = verify_reference(reference, game, evidence)
        # Write and close the complete JSON on the same filesystem before
        # publishing it atomically. Cleanup also covers publication errors.
        with tempfile.TemporaryDirectory(prefix=".reference-report-", dir=evidence) as temporary:
            staged = Path(temporary) / target.name
            staged.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n",
                              encoding="utf-8")
            os.replace(staged, target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
