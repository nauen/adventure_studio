"""Author ordered native SCUMM interactions without editing project JSON by hand."""

from __future__ import annotations

from collections import Counter
from dataclasses import replace
from hashlib import sha1, sha256
from math import isfinite
from pathlib import Path
import re
import tempfile
import unicodedata

from .scumm_named_calculation import CalculateWithNamedFormula, NamedCalculation
from .scumm_value_calculation import CALCULATE_GAME_VALUE_KIND, CalculateGameValueStep, calculation_from_form

from .scumm_music_loop import (
    MUSIC_POSITION_KINDS, MUSIC_POSITION_LABELS, MUSIC_WAIT_KIND, MUSIC_LOOP_CLEAR_KIND, MUSIC_LOOP_KIND,
    ClearMusicLoopStep, MusicLoopStep, MusicPositionStep,
)
from .scumm_music_stop_all import STOP_ALL_MUSIC_KIND, StopAllMusicStep
from .scumm_music_playback import MUSIC_PLAYBACK_ACTIONS, MusicPlaybackStep
from .scumm_music_parts import MUSIC_PART_ACTIONS, MusicPartStep, part_label, part_target
from .scumm_music_groups import (ASSIGN_MUSIC_GROUP, MUSIC_GROUP_ACTIONS, SET_MUSIC_GROUP_CAPACITY,
                                 SET_MUSIC_GROUP_LEVEL, AssignMusicGroupStep, SetMusicGroupCapacityStep,
                                 SetMusicGroupLevelStep, add_music_group, group_target, target_group)
from .scumm_music_master_level import (MASTER_MUSIC_LEVEL_READ, MASTER_MUSIC_LEVEL_SET,
                                     ReadMasterMusicLevelStep, SetMasterMusicLevelStep)
from .scumm_speech_placement import SpeechPlacement
from .studio_dialogue_list import direct_answer_ids, render_room_answer
from .scumm_project import (
    PUZZLE_FLAG_ACTIONS, PUZZLE_FLAG_SET, PUZZLE_FLAG_CLEAR, is_puzzle_flag, puzzle_flag_label, puzzle_flag_reference,
    puzzle_flag_form_target, puzzle_flag_form_value,
)
from .scumm_project import STOP_OTHER_SCRIPTS_KIND, StopOtherScriptsStep, NamedObjectClass
from .scumm_music_queue import (CLEAR_MUSIC_QUEUE_KIND, MUSIC_QUEUE_QUERIES, MUSIC_QUEUE_VALUE_KIND, QUEUE_MUSIC_KIND,
                               ClearMusicQueueStep, QueueMusicStartStep, SampleMusicQueueStep)
from .studio_screen_overlay import SCREEN_OVERLAY_KIND, ScreenOverlayStep, import_screen_overlay
from .scumm_room_notice import ROOM_NOTICE_KIND, ROOM_NOTICE_KINDS, TEXT_DEFAULT_MODES, RoomNoticeStep
from .scumm_cue_cases import CASES_CUE_KIND, CueCases, cue_cases_from_form
from .scumm_cue_repeat import CUE_REPEAT_ACTIONS, CueRepeatAction
from .scumm_cue_condition import (
    BRANCH_CUE_KIND, CONTINUE_CUE_KIND, BranchCue, ContinueCueIf,
    cue_operand_description, cue_operand_from_form, cue_operand_to_form, walk_cue_actions,
)
from .scumm_cue_local_layout import CUE_TEMPORARY_LABELS, CueTemporaryValue
from .scumm_glyph_code_copy import CAPTION_COPY_KIND, CopyGlyphCodeStep, GlyphCodeSource
from .scumm_live_caption import (CAPTION_SET_KIND, CAPTION_CLEAR_KIND, CAPTION_APPLY_KIND,
                                 SetCaptionValueStep, ClearCaptionValueStep, ApplyCaptionValueStep)
from .scumm_stamp_room_object import STAMP_ROOM_OBJECT, StampRoomObjectStep
from .scumm_actor_point_query import ACTOR_AT_POINT_KIND, ANY_ACTOR, SampleActorAtPoint
from .scumm_playfield_pixel import PLAYFIELD_PIXEL_VALUE, SamplePlayfieldPixelStep
from .scumm_palette_lookup import PALETTE_LOOKUP_KIND, SamplePaletteColorStep
from .scumm_player_switch import ORIGINAL_PLAYER, SWITCH_PLAYER_KIND, SwitchPlayerStep
from .scumm_game_state_sample import GAME_STATE_VALUE_KIND, SampleGameStateStep
from .scumm_room_box_queries import ROOM_BOX_ACTIONS, RoomBoxQuery, RoomBoxQueryKind, SampleRoomBoxStep
from .scumm_held_key import HELD_KEY_ACTION, HELD_KEY_NAMES, HeldKeySample
from .scumm_actor_local_value import (ACTOR_VALUE_READ_KIND, ACTOR_VALUE_SET_KIND, ActorLocalValue,
                                      ActorLocalReadStep, ActorLocalWriteStep)
from .scumm_actor_approach_width import (ACTOR_APPROACH_WIDTH_READ, ACTOR_APPROACH_WIDTH_SET,
                                        SampleActorApproachWidthStep, SetActorApproachWidthStep)
from .scumm_cursor import (CAPTURE_PLAYFIELD_CURSOR, OBJECT_IMAGE_CURSOR, RESTORE_PROJECT_CURSOR,
                           ObjectImageCursorStep, PlayfieldCursorStep, RestoreProjectCursorStep)
from .scumm_room_object_start import (START_ROOM_OBJECT_KIND, STOP_ROOM_OBJECT_KIND,
                                     StartRoomObjectStep, StopRoomObjectStep)
from .scumm_state_lists import SHUFFLE_STATE_LIST_KIND, ShuffleStateListStep
from .scumm_custom_verbs import ACTION_BAR_POSITION_LABELS, ACTION_BAR_SLOT_LABELS, ActionBarPositionStep, ActionBarSlotStep
from .scumm_action_room_image import ACTION_ROOM_IMAGE_KIND, RESTORE_ACTION_LABEL_KIND, RoomActionImageStep
from .scumm_action_position import ACTION_POSITION_AXES, ACTION_POSITION_KIND, SampleActionPositionStep
from .scumm_verb_presentation import (SCREEN_VERBS, VERB_AVAILABILITY_LABELS, VERB_PRESENTATION_KIND, VerbPresentationStep, VERB_SNAPSHOT_LABELS, VerbSnapshotStep,
                                     key_for_form, key_from_form)
from .scumm_walk_target import (
    FACE_ACTOR_KIND, FACE_OBJECT_KIND, FACE_TARGET_KINDS, FaceActorTargetStep,
    PLACE_OBJECT_KIND, PlaceActorAtObjectStep,
    WALK_TARGET_KINDS, WALK_TO_ACTOR_KIND, WALK_TO_OBJECT_KIND, WalkActorTargetStep,
)

from .scumm_charset_switch import TextCharsetColorsStep, TextCharsetStep, TEXT_CHARSET_COLORS_KIND, TEXT_CHARSET_LABELS, TEXT_CHARSET_PRELOAD_KIND, TEXT_CHARSET_RELEASE_KIND
from .scumm_project import REMOVE_PLACED_PROP_KIND, RemovePlacedPropStep, ACTOR_COSTUME_CHANGE_KIND, COSTUME_PRELOAD_KIND, COSTUME_PROTECTION_LABELS, COSTUME_EVICTION_HINT_KIND, INTERACTION_SEQUENCE_VERBS, ActorCostumeStep, CostumePreloadStep, CostumeProtectionStep, CostumeEvictionHintStep
from .scumm_project import (AnimateActorStep, DelayStep, TimedObjectStateStep, MoveActorStep, TransferActorZClipStep, WalkActorStep, StopActorStep, WaitActorStep, WaitActorDrawIdleStep, WaitAnimationMarkerStep, WaitRoomObjectStep,
                            FaceActorStep, ActorDrawLayerStep, ACTOR_DRAW_LAYER_KIND, ActorElevationStep, ACTOR_ELEVATION_KIND, ActorTalkColorStep, ActorTalkPositionStep, ActorZClipStep, FollowActorCameraStep, PanCameraStep, SetCameraStep, CameraScrollRangeStep, WaitCameraStep, GameDocument,
                            InteractionSequence, ObjectStateStep, SavedActorPositionStep, SAVED_ACTOR_POSITION_KIND, SAVED_ACTOR_POSITION_KINDS, WALK_TO_SAVED_POSITION_KIND, SetGameVariableStep, SelectGameValueStep, CHOICE_GAME_VALUE_KIND, MeasureGameValueGapStep, GAME_VALUE_GAP_KIND, ROOM_POINT_DISTANCE_KIND, SampleRoomPositionStep, SampleCalendarValueStep, CALENDAR_PARTS, CALENDAR_VALUE_KIND, SampleScreenActionStep, SCREEN_ACTION_VALUE_KIND, SampleMusicStatusStep, MUSIC_STATUS_VALUE_KIND, ROOM_POSITION_VALUE_KIND, OBJECT_DIRECTION_VALUE_KIND, OBJECT_IMAGE_MEASURES, ObjectClassStep, MoveObjectStep, RenameObjectStep, RenameActorStep, ACTOR_RENAME_KIND, PickupObjectStep,
                            InventoryHandoffStep, INVENTORY_HANDOFF_KINDS, INVENTORY_GIVE_KIND, INVENTORY_RETURN_KIND,
                            CombineInventoryStep, SharedRoomRoute, RemapSharedRoomRouteStep, ChangeRoomStep, RoomPreloadStep, RoomProtectionStep, RoomEvictionHintStep, EndGameStep, PauseGameStep, RestartGameStep, GameplayControlStep, GAMEPLAY_CONTROL_LABELS, ScriptedCheckpointStep, DrawScreenRectangleStep, MusicCueStep, MusicLevelStep, MUSIC_LEVEL_KIND, MusicAsset, ScreenFadeStep, ScreenTransitionStep, ScreenShakeStep,
                            SoundAsset, SoundEffectStep, VoiceLineStep, VoiceVariant,
                            DialogueVoiceCue, DialogueAnimationCue,
                            SpeakingSequenceTemplate, RoomCue, RoomCueStep, room_cue_inputs,
                            available_room_cues, canonical_json, game_variable_names, parse_document, resolve_sequence_use_rule)
from .story_document import parse_story_document
from .story_to_scumm import compile_story_to_scumm
from .studio_actors import (add_costume_frame, set_costume_speaking_pose, render_costume_frame,
                            costume_timeline_images, render_costume_preview,
                            render_costume_frame_sequence_preview, render_scaled_actor_pose, actor_pose_frame_choices)
from .scumm_costume import CostumeAnimation, CostumeDirection
from .scumm_proximity import DISTANCE_PREFIX, DistancePredicate
from .studio_proximity import parse_relative_distance
from .scumm_queued_game_actions import (
    AUTHORED_PLAYER_COMMAND_KIND, AUTHORED_PLAYER_VERBS, QUEUED_GAME_ACTIONS, AuthoredPlayerCommand, QueuedGameActionStep,
)
from .scumm_room_membership import ROOM_OBJECT_MEMBERSHIP_KIND
from .scumm_native_predicates import (ACTOR_ANIMATION_COUNT_PREFIX, ACTOR_LAYER_PREFIX, ACTOR_ELEVATION_PREFIX, ACTOR_SCALE_X_PREFIX, ACTOR_COSTUME, ACTOR_CURRENT_ANIMATION, ACTOR_FACING, ACTOR_FACING_LABELS, ACTOR_MOVING, ACTOR_IN_ROOM, ACTIVE_PLAYER, ROOM_CUE_RUNNING, ROOM_OBJECT_SCRIPT_RUNNING, ROOM_POSITION,
                                     ROOM_POSITION_PREFIXES, ASSIGNED_WALKBOX, GEOMETRIC_WALKBOX,
                                     ActorAnimationCountPredicate, ActorLayerPredicate, ActorElevationPredicate, ActorCurrentScalePredicate, ActorCostumePredicate, ActorCurrentAnimationPredicate, ActorFacingPredicate, INVENTORY_POSSESSED, WALKBOX_PREDICATES,
                                     OBJECT_CLASS, UNTOUCHABLE_CLASS, ObjectClassPredicate,
                                     INVENTORY_COUNT_TARGET, INVENTORY_POSITION_PREFIX, EMPTY_INVENTORY_POSITION, INVENTORY_OWNER_SUFFIX, is_inventory_condition, RoomPositionPredicate, InventoryCountPredicate, InventoryPositionPredicate, NativePredicate,
                                     RuntimePredicate, native_predicate_target)
from .scumm_actor_movement_animation import (ActorMovementAnimationStep, MOVEMENT_ANIMATION_KINDS,
                                               movement_animation_choices)
from .scumm_actor_cadence import ActorAnimationCadenceStep, ActorWalkPaceStep
from .scumm_actor_leave import ACTOR_LEAVE_KIND, ActorLeaveStep
from .scumm_actor_reset import ACTOR_RESET_KIND, ACTOR_RESET_MODES, ActorResetStep
from .scumm_queued_actor_turn import (HOLD_FIGURE_FACING_KIND, RELEASE_FIGURE_FACING_KIND, TURN_FIGURE_KIND,
                                      ActorTurnPolicyStep, QueuedActorTurnStep)
from .scumm_actor_scale import ActorScaleStep
from .scumm_actor_paths import ACTOR_FOLLOW_PATH_KIND, ACTOR_PATH_KINDS, ActorPathPolicyStep
from .scumm_actor_palette_mapping import ActorPaletteStep, CLASSIC_ACTOR_SHADOW_COLOR
from .scumm_palette_transition import ROOM_PALETTE_TRANSITION_KIND, RoomPaletteTransition, palette_transition_frames
from .scumm_frame_wait import DIALOGUE_STOP_KIND, DIALOGUE_WAIT_KIND, FRAME_WAIT_KIND, StopActiveMessage, WaitForActiveMessage, WaitScriptUpdates
from .scumm_room_palette_actions import RoomColor, RoomLight, RoomPaletteTransfer, apply_palette_action
from .scumm_room_shadow import (
    ACTOR_SHADOW_ON_KIND, ACTOR_SHADOW_OFF_KIND, ROOM_SHADOW_KIND, SHADOW_SOURCE_UNCHANGED,
    ActorShadowStep, RoomShadowStep,
)
from .scumm_room_cycle_speed import RoomCycleSpeed, native_cycle_ticks
from .scumm_room_palette_sets import RoomPaletteSwitch
from .scumm_assets import AUTHORED_OBJECT_CLASS_SLOTS, CAMERA_HOLD_MAX_TICKS, MAX_OBJECT_IMAGE_STATE, CameraCue, ObjectImageState, RoomAsset, RoomHotspot, ScaleCurve, UseRule, Walkbox, ZPlane, expected_vertical_scale, talk_opening_line_id


THOUGHT_KIND = "Gedanken einer Figur anzeigen"
ROOM_CYCLE_SPEED_KIND = "Farbzyklus steuern"
ACTOR_PALETTE_KIND = "Actor Kostümfarbe"
ACTOR_FIXED_SCALE_KIND = "Actor Größe festlegen"
ACTOR_WALKBOX_SCALE_KIND = "Actor Walkbox-Perspektive"
ACTOR_SCALE_KINDS = (ACTOR_FIXED_SCALE_KIND, ACTOR_WALKBOX_SCALE_KIND)
ACTOR_WALK_PACE_KIND = "Actor Lauftempo"
ACTOR_ANIM_CADENCE_KIND = "Actor Animationsrhythmus"
ACTOR_PACING_KINDS = (ACTOR_WALK_PACE_KIND, ACTOR_ANIM_CADENCE_KIND)
ROOM_PALETTE_SWITCH_KIND = "Raumpalette wechseln"
ROOM_COLOR_KIND = "Raumfarbe setzen"
ROOM_BRIGHTNESS_KIND = "Raumhelligkeit ändern"
ROOM_TINT_KIND = "Raumlicht färben"
ROOM_PALETTE_TRANSFER_LABELS = {"copy": "Raumfarbe kopieren", "swap": "Raumfarben tauschen"}
ROOM_PALETTE_ACTION_KINDS = (ROOM_COLOR_KIND, ROOM_BRIGHTNESS_KIND, ROOM_TINT_KIND,
                             *ROOM_PALETTE_TRANSFER_LABELS.values())


def room_camera_form_values(raw: str, room_name: str) -> tuple[int, int, str, bool]:
    """Read persisted native camera authoring into the Studio edit fields."""
    document = parse_document(raw)
    room = next((item for item in document.rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen")
    return (room.ego_start_x, room.ego_start_y, ";".join(map(camera_cue_text, room.camera_cues)),
            room.demo_walk_to_x is None)


def camera_cue_text(cue: CameraCue) -> str:
    if cue.operation in ("set", "pan"):
        return f"{cue.operation}:{cue.x}"
    if cue.operation == "hold":
        return f"hold:{cue.ticks}"
    return cue.operation


def room_camera_cue_steps(raw: str, room_name: str, instructions: str) -> tuple[CameraCue, ...]:
    """Parse and validate the same native cues used by the text and visual editors."""
    room = next((r for r in parse_document(raw).rooms if r.name == room_name), None)
    if room is None or not isinstance(instructions, str):
        raise ValueError("Bitte einen vorhandenen Raum und gültige Kameracues wählen")
    cues = []
    for step in (piece.strip() for piece in instructions.split(";")):
        if not step:
            if instructions.strip():
                raise ValueError("Leeren Kamera-Cue entfernen")
            continue
        match = re.fullmatch(r"(set|pan|hold)\s*:\s*(\d+)", step)
        if match:
            operation, value = match.group(1), int(match.group(2))
            if operation == "hold":
                if not 1 <= value <= CAMERA_HOLD_MAX_TICKS:
                    raise ValueError(f"Kamerapause benötigt 1–{CAMERA_HOLD_MAX_TICKS} native Ticks")
                cues.append(CameraCue("hold", ticks=value))
            else:
                if not 0 <= value < room.geometry.room_width:
                    raise ValueError("Kamera-X muss innerhalb des Raums liegen")
                cues.append(CameraCue(operation, value))
        elif step in ("wait", "follow_ego"):
            cues.append(CameraCue(step))
        else:
            raise ValueError(f"Ungültiger SCUMM-v6-Kamera-Cue: {step}")
    return tuple(cues)


def edit_room_camera_cues(raw: str, room_name: str, instructions: str,
                          action: str, index: int | None, kind: str | None = None,
                          value: int | None = None) -> str:
    """Edit only the textual draft; the native project changes on explicit save."""
    cues = list(room_camera_cue_steps(raw, room_name, instructions))
    if action not in ("append", "replace", "remove", "up", "down"):
        raise ValueError("Unbekannte Kamerafolgen-Aktion")
    if action != "append" and (type(index) is not int or not 0 <= index < len(cues)):
        raise ValueError("Bitte einen vorhandenen Kameraschritt auswählen")
    if action in ("append", "replace"):
        if kind in ("set", "pan", "hold"):
            if type(value) is not int:
                raise ValueError("Kameraschritt benötigt eine ganze Zahl")
            text = f"{kind}:{value}"
        elif kind in ("wait", "follow_ego"):
            text = kind
        else:
            raise ValueError("Bitte einen gültigen Kameraschritt wählen")
        cue, = room_camera_cue_steps(raw, room_name, text)
        if action == "append":
            cues.append(cue)
        else:
            cues[index] = cue
    elif action == "remove":
        del cues[index]
    else:
        adjacent = index + (-1 if action == "up" else 1)
        if not 0 <= adjacent < len(cues):
            raise ValueError("Kameraschritt kann nicht weiter verschoben werden")
        cues[index], cues[adjacent] = cues[adjacent], cues[index]
    return ";".join(map(camera_cue_text, cues))


def author_room_camera_plan(raw: str, room_name: str, start_x: int, start_y: int,
                            instructions: str, stationary_actor: bool = False) -> str:
    """Author the world-start, camera cues and optional explicit no-demo-walk."""
    document = parse_document(raw)
    room = next((item for item in document.rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen")
    if type(start_x) is not int or type(start_y) is not int:
        raise ValueError("Ego-Startkoordinaten müssen ganze Zahlen sein")
    if not 0 <= start_x < room.geometry.room_width or not 0 <= start_y < room.geometry.room_height:
        raise ValueError("Ego-Startkoordinaten liegen außerhalb des Raums")
    cues = room_camera_cue_steps(raw, room_name, instructions)
    if type(stationary_actor) is not bool:
        raise ValueError("Stationärer Actor muss ein Wahrheitswert sein")
    updated = replace(room, ego_start_x=start_x, ego_start_y=start_y,
                      camera_cues=tuple(cues),
                      demo_walk_to_x=None if stationary_actor else room.demo_walk_to_x,
                      demo_walk_to_y=None if stationary_actor else room.demo_walk_to_y)
    rooms = tuple(updated if item.name == room_name else item for item in document.rooms)
    return _checked(replace(document, rooms=rooms))


def ego_start_click_position(raw: str, room_name: str,
                             point: tuple[int, int]) -> tuple[int, int]:
    """Resolve a clicked world pixel without changing camera or project data."""
    room = next((r for r in parse_document(raw).rooms if r.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen")
    if (not isinstance(point, (tuple, list)) or len(point) != 2
            or any(type(v) is not int for v in point)
            or not 0 <= point[0] < room.geometry.room_width
            or not 0 <= point[1] < room.geometry.room_height):
        raise ValueError("Ego-Start erfordert ganzzahlige Weltpixel innerhalb des Raums")
    return point[0], point[1]


def render_ego_start_preview(raw: str, room_name: str,
                             draft: tuple[int, int] | None = None):
    """Show the normal room entry anchor, distinct from exit-specific arrivals."""
    from PIL import ImageDraw

    room = next((r for r in parse_document(raw).rooms if r.name == room_name), None)
    if room is None:
        return None
    image = render_room_walkbox_preview(raw, room_name, None)
    draw = ImageDraw.Draw(image)

    def marker(point, color):
        x, y = point
        draw.ellipse((x - 5, y - 5, x + 5, y + 5), outline=color, width=2)
        draw.line((x - 7, y, x + 7, y), fill=color)
        draw.line((x, y - 7, x, y + 7), fill=color)

    marker((room.ego_start_x, room.ego_start_y), (255, 190, 60))
    if draft is not None:
        marker(ego_start_click_position(raw, room_name, draft), (255, 255, 255))
    return image


ACTOR_TRANSFER_KIND = "Actor-Raumtransfer mit Z-Clipping"
ACTOR_MOVEMENT_KINDS = ("Actor laufen lassen", "Actor versetzen", ACTOR_TRANSFER_KIND)
OBJECT_MOVEMENT_KIND = "Objekt versetzen"
CAMERA_FOLLOW_EGO_KIND = "Kamera folgt Spielfigur"
CAMERA_PAN_KIND = "Kamera schwenken"
CAMERA_SET_KIND = "Kamera direkt setzen"
CAMERA_POSITION_KINDS = (CAMERA_PAN_KIND, CAMERA_SET_KIND)
CAMERA_BOUND_KIND = "Kamerabereich begrenzen"
CAMERA_RELEASE_KIND = "Kamerabereich freigeben"
PAUSE_GAME_KIND = "Spiel pausieren"
RESTART_GAME_KIND = "Neues Spiel starten"
PLAY_MENU_KINDS = (PAUSE_GAME_KIND, RESTART_GAME_KIND)
REMAP_SHARED_ROOM_ROUTE_KIND = "Gemeinsames Raumziel umschalten"
DRAW_SCREEN_RECTANGLE_KIND = "Farbfläche im Spiel zeichnen"
RESTORE_SCREEN_RECTANGLE_KIND = "Hintergrund im Bildausschnitt wiederherstellen"
CHECKPOINT_LABELS = {"save": "Zwischenstand sichern", "load": "Zwischenstand laden"}
CHECKPOINT_MUSIC_CHOICES = (
    ("Bisheriger Standard", "default"),
    ("Gespeicherte Musik wiederherstellen", "restore"),
    ("Laufende Musik beibehalten", "keep"),
)


def set_checkpoint_music_mode(raw: str, slot: int, mode: str) -> str:
    """Save one setting for every save/load action using the same game slot."""
    ScriptedCheckpointStep("save", slot)
    document = parse_document(raw)
    modes = dict(document.checkpoint_music_modes)
    if mode == "default":
        modes.pop(slot, None)
    else:
        modes[slot] = mode
    return _checked(replace(document, checkpoint_music_modes=tuple(sorted(modes.items()))))

CAMERA_SAVED_POSITION_KIND = "Kamera auf gemerkte Position setzen"
CAMERA_SAVED_PAN_KIND = "Kamera zu gemerkter Position schwenken"
CAMERA_SAVED_KINDS = (CAMERA_SAVED_POSITION_KIND, CAMERA_SAVED_PAN_KIND)


def action_movement_room(room_name: str, kind: str, target: str | None) -> str | None:
    if kind == ACTOR_TRANSFER_KIND:
        return target if target and target != room_name else None
    return room_name if kind in (*ACTOR_MOVEMENT_KINDS, OBJECT_MOVEMENT_KIND, STAMP_ROOM_OBJECT, *CAMERA_POSITION_KINDS) else None


def transfer_plane_choices(raw: str, source: str, destination: str, actor_id: str | None):
    document = parse_document(raw)
    room = next((r for r in document.rooms if r.name == destination), None)
    actor = next((a for a in document.actors if a.id == actor_id), None)
    if (room is None or actor is None or source == destination
            or not any(r.name == source for r in document.rooms)):
        return ()
    profile = dict(actor.room_zclips)
    # Room authoring retains planes 5–9, but the native transfer contract
    # accepts explicit Actor force-clip planes 1–4 only.
    choices = [("Automatik (0)", 0),
               *[(f"ZP{p.index:02d}", p.index) for p in room.zplanes if 1 <= p.index <= 4]]
    if destination == actor.room or destination in profile:
        choices.append(("Raumprofil (-1)", -1))
    if actor.restore_profile_on_entry and destination in profile:
        choices = [choice for choice in choices if choice[1] in (-1, profile[destination])]
    if actor.reset_zclip_on_room_entry and destination == actor.room:
        choices = [choice for choice in choices if choice[1] == -1]
    return tuple(choices)


def transfer_preview_plane(raw: str, destination: str, actor_id: str | None, plane):
    if plane != -1:
        return plane
    actor = next((a for a in parse_document(raw).actors if a.id == actor_id), None)
    if actor is None:
        return None
    return dict(actor.room_zclips).get(destination, actor.initial_zclip if actor.room == destination else None)


def action_movement_click_position(raw: str, room_name: str, kind: str,
                                   point: tuple[int, int]) -> tuple[int, int]:
    """Only native Actor movement or transfer interprets these fields as a footpoint."""
    if kind not in ACTOR_MOVEMENT_KINDS:
        raise ValueError("Bildauswahl nur für Actor-Laufziel, Versetzen oder Raumtransfer")
    return ego_start_click_position(raw, room_name, point)


def render_action_movement_preview(raw: str, room_name: str, kind: str,
                                   draft: tuple[int, int] | None = None, *, plane=None):
    """Show navigation and an optional destination mask, not a simulated movement path."""
    from PIL import Image, ImageDraw

    if kind not in ACTOR_MOVEMENT_KINDS:
        return None
    room = next((r for r in parse_document(raw).rooms if r.name == room_name), None)
    if room is None:
        return None
    image = render_room_walkbox_preview(raw, room_name, None)
    if kind == ACTOR_TRANSFER_KIND and type(plane) is int and plane > 0:
        mask = next((p for p in room.zplanes if p.index == plane), None)
        if mask is not None:
            opacity = Image.frombytes("L", image.size, mask.pixels).point([0, 100] + [0] * 254)
            image.paste((225, 75, 210), (0, 0, *image.size), opacity)
    if draft is not None:
        x, y = action_movement_click_position(raw, room_name, kind, draft)
        draw = ImageDraw.Draw(image)
        draw.ellipse((x - 5, y - 5, x + 5, y + 5), outline=(255, 255, 255), width=2)
        draw.line((x - 7, y, x + 7, y), fill=(255, 255, 255))
        draw.line((x, y - 7, x, y + 7), fill=(255, 255, 255))
    return image


def _movable_object(raw: str, room_name: str, target: str | None):
    from .scumm_assets import movable_room_object
    document = parse_document(raw)
    room = next((r for r in document.rooms if r.name == room_name), None)
    hotspot = movable_room_object(document, room_name, target) if room else None
    return room, hotspot


def object_movement_choices(document, room_name: str):
    from .scumm_assets import movable_room_object
    return tuple((label, target)
                 for room in sorted(document.rooms, key=lambda room: room.name != room_name)
                 for obj in room.hotspots
                 for label, target in ((f"Objekt: {obj.id}", obj.id) if room.name == room_name
                                       else (f"{room.name}: {obj.label or obj.id}", f"{room.name}::{obj.id}"),)
                 if movable_room_object(document, room_name, target) is not None)


def object_movement_click_position(raw: str, room_name: str, target: str,
                                  point: tuple[int, int]) -> tuple[int, int]:
    """Snap down to the containing native 8-pixel cell; never clip an image."""
    room, hotspot = _movable_object(raw, room_name, target)
    if hotspot is None:
        raise ValueError("Bitte ein Raumobjekt mit Bild auswählen (kein Inventargegenstand)")
    if (not isinstance(point, (tuple, list)) or len(point) != 2
            or any(type(v) is not int for v in point)
            or not 0 <= point[0] < room.geometry.room_width
            or not 0 <= point[1] < room.geometry.room_height):
        raise ValueError("Objektziel erfordert ganzzahlige Weltpixel im Raum")
    x, y = (v // 8 * 8 for v in point)
    if x + hotspot.width > room.geometry.room_width or y + hotspot.height > room.geometry.room_height:
        raise ValueError("Das vollständige Objektbild muss innerhalb des Raums liegen")
    return x, y


def render_object_movement_preview(raw: str, room_name: str, target: str,
                                   draft: tuple[int, int] | None = None):
    """Show the authored source rectangle and the proposed IM01 image footprint."""
    from PIL import Image, ImageDraw

    room, hotspot = _movable_object(raw, room_name, target)
    if hotspot is None:
        return None
    image = render_room_walkbox_preview(raw, room_name, None)
    draw = ImageDraw.Draw(image)
    if "::" not in target:
        draw.rectangle((hotspot.x, hotspot.y, hotspot.x + hotspot.width - 1,
                        hotspot.y + hotspot.height - 1), outline=(255, 190, 60), width=1)
    if draft is not None:
        x, y = object_movement_click_position(raw, room_name, target, draft)
        if (x, y) != tuple(draft):
            raise ValueError("Objektziel muss auf dem 8-Pixel-Raster liegen")
        sprite = Image.frombytes("P", (hotspot.width, hotspot.height), hotspot.sprite_pixels)
        sprite.putpalette([c for rgb in room.palette for c in rgb])
        image.paste(sprite.convert("RGB"), (x, y))
        draw.rectangle((x, y, x + hotspot.width - 1, y + hotspot.height - 1),
                       outline=(255, 255, 255), width=1)
    return image


def camera_pan_click_x(raw: str, room_name: str, point: tuple[int, int]) -> int:
    """A click supplies the native world X; its Y is not an action parameter."""
    return ego_start_click_position(raw, room_name, point)[0]


def camera_pan_viewport(raw: str, room_name: str, world_x: int) -> tuple[int, int, int, int]:
    """Ideal horizontal viewport at the requested center, clamped to room bounds.

    The right and bottom coordinates are exclusive; native timing and
    intermediate scrolling are deliberately not simulated.
    """
    room = next((r for r in parse_document(raw).rooms if r.name == room_name), None)
    if room is None or type(world_x) is not int or not 0 <= world_x < room.geometry.room_width:
        raise ValueError("Kamera-X muss ein ganzzahliges Weltpixel im Raum sein")
    geometry = room.geometry
    left = max(0, min(world_x - geometry.viewport_width // 2,
                      geometry.room_width - geometry.viewport_width))
    return left, 0, left + geometry.viewport_width, geometry.viewport_height


def render_camera_pan_preview(raw: str, room_name: str, world_x: int | None = None):
    """Render actual room art, ideal viewport and requested native camera X."""
    from PIL import Image, ImageDraw

    room = next((r for r in parse_document(raw).rooms if r.name == room_name), None)
    if room is None:
        return None
    size = room.geometry.room_width, room.geometry.room_height
    image = Image.frombytes("P", size, room.pixels)
    image.putpalette([c for rgb in room.palette for c in rgb])
    image = image.convert("RGB")
    if world_x is None:
        return image
    left, top, right, bottom = camera_pan_viewport(raw, room_name, world_x)
    draw = ImageDraw.Draw(image)
    draw.rectangle((left, top, right - 1, bottom - 1), outline=(80, 225, 255), width=2)
    effective_center = left + room.geometry.viewport_width // 2
    if effective_center != world_x:
        draw.line((effective_center, top, effective_center, bottom - 1), fill=(255, 190, 60), width=1)
    draw.line((world_x, top, world_x, bottom - 1), fill=(255, 255, 255), width=1)
    return image


def validate_action_movement_draft(room_name: str, kind: str, x, y, draft, *, target=None) -> None:
    """A picked point cannot be silently applied in another room or to another object."""
    expected = (room_name, x, y, target) if kind in (OBJECT_MOVEMENT_KIND, STAMP_ROOM_OBJECT) else (
        (room_name, x) if kind in CAMERA_POSITION_KINDS else (room_name, x, y))
    if kind in (*ACTOR_MOVEMENT_KINDS, OBJECT_MOVEMENT_KIND, STAMP_ROOM_OBJECT, *CAMERA_POSITION_KINDS) and draft is not None and draft != expected:
        raise ValueError("Bewegungsziel erneut im vorgesehenen Raum wählen oder X/Y direkt eingeben")


def native_hotspot_geometry(raw: str, room_name: str, hotspot_id: str):
    room = next((r for r in parse_document(raw).rooms if r.name == room_name), None)
    hotspot = next((h for h in room.hotspots if h.id == hotspot_id), None) if room else None
    return (hotspot.x, hotspot.y, hotspot.width, hotspot.height) if hotspot else None


def native_hotspot_click_position(raw: str, room_name: str, hotspot_id: str,
                                  point: tuple[int, int]) -> tuple[int, int]:
    """Validate a top-left world-pixel position using the actual object's size."""
    room = next((r for r in parse_document(raw).rooms if r.name == room_name), None)
    hotspot = next((h for h in room.hotspots if h.id == hotspot_id), None) if room else None
    if hotspot is None:
        raise ValueError("Bitte einen vorhandenen Hotspot auswählen")
    if (not isinstance(point, (tuple, list)) or len(point) != 2
            or any(type(v) is not int for v in point)):
        raise ValueError("Hotspot-Position erfordert ganzzahlige Weltpixel")
    x, y = point
    if not (0 <= x <= room.geometry.room_width - hotspot.width
            and 0 <= y <= room.geometry.room_height - hotspot.height):
        raise ValueError("Der vollständige Hotspot muss innerhalb des Raums liegen")
    return x, y


def author_hotspot_position(raw: str, room_name: str, hotspot_id: str, x: int, y: int) -> str:
    """Move a native hotspot or delegate exit placement to the existing author."""
    x, y = native_hotspot_click_position(raw, room_name, hotspot_id, (x, y))
    document = parse_document(raw)
    room = next(r for r in document.rooms if r.name == room_name)
    hotspot = next(h for h in room.hotspots if h.id == hotspot_id)
    if hotspot.authored_image_bounds and x != hotspot.x and x%8:
        raise ValueError("Native Objektbildfläche: X muss auf einem 8-Pixel-Streifen liegen (Vielfaches von 8).")
    if hotspot.exit_destination is not None:
        return author_exit_position(raw, room_name, hotspot_id, x, y)
    updated = replace(hotspot, x=x, y=y, authored_hotspot_position=True)
    return _checked(replace(document, rooms=tuple(
        replace(r, hotspots=tuple(updated if h.id == hotspot_id else h for h in r.hotspots))
        if r.name == room_name else r for r in document.rooms)))


def author_object_approach_direction(raw: str, room_name: str, hotspot_id: str,
                                     direction: str | None) -> str:
    """Change one native object setting without moving its Story hotspot."""
    document = parse_document(raw)
    room = next((r for r in document.rooms if r.name == room_name), None)
    if room is None or all(h.id != hotspot_id for h in room.hotspots):
        raise ValueError("Bitte ein vorhandenes Raumobjekt wählen.")
    updated = replace(room, hotspots=tuple(replace(h, approach_direction=direction)
                                          if h.id == hotspot_id else h for h in room.hotspots))
    return _checked(replace(document, rooms=tuple(updated if r.name == room_name else r
                                                   for r in document.rooms)))


def author_story_subtitles(raw: str, room_name: str, placement: SpeechPlacement | None) -> str:
    """Set the shared story-text area in a room without altering individual cues."""
    document = parse_document(raw)
    if not any(r.name == room_name for r in document.rooms):
        raise ValueError("Bitte einen vorhandenen Raum wählen.")
    return _checked(replace(document, rooms=tuple(
        replace(r, story_subtitles=placement) if r.name == room_name else r
        for r in document.rooms)))


def author_object_feedback(raw: str, room_name: str, hotspot_id: str,
                           pickup_text: str | None, use_miss_text: str | None) -> str:
    """Set the ordinary native pickup and unmatched-use responses for one object."""
    document = parse_document(raw)
    room = next((r for r in document.rooms if r.name == room_name), None)
    if room is None or all(h.id != hotspot_id for h in room.hotspots):
        raise ValueError("Bitte ein vorhandenes Raumobjekt wählen.")
    updated = replace(room, hotspots=tuple(
        replace(h, pickup_text=pickup_text, use_miss_text=use_miss_text)
        if h.id == hotspot_id else h for h in room.hotspots))
    from .scumm_project import reconcile_changed_voice_cues
    return _checked(reconcile_changed_voice_cues(replace(document, rooms=tuple(
        updated if r.name == room_name else r for r in document.rooms))))


OBJECT_CLASS_ACTIONS = ("Objektklasse setzen", "Objektklasse entfernen")


def named_object_class_action_target(obj, slot):
    return f"property:{obj}:{slot}"


def resolve_named_object_class_action(document, kind, target, amount):
    if kind not in OBJECT_CLASS_ACTIONS or not isinstance(target, str) or not target.startswith("property:"):
        return target, amount
    token, _, index = target.rpartition(":")
    # limit: domain: UI token encodes an existing one- or two-digit NamedObjectClass.slot.
    if not index.isascii() or not index.isdecimal() or len(index) > 2:
        raise ValueError("Bitte eine vorhandene Objekteigenschaft wählen.")
    slot = int(index)
    if not any(item.slot == slot for item in document.object_classes):
        raise ValueError("Bitte eine vorhandene Objekteigenschaft wählen.")
    return token.removeprefix("property:"), slot


def named_object_class_condition_target(target, slot):
    return f"{target}@{slot}"


def create_object_class(raw: str, label: str) -> tuple[str, int]:
    document = parse_document(raw)
    if not isinstance(label, str) or not label.strip():
        raise ValueError("Bitte einen Namen für die Objekteigenschaft eingeben.")
    label = unicodedata.normalize("NFC", label.strip())
    for item in document.object_classes:
        if item.label.casefold() == label.casefold():
            return raw, item.slot

    def class_steps(steps):
        return {step.class_id for step in walk_cue_actions(steps) if isinstance(step, ObjectClassStep)}

    occupied = {item.slot for item in document.object_classes}
    for sequence in document.interaction_sequences:
        occupied.update(class_steps(sequence.steps))
        if isinstance(sequence.condition_native, ObjectClassPredicate):
            occupied.add(sequence.condition_native.class_id)
        occupied.update(value for _, target, _, value in sequence.condition_tail
                        if target.startswith(f"native:{OBJECT_CLASS}:") and type(value) is int)
    for cue in document.room_cues:
        occupied.update(class_steps((*cue.steps, *cue.on_cancel)))
    free = AUTHORED_OBJECT_CLASS_SLOTS - occupied
    if not free:
        raise ValueError("Alle nativen Klassenplätze für eigene Objekteigenschaften sind belegt.")
    slot = min(free)
    item = NamedObjectClass(slot, label)
    return _checked(replace(document, object_classes=(*document.object_classes, item))), slot


def author_object_starting_classes(raw: str, room_name: str, hotspot_id: str, slots) -> str:
    document = parse_document(raw)
    room = next((r for r in document.rooms if r.name == room_name), None)
    if room is None or all(h.id != hotspot_id for h in room.hotspots):
        raise ValueError("Bitte ein vorhandenes Raumobjekt wählen.")
    available = {item.slot for item in document.object_classes}
    if (not isinstance(slots, (tuple, list)) or any(type(slot) is not int or slot not in available for slot in slots)
            or len(set(slots)) != len(slots)):
        raise ValueError("Für das Raumobjekt vorhandene Starteigenschaften einmalig auswählen.")
    updated = replace(room, hotspots=tuple(replace(h, initial_object_classes=tuple(sorted(slots)))
                                          if h.id == hotspot_id else h for h in room.hotspots))
    return _checked(replace(document, rooms=tuple(updated if r.name == room_name else r
                                                   for r in document.rooms)))


def author_object_parent(raw: str, room_name: str, hotspot_id: str,
                         parent_id: str | None, state: int | None) -> str:
    document = parse_document(raw)
    room = next((r for r in document.rooms if r.name == room_name), None)
    if room is None or not any(h.id == hotspot_id for h in room.hotspots):
        raise ValueError("Bitte ein Objekt im gewählten Raum auswählen.")
    updated = replace(room, hotspots=tuple(
        replace(h, parent_id=parent_id, parent_state=state) if h.id == hotspot_id else h
        for h in room.hotspots))
    return _checked(replace(document, rooms=tuple(
        updated if r.name == room_name else r for r in document.rooms)))


def render_native_hotspot_preview(raw: str, room_name: str, hotspot_id: str | None,
                                  position: tuple[int, int] | None = None):
    """Show saved interaction rectangles on the real room art, plus an optional draft."""
    from PIL import Image, ImageDraw

    room = next((r for r in parse_document(raw).rooms if r.name == room_name), None)
    if room is None:
        return None
    size = room.geometry.room_width, room.geometry.room_height
    image = Image.frombytes("P", size, room.pixels)
    image.putpalette([c for rgb in room.palette for c in rgb])
    image = image.convert("RGB")
    draw = ImageDraw.Draw(image)
    for h in sorted(room.hotspots, key=lambda h: h.id == hotspot_id):
        color = (255, 190, 60) if h.id == hotspot_id else (80, 225, 255)
        draw.rectangle((h.x, h.y, h.x + h.width - 1, h.y + h.height - 1),
                       outline=color, width=1)
        draw.text((h.x, max(0, h.y - 12)), h.id, fill=color, stroke_width=1, stroke_fill=(0, 0, 0))
    if position is not None:
        x, y = native_hotspot_click_position(raw, room_name, hotspot_id, position)
        h = next(h for h in room.hotspots if h.id == hotspot_id)
        draw.rectangle((x, y, x + h.width - 1, y + h.height - 1),
                       outline=(255, 255, 255), width=1)
    return image


def _exit_arrival_target(raw, room_name, hotspot_id):
    document = parse_document(raw)
    source = next((r for r in document.rooms if r.name == room_name), None)
    hotspot = next((h for h in source.hotspots if h.id == hotspot_id), None) if source else None
    target = next((r for r in document.rooms if r.name == hotspot.exit_destination), None) if hotspot else None
    return hotspot, target


def exit_arrival_objects(raw: str, room_name: str, hotspot_id: str):
    """Offer only objects in this connection's destination."""
    hotspot, target = _exit_arrival_target(raw, room_name, hotspot_id)
    if target is None:
        return (), None
    return tuple((f"{obj.label} ({obj.id})", obj.id) for obj in target.hotspots), hotspot.arrival_object


def exit_arrival_info(raw: str, room_name: str, hotspot_id: str):
    """Resolve destination, explicit arrival and normal Ego start."""
    hotspot, target = _exit_arrival_target(raw, room_name, hotspot_id)
    if target is None:
        return None
    arrival = hotspot.arrival_position
    if hotspot.arrival_object is not None:
        obj = next(obj for obj in target.hotspots if obj.id == hotspot.arrival_object)
        arrival = (obj.x, obj.y)
    return target.name, arrival, (target.ego_start_x, target.ego_start_y)


def exit_arrival_click_position(raw: str, room_name: str, hotspot_id: str,
                                point: tuple[int, int]) -> tuple[int, int]:
    info = exit_arrival_info(raw, room_name, hotspot_id)
    if info is None:
        raise ValueError("Bitte einen vorhandenen Raumausgang wählen")
    target = next(r for r in parse_document(raw).rooms if r.name == info[0])
    if (not isinstance(point, (tuple, list)) or len(point) != 2
            or any(type(v) is not int for v in point)
            or not 0 <= point[0] < target.geometry.room_width
            or not 0 <= point[1] < target.geometry.room_height):
        raise ValueError("Ankunft erfordert ganzzahlige Weltpixel innerhalb des Zielraums")
    return point[0], point[1]


def render_exit_arrival_preview(raw: str, room_name: str, hotspot_id: str,
                                 draft: tuple[int, int] | None = None, *, draft_object: str | None = None):
    """Render the destination's saved navigation and entry markers."""
    from PIL import ImageDraw

    info = exit_arrival_info(raw, room_name, hotspot_id)
    if info is None:
        return None
    destination, saved, default = info
    image = render_room_walkbox_preview(raw, destination, None)
    draw = ImageDraw.Draw(image)
    def marker(point, color):
        x, y = point
        draw.ellipse((x - 5, y - 5, x + 5, y + 5), outline=color, width=2)
        draw.line((x - 7, y, x + 7, y), fill=color, width=1)
        draw.line((x, y - 7, x, y + 7), fill=color, width=1)

    marker(default, (80, 225, 255))
    if saved is not None:
        marker(saved, (255, 190, 60))
    if draft_object is not None:
        _, target = _exit_arrival_target(raw, room_name, hotspot_id)
        obj = next((obj for obj in target.hotspots if obj.id == draft_object), None)
        if obj is None:
            raise ValueError("Eintrittsobjekt ist nicht im gewählten Zielraum.")
        marker((obj.x, obj.y), (255, 255, 255))
    elif draft is not None:
        marker(exit_arrival_click_position(raw, room_name, hotspot_id, draft), (255, 255, 255))
    return image


def actor_placement_click_position(raw: str, actor_id: str, room_name: str,
                                   point: tuple[int, int]) -> tuple[int, int]:
    document = parse_document(raw)
    actor = next((a for a in document.actors if a.id == actor_id), None)
    room = next((r for r in document.rooms if r.name == room_name), None)
    if actor is None or room is None:
        raise ValueError("Bitte einen vorhandenen Actor und Zielraum wählen")
    if actor.talk_hotspot is not None and actor.room != room_name:
        raise ValueError("Vor dem Raumwechsel die NPC-Dialogbindung entfernen")
    if (not isinstance(point, (tuple, list)) or len(point) != 2
            or any(type(v) is not int for v in point)
            or not 0 <= point[0] < room.geometry.room_width
            or not 0 <= point[1] < room.geometry.room_height):
        raise ValueError("Actor-Position erfordert ganzzahlige Weltpixel innerhalb des Zielraums")
    return point[0], point[1]


def render_actor_placement_preview(raw: str, actor_id: str, room_name: str,
                                   draft: tuple[int, int] | None = None):
    """Show initial actor anchor points, not a simulated runtime rendering."""
    from PIL import ImageDraw

    document = parse_document(raw)
    if (not any(a.id == actor_id for a in document.actors)
            or not any(r.name == room_name for r in document.rooms)):
        return None
    image = render_room_walkbox_preview(raw, room_name, None)
    draw = ImageDraw.Draw(image)

    def marker(x, y, color, label=None):
        draw.ellipse((x - 4, y - 4, x + 4, y + 4), outline=color, width=1)
        draw.line((x - 6, y, x + 6, y), fill=color)
        draw.line((x, y - 6, x, y + 6), fill=color)
        if label:
            draw.text((x + 7, max(0, y - 15)), label, fill=color,
                      stroke_width=1, stroke_fill=(0, 0, 0))

    for actor in sorted(document.actors, key=lambda a: a.id == actor_id):
        if actor.room == room_name:
            color = (255, 190, 60) if actor.id == actor_id else (80, 225, 255)
            marker(actor.x, actor.y, color, actor.id)
    if draft is not None:
        x, y = actor_placement_click_position(raw, actor_id, room_name, draft)
        marker(x, y, (255, 255, 255))
    return image


def author_exit_position(raw: str, room_name: str, hotspot_id: str, x: int, y: int, *,
                         arrival_position=..., arrival_object=...) -> str:
    """Place an existing exit; an explicit None resets its optional arrival position."""
    document = parse_document(raw)
    room = next((item for item in document.rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen")
    exit_hotspot = next((h for h in room.hotspots
                         if h.id == hotspot_id and h.exit_destination is not None), None)
    if exit_hotspot is None:
        raise ValueError("Bitte einen vorhandenen Raumausgang wählen")
    if exit_hotspot.authored_image_bounds and type(x) is int and x != exit_hotspot.x and x%8:
        raise ValueError("Native Objektbildfläche: X muss auf einem 8-Pixel-Streifen liegen (Vielfaches von 8).")
    if arrival_object is not ... and arrival_object is not None and arrival_position is ...:
        arrival_position = None
    if arrival_position is not ... and arrival_object is ...:
        arrival_object = None
    updated = replace(exit_hotspot, x=x, y=y, authored_exit_position=True,
                      arrival_position=exit_hotspot.arrival_position if arrival_position is ... else arrival_position,
                      arrival_object=exit_hotspot.arrival_object if arrival_object is ... else arrival_object)
    room = replace(room, hotspots=tuple(updated if h.id == hotspot_id else h for h in room.hotspots))
    return _checked(replace(document, rooms=tuple(room if r.name == room_name else r
                                                  for r in document.rooms)))


def author_exit_connection(raw: str, room_name: str, hotspot_id: str,
                           destination: str | None) -> str:
    """Attach or remove a free connection without replacing the underlying object."""
    document = parse_document(raw)
    room = next((r for r in document.rooms if r.name == room_name), None)
    hotspot = next((h for h in room.hotspots if h.id == hotspot_id), None) if room else None
    if hotspot is None:
        raise ValueError("Bitte ein vorhandenes Raumobjekt wählen")
    if hotspot.exit_destination is not None and not hotspot.authored_exit_connection:
        raise ValueError("Generierte Rätsel- und Rückausgänge können hier nicht geändert werden")
    if destination is None:
        if not hotspot.authored_exit_connection:
            raise ValueError("Das Objekt hat keine freie Raumverbindung")
        updated = replace(hotspot, exit_destination=None, authored_exit_connection=False,
                          authored_exit_position=False, arrival_position=None, arrival_object=None, shared_room_route=None)
    else:
        if destination == room_name or destination not in {r.name for r in document.rooms}:
            raise ValueError("Bitte einen anderen vorhandenen Zielraum wählen")
        if destination != hotspot.exit_destination:
            if hotspot.arrival_position is not None:
                raise ValueError("Vor Zieländerung die individuellen Ankunftskoordinaten zurücksetzen")
            if hotspot.arrival_object is not None:
                raise ValueError("Vor Zieländerung das Eintrittsobjekt zurücksetzen.")
        updated = replace(hotspot, exit_destination=destination, authored_exit_connection=True)
    room = replace(room, hotspots=tuple(updated if h.id == hotspot_id else h for h in room.hotspots))
    return _checked(replace(document, rooms=tuple(room if r.name == room_name else r
                                                  for r in document.rooms)))


def room_walkbox_form_values(raw: str, room_name: str, index: int) -> tuple[str, int | None]:
    """Return stored geometry and Z-mask; a new box has no existing values."""
    room = next((room for room in parse_document(raw).rooms if room.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen")
    if type(index) is not int or not 1 <= index <= 254:
        raise ValueError("Walkbox-Nummer muss zwischen 1 und 254 liegen")
    if index > len(room.walkboxes):
        return "", None
    box = room.walkboxes[index - 1]
    points = box.corners[:3] if box.corners[2] == box.corners[3] else box.corners
    return "; ".join(f"{x},{y}" for x, y in points), box.mask


def refresh_walkbox_geometry_selection(raw: str, room_name: str, index: int, previous):
    """Do not clear typed or clicked corners for an unchanged stored box."""
    document = parse_document(raw)
    corners, _layer = room_walkbox_form_values(raw, room_name, index)
    context = (document.id, room_name, index, corners)
    if context == previous:
        return None
    return context, corners


def refresh_walkbox_mask_selection(raw: str, room_name: str, index: int, previous):
    """Refresh a walkbox layer only if its authoritative assignment changed."""
    document = parse_document(raw)
    _corners, layer = room_walkbox_form_values(raw, room_name, index)
    context = (document.id, room_name, index, layer)
    if context == previous:
        return None
    return context, layer


def _walkbox_draft_points(room: RoomAsset, text: str) -> list[tuple[int, int]]:
    if not text.strip():
        return []
    parts = [part.strip() for part in text.split(";")]
    if len(parts) > 4:
        raise ValueError("Maximal vier Eckpunkte; letzten Punkt entfernen oder neu beginnen")
    points = []
    for part in parts:
        if not re.fullmatch(r"\d+\s*,\s*\d+", part):
            raise ValueError("Eckpunkte als x,y; x,y eingeben")
        x, y = map(int, part.split(","))
        if not 0 <= x < room.geometry.room_width or not 0 <= y < room.geometry.room_height:
            raise ValueError("Eckpunkt liegt außerhalb des Raums")
        if (x, y) in points:
            raise ValueError("Eckpunkt ist bereits vorhanden")
        points.append((x, y))
    return points


def edit_room_walkbox_draft(raw: str, room_name: str, text: str,
                            point: tuple[int, int] | None, *, corner: int | None = None) -> str:
    """Append, replace one indexed point or undo, without authoring."""
    room = next((item for item in parse_document(raw).rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen")
    points = _walkbox_draft_points(room, text)
    if corner is not None and (type(corner) is not int or not 1 <= corner <= len(points)
                               or point is None):
        raise ValueError("Bitte einen vorhandenen Eckpunkt zum Verschieben wählen")
    if point is None:
        if points:
            points.pop()
    else:
        if (not isinstance(point, (tuple, list)) or len(point) != 2
                or any(type(value) is not int for value in point)):
            raise ValueError("Keine gültige Weltpixelkoordinate")
        if corner is None:
            points.append(tuple(point))
        else:
            points[corner - 1] = tuple(point)
        points = _walkbox_draft_points(room, "; ".join(f"{x},{y}" for x, y in points))
    return "; ".join(f"{x},{y}" for x, y in points)


def _shared_walkbox_border(first: Walkbox, second: Walkbox) -> bool:
    """Require a positive-length shared edge, not merely one common corner."""
    for polygon_a, polygon_b in ((first.corners, second.corners),):
        for i in range(4):
            ax, ay = polygon_a[i]
            bx, by = polygon_a[(i + 1) % 4]
            vx, vy = bx - ax, by - ay
            for j in range(4):
                cx, cy = polygon_b[j]
                dx, dy = polygon_b[(j + 1) % 4]
                if vx * (cy - ay) - vy * (cx - ax):
                    continue
                if vx * (dy - ay) - vy * (dx - ax):
                    continue
                if (vx and min(max(ax, bx), max(cx, dx)) >
                        max(min(ax, bx), min(cx, dx))) or (
                        not vx and min(max(ay, by), max(cy, dy)) >
                        max(min(ay, by), min(cy, dy))):
                    return True
    return False


def author_room_walkbox(raw: str, room_name: str, index: int, corners_text: str) -> str:
    """Create or replace one convex native walkbox without inventing box routes."""
    document = parse_document(raw)
    room = next((room for room in document.rooms if room.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen")
    if type(index) is not int or not 1 <= index <= 254:
        raise ValueError("Walkbox-Nummer muss zwischen 1 und 254 liegen")
    if index > len(room.walkboxes) + 1:
        raise ValueError("Walkboxen müssen lückenlos ab 1 angelegt werden")
    parts = [part.strip() for part in corners_text.split(";")]
    if len(parts) not in (3, 4):
        raise ValueError("Drei oder vier Eckpunkte im Uhrzeigersinn erforderlich")
    points = []
    for part in parts:
        if not re.fullmatch(r"\d+\s*,\s*\d+", part):
            raise ValueError("Eckpunkte als x,y; x,y; x,y (optional x,y) eingeben")
        points.append(tuple(int(value.strip()) for value in part.split(",")))
    width, height = room.geometry.room_width, room.geometry.room_height
    if any(not 0 <= x < width or not 0 <= y < height for x, y in points):
        raise ValueError(f"Walkbox-Eckpunkte müssen innerhalb {width} × {height} liegen")
    count = len(points)
    turns = []
    for i in range(count):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % count]
        x3, y3 = points[(i + 2) % count]
        turns.append((x2 - x1) * (y3 - y2) - (y2 - y1) * (x3 - x2))
    if any(turn <= 0 for turn in turns):
        raise ValueError("Walkbox muss ein nicht entartetes, konvexes Polygon im Uhrzeigersinn sein")
    if count == 3:
        # SCUMM v6 BOXD always stores four vertices. Repeat the last triangle
        # vertex rather than silently extending the authored walking area.
        points.append(points[-1])
    boxes = list(room.walkboxes)
    if index <= len(boxes):
        boxes[index - 1] = replace(boxes[index - 1], corners=tuple(points))
        # Preserve already-valid authored edges. Imported/legacy matrices may
        # describe other geometries; do not make unrelated edits impossible.
        for first, second in _direct_box_links(room):
            if index not in (first, second):
                continue
            if (_shared_walkbox_border(room.walkboxes[first - 1], room.walkboxes[second - 1])
                    and not _shared_walkbox_border(boxes[first - 1], boxes[second - 1])):
                raise ValueError(f"BOXM-Verbindung {first}-{second} verliert ihre gemeinsame Kante. "
                                 "Bitte zuerst diese Verbindung entfernen.")
    else:
        boxes.append(Walkbox(tuple(points)))
    routes = room.box_routes
    if len(boxes) > len(room.walkboxes) and routes:
        # Newly appended box starts isolated; existing paths remain unchanged.
        # BOXM edges are only recomputed after explicit connection authoring.
        new_index = len(boxes)
        routes = tuple(tuple(row) + (None,) for row in routes) + (
            tuple([None] * new_index + [new_index]),)
    rooms = tuple(replace(item, walkboxes=tuple(boxes), box_routes=routes)
                  if item.name == room_name else item for item in document.rooms)
    return _checked(replace(document, rooms=rooms))




def author_room_walkbox_zplane(raw: str, room_name: str, box_index: int, zplane_index: int) -> str:
    """Assign a native room ZPxx layer to an existing walkbox, without changing routes."""
    document = parse_document(raw)
    room = next((item for item in document.rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen")
    if type(box_index) is not int or not 1 <= box_index <= len(room.walkboxes):
        raise ValueError("Eine vorhandene Walkbox-Nummer wählen")
    if type(zplane_index) is not int or not 0 <= zplane_index <= len(room.zplanes):
        raise ValueError("Z-Ebene muss 0 oder eine vorhandene PNG-Z-Maske sein")
    boxes = list(room.walkboxes)
    boxes[box_index - 1] = replace(boxes[box_index - 1], mask=zplane_index)
    rooms = tuple(replace(item, walkboxes=tuple(boxes)) if item.name == room_name else item
                  for item in document.rooms)
    return _checked(replace(document, rooms=rooms))



def room_walkbox_gate_form_values(raw: str, room_name: str, door_id: str | None = None
                                  ) -> tuple[tuple[str, ...], str | None, int | None, bool]:
    """Select a local open-state Use target and restore its own gate settings."""
    room = next((item for item in parse_document(raw).rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen")
    rules = {rule.target_id: rule for rule in room.use_rules
             if rule.open_target and rule.destination_room is None and not rule.hide_target}
    choices = tuple(rules)
    if door_id not in rules:
        door_id = next((key for key, rule in rules.items() if rule.unlock_walkbox is not None),
                       choices[0] if choices else None)
    rule = rules.get(door_id)
    return choices, door_id, rule.unlock_walkbox if rule else None, rule.reversible_walkbox if rule else False


def author_room_walkbox_gate(raw: str, room_name: str, door_id: str,
                             box_index: int | None, reversible: bool = False) -> str:
    """Attach or explicitly remove a real SCUMM-v6 box unlock on a door Use rule.

    This is a persistent rule parameter, never user-supplied script source.
    The door's existing successful inventory Use action changes the box state.
    """
    if type(reversible) is not bool:
        raise ValueError("Reversibles Tür-Gate muss ein Wahrheitswert sein")
    document = parse_document(raw)
    room = next((item for item in document.rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen")
    if box_index is not None and (type(box_index) is not int or not 1 <= box_index <= len(room.walkboxes)):
        raise ValueError("Eine vorhandene Walkbox-Nummer wählen")
    matching = [rule for rule in room.use_rules if rule.target_id == door_id]
    if len(matching) != 1 or not matching[0].open_target:
        raise ValueError("Tür benötigt eine bestehende Use-Regel mit Open-State")
    if box_index is None:
        if reversible or matching[0].unlock_walkbox is None:
            raise ValueError("Bitte eine bestehende Tür-Walkbox-Zuordnung zum Entfernen wählen")
    elif any(rule.unlock_walkbox == box_index and rule.target_id != door_id
             for rule in room.use_rules):
        raise ValueError("Walkbox ist bereits einer anderen Tür zugeordnet")
    rules = tuple(replace(rule, unlock_walkbox=box_index,
                          reversible_walkbox=reversible)
                  if rule.target_id == door_id else rule for rule in room.use_rules)
    rooms = tuple(replace(item, use_rules=rules) if item.name == room_name else item
                  for item in document.rooms)
    return _checked(replace(document, rooms=rooms))


def author_use_rule(raw: str, room_name: str, target_id: str,
                    item_id: str | None, response: str = "", *,
                    source_item_id: str | None = None) -> str:
    """Edit a specific operand pair; an unqualified legacy edit needs a unique target."""
    document = parse_document(raw)
    room = next((r for r in document.rooms if r.name == room_name), None)
    if room is None or not any(h.id == target_id for h in room.hotspots):
        raise ValueError("Bitte ein vorhandenes Raumobjekt wählen")
    matching = [r for r in room.use_rules if r.target_id == target_id
                and (source_item_id is None or r.item_id == source_item_id)]
    if len(matching) > 1:
        raise ValueError("Bitte einen eindeutigen Use-Inventargegenstand wählen")
    existing = matching[0] if matching else None
    if existing is None and source_item_id is not None and item_id != source_item_id:
        raise ValueError("Keine authorierte Use-Regel für den gewählten Inventargegenstand vorhanden")
    if existing is not None and not existing.authored:
        raise ValueError("Story-generierte Use-Regel kann hier nicht ersetzt werden")
    if existing is not None and item_id != existing.item_id and any(
            seq.room == room_name and seq.hotspot_id == target_id and seq.verb == "Use"
            and (seq.use_item_id is None or seq.use_item_id == existing.item_id)
            for seq in document.interaction_sequences):
        raise ValueError("Use-Regel ist an eine Erfolgssequenz gebunden")
    if item_id is None:
        if existing is None:
            raise ValueError("Keine authorierte Use-Regel vorhanden")
        rules = tuple(r for r in room.use_rules if r != existing)
    else:
        if not isinstance(response, str) or not response.strip():
            raise ValueError("Use-Antwort darf nicht leer sein")
        rule = (replace(existing, item_id=item_id, response=response.strip()) if existing
                else UseRule(item_id, target_id, response.strip(), authored=True))
        rules = tuple(rule if r == existing else r for r in room.use_rules) if existing else (*room.use_rules, rule)
    return _checked(replace(document, rooms=tuple(
        replace(r, use_rules=rules) if r.name == room_name else r for r in document.rooms)))


def author_use_consumption(raw: str, room_name: str, target_id: str, consume: bool,
                           *, item_id: str | None = None) -> str:
    """Set or reset consumption on exactly the chosen inventory Use rule."""
    if type(consume) is not bool:
        raise ValueError("Inventarverbrauch muss ein Wahrheitswert sein")
    document = parse_document(raw)
    room = next((item for item in document.rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen")
    matching = [rule for rule in room.use_rules if rule.target_id == target_id
                and (item_id is None or rule.item_id == item_id)]
    if len(matching) != 1:
        raise ValueError("Bitte einen eindeutigen Inventargegenstand einer vorhandenen Use-Regel wählen")
    rules = tuple(replace(rule, consume_item=consume) if rule == matching[0] else rule
                  for rule in room.use_rules)
    return _checked(replace(document, rooms=tuple(
        replace(item, use_rules=rules) if item.name == room_name else item
        for item in document.rooms)))


def author_room_box_connections(raw: str, room_name: str, connections: str) -> str:
    """Author touching box links and deterministic shortest-hop native BOXM routes.

    A link '1-2' is bidirectional. Empty input explicitly disconnects all
    boxes. The reserved native box zero remains inaccessible. Each route
    destination stores the immediate next box, not the final destination.
    """
    document = parse_document(raw)
    room = next((item for item in document.rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen")
    count = len(room.walkboxes)
    if count < 2:
        raise ValueError("BOXM-Verbindungen benötigen mindestens zwei Walkboxen")

    graph = {index: set() for index in range(1, count + 1)}
    tokens = [part.strip() for part in connections.split(";") if part.strip()]
    for token in tokens:
        match = re.fullmatch(r"(\d+)\s*-\s*(\d+)", token)
        if match is None:
            raise ValueError("BOXM-Verbindungen als 1-2; 2-3 eingeben")
        first, second = map(int, match.groups())
        if not 1 <= first <= count or not 1 <= second <= count or first == second:
            raise ValueError(f"Ungültige BOXM-Verbindung {token}: Boxen 1 bis {count}, ohne Selbstverbindung")
        if not _shared_walkbox_border(room.walkboxes[first - 1], room.walkboxes[second - 1]):
            raise ValueError(f"Walkboxen {first} und {second} haben keine gemeinsame Kante")
        graph[first].add(second)
        graph[second].add(first)

    matrix = [[None] * (count + 1) for _ in range(count + 1)]
    matrix[0][0] = 0
    for start in range(1, count + 1):
        matrix[start][start] = start
        queue = [start]
        first_hop = {start: start}
        for current in queue:
            for neighbor in sorted(graph[current]):
                if neighbor not in first_hop:
                    first_hop[neighbor] = neighbor if current == start else first_hop[current]
                    queue.append(neighbor)
        for destination, next_box in first_hop.items():
            matrix[start][destination] = next_box

    routes = tuple(tuple(row) for row in matrix)
    rooms = tuple(replace(item, box_routes=routes) if item.name == room_name else item
                  for item in document.rooms)
    return _checked(replace(document, rooms=rooms))


def _direct_box_links(room: RoomAsset) -> tuple[tuple[int, int], ...]:
    matrix = room.box_routes
    return tuple((first, second)
                 for first in range(1, len(matrix))
                 for second in range(first + 1, len(matrix))
                 if matrix[first][second] == second and matrix[second][first] == first)


def render_room_walkbox_preview(raw: str, room_name: str, selected_index: int | None,
                                draft_text: str | None = None, *, background=None):
    """Render saved world-space geometry without changing the native document."""
    from PIL import Image, ImageDraw

    room = next((item for item in parse_document(raw).rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen")
    size = room.geometry.room_width, room.geometry.room_height
    image = Image.frombytes("P", size, room.pixels)
    image.putpalette([c for rgb in room.palette for c in rgb])
    image = image.convert("RGB")
    if background is not None:
        if background.size != size or background.mode != "RGB":
            raise ValueError("Vorschau-Hintergrund muss der Raumgröße entsprechen")
        image = background.copy()
    if type(selected_index) is int and 1 <= selected_index <= len(room.walkboxes):
        mask = room.walkboxes[selected_index - 1].mask
        plane = next((item for item in room.zplanes if item.index == mask), None)
        if plane is not None:
            opacity = Image.frombytes("L", size, plane.pixels).point([0, 100] + [0] * 254)
            image.paste((225, 75, 210), (0, 0, *size), opacity)

    draw = ImageDraw.Draw(image, "RGBA")
    centers = {}
    labels = []
    for index, box in enumerate(room.walkboxes, 1):
        points = box.corners[:3] if box.corners[2] == box.corners[3] else box.corners
        center = tuple(round(sum(point[axis] for point in points) / len(points))
                       for axis in (0, 1))
        centers[index] = center
        selected = index == selected_index
        draw.polygon(points, fill=(255, 190, 60, 45) if selected else (65, 225, 120, 35))
        labels.append((index, points, center, box.mask))

    # Draw outlines after fills, with the selected outline on top of shared edges.
    for index, points, center, mask in sorted(labels, key=lambda item: item[0] == selected_index):
        color = (255, 190, 60, 255) if index == selected_index else (65, 225, 120, 255)
        draw.line((*points, points[0]), fill=color, width=2)
    for first, second in _direct_box_links(room):
        draw.line((centers[first], centers[second]), fill=(80, 225, 255, 255), width=2)
    for index, points, (x, y), mask in labels:
        label = f"{index} / Z{mask}"
        bounds = draw.textbbox((0, 0), label)
        w, h = bounds[2] - bounds[0], bounds[3] - bounds[1]
        left = max(0, min(size[0] - w - 4, x - w // 2 - 2))
        top = max(0, min(size[1] - h - 4, y - h // 2 - 2))
        draw.rectangle((left, top, left + w + 4, top + h + 4), fill=(15, 20, 25, 255))
        draw.text((left + 2 - bounds[0], top + 2 - bounds[1]), label, fill=(255, 255, 255, 255))
    if draft_text is not None:
        points = _walkbox_draft_points(room, draft_text)
        if len(points) > 1:
            path = points + [points[0]] if len(points) >= 3 else points
            draw.line(path, fill=(255, 255, 255, 255), width=2)
        for index, (x, y) in enumerate(points, 1):
            draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(255, 255, 255, 255))
            draw.text((max(0, min(size[0] - 8, x + 5)), max(0, min(size[1] - 12, y - 12))),
                      str(index), fill=(255, 255, 255, 255), stroke_width=1,
                      stroke_fill=(0, 0, 0, 255))
    return image


def walkbox_link_click_index(raw: str, room_name: str, point: tuple[int, int]) -> int:
    """Select a unique convex walkbox; shared boundaries are intentionally ambiguous."""
    x, y = ego_start_click_position(raw, room_name, point)
    room = next(r for r in parse_document(raw).rooms if r.name == room_name)
    hits = []
    for index, box in enumerate(room.walkboxes, 1):
        corners = box.corners
        cross = [(b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])
                 for a, b in zip(corners, corners[1:] + corners[:1])]
        if all(v >= 0 for v in cross) or all(v <= 0 for v in cross):
            hits.append(index)
    if len(hits) != 1:
        raise ValueError("Bitte eindeutig innerhalb einer Walkbox klicken")
    return hits[0]


def edit_room_box_links(raw: str, room_name: str, connections: str,
                        first: int, second: int, connect: bool) -> str:
    """Edit a reciprocal edge in the draft using the existing native route validator."""
    room = next((r for r in parse_document(raw).rooms if r.name == room_name), None)
    if (room is None or any(type(i) is not int or not 1 <= i <= len(room.walkboxes)
                            for i in (first, second)) or first == second or type(connect) is not bool):
        raise ValueError("Bitte zwei unterschiedliche vorhandene Walkboxen auswählen")
    draft = parse_document(author_room_box_connections(raw, room_name, connections))
    draft_room = next(r for r in draft.rooms if r.name == room_name)
    links = set(_direct_box_links(draft_room))
    edge = tuple(sorted((first, second)))
    if connect:
        links.add(edge)
    else:
        links.discard(edge)
    updated = "; ".join(f"{a}-{b}" for a, b in sorted(links))
    author_room_box_connections(raw, room_name, updated)
    return updated


def render_room_box_links_preview(raw: str, room_name: str, connections: str,
                                  first: int | None = None, second: int | None = None):
    """Show draft edges on saved geometry without modifying the input document."""
    from PIL import ImageDraw

    candidate = author_room_box_connections(raw, room_name, connections)
    room = next(r for r in parse_document(candidate).rooms if r.name == room_name)
    image = render_room_walkbox_preview(candidate, room_name, None)
    draw = ImageDraw.Draw(image)
    for index, color in ((first, (255, 190, 60)), (second, (255, 255, 255))):
        if type(index) is int and 1 <= index <= len(room.walkboxes):
            points = room.walkboxes[index - 1].corners
            draw.line((*points, points[0]), fill=color, width=2)
    if (type(first) is int and type(second) is int and first != second
            and 1 <= first <= len(room.walkboxes) and 1 <= second <= len(room.walkboxes)
            and tuple(sorted((first, second))) in _direct_box_links(room)):
        def center(index):
            points = room.walkboxes[index - 1].corners
            return tuple(round(sum(p[axis] for p in points) / len(points)) for axis in (0, 1))
        draw.line((center(first), center(second)), fill=(255, 255, 255), width=2)
    return image


def room_box_connections_context(raw: str, room_name: str):
    room = next((item for item in parse_document(raw).rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen")
    return room.name, room.walkboxes, room.box_routes, sha256(raw.encode("utf-8")).hexdigest()


def refresh_room_box_connections(raw: str, room_name: str, previous):
    context = room_box_connections_context(raw, room_name)
    if context == previous:
        return None
    return (context, *room_box_connections_form_values(raw, room_name),
            list(range(1, len(context[1]) + 1)))


def room_box_connections_form_values(raw: str, room_name: str) -> tuple[str, str]:
    """Recover direct reciprocal links, never confuse indirect next hops with edges."""
    room = next((item for item in parse_document(raw).rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen")
    if not room.box_routes:
        return "", "Keine explizite BOXM-Matrix; Walkboxen sind beim Export getrennt."
    matrix = room.box_routes
    links = "; ".join(f"{first}-{second}" for first, second in _direct_box_links(room))
    if len(room.walkboxes) == 1 and matrix == ((0, None), (None, 1)):
        return links, "Gespeicherte BOXM-Matrix ist verlustfrei darstellbar."
    try:
        rebuilt = parse_document(author_room_box_connections(raw, room_name, links))
        candidate = next(item for item in rebuilt.rooms if item.name == room_name)
        if candidate.box_routes == matrix:
            return links, "Gespeicherte BOXM-Matrix ist verlustfrei darstellbar."
    except ValueError:
        pass
    return links, ("Achtung: Gespeicherte BOXM-Matrix ist nicht verlustfrei als "
                   "beidseitige Kanten darstellbar. Angezeigt werden nur direkte "
                   "beidseitige Verbindungen. Erst explizites Übernehmen berechnet "
                   "die Matrix aus gültigen Kanten neu.")


def room_scale_form_values(raw: str, room_name: str, slot: int) -> tuple[int, int, int, int, str]:
    """Read the selected persisted SCAL slot and its actual box assignments."""
    document = parse_document(raw)
    room = next((item for item in document.rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen")
    if type(slot) is not int or not 1 <= slot <= 4:
        raise ValueError("SCAL-Slot muss zwischen 1 und 4 liegen")
    curve = next((item for item in room.scale_curves if item.slot == slot), None)
    if curve is None:
        return (80, 70, 255, 155,
                ",".join(str(i) for i, box in enumerate(room.walkboxes, 1)
                         if box.scale_slot is None))
    assigned = ",".join(str(i) for i, box in enumerate(room.walkboxes, 1)
                        if box.scale_slot == slot)
    return curve.scale1, curve.y1, curve.scale2, curve.y2, assigned


def author_room_scale_curve(raw: str, room_name: str, slot: int, scale1: int,
                            y1: int, scale2: int, y2: int, box_indices: str) -> str:
    """Set a SCAL curve and its complete assignment list, preserving other slots and BOXM."""
    document = parse_document(raw)
    room = next((item for item in document.rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen")
    if not room.walkboxes:
        raise ValueError("SCAL benötigt mindestens eine vorhandene Walkbox")
    height = room.geometry.room_height
    if (type(slot) is not int or not 1 <= slot <= 4
        or any(type(v) is not int for v in (scale1, y1, scale2, y2))
        or not 1 <= scale1 <= 255 or not 1 <= scale2 <= 255
        or not 0 <= y1 < y2 < height):
        raise ValueError(f"SCAL: Slot 1–4, Skalierung 1–255 und 0 ≤ y1 < y2 < {height} eingeben")
    if room.scale_slots is not None and any(room.scale_slots):
        raise ValueError("Vorhandene rohe SCAL-Daten dürfen nicht still überschrieben werden")
    tokens = [part.strip() for part in box_indices.split(",")] if box_indices.strip() else []
    if ((not tokens and not any(curve.slot == slot for curve in room.scale_curves))
            or any(not re.fullmatch(r"[1-9]\d*", part) for part in tokens)):
        raise ValueError("Walkbox-Nummern als 1,2,3 eingeben")
    indices = tuple(int(part) for part in tokens)
    if len(set(indices)) != len(indices) or any(i > len(room.walkboxes) for i in indices):
        raise ValueError(f"Walkbox-Nummern müssen eindeutig zwischen 1 und {len(room.walkboxes)} liegen")
    curve = ScaleCurve(slot, scale1, y1, scale2, y2)
    curves = tuple(sorted(tuple(item for item in room.scale_curves if item.slot != slot)
                          + (curve,), key=lambda item: item.slot))
    boxes = tuple(replace(box, scale=255, scale_slot=slot) if index in indices
                  else replace(box, scale_slot=None) if box.scale_slot == slot else box
                  for index, box in enumerate(room.walkboxes, start=1))
    updated = replace(room, walkboxes=boxes, scale_curves=curves, scale_slots=None)
    rooms = tuple(updated if item.name == room_name else item for item in document.rooms)
    return _checked(replace(document, rooms=rooms))


def scale_curve_click(raw: str, room_name: str, point: tuple[int, int],
                      anchor: str, y1: int, y2: int) -> tuple[int, int]:
    """Move one Y anchor using a world-space pixel; retain the other anchor."""
    _, y = ego_start_click_position(raw, room_name, point)
    if anchor not in ("upper", "lower") or any(type(v) is not int for v in (y1, y2)):
        raise ValueError("Bitte einen gültigen SCAL-Anker wählen")
    upper, lower = (y, y2) if anchor == "upper" else (y1, y)
    room = next(r for r in parse_document(raw).rooms if r.name == room_name)
    if not 0 <= upper < lower < room.geometry.room_height:
        raise ValueError("Oberer SCAL-Anker muss vor dem unteren liegen")
    return upper, lower


def scale_preview_mask_index(raw: str, room_name: str, box_index: int, zclip: int = 0) -> int:
    """Resolve the selected preview plane: automatic BOXD, explicit ZP, or no mask.

    -1 is an editor-only comparison mode, never a native force-clip value.
    Explicit overrides follow the existing Actor force-clip range 1..4.
    """
    room = next((r for r in parse_document(raw).rooms if r.name == room_name), None)
    if (room is None or type(box_index) is not int or not 1 <= box_index <= len(room.walkboxes)
            or type(zclip) is not int or zclip not in (-1, 0, 1, 2, 3, 4)):
        raise ValueError("Bitte vorhandene Walkbox und gültige Z-Vorschau wählen")
    index = room.walkboxes[box_index - 1].mask if zclip == 0 else max(0, zclip)
    if index and not any(p.index == index for p in room.zplanes):
        raise ValueError("Gewählte Z-Ebene fehlt im Raum")
    return index


def scale_object_state_choices(raw: str, room_name: str, object_id: str | None):
    """Offer only image states actually present in the selected room object."""
    room = next((r for r in parse_document(raw).rooms if r.name == room_name), None)
    obj = next((h for h in room.hotspots if h.id == object_id), None) if room else None
    return _scale_object_states(obj)


def _scale_object_states(obj: RoomHotspot | None) -> tuple[int, ...]:
    if obj is None or obj.sprite_pixels is None:
        return ()
    return (0, *(number for number, _ in obj.image_states()))


def _validate_scale_object_layers(raw: str, room_name: str, layers):
    room = next((r for r in parse_document(raw).rooms if r.name == room_name), None)
    if room is None or not isinstance(layers, (tuple, list)):
        raise ValueError("Bitte einen vorhandenen Raum und eine Objektfolge wählen")
    objects = {obj.id: obj for obj in room.hotspots}
    result = []
    seen = set()
    for entry in layers:
        if not isinstance(entry, (tuple, list)) or len(entry) != 2:
            raise ValueError("Objektfolge benötigt Objekt-ID und Bildzustand")
        object_id, state = entry
        if (not isinstance(object_id, str) or object_id in seen or type(state) is not int
                or state not in _scale_object_states(objects.get(object_id))):
            raise ValueError("Objektfolge enthält ein doppeltes Objekt oder einen ungültigen Bildzustand")
        seen.add(object_id)
        result.append((object_id, state))
    return room, tuple(result)


def edit_scale_object_layers(raw: str, room_name: str, layers, action: str,
                             object_id: str, state: int):
    """Edit a temporary ordered composition; first entry drawn first."""
    _, layers = _validate_scale_object_layers(raw, room_name, layers)
    entries = list(layers)
    index = next((i for i, pair in enumerate(entries) if pair[0] == object_id), None)
    if action == "set":
        _validate_scale_object_layers(raw, room_name, ((object_id, state),))
        if index is None:
            entries.append((object_id, state))
        else:
            entries[index] = (object_id, state)
    elif action == "clear":
        entries.clear()
    elif action in ("remove", "earlier", "later"):
        if index is None:
            raise ValueError("Bitte ein Objekt aus der Kompositionsfolge wählen")
        if action == "remove":
            entries.pop(index)
        else:
            target = index + (-1 if action == "earlier" else 1)
            if not 0 <= target < len(entries):
                raise ValueError("Objekt kann nicht weiter verschoben werden")
            entries[index], entries[target] = entries[target], entries[index]
    else:
        raise ValueError("Unbekannte Kompositionsaktion")
    return tuple(entries)


def render_scale_object_layer(raw: str, room_name: str, object_id: str | None,
                              state: int, plane_index: int):
    """Compatibility entry point for a single-object preview."""
    return render_scale_object_layers(raw, room_name,
        () if object_id is None else ((object_id, state),), plane_index)


def render_scale_object_layers(raw: str, room_name: str, layers, plane_index: int):
    """Compose opaque authored objects in explicitly selected editor order.

    ScummC scc_roobj.c emits opaque SMAP data (transparent index -1).
    ScummVM gfx.cpp decodeMask replaces the corresponding opaque strip
    mask when a plane exists, but skips a missing plane. This is a static
    comparison, not the native object redraw queue or engine ordering.
    """
    from PIL import Image

    room, layers = _validate_scale_object_layers(raw, room_name, layers)
    if type(plane_index) is not int or not 0 <= plane_index <= 9:
        raise ValueError("Bitte vorhandenen Raum und gültige Z-Ebene wählen")
    size = room.geometry.room_width, room.geometry.room_height
    art = Image.frombytes("P", size, room.pixels)
    palette = [c for rgb in room.palette for c in rgb]
    art.putpalette(palette)
    art = art.convert("RGB")
    plane = next((p for p in room.zplanes if p.index == plane_index), None)
    if plane_index and plane is None:
        raise ValueError("Gewählte Z-Ebene fehlt im Raum")
    mask = (Image.frombytes("L", size, plane.pixels).point([0, 255] + [0] * 254)
            if plane else Image.new("L", size))
    objects = {obj.id: obj for obj in room.hotspots}
    for object_id, state in layers:
        if state == 0:
            continue
        obj = objects[object_id]
        image = obj.image_state(state)
        position = (obj.x // 8 * 8, obj.y)
        from .scumm_object_background_key import compose_object_indices

        sprite = Image.frombytes("P", (obj.width, obj.height),
                                 compose_object_indices(room, obj, state, obj.object_background_key))
        sprite.putpalette(palette)
        art.paste(sprite.convert("RGB"), position)
        if 1 <= plane_index <= len(image.masks):
            pixels = image.masks[plane_index - 1]
            mask.paste(Image.frombytes("L", (obj.width, obj.height), pixels).point(
                [0, 255] + [0] * 254), position)
    return art, mask


def _scale_actor_pose_info(raw: str, room_name: str, entry):
    if not isinstance(entry, (tuple, list)) or len(entry) not in (5, 7):
        raise ValueError("Actor-Probe benötigt Actor, X, Y, Richtung, Z-Ebene und optional Animation/Frame")
    actor_id, x, y, direction, zclip = entry[:5]
    animation, frame_id = entry[5:] if len(entry) == 7 else ("stand", None)
    if not isinstance(actor_id, str):
        raise ValueError("Bitte einen vorhandenen Actor wählen")
    frames = actor_pose_frame_choices(raw, actor_id, animation, direction)
    if not frames or (frame_id is not None and frame_id not in frames):
        raise ValueError("Kein Bildframe für diese Actor-Animation und Blickrichtung vorhanden")
    x, y = ego_start_click_position(raw, room_name, (x, y))
    index = walkbox_link_click_index(raw, room_name, (x, y))
    room = next(r for r in parse_document(raw).rooms if r.name == room_name)
    box = room.walkboxes[index - 1]
    scale = box.scale
    if box.scale_slot is not None:
        curve = next((c for c in room.scale_curves if c.slot == box.scale_slot), None)
        if curve is None:
            raise ValueError("Walkbox besitzt keine authorierte SCAL-Kurve")
        scale = expected_vertical_scale(y, y1=curve.y1, scale1=curve.scale1,
                                       y2=curve.y2, scale2=curve.scale2)
    if type(scale) is not int or not 1 <= scale <= 255:
        raise ValueError("Actor-Probe benötigt eine Skalierung von 1–255")
    plane = scale_preview_mask_index(raw, room_name, index, zclip)
    pose = (actor_id, x, y, direction, zclip)
    if len(entry) == 7:
        pose += (animation, frame_id if frame_id is not None else frames[0])
    return pose, index, scale, plane


def _validate_scale_actor_poses(raw: str, room_name: str, poses):
    if not isinstance(poses, (tuple, list)):
        raise ValueError("Bitte eine Actor-Kompositionsfolge wählen")
    entries = []
    seen = set()
    for entry in poses:
        info = _scale_actor_pose_info(raw, room_name, entry)
        actor_id = info[0][0]
        if actor_id in seen:
            raise ValueError("Jeder Actor darf nur einmal in der Vorschau vorkommen")
        seen.add(actor_id)
        entries.append(info)
    return entries


def edit_scale_actor_poses(raw: str, room_name: str, poses, action: str,
                           actor_id: str | None, point, direction, zclip, *,
                           animation: str = "stand", frame_id: str | None = None):
    """Update a temporary world pose; no Actor or Costume data is changed."""
    if action == "clear":
        return ()
    if action == "remove":
        # Permit removing an entry invalidated by an edited SCAL draft.
        if not isinstance(poses, (tuple, list)) or not any(p[0] == actor_id for p in poses):
            raise ValueError("Bitte einen Actor aus der Komposition wählen")
        return tuple(p for p in poses if p[0] != actor_id)
    if action != "set" or point is None or not isinstance(point, (tuple, list)) or len(point) != 2:
        raise ValueError("Bitte einen Actor und eine eindeutige Walkbox-Position wählen")
    entry = (actor_id, *point, direction, zclip)
    if animation != "stand" or frame_id is not None:
        entry += (animation, frame_id)
    entry = _scale_actor_pose_info(raw, room_name, entry)[0]
    entries = list(poses)
    index = next((i for i, p in enumerate(entries) if p[0] == actor_id), None)
    if index is None:
        entries.append(entry)
    else:
        entries[index] = entry
    _validate_scale_actor_poses(raw, room_name, entries)
    return tuple(entries)


def render_scale_actor_poses(raw: str, room_name: str, poses, object_layers=(), *, background=None):
    """Composite still poses by increasing world Y, preserving insertion order for ties.

    This editor ordering is deliberately not a claim about native actor IDs or
    script layers. Each pose has its own walkbox scale and selected Z-mask.
    """
    from PIL import ImageChops

    art, _ = render_scale_object_layers(raw, room_name, object_layers, 0)
    if background is not None:
        if background.size != art.size or background.mode != "RGB":
            raise ValueError("Actor-Vorschau benötigt einen RGB-Raumhintergrund")
        art = background.copy()
    samples = []
    masks = {}
    for entry, index, scale, plane in sorted(_validate_scale_actor_poses(raw, room_name, poses),
                                              key=lambda info: info[0][2]):
        actor_id, x, y, direction, _ = entry[:5]
        animation, frame_id = entry[5:] if len(entry) == 7 else ("stand", None)
        pose, offset, frame = render_scaled_actor_pose(raw, actor_id, direction, scale,
                                                      animation=animation, frame_id=frame_id)
        left, top = x + offset[0], y + offset[1]
        if plane:
            if plane not in masks:
                _, masks[plane] = render_scale_object_layers(raw, room_name, object_layers, plane)
            occluded = masks[plane].crop((left, top, left + pose.width, top + pose.height))
            pose.putalpha(ImageChops.multiply(pose.getchannel("A"), ImageChops.invert(occluded)))
        art.paste(pose, (left, top), pose)
        samples.append((actor_id, index, x, y, direction, scale, pose.height, plane, frame))
    return art, tuple(samples)


def render_room_scale_preview(raw: str, room_name: str, slot: int, scale1: int,
                              y1: int, scale2: int, y2: int, box_indices: str,
                              *, point: tuple[int, int] | None = None,
                              actor_id: str | None = None, direction: str = "S", zclip: int = 0,
                              object_id: str | None = None, object_state: int = 1,
                              object_layers=None, actor_poses=(), animation: str = "stand",
                              frame_id: str | None = None, show_geometry: bool = True):
    """Render a validated SCAL draft with optional authored animation poses.

    Sample only a uniquely selected walkbox that will use this slot after save.
    The still preview uses approximate scaling and explicit editor object
    order, not native costume rasterization or runtime redraw order.
    """
    from PIL import ImageChops, ImageDraw

    candidate = author_room_scale_curve(raw, room_name, slot, scale1, y1, scale2, y2, box_indices)
    room = next(r for r in parse_document(candidate).rooms if r.name == room_name)
    if type(show_geometry) is not bool:
        raise ValueError("Geometrieanzeige benötigt einen booleschen Wert")
    layers = object_layers if object_layers is not None else (
        () if object_id is None else ((object_id, object_state),))
    background, _ = render_scale_object_layers(candidate, room_name, layers, 0)
    image = (render_room_walkbox_preview(candidate, room_name, None, background=background)
             if show_geometry else background)
    draw = ImageDraw.Draw(image, "RGBA")
    if show_geometry:
        for box in room.walkboxes:
            if box.scale_slot == slot:
                draw.polygon(box.corners, fill=(80, 225, 255, 35))
                draw.line((*box.corners, box.corners[0]), fill=(80, 225, 255, 255), width=2)
        width = room.geometry.room_width
        draw.line((0, y1, width - 1, y1), fill=(80, 225, 255, 255), width=2)
        draw.line((0, y2, width - 1, y2), fill=(255, 190, 60, 255), width=2)
    sample = None
    if actor_poses:
        return render_scale_actor_poses(candidate, room_name, actor_poses, layers, background=image)
    if point is not None:
        x, y = ego_start_click_position(raw, room_name, point)
        try:
            index = walkbox_link_click_index(candidate, room_name, (x, y))
        except ValueError:
            index = None
        if index is not None and room.walkboxes[index - 1].scale_slot == slot:
            scale = expected_vertical_scale(y, y1=y1, scale1=scale1, y2=y2, scale2=scale2)
            if actor_id is not None:
                pose, offset, _ = render_scaled_actor_pose(raw, actor_id, direction, scale,
                                                          animation=animation, frame_id=frame_id)
                left, top = x + offset[0], y + offset[1]
                plane_index = scale_preview_mask_index(candidate, room_name, index, zclip)
                if plane_index:
                    _, mask = render_scale_object_layers(candidate, room_name, layers, plane_index)
                    occluded = mask.crop((left, top, left + pose.width, top + pose.height))
                    visible_alpha = ImageChops.multiply(pose.getchannel("A"), ImageChops.invert(occluded))
                    pose.putalpha(visible_alpha)
                image.paste(pose, (left, top), pose)
                height = pose.height
            else:
                height = max(1, round(48 * scale / 255))
                head = max(1, height // 6)
                half = max(1, height // 5)
                top = y - height + 1
                color = (255, 255, 255, 255)
                draw.ellipse((x - head, top, x + head, top + 2 * head), fill=color)
                draw.line((x, top + 2 * head, x, y - height // 3), fill=color, width=max(1, height // 10))
                draw.line((x - half, y - height // 2, x + half, y - height // 2), fill=color, width=2)
                draw.line((x - half, y, x, y - height // 3, x + half, y), fill=color, width=2)
            sample = (index, x, y, scale, height)
    return image, sample


def validate_background_width(current: int, width: int) -> None:
    # ScummVM scumm.h: gfxUsageBits has 410 eight-pixel screen strips.
    if type(width) is not int or width < current or width % 8 or width > 410 * 8:
        raise ValueError("Raumbreite darf nur nach rechts wachsen (8-Pixel-Schritte, höchstens 3280 Pixel)")


def import_room_background(raw: str, room_name: str, png_path: str,
                           expand_width: bool = False) -> str:
    """Import opaque PNG pixels, optionally extending the room to the right."""
    from PIL import Image

    document = parse_document(raw)
    room = next((r for r in document.rooms if r.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen")
    palette = list(room.palette)
    indices = {rgb: i for i, rgb in reversed(tuple(enumerate(palette)))}
    size = (room.geometry.room_width, room.geometry.room_height)
    try:
        with Path(png_path).open("rb") as file:
            header = file.read(25)
            file.seek(0)
            with Image.open(file) as source:
                if source.format != "PNG" or source.height != size[1] or (
                        not expand_width and source.width != size[0]):
                    raise ValueError(f"Raumhintergrund benötigt echtes PNG in {size[0]} × {size[1]} Pixel")
                if source.width != size[0]:
                    validate_background_width(size[0], source.width)
                width = source.width
                # PNG IHDR bit depth; Pillow otherwise silently reduces RGB16 to RGB8.
                if header[24] > 8 or getattr(source, "n_frames", 1) != 1:
                    raise ValueError("Raumhintergrund benötigt ein statisches PNG mit maximal 8 Bit pro Kanal")
                rgba = source.convert("RGBA")
            pixels = bytearray()
            for red, green, blue, alpha in rgba.getdata():
                if alpha != 255:
                    raise ValueError("Raumhintergrund muss vollständig deckend sein")
                rgb = (red, green, blue)
                if rgb not in indices:
                    if len(palette) == 256:
                        raise ValueError("Raumpalette einschließlich vorhandener Farben überschreitet 256 Einträge")
                    indices[rgb] = len(palette)
                    palette.append(rgb)
                pixels.append(indices[rgb])
    except (OSError, Image.DecompressionBombError) as error:
        raise ValueError(f"PNG-Raumhintergrund nicht lesbar: {error}") from error
    zplanes = room.zplanes
    if width != size[0]:
        # Existing world coordinates are unchanged; newly added columns are transparent.
        padding = bytes(width - size[0])
        zplanes = tuple(replace(plane, pixels=b"".join(
            plane.pixels[y:y + size[0]] + padding
            for y in range(0, len(plane.pixels), size[0]))) for plane in zplanes)
    updated = replace(room, geometry=replace(room.geometry, room_width=width),
                      pixels=bytes(pixels), palette=tuple(palette), zplanes=zplanes,
                      authored_background=True)
    return _checked(replace(document, rooms=tuple(
        updated if r.name == room_name else r for r in document.rooms)))


def import_room_zplane(raw: str, room_name: str, index: int, png_path: str) -> str:
    """Author one full-room native occlusion plane from a white-on-black PNG.

    White pixels occlude actors; black pixels remain transparent. The alpha
    channel is respected, so fully transparent pixels never occlude.
    """
    from PIL import Image

    document = parse_document(raw)
    room = next((item for item in document.rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen")
    if type(index) is not int or not 1 <= index <= 9:
        raise ValueError("Z-Ebenenindex muss zwischen 1 und 9 liegen")
    if index > len(room.zplanes) + 1:
        raise ValueError("Z-Ebenen müssen lückenlos ab 1 angelegt werden")
    path = Path(png_path)
    if path.suffix.lower() != ".png":
        raise ValueError("Bitte eine PNG-Z-Maske wählen")
    try:
        with Image.open(path) as source:
            if source.format != "PNG":
                raise ValueError("Z-Maske muss eine echte PNG-Datei sein")
            size = (room.geometry.room_width, room.geometry.room_height)
            if source.size != size:
                raise ValueError(f"Z-Maske muss exakt {size[0]} × {size[1]} Pixel groß sein")
            rgba = source.convert("RGBA")
            pixels = bytes(1 if alpha >= 128 and
                           (red * 299 + green * 587 + blue * 114) >= 128000
                           else 0 for red, green, blue, alpha in rgba.getdata())
    except (OSError, Image.DecompressionBombError) as error:
        raise ValueError(f"PNG-Z-Maske nicht lesbar: {error}") from error
    planes = list(room.zplanes)
    if index <= len(planes):
        planes[index - 1] = ZPlane(index, pixels)
    else:
        planes.append(ZPlane(index, pixels))
    rooms = tuple(replace(item, zplanes=tuple(planes)) if item.name == room_name else item
                  for item in document.rooms)
    return _checked(replace(document, rooms=rooms))



ZPlaneDraft = tuple[str, int, bytes | None, bytes]


def load_room_zplane_draft(raw: str, room_name: str, index: int) -> ZPlaneDraft | None:
    """Load an existing binary mask into an isolated authoring draft."""
    room = next((item for item in parse_document(raw).rooms if item.name == room_name), None)
    if room is None or type(index) is not int or not 1 <= index <= len(room.zplanes):
        return None
    pixels = room.zplanes[index - 1].pixels
    return room_name, index, pixels, pixels


def room_zplane_selection_key(raw: str, room_name: str, index: int) -> tuple[str, str, int]:
    return sha256(raw.encode("utf-8")).hexdigest(), room_name, index


def refresh_room_zplane_selection(raw: str, room_name: str, index: int,
                                 previous: tuple[str, str, int] | None):
    """Ignore duplicate refreshes, but reload on real project or selection changes."""
    context = room_zplane_selection_key(raw, room_name, index)
    if context == previous:
        return None
    return context, load_room_zplane_draft(raw, room_name, index)


def new_room_zplane_draft(raw: str, room_name: str, index: int) -> ZPlaneDraft:
    """Start an empty mask only at the next consecutive native plane index."""
    room = next((item for item in parse_document(raw).rooms if item.name == room_name), None)
    if (room is None or type(index) is not int or not 1 <= index <= 9
            or index != len(room.zplanes) + 1):
        raise ValueError("Neue Z-Ebene muss die nächste freie Nummer (1–9) haben")
    return room_name, index, None, bytes(room.geometry.room_width * room.geometry.room_height)


def _check_room_zplane_draft(room, draft: ZPlaneDraft) -> None:
    if (room is None or room.name != draft[0] or type(draft[1]) is not int
            or not 1 <= draft[1] <= 9
            or len(draft[3]) != room.geometry.room_width * room.geometry.room_height
            or any(pixel not in (0, 1) for pixel in draft[3])):
        raise ValueError("Z-Masken-Entwurf ist nicht mehr aktuell; bitte neu laden")
    index = draft[1]
    if draft[2] is None:
        valid = index == len(room.zplanes) + 1
    else:
        valid = index <= len(room.zplanes) and room.zplanes[index - 1].pixels == draft[2]
    if not valid:
        raise ValueError("Z-Masken-Entwurf ist nicht mehr aktuell; bitte neu laden")


def paint_room_zplane_draft(raw: str, draft: ZPlaneDraft, point: tuple[int, int],
                           radius: int, occlude: bool) -> ZPlaneDraft:
    """Paint a clipped square brush in world pixels; the project is not mutated."""
    room = next((item for item in parse_document(raw).rooms if item.name == draft[0]), None)
    _check_room_zplane_draft(room, draft)
    pixels = _paint_binary_mask(draft[3], room.geometry.room_width, room.geometry.room_height,
                                point, radius, occlude)
    return draft[0], draft[1], draft[2], pixels


def _paint_binary_mask(original: bytes, width: int, height: int,
                       point: tuple[int, int], radius: int, occlude: bool) -> bytes:
    if (not isinstance(point, (tuple, list)) or len(point) != 2
            or any(type(value) is not int for value in point)
            or not 0 <= point[0] < width or not 0 <= point[1] < height
            or type(radius) is not int or not 0 <= radius <= 32
            or type(occlude) is not bool):
        raise ValueError("Gültige Weltpixelposition, Radius 0–32 und Pinselmodus erforderlich")
    x, y = point
    left, right = max(0, x - radius), min(width, x + radius + 1)
    pixels = bytearray(original)
    fill = bytes([int(occlude)]) * (right - left)
    for row in range(max(0, y - radius), min(height, y + radius + 1)):
        pixels[row * width + left:row * width + right] = fill
    return bytes(pixels)


def render_room_zplane_draft(raw: str, draft: ZPlaneDraft):
    """Show the exact binary draft as a magenta overlay on native room art."""

    room = next((item for item in parse_document(raw).rooms if item.name == draft[0]), None)
    _check_room_zplane_draft(room, draft)
    size = room.geometry.room_width, room.geometry.room_height
    return _render_binary_mask(size, room.pixels, room.palette, draft[3])


def _render_binary_mask(size, image_pixels, palette, mask_pixels):
    from PIL import Image

    image = Image.frombytes("P", size, image_pixels)
    image.putpalette([c for rgb in palette for c in rgb])
    image = image.convert("RGB")
    opacity = Image.frombytes("L", size, mask_pixels).point([0, 125] + [0] * 254)
    image.paste((225, 75, 210), (0, 0, *size), opacity)
    return image


def commit_room_zplane_draft(raw: str, draft: ZPlaneDraft) -> str:
    """Append or replace only the selected plane, rejecting an outdated draft."""
    document = parse_document(raw)
    room = next((item for item in document.rooms if item.name == draft[0]), None)
    _check_room_zplane_draft(room, draft)
    planes = list(room.zplanes)
    plane = ZPlane(draft[1], draft[3])
    if draft[2] is None:
        planes.append(plane)
    else:
        planes[draft[1] - 1] = plane
    return _checked(replace(document, rooms=tuple(
        replace(item, zplanes=tuple(planes)) if item.name == room.name else item
        for item in document.rooms)))


def remove_room_zplane(raw: str, draft: ZPlaneDraft) -> str:
    """Remove only the highest saved, unreferenced room mask."""
    document = parse_document(raw)
    room = next((item for item in document.rooms if item.name == draft[0]), None)
    _check_room_zplane_draft(room, draft)
    if draft[2] is None or draft[2] != draft[3]:
        raise ValueError("Bitte zuerst den gespeicherten Z-Masken-Entwurf laden")
    index = draft[1]
    if index != len(room.zplanes):
        raise ValueError("Nur die höchste vorhandene Raum-Z-Ebene kann gelöscht werden")
    assigned = [str(i) for i, box in enumerate(room.walkboxes, 1) if box.mask == index]
    if assigned:
        raise ValueError("Z-Ebene wird noch von Walkbox(en) " + ", ".join(assigned) + " verwendet")
    # Full native validation also rejects actor Z-clip references to this plane.
    return _checked(replace(document, rooms=tuple(
        replace(item, zplanes=item.zplanes[:-1]) if item.name == room.name else item
        for item in document.rooms)))


def import_object_state_image(raw: str, room_name: str, hotspot_id: str, png_path: str, state: int) -> str:
    """Import PNG into a visible state without changing the other images."""
    from PIL import Image

    document = parse_document(raw)
    room = next((r for r in document.rooms if r.name == room_name), None)
    hotspot = next((h for h in room.hotspots if h.id == hotspot_id), None) if room else None
    if hotspot is None or hotspot.sprite_pixels is None:
        raise ValueError("Objektbild benötigt ein vorhandenes Grundbild")
    if type(state) is not int or not 1 <= state <= MAX_OBJECT_IMAGE_STATE:
        raise ValueError(f"Bildzustand muss zwischen 1 und {MAX_OBJECT_IMAGE_STATE} liegen.")
    if state > 2 and hotspot.image_state(state - 1) is None:
        raise ValueError(f"Zuerst Bildzustand {state - 1} hinzufügen.")
    if state == 2 and hotspot.open_sprite_pixels is None and (hotspot.pickup or hotspot.exit_destination is not None
                       or hotspot.talk_lines or any(r.speaker_id == hotspot.id for r in room.talk_rules)
                       or any(r.target_id == hotspot.id for r in room.use_rules)):
        raise ValueError("Eigenes IM02 benötigt ein Dekorationsobjekt ohne Use-Regel oder Ausgang")
    palette = {rgb: index for index, rgb in reversed(tuple(enumerate(room.palette)))}
    path = Path(png_path)
    if path.suffix.lower() != ".png":
        raise ValueError("Bitte ein PNG-Objektbild wählen")
    try:
        with Image.open(path) as source:
            if source.format != "PNG" or source.size != (hotspot.width, hotspot.height):
                raise ValueError(f"IM0{state} benötigt eine echte PNG-Datei in exakter Objektgröße")
            rgba = source.convert("RGBA")
            pixels = bytearray()
            for red, green, blue, alpha in rgba.getdata():
                rgb = (red, green, blue)
                if alpha != 255 or rgb not in palette:
                    raise ValueError(f"IM0{state} benötigt deckende Pixel aus der vorhandenen Raumpalette")
                pixels.append(palette[rgb])
    except (OSError, Image.DecompressionBombError) as error:
        raise ValueError(f"PNG-Objektbild nicht lesbar: {error}") from error
    current = hotspot.image_state(state)
    updated = hotspot.with_image_state(state, ObjectImageState(bytes(pixels), current.masks if current else ()))
    if state == 1:
        updated = replace(updated, authored_sprite=True)
    if state in hotspot.indexed_sprite_states:
        updated = replace(updated, indexed_sprite_states=tuple(
            selected for selected in hotspot.indexed_sprite_states if selected != state
        ))
    if state == 2 and hotspot.open_sprite_pixels is not None and (
            hotspot.exit_destination is not None or any(r.target_id == hotspot.id for r in room.use_rules)):
        # An existing native open state is artwork, not a new game action.
        updated = replace(updated, indexed_sprite_states=tuple(sorted(set(updated.indexed_sprite_states) | {2})))
    rooms = tuple(replace(r, hotspots=tuple(updated if h.id == hotspot_id else h
                                            for h in r.hotspots)) if r.name == room_name else r
                  for r in document.rooms)
    return _checked(replace(document, rooms=rooms))


def import_object_base_image(raw: str, room_name: str, hotspot_id: str, png_path: str) -> str:
    return import_object_state_image(raw, room_name, hotspot_id, png_path, 1)


def import_object_open_image(raw: str, room_name: str, hotspot_id: str, png_path: str) -> str:
    return import_object_state_image(raw, room_name, hotspot_id, png_path, 2)


def import_object_third_image(raw: str, room_name: str, hotspot_id: str, png_path: str) -> str:
    return import_object_state_image(raw, room_name, hotspot_id, png_path, 3)


def import_object_zplane(raw: str, room_name: str, hotspot_id: str, png_path: str,
                         image_state: int = 1, zplane_index: int = 1) -> str:
    """Assign a PNG mask to one visible image state."""
    from PIL import Image

    document = parse_document(raw)
    room = next((item for item in document.rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen")
    hotspot = next((item for item in room.hotspots if item.id == hotspot_id), None)
    if hotspot is None or hotspot.sprite_pixels is None:
        raise ValueError("Objekt-Z-Maske benötigt ein vorhandenes Objektbild")
    if type(image_state) is not int or (current := hotspot.image_state(image_state)) is None:
        raise ValueError("Bitte einen vorhandenen Objektbildzustand wählen.")
    if type(zplane_index) is not int or not 1 <= zplane_index <= 4:
        raise ValueError("Objekt-Z-Ebene muss zwischen 1 und 4 liegen.")
    if zplane_index > len(current.masks) + 1:
        raise ValueError(f"ZP{zplane_index:02} benötigt zuerst die vorherige Ebene dieses Bildzustands.")
    path = Path(png_path)
    if path.suffix.lower() != ".png":
        raise ValueError("Bitte eine PNG-Objekt-Z-Maske wählen")
    try:
        with Image.open(path) as image:
            if image.format != "PNG":
                raise ValueError("Objekt-Z-Maske muss eine echte PNG-Datei sein")
            expected = (hotspot.width, hotspot.height)
            if image.size != expected:
                raise ValueError(f"Objekt-Z-Maske muss exakt {expected[0]} × {expected[1]} Pixel groß sein")
            pixels = bytes(
                1 if alpha >= 128 and (red * 299 + green * 587 + blue * 114) >= 128000 else 0
                for red, green, blue, alpha in image.convert("RGBA").getdata()
            )
    except (OSError, Image.DecompressionBombError) as error:
        raise ValueError(f"PNG-Objekt-Z-Maske nicht lesbar: {error}") from error
    masks = list(current.masks)
    masks[zplane_index - 1:zplane_index] = [pixels]
    updated = hotspot.with_image_state(image_state, replace(current, masks=tuple(masks)))
    rooms = tuple(
        replace(item, hotspots=tuple(updated if obj.id == hotspot_id else obj for obj in item.hotspots))
        if item.name == room_name else item for item in document.rooms
    )
    return _checked(replace(document, rooms=rooms))


# Draft identity includes the selected object image and its original mask.
ObjectZPlaneDraft = tuple[str, str, int, int, tuple[int, int], bytes, bytes | None, bytes]


def _object_zplane_target(document: GameDocument, room_name: str, hotspot_id: str,
                          state: int, layer: int):
    if type(state) is not int or type(layer) is not int or not 1 <= layer <= 4:
        return None
    room = next((r for r in document.rooms if r.name == room_name), None)
    hotspot = next((h for h in room.hotspots if h.id == hotspot_id), None) if room else None
    image = hotspot.image_state(state) if hotspot is not None else None
    if image is None or layer > len(image.masks) + 1:
        return None
    mask = image.masks[layer - 1] if layer <= len(image.masks) else None
    return room, hotspot, image, image.pixels, mask


def load_object_zplane_draft(raw: str, room_name: str, hotspot_id: str,
                             state: int, layer: int) -> ObjectZPlaneDraft | None:
    target = _object_zplane_target(parse_document(raw), room_name, hotspot_id, state, layer)
    if target is None or target[4] is None:
        return None
    room, hotspot, field, sprite, mask = target
    return room_name, hotspot_id, state, layer, (hotspot.width, hotspot.height), sprite, mask, mask


def new_object_zplane_draft(raw: str, room_name: str, hotspot_id: str,
                             state: int, layer: int) -> ObjectZPlaneDraft:
    """Start an empty mask for the next unused layer of an existing image."""
    target = _object_zplane_target(parse_document(raw), room_name, hotspot_id, state, layer)
    if target is None or target[4] is not None:
        raise ValueError("Neue Objekt-Z-Ebene benötigt ein vorhandenes Bild und die nächste freie ZP01–04")
    room, hotspot, field, sprite, _ = target
    size = (hotspot.width, hotspot.height)
    return room_name, hotspot_id, state, layer, size, sprite, None, bytes(size[0] * size[1])


def _check_object_zplane_draft(document: GameDocument, draft: ObjectZPlaneDraft):
    target = _object_zplane_target(document, *draft[:4])
    if target is not None:
        room, hotspot, field, sprite, mask = target
        if ((hotspot.width, hotspot.height) == draft[4] and sprite == draft[5]
                and mask == draft[6] and len(draft[7]) == hotspot.width * hotspot.height
                and all(pixel in (0, 1) for pixel in draft[7])):
            return target
    raise ValueError("Objekt-Z-Masken-Entwurf ist nicht mehr aktuell; bitte neu laden")


def paint_object_zplane_draft(raw: str, draft: ObjectZPlaneDraft,
                              point: tuple[int, int], radius: int, occlude: bool) -> ObjectZPlaneDraft:
    _check_object_zplane_draft(parse_document(raw), draft)
    pixels = _paint_binary_mask(draft[7], *draft[4], point, radius, occlude)
    return (*draft[:7], pixels)


def render_object_zplane_draft(raw: str, draft: ObjectZPlaneDraft):
    room, _, _, _, _ = _check_object_zplane_draft(parse_document(raw), draft)
    return _render_binary_mask(draft[4], draft[5], room.palette, draft[7])


def commit_object_zplane_draft(raw: str, draft: ObjectZPlaneDraft) -> str:
    document = parse_document(raw)
    room, hotspot, image, _, _ = _check_object_zplane_draft(document, draft)
    state, layer = draft[2:4]
    masks = list(image.masks)
    masks[layer - 1:layer] = [draft[7]]
    updated = hotspot.with_image_state(state, replace(image, masks=tuple(masks)))
    return _checked(replace(document, rooms=tuple(
        replace(item, hotspots=tuple(updated if h.id == hotspot.id else h for h in item.hotspots))
        if item.name == room.name else item for item in document.rooms)))


def remove_object_zplane(raw: str, draft: ObjectZPlaneDraft) -> str:
    """Remove only the highest saved mask of the selected object image state."""
    document = parse_document(raw)
    room, hotspot, image, _, _ = _check_object_zplane_draft(document, draft)
    if draft[6] is None or draft[6] != draft[7]:
        raise ValueError("Bitte zuerst den gespeicherten Objekt-Z-Masken-Entwurf laden")
    state, layer = draft[2:4]
    if layer < 4:
        higher = _object_zplane_target(document, room.name, hotspot.id, state, layer + 1)
        if higher is not None and higher[4] is not None:
            raise ValueError("Nur die höchste vorhandene Objekt-Z-Ebene dieses Bildzustands kann gelöscht werden")
    updated = hotspot.with_image_state(state, replace(image, masks=image.masks[:-1]))
    return _checked(replace(document, rooms=tuple(
        replace(item, hotspots=tuple(updated if h.id == hotspot.id else h for h in item.hotspots))
        if item.name == room.name else item for item in document.rooms)))


def import_room_music(raw: str, room_name: str, music_id: str, midi_path: str, *, assign=True) -> str:
    """Import MIDI, optionally making it the automatically played room theme."""
    document = parse_document(raw)
    if room_name not in {room.name for room in document.rooms}:
        raise ValueError("Bitte einen vorhandenen Musikraum wählen")
    if music_id in {asset.id for asset in document.music_assets}:
        raise ValueError("Musik-ID existiert bereits")
    path = Path(midi_path)
    if path.suffix.lower() not in (".mid", ".midi"):
        raise ValueError("Bitte eine MIDI-Datei (.mid) wählen")
    midi = path.read_bytes()
    rooms = tuple(replace(room, music_id=music_id) if assign and room.name == room_name else room
                  for room in document.rooms)
    return _checked(replace(document, rooms=rooms,
                            music_assets=(*document.music_assets, MusicAsset(music_id, midi))))


def set_room_music_entry(raw: str, room_name: str, automatic: bool) -> str:
    """Retain the assigned MIDI resource for scenes without auto-playing it."""
    document = parse_document(raw)
    room = next((r for r in document.rooms if r.name == room_name), None)
    if room is None or room.music_id is None:
        raise ValueError("Bitte einen Raum mit zugewiesener MIDI-Musik wählen.")
    if type(automatic) is not bool:
        raise ValueError("Bitte eine MIDI-Startart wählen.")
    return _checked(replace(document, rooms=tuple(
        replace(r, music_start_on_entry=automatic) if r.name == room_name else r
        for r in document.rooms)))


def import_room_sound(raw: str, room_name: str, sound_id: str, voc_path: str) -> str:
    """Attach a native Creative Voice File effect to one authored room."""
    document = parse_document(raw)
    if room_name not in {room.name for room in document.rooms}:
        raise ValueError("Bitte einen vorhandenen Soundraum wählen")
    if sound_id in {asset.id for asset in document.sound_assets}:
        raise ValueError("Sound-ID existiert bereits")
    path = Path(voc_path)
    if path.suffix.lower() != ".voc":
        raise ValueError("Bitte eine Creative-Voice-Datei (.voc) wählen")
    voc = path.read_bytes()
    return _checked(replace(document, sound_assets=(
        *document.sound_assets, SoundAsset(sound_id, room_name, voc))))


def room_sound_ids(raw: str, room_name: str) -> tuple[str, ...]:
    return tuple(asset.id for asset in parse_document(raw).sound_assets
                 if asset.room == room_name)


def room_action_sound_ids(raw: str, room_name: str) -> tuple[str, ...]:
    doc = parse_document(raw)
    return tuple(asset.id for asset in (*doc.sound_assets, *doc.device_sound_assets)
                 if asset.room == room_name)


def room_device_sound_scope(raw: str) -> dict:
    doc = parse_document(raw)
    return {"rooms": {room.name for room in doc.rooms},
            "reserved_ids": {asset.id for asset in (*doc.music_assets, *doc.sound_assets, *doc.device_sound_assets)}}


def assign_room_device_sound(raw: str, asset) -> str:
    doc = parse_document(raw)
    return _checked(replace(doc, device_sound_assets=(*doc.device_sound_assets, asset)))


def dialogue_voice_lines(raw: str) -> tuple[tuple[str, str], ...]:
    """Stable choices for authored NPC opening and answer dialogue lines."""
    document = parse_document(raw)
    result = []
    for room in document.rooms:
        for hotspot in room.hotspots:
            for index,line in enumerate(hotspot.talk_lines):
                result.append((f"{room.name} / {hotspot.id} / {line}",
                               f"room.{room.name.lower()}.object.{hotspot.id.lower()}.talk.{index}"))
        for rule_index, rule in enumerate(room.talk_rules):
            for stage_index, stage in enumerate((rule, *rule.stages)):
                base = f"room.{room.name.lower()}.dialogue.{rule_index}"
                if stage_index:
                    base += f".stage.{stage_index - 1}"
                for line_index, line in enumerate(stage.opening_lines):
                    result.append((f"{room.name} / {rule.speaker_id} / {line}",
                                   talk_opening_line_id(room.name, rule.speaker_id, base,
                                                        line_index, stage_index == 0 and rule.legacy_opening_keys)))
                for choice_index, choice in enumerate(stage.choices):
                    result.append((f"{room.name} / Spielfigur / {choice.caption}",
                                   f"{base}.choice.{choice_index}.caption"))
                    for line_index, line in enumerate(choice.reply_lines):
                        result.append((f"{room.name} / {choice.caption} / {line}",
                                       f"{base}.choice.{choice_index}.reply.{line_index}"))
    return tuple(result)


def _dialogue_animation_targets(document):
    targets = {}
    for room in document.rooms:
        for hotspot in room.hotspots:
            for index, actor in enumerate(hotspot.talk_actor_lines):
                key = f"room.{room.name.lower()}.object.{hotspot.id.lower()}.talk.{index}"
                targets[key] = (hotspot.talk_lines[index], actor)
        for rule_index, rule in enumerate(room.talk_rules):
            actors = dict(rule.actor_lines)
            for stage_index, stage in enumerate((rule, *rule.stages)):
                prefix = f"room.{room.name.lower()}.dialogue.{rule_index}"
                if stage_index:
                    prefix += f".stage.{stage_index - 1}"
                for index, line in enumerate(stage.opening_lines):
                    key = talk_opening_line_id(room.name, rule.speaker_id, prefix, index,
                                               stage_index == 0 and rule.legacy_opening_keys)
                    if key in actors:
                        targets[key] = (line, actors[key])
                for choice_index, choice in enumerate(stage.choices):
                    for index, line in enumerate(choice.reply_lines):
                        key = f"{prefix}.choice.{choice_index}.reply.{index}"
                        if key in actors:
                            targets[key] = (line, actors[key])
    return targets


def qualified_dialogue_labels(choices):
    """Distinguish repeated text by the existing stable native occurrence."""
    choices = tuple(choices)
    counts = Counter(label for label, _ in choices)
    parts = {"dialogue": "Gespräch", "stage": "Folgestufe", "choice": "Antwort",
             "reply": "Zeile", "talk": "Zeile", "opening": "Einstieg"}

    def qualifier(identity):
        return re.sub(r"\.(dialogue|stage|choice|reply|talk|opening)\.(\d+)",
                      lambda m: f" · {parts[m[1]]} {int(m[2])+1}",
                      identity.removeprefix("room."))
    return tuple((label if counts[label] == 1 else f"{label} ({qualifier(identity)})", identity)
                 for label, identity in choices)


def dialogue_animation_lines(raw: str) -> tuple[tuple[str, str], ...]:
    targets = _dialogue_animation_targets(parse_document(raw))
    return qualified_dialogue_labels((f"{actor} / {line}", key) for key, (line, actor) in targets.items())


def dialogue_costume_isolation_preview(raw: str | None, line_id: str | None) -> str:
    """Describe the exact Actor/Costume effects before creating a private copy."""
    if not raw or not line_id:
        return "Bitte eine native Sprecher-Dialogzeile wählen"
    document = parse_document(raw)
    target = _dialogue_animation_targets(document).get(line_id)
    if target is None:
        return "Diese Zeile hat keinen nativen Sprecher-Actor"
    actor = next(item for item in document.actors if item.id == target[1])
    sharing = sorted(item.id for item in document.actors
                     if item.id != actor.id and item.costume == actor.costume)
    if not sharing:
        return f"{actor.id}: Costume {actor.costume} gehört bereits nur dieser Figur"
    name = _isolated_costume_name(document, actor.costume, actor.id)
    return (f"{actor.id}: {actor.costume} → {name}. Die vollständige Costume samt "
            "Frames und Animationen wird kopiert. Nur diese Figur erhält die neue "
            "Costume; unverändert bleiben: " + ", ".join(sharing))


def _isolated_costume_name(document: GameDocument, costume: str, actor: str) -> str:
    existing = {item.name for item in document.costumes}
    base = f"{costume}_{actor}"
    name = base
    suffix = 2
    while name in existing:
        name = f"{base}_{suffix}"
        suffix += 1
    return name


def isolate_dialogue_speaker_costume(raw: str, line_id: str) -> str:
    """Copy-on-write a shared native Costume for all lines of one speaker Actor."""
    document = parse_document(raw)
    target = _dialogue_animation_targets(document).get(line_id)
    if target is None:
        raise ValueError("Bitte eine native Sprecher-Dialogzeile auswählen")
    actor = next(item for item in document.actors if item.id == target[1])
    if not any(item.id != actor.id and item.costume == actor.costume
               for item in document.actors):
        raise ValueError("Die Costume dieser Figur ist bereits exklusiv")
    costume = next(item for item in document.costumes if item.name == actor.costume)
    name = _isolated_costume_name(document, costume.name, actor.id)
    actors = tuple(replace(item, costume=name) if item.id == actor.id else item
                   for item in document.actors)
    return _checked(replace(document, actors=actors,
                            costumes=(*document.costumes, replace(costume, name=name))))


def dialogue_animation_choices(raw: str, line_id: str | None):
    document = parse_document(raw)
    target = _dialogue_animation_targets(document).get(line_id)
    if target is None:
        return (), None, True
    actor = next(item for item in document.actors if item.id == target[1])
    costume = next(item for item in document.costumes if item.name == actor.costume)
    options = tuple(animation.name for animation in costume.animations
                    if animation.index is not None and animation.index >= 24)
    selected = next((cue.animation for cue in document.dialogue_animation_cues
                     if cue.line_id == line_id), None)
    reset = next((cue.reset_to_stand for cue in document.dialogue_animation_cues
                  if cue.line_id == line_id), True)
    return options, selected, reset


def dialogue_animation_phase_selection(raw: str, line_id: str | None) -> tuple[int, int]:
    """Native script ticks before and after the selected line's gesture start."""
    if not raw:
        return 1, 60
    cue = next((item for item in parse_document(raw).dialogue_animation_cues
                if item.line_id == line_id), None)
    return ((cue.start_delay_ticks, cue.minimum_animation_ticks)
            if cue is not None else (1, 60))


def dialogue_ending_animation_selection(raw: str, line_id: str | None):
    """Costume animations available as the selected line's native ending cue."""
    if not raw:
        return (), None, 12
    options, _selected, _reset = dialogue_animation_choices(raw, line_id)
    cue = next((item for item in parse_document(raw).dialogue_animation_cues
                if item.line_id == line_id), None)
    return (options, cue.ending_animation if cue else None,
            cue.ending_animation_ticks if cue and cue.ending_animation else 12)


def edit_dialogue_ending_animation(raw: str, line_id: str,
                                   animation: str | None, ticks: int | float) -> str:
    """Author an optional ending gesture after native waitForMessage."""
    document = parse_document(raw)
    cue = next((item for item in document.dialogue_animation_cues
                if item.line_id == line_id), None)
    if cue is None:
        raise ValueError("Bitte zuerst eine Sprechanimation für diese Dialogzeile zuweisen")
    if animation is None:
        updated = replace(cue, ending_animation=None, ending_animation_ticks=0)
    else:
        if (type(ticks) not in (int, float) or int(ticks) != ticks or ticks <= 0):
            raise ValueError("Die Abschlussgeste benötigt mindestens einen ganzen nativen Tick")
        updated = replace(cue, ending_animation=animation,
                          ending_animation_ticks=int(ticks))
    return _checked(replace(document, dialogue_animation_cues=tuple(
        updated if item.line_id == line_id else item
        for item in document.dialogue_animation_cues)))


def dialogue_ending_timeline(raw: str, line_id: str | None, direction: str):
    """Read the authored ending COST frames for one line and facing."""
    if direction not in ("N", "E", "S", "W"):
        raise ValueError("Bitte eine gültige Blickrichtung N/E/S/W auswählen")
    if not raw:
        return [], (), ()
    document = parse_document(raw)
    target = _dialogue_animation_targets(document).get(line_id)
    if target is None:
        return [], (), ()
    actor = next(item for item in document.actors if item.id == target[1])
    costume = next(item for item in document.costumes if item.name == actor.costume)
    cue = next((item for item in document.dialogue_animation_cues
                if item.line_id == line_id), None)
    animation = next((item for item in costume.animations
                      if cue and item.name == cue.ending_animation), None)
    selected = next((item for item in animation.directions
                     if item.direction == direction), None) if animation else None
    steps = selected.commands if selected else ()
    images = (costume_timeline_images(raw, costume.name, animation.name, direction)
              if selected and all(step in {f.id for f in costume.frames} for step in steps)
              else [])
    return (images, tuple((f"{i + 1}. {step}", i) for i, step in enumerate(steps)),
            tuple(frame.id for frame in costume.frames))


def assign_dialogue_ending_sequence(raw: str, line_id: str, direction: str,
                                    frame_ids: str, ticks: int | float = 12) -> str:
    """Create/re-edit a private native ending COST channel without the Costume editor."""
    document = parse_document(raw)
    target = _dialogue_animation_targets(document).get(line_id)
    if target is None:
        raise ValueError("Bitte eine native Sprecher-Dialogzeile auswählen")
    if direction not in ("N", "E", "S", "W"):
        raise ValueError("Bitte eine gültige Blickrichtung N/E/S/W auswählen")
    cue = next((item for item in document.dialogue_animation_cues
                if item.line_id == line_id), None)
    if cue is None:
        raise ValueError("Bitte zuerst eine Sprechanimation für diese Dialogzeile zuweisen")
    actor = next(item for item in document.actors if item.id == target[1])
    sharing = [item.id for item in document.actors
               if item.id != actor.id and item.costume == actor.costume]
    if sharing:
        raise ValueError("Die Costume wird auch von anderen Figuren verwendet: "
                         + ", ".join(sharing) + ". Bitte zuerst eine eigene Costume zuweisen")
    costume = next(item for item in document.costumes if item.name == actor.costume)
    if not isinstance(frame_ids, str) or not frame_ids.strip():
        raise ValueError("Bitte mindestens ein importiertes PNG-Frame auswählen")
    sequence = tuple(part.strip() for part in frame_ids.split(","))
    available = {frame.id for frame in costume.frames}
    if any(not part or part not in available for part in sequence):
        raise ValueError("Die Abschlussfolge darf nur vorhandene PNG-Frames enthalten")
    name = "ending_line_" + sha1(line_id.encode("utf-8")).hexdigest()[:12]
    previous = next((item for item in costume.animations if item.name == name), None)
    if any(other.line_id != line_id and
           (other.animation == name or other.ending_animation == name)
           for other in document.dialogue_animation_cues):
        raise ValueError("Der native Abschluss-Slot gehört einer anderen Dialogzeile")
    if previous is None:
        occupied = {item.index for item in costume.animations if item.index is not None}
        index = next((slot for slot in range(28, 253, 4) if slot not in occupied), None)
        if index is None:
            raise ValueError("Keine freien nativen Costume-Animationsslots für Abschlussfolgen")
        base = next((item for item in costume.animations
                     if item.name == (cue.ending_animation or cue.animation)), None)
    else:
        if previous.index is None or previous.index < 28:
            raise ValueError("Vorhandene Abschlussanimation verwendet einen reservierten Slot")
        index, base = previous.index, previous
    if base is None or {item.direction for item in base.directions} != {"N", "E", "S", "W"}:
        raise ValueError("Die Abschlussfolge benötigt eine bestehende Animation mit vier Blickrichtungen")
    directions = tuple(replace(item, commands=sequence, loop=True)
                       if item.direction == direction else item
                       for item in base.directions)
    animation = CostumeAnimation(name, directions, index)
    updated_costume = replace(costume, animations=tuple(
        item for item in costume.animations if item.name != name) + (animation,))
    updated = canonical_json(replace(document, costumes=tuple(
        updated_costume if item.name == costume.name else item for item in document.costumes)))
    return edit_dialogue_ending_animation(updated, line_id, name, ticks)


def edit_dialogue_ending_timeline(raw: str, line_id: str, direction: str,
                                  step_number: int | float | None, operation: str,
                                  frame_id: str | None = None,
                                  ticks: int | float = 12) -> str:
    """Append, reorder or remove a PNG in the line-specific ending timeline."""
    _, steps, available = dialogue_ending_timeline(raw, line_id, direction)
    if not available:
        raise ValueError("Bitte eine Sprecher-Dialogzeile mit PNG-Costume auswählen")
    if steps and any(part.split(". ", 1)[1] not in available for part, _ in steps):
        raise ValueError("Diese Abschlussanimation enthält native Kommandos")
    sequence = [part.split(". ", 1)[1] for part, _ in steps]
    if operation == "Anhängen":
        if frame_id not in available:
            raise ValueError("Bitte ein vorhandenes PNG-Frame auswählen")
        sequence.append(frame_id)
    else:
        if (type(step_number) not in (int, float) or int(step_number) != step_number
                or not 0 <= int(step_number) < len(sequence)):
            raise ValueError("Bitte einen gültigen Abschlussframe-Schritt auswählen")
        index = int(step_number)
        if operation == "Entfernen":
            if len(sequence) == 1:
                raise ValueError("Zum Entfernen der gesamten Abschlussgeste den Entfernen-Button nutzen")
            sequence.pop(index)
        elif operation in ("Nach links", "Nach rechts"):
            other = index + (-1 if operation == "Nach links" else 1)
            if not 0 <= other < len(sequence):
                raise ValueError("Abschlussframe ist bereits am Rand")
            sequence[index], sequence[other] = sequence[other], sequence[index]
        else:
            raise ValueError("Unbekannte Abschluss-Timeline-Aktion")
    return assign_dialogue_ending_sequence(raw, line_id, direction, ", ".join(sequence), ticks)


def import_dialogue_png_frame(raw: str, line_id: str, direction: str,
                              png_path: str, frame_id: str, target: str,
                              ending_ticks: int | float = 12,
                              reset_to_stand: bool = True) -> str:
    """Import actual PNG pixels and append them to one authored dialogue channel.

    Both operations are atomic with respect to the returned project JSON: a
    missing actor, invalid image, full native palette or invalid cue cannot
    leave an orphan imported frame in the editor state.
    """
    document = parse_document(raw)
    selected = _dialogue_animation_targets(document).get(line_id)
    if selected is None:
        raise ValueError("Bitte eine native Sprecher-Dialogzeile auswählen")
    if direction not in ("N", "E", "S", "W"):
        raise ValueError("Bitte eine gültige Blickrichtung N/E/S/W auswählen")
    if target not in ("Sprechfolge", "Abschlussfolge"):
        raise ValueError("Bitte Sprechfolge oder Abschlussfolge auswählen")
    if not isinstance(frame_id, str) or not frame_id.strip():
        raise ValueError("Bitte eine eindeutige native PNG-Frame-ID eingeben")
    actor = next(item for item in document.actors if item.id == selected[1])
    sharing = [item.id for item in document.actors
               if item.id != actor.id and item.costume == actor.costume]
    if sharing:
        raise ValueError("Die Costume wird auch von anderen Figuren verwendet: "
                         + ", ".join(sharing) + ". Bitte zuerst eine eigene Costume zuweisen")
    # In particular, reject a duplicate before PNG decoding or any animation
    # reassignment. Existing native Costume frame IDs are immutable.
    costume = next(item for item in document.costumes if item.name == actor.costume)
    if frame_id in {frame.id for frame in costume.frames}:
        raise ValueError("Die PNG-Frame-ID existiert bereits in dieser Costume")
    imported = add_costume_frame(raw, costume.name, png_path, frame_id)
    if target == "Sprechfolge":
        return edit_dialogue_speaking_timeline(
            imported, line_id, direction, None, "Anhängen", frame_id, reset_to_stand)
    return edit_dialogue_ending_timeline(
        imported, line_id, direction, None, "Anhängen", frame_id, ending_ticks)


def _dialogue_png_batch_entries(paths: list[str] | tuple[str, ...] | None,
                                frame_ids: list[str] | tuple[str, ...] | None = None
                                ) -> tuple[tuple[str, str], ...]:
    if not isinstance(paths, (list, tuple)) or not paths:
        raise ValueError("Bitte mindestens eine PNG-Datei auswählen")
    entries = []
    if frame_ids is not None and len(frame_ids) != len(paths):
        raise ValueError("Die PNG-Frame-IDs passen nicht mehr zur Dateiauswahl")
    for index, path in enumerate(paths):
        if not isinstance(path, str) or not path or Path(path).suffix.lower() != ".png":
            raise ValueError("Die Folge darf nur PNG-Dateien enthalten")
        stem = unicodedata.normalize("NFKD", Path(path).stem).encode("ascii", "ignore").decode("ascii")
        frame_id = re.sub(r"[^A-Za-z0-9_]", "_", stem).strip("_")
        if not frame_id or not frame_id[0].isalpha():
            frame_id = "Frame_" + (frame_id or "PNG")
        if frame_ids is not None:
            frame_id = frame_ids[index]
            if not isinstance(frame_id, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", frame_id):
                raise ValueError(f"Ungültige native Frame-ID für {Path(path).name}: "
                                 "nur Buchstaben, Zahlen und _; Beginn mit Buchstabe")
        entries.append((path, frame_id))
    names = [frame_id for _path, frame_id in entries]
    if len(set(names)) != len(names):
        raise ValueError("Mehrere PNG-Dateinamen ergeben dieselbe Frame-ID; bitte Dateien umbenennen")
    return tuple(entries)


def dialogue_png_batch_entries(paths: list[str] | tuple[str, ...] | None,
                               order: list[int] | tuple[int, ...] | None = None,
                               frame_ids: dict[int, str] | None = None
                               ) -> tuple[tuple[str, str], ...]:
    """Resolve explicit IDs by original upload index, across sorting and exclusion."""
    included = dialogue_png_batch_order(paths, order)
    indexes = tuple(range(len(paths))) if order is None else tuple(order)
    if frame_ids is not None and (not isinstance(frame_ids, dict) or
                                  any(type(index) is not int or index not in range(len(paths))
                                      for index in frame_ids)):
        raise ValueError("Die PNG-Frame-IDs passen nicht mehr zur Dateiauswahl")
    default_ids = tuple(_dialogue_png_batch_entries((path,))[0][1] for path in included)
    ids = tuple(frame_ids.get(index, default_id) if frame_ids else default_id
                for index, default_id in zip(indexes, default_ids))
    return _dialogue_png_batch_entries(included, ids)


def set_dialogue_png_batch_frame_id(paths: list[str] | tuple[str, ...] | None,
                                    order: list[int] | tuple[int, ...] | None,
                                    selected: int | None, frame_id: str,
                                    overrides: dict[int, str] | None = None
                                    ) -> dict[int, str]:
    """Set the selected native ID without mutating another staged upload."""
    included = dialogue_png_batch_order(paths, order)
    if type(selected) is not int or selected not in range(len(included)):
        raise ValueError("Bitte zuerst ein PNG-Frame in der Importauswahl auswählen")
    index = selected if order is None else order[selected]
    updated = dict(overrides or {})
    updated[index] = frame_id
    _dialogue_png_batch_entries((included[selected],), (frame_id,))
    return updated


def dialogue_png_batch_selected_frame_id(paths: list[str] | tuple[str, ...] | None,
                                          order: list[int] | tuple[int, ...] | None,
                                          selected: int | None,
                                          frame_ids: dict[int, str] | None = None) -> str:
    """Show an editable ID even while other staged frames conflict."""
    if not paths:
        return ""
    included = dialogue_png_batch_order(paths, order)
    if type(selected) is not int or selected not in range(len(included)):
        return ""
    source_index = selected if order is None else order[selected]
    default_id = _dialogue_png_batch_entries((included[selected],))[0][1]
    return frame_ids.get(source_index, default_id) if frame_ids else default_id


def suggest_dialogue_png_batch_frame_id(raw: str | None, line_id: str | None,
                                         paths: list[str] | tuple[str, ...] | None,
                                         order: list[int] | tuple[int, ...] | None,
                                         selected: int | None,
                                         frame_ids: dict[int, str] | None = None
                                         ) -> dict[int, str]:
    """Reserve the first free native ID across this Costume and included uploads."""
    included = dialogue_png_batch_order(paths, order)
    if type(selected) is not int or selected not in range(len(included)):
        raise ValueError("Bitte zuerst ein PNG-Frame in der Importauswahl auswählen")
    if not raw or not line_id:
        raise ValueError("Bitte zuerst eine native Sprecher-Dialogzeile auswählen")
    document = parse_document(raw)
    target = _dialogue_animation_targets(document).get(line_id)
    if target is None:
        raise ValueError("Bitte eine native Sprecher-Dialogzeile auswählen")
    actor = next(item for item in document.actors if item.id == target[1])
    costume = next(item for item in document.costumes if item.name == actor.costume)
    used = {frame.id for frame in costume.frames}
    used.update(dialogue_png_batch_selected_frame_id(paths, order, index, frame_ids)
                for index in range(len(included)) if index != selected)
    original = dialogue_png_batch_selected_frame_id(paths, order, selected, frame_ids)
    candidate = original
    suffix = 2
    while candidate in used:
        candidate = f"{original}_{suffix}"
        suffix += 1
    return set_dialogue_png_batch_frame_id(paths, order, selected, candidate, frame_ids)


def resolve_dialogue_png_batch_frame_ids(raw: str | None, line_id: str | None,
                                          paths: list[str] | tuple[str, ...] | None,
                                          order: list[int] | tuple[int, ...] | None,
                                          frame_ids: dict[int, str] | None = None
                                          ) -> dict[int, str]:
    """Fix all ID collisions atomically, preserving every already-free staged ID."""
    included = dialogue_png_batch_order(paths, order)
    if not included:
        raise ValueError("Die Importauswahl enthält keine Bilder")
    if not raw or not line_id:
        raise ValueError("Bitte zuerst eine native Sprecher-Dialogzeile auswählen")
    document = parse_document(raw)
    target = _dialogue_animation_targets(document).get(line_id)
    if target is None:
        raise ValueError("Bitte eine native Sprecher-Dialogzeile auswählen")
    actor = next(item for item in document.actors if item.id == target[1])
    costume = next(item for item in document.costumes if item.name == actor.costume)
    known = {frame.id for frame in costume.frames}
    names = [dialogue_png_batch_selected_frame_id(paths, order, index, frame_ids)
             for index in range(len(included))]
    for path, name in zip(included, names):
        _dialogue_png_batch_entries((path,), (name,))
    # Reserve every first usable occurrence before assigning new suffixes.
    reserved = set(known)
    conflict_positions = []
    for position, name in enumerate(names):
        if name in reserved:
            conflict_positions.append(position)
        else:
            reserved.add(name)
    updated = dict(frame_ids or {})
    indexes = tuple(range(len(paths))) if order is None else tuple(order)
    for position in conflict_positions:
        base = names[position]
        suffix = 2
        candidate = f"{base}_{suffix}"
        while candidate in reserved:
            suffix += 1
            candidate = f"{base}_{suffix}"
        updated[indexes[position]] = candidate
        reserved.add(candidate)
    dialogue_png_batch_entries(paths, order, updated)
    return updated


def dialogue_png_batch_order(paths: list[str] | tuple[str, ...] | None,
                             order: list[int] | tuple[int, ...] | None = None
                             ) -> tuple[str, ...]:
    """Resolve included uploads, in order, without deleting staged files."""
    if not isinstance(paths, (list, tuple)) or not paths:
        raise ValueError("Bitte mindestens eine PNG-Datei auswählen")
    indexes = tuple(range(len(paths))) if order is None else tuple(order)
    if (len(indexes) > len(paths) or
            any(type(index) is not int for index in indexes) or
            len(set(indexes)) != len(indexes) or
            any(index not in range(len(paths)) for index in indexes)):
        raise ValueError("Die PNG-Reihenfolge passt nicht mehr zur Dateiauswahl; bitte neu auswählen")
    return tuple(paths[index] for index in indexes)


def _dialogue_png_sprite_sheet_cells(
        sheet_path: str | None, columns: int | float, rows: int | float,
        margin_x: int | float = 0, margin_y: int | float = 0,
        gap_x: int | float = 0, gap_y: int | float = 0
        ) -> tuple[object, tuple[tuple[int, int, int, int], ...]]:
    """The single pixel-exact grid contract for both preview and native staging."""
    from PIL import Image

    if (not isinstance(sheet_path, str) or not sheet_path or
            Path(sheet_path).suffix.lower() != ".png"):
        raise ValueError("Bitte ein PNG-Sprite-Sheet auswählen")
    for label, count in (("Spalten", columns), ("Zeilen", rows)):
        if (type(count) not in (int, float) or not isfinite(count) or count < 1 or
                int(count) != count):
            raise ValueError(f"Sprite-Sheet-{label} müssen positive ganze Zahlen sein")
    for label, count in (("Außenrand X", margin_x), ("Außenrand Y", margin_y),
                         ("Zellabstand X", gap_x), ("Zellabstand Y", gap_y)):
        if (type(count) not in (int, float) or not isfinite(count) or count < 0 or
                int(count) != count):
            raise ValueError(f"Sprite-Sheet-{label} muss eine nichtnegative ganze Pixelzahl sein")
    columns, rows = int(columns), int(rows)
    margin_x, margin_y, gap_x, gap_y = (int(value) for value in
                                      (margin_x, margin_y, gap_x, gap_y))
    with Image.open(sheet_path) as source:
        if source.format != "PNG" or getattr(source, "n_frames", 1) != 1:
            raise ValueError("Das Sprite-Sheet muss ein einzelnes PNG-Bild sein")
        width, height = source.size
        usable_width = width - 2 * margin_x - (columns - 1) * gap_x
        usable_height = height - 2 * margin_y - (rows - 1) * gap_y
        if usable_width < columns or usable_height < rows:
            raise ValueError("Außenränder/Zellabstände lassen keinen Platz für gültige Sprite-Zellen")
        if usable_width % columns or usable_height % rows:
            raise ValueError("Sprite-Sheet-Abmessungen nach Außenrändern und Zellabständen "
                             "müssen durch Spalten und Zeilen teilbar sein")
        cell_width, cell_height = usable_width // columns, usable_height // rows
        pixels = source.convert("RGBA")
    boxes = []
    for row in range(rows):
        for column in range(columns):
            left = margin_x + column * (cell_width + gap_x)
            top = margin_y + row * (cell_height + gap_y)
            boxes.append((left, top, left + cell_width, top + cell_height))
    return pixels, tuple(boxes)


def dialogue_png_sprite_sheet_preview(
        sheet_path: str | None, columns: int | float, rows: int | float,
        margin_x: int | float = 0, margin_y: int | float = 0,
        gap_x: int | float = 0, gap_y: int | float = 0,
        skipped: list[int] | tuple[int, ...] | None = None,
        cell_order: list[int] | tuple[int, ...] | None = None,
        repeats: dict[int, int] | None = None,
        timeline: str | None = None
        ) -> tuple[object, list[tuple[object, str]], str]:
    """Show the exact prospective source rectangles without staging any frames."""
    from PIL import ImageDraw

    pixels, boxes = _dialogue_png_sprite_sheet_cells(
        sheet_path, columns, rows, margin_x, margin_y, gap_x, gap_y)
    excluded = _dialogue_png_sprite_skipped(boxes, skipped)
    sequence = dialogue_png_sprite_sheet_order(len(boxes), cell_order)
    expanded = dialogue_png_sprite_sheet_sequence(
        len(boxes), skipped, cell_order, repeats, timeline)
    positions: dict[int, list[int]] = {}
    for number, index in enumerate(expanded, 1):
        positions.setdefault(index, []).append(number)
    overlay = pixels.copy()
    draw = ImageDraw.Draw(overlay)
    for index, (left, top, right, bottom) in enumerate(boxes):
        draw.rectangle((left, top, right - 1, bottom - 1),
                       outline=((130, 130, 130, 255) if index in excluded else
                                (255, 75, 35, 255)), width=1)
    thumbnails = [(pixels.crop(box), f"{index}. Zeile {(index - 1) // int(columns) + 1}, "
                    f"Spalte {(index - 1) % int(columns) + 1} · "
                    + ("⛔ Überspringen" if index - 1 in excluded else
                       ("✓ Abspielpositionen " if len(positions[index - 1]) > 1 and timeline else
                        "✓ Abspielposition ") +
                       (", ".join(str(i) for i in positions[index - 1]) if timeline else
                        str(positions[index - 1][0])) +
                       (f" · {len(positions[index - 1])}×" if len(positions[index - 1]) > 1 else "")))
                  for index, box in enumerate(boxes, 1)]
    width = boxes[0][2] - boxes[0][0]
    height = boxes[0][3] - boxes[0][1]
    return overlay, thumbnails, (f"{len(boxes) - len(excluded)} von {len(boxes)} "
                                  "PNG-Frames ausgewählt · "
                                  f"{len(expanded)} Abspielbilder · "
                                  + ("Freie Abspielsequenz " if timeline and timeline.strip() else
                                     "Abspielreihenfolge ") +
                                  f"· je {width} × {height} Pixel · noch nicht hinzugefügt")


def dialogue_png_sprite_sheet_playback_frames(
        sheet_path: str | None, columns: int | float, rows: int | float,
        margin_x: int | float = 0, margin_y: int | float = 0,
        gap_x: int | float = 0, gap_y: int | float = 0,
        skipped: list[int] | tuple[int, ...] | None = None,
        cell_order: list[int] | tuple[int, ...] | None = None,
        repeats: dict[int, int] | None = None,
        timeline: str | None = None) -> list[tuple[object, str]]:
    """Return one inspectable thumbnail for every actual native playback position."""
    pixels, boxes = _dialogue_png_sprite_sheet_cells(
        sheet_path, columns, rows, margin_x, margin_y, gap_x, gap_y)
    sequence = dialogue_png_sprite_sheet_sequence(
        len(boxes), skipped, cell_order, repeats, timeline)
    return [(pixels.crop(boxes[source]), f"{position}. Bild · Zelle {source + 1}")
            for position, source in enumerate(sequence, 1)]


def _dialogue_png_sprite_repeat_counts(count: int,
                                       repeats: dict[int, int] | None) -> dict[int, int]:
    if repeats is None:
        return {}
    if (not isinstance(repeats, dict) or
            any(type(index) is not int or index not in range(count) or
                type(amount) is not int or amount < 2
                for index, amount in repeats.items())):
        raise ValueError("Die Sprite-Sheet-Wiederholungen passen nicht mehr zum Raster")
    return repeats


def dialogue_png_sprite_sheet_sequence(count: int,
                                       skipped: list[int] | tuple[int, ...] | None,
                                       cell_order: list[int] | tuple[int, ...] | None,
                                       repeats: dict[int, int] | None = None,
                                       timeline: str | None = None
                                       ) -> tuple[int, ...]:
    """One sequence for native staging, visual thumbnails and GIF playback."""
    order = dialogue_png_sprite_sheet_order(count, cell_order)
    excluded = _dialogue_png_sprite_skipped(tuple((0, 0, 1, 1) for _ in range(count)), skipped)
    counts = _dialogue_png_sprite_repeat_counts(count, repeats)
    if timeline is not None and not isinstance(timeline, str):
        raise ValueError("Die freie Sprite-Sheet-Abspielsequenz muss eine Zellnummernliste sein")
    if timeline is not None and timeline.strip():
        parts = [part.strip() for part in timeline.split(",")]
        if any(not part.isascii() or not part.isdecimal() for part in parts):
            raise ValueError("Freie Abspielsequenz: Zellnummern mit Kommas trennen, z. B. 1,2,1")
        selected = tuple(int(part) - 1 for part in parts)
        if any(index not in range(count) for index in selected):
            raise ValueError("Freie Abspielsequenz: Zellnummer liegt außerhalb des Rasters")
        if any(index in excluded for index in selected):
            raise ValueError("Freie Abspielsequenz enthält eine ausgeschlossene Zelle")
        missing = [index + 1 for index in order if index not in excluded and index not in selected]
        if missing:
            raise ValueError("Freie Abspielsequenz: ausgewählte Zellen fehlen: " +
                             ", ".join(str(index) for index in missing))
        return selected
    return tuple(index for index in order if index not in excluded
                 for _ in range(counts.get(index, 1)))


# Bounded, in-memory editor history; this is not a SCUMM-v6 sequence limit.
SPRITE_SHEET_UNDO_STEPS = 20


def track_dialogue_png_sprite_sheet_undo(
        history: tuple[tuple[object, ...], tuple[str, ...], int] | None,
        timeline: str, context: tuple[object, ...]
        ) -> tuple[tuple[object, ...], tuple[str, ...], int]:
    """Record each actual edit, discarding redo states on a new branch."""
    if not isinstance(timeline, str):
        raise ValueError("Die Abspielsequenz muss eine Zellnummernliste sein")
    if history is None:
        states = ("",) if timeline == "" else ("", timeline)
        return context, states, len(states) - 1
    if history[0] != context:
        return context, (timeline,), 0
    _, states, index = history
    if states[index] == timeline:
        return history
    updated = (*states[:index + 1], timeline)[-(SPRITE_SHEET_UNDO_STEPS + 1):]
    return context, updated, len(updated) - 1


def undo_dialogue_png_sprite_sheet_edit(
        history: tuple[tuple[object, ...], tuple[str, ...], int] | None,
        timeline: str, context: tuple[object, ...]
        ) -> tuple[str, tuple[tuple[object, ...], tuple[str, ...], int]]:
    """Move backward one state without changing the stored future."""
    if (history is None or history[0] != context or
            history[1][history[2]] != timeline or history[2] == 0):
        raise ValueError("Keine rückgängig machbare Änderung der aktuellen Bildfolge")
    next_index = history[2] - 1
    return history[1][next_index], (context, history[1], next_index)


def redo_dialogue_png_sprite_sheet_edit(
        history: tuple[tuple[object, ...], tuple[str, ...], int] | None,
        timeline: str, context: tuple[object, ...]
        ) -> tuple[str, tuple[tuple[object, ...], tuple[str, ...], int]]:
    """Move forward one state while no intervening edit changed the branch."""
    if (history is None or history[0] != context or
            history[1][history[2]] != timeline or
            history[2] == len(history[1]) - 1):
        raise ValueError("Keine wiederherstellbare Änderung der aktuellen Bildfolge")
    next_index = history[2] + 1
    return history[1][next_index], (context, history[1], next_index)



def dialogue_png_sprite_sheet_history_choices(
        history: tuple[tuple[object, ...], tuple[str, ...], int] | None
        ) -> list[tuple[str, int]]:
    """Give every reachable history state a readable, factual description."""
    if history is None:
        return []
    states = history[1]
    choices = []
    for index, timeline in enumerate(states):
        count = len([cell for cell in timeline.split(",") if cell.strip()])
        if index == 0:
            label = "Ausgangsstand" if len(states) <= 1 or timeline == "" else "Ältester Stand"
        else:
            previous_count = len([cell for cell in states[index - 1].split(",")
                                  if cell.strip()])
            if count > previous_count:
                label = f"Auf {count} Bilder erweitert"
            elif count < previous_count:
                label = f"Auf {count} Bilder gekürzt"
            else:
                label = f"Folge mit {count} Bildern geändert"
        preview = timeline if len(timeline) <= 32 else timeline[:29] + "…"
        choices.append((f"Schritt {index}: {label} · {preview or '(Knopf-Reihenfolge)'}",
                        index))
    return choices


def jump_dialogue_png_sprite_sheet_history(
        history: tuple[tuple[object, ...], tuple[str, ...], int] | None,
        timeline: str, context: tuple[object, ...], position: int
        ) -> tuple[str, tuple[tuple[object, ...], tuple[str, ...], int]]:
    """Navigate to an existing state without inventing a new history entry."""
    if (history is None or history[0] != context or
            history[1][history[2]] != timeline):
        raise ValueError("Der Bildfolgenverlauf passt nicht zum aktuellen Editorzustand")
    if type(position) is not int or not 0 <= position < len(history[1]):
        raise ValueError("Diese Bildfolgen-Historienposition ist nicht verfügbar")
    return history[1][position], (context, history[1], position)


def edit_dialogue_png_sprite_sheet_sequence(
        count: int, skipped: list[int] | tuple[int, ...] | None,
        cell_order: list[int] | tuple[int, ...] | None,
        repeats: dict[int, int] | None, timeline: str | None,
        action: str, position: int | None = None,
        source_index: int | None = None, step: int | None = None,
        end_position: int | None = None,
        destination_position: int | None = None,
        repetitions: int | None = None) -> str:
    """Compose a free play sequence using source-cell and position selectors."""
    if action == "reset":
        return ""
    sequence = list(dialogue_png_sprite_sheet_sequence(
        count, skipped, cell_order, repeats, timeline))
    if type(position) is not int:
        raise ValueError("Bitte eine Abspielposition auswählen")
    if action == "insert":
        if position not in range(len(sequence) + 1):
            raise ValueError("Die Einfügeposition gehört nicht zur aktuellen Abspielsequenz")
        excluded = _dialogue_png_sprite_skipped(
            tuple((0, 0, 1, 1) for _ in range(count)), skipped)
        if (type(source_index) is not int or source_index not in range(count) or
                source_index in excluded):
            raise ValueError("Bitte eine übernommene Sprite-Sheet-Zelle auswählen")
        sequence.insert(position, source_index)
    elif action == "remove":
        if position not in range(1, len(sequence) + 1):
            raise ValueError("Bitte ein vorhandenes Abspielbild zum Entfernen auswählen")
        index = sequence[position - 1]
        if sequence.count(index) <= 1:
            raise ValueError("Die letzte Kopie einer ausgewählten Zelle muss erhalten bleiben")
        sequence.pop(position - 1)
    elif action == "move":
        if position not in range(1, len(sequence) + 1):
            raise ValueError("Bitte ein vorhandenes Abspielbild zum Verschieben auswählen")
        if type(step) is not int or step not in (-1, 1):
            raise ValueError("Ungültige Richtung für das Verschieben eines Abspielbildes")
        target = position - 1 + step
        if target not in range(len(sequence)) or sequence[target] == sequence[position - 1]:
            return timeline or ""
        sequence[position - 1], sequence[target] = sequence[target], sequence[position - 1]
    elif action == "move_block":
        if (position not in range(1, len(sequence) + 1) or
                type(end_position) is not int or
                end_position not in range(position, len(sequence) + 1)):
            raise ValueError("Bitte einen gültigen Abspielblock von Start bis Ende auswählen")
        if type(step) is not int or step not in (-1, 1):
            raise ValueError("Ungültige Richtung für das Verschieben des Abspielblocks")
        if (step == -1 and position == 1) or (step == 1 and end_position == len(sequence)):
            return timeline or ""
        previous = tuple(sequence)
        if step == -1:
            sequence[position - 2:end_position] = (
                sequence[position - 1:end_position] + [sequence[position - 2]])
        else:
            sequence[position - 1:end_position + 1] = (
                [sequence[end_position]] + sequence[position - 1:end_position])
        if tuple(sequence) == previous:
            return timeline or ""
    elif action == "relocate_block":
        if (position not in range(1, len(sequence) + 1) or
                type(end_position) is not int or
                end_position not in range(position, len(sequence) + 1)):
            raise ValueError("Bitte einen gültigen Bildblock von Start bis Ende auswählen")
        if (type(destination_position) is not int or
                destination_position not in range(len(sequence) + 1)):
            raise ValueError("Bitte eine gültige Zielposition für den Bildblock auswählen")
        # Destination is a boundary in the original sequence: 0 before the
        # first image, N after image N. Boundaries within the block are no-ops.
        if position - 1 <= destination_position <= end_position:
            return timeline or ""
        block = sequence[position - 1:end_position]
        del sequence[position - 1:end_position]
        insertion = (destination_position if destination_position < position - 1
                     else destination_position - len(block))
        sequence[insertion:insertion] = block
    elif action == "remove_block":
        if (position not in range(1, len(sequence) + 1) or
                type(end_position) is not int or
                end_position not in range(position, len(sequence) + 1)):
            raise ValueError("Bitte einen gültigen Bildblock von Start bis Ende auswählen")
        block = sequence[position - 1:end_position]
        if any(sequence.count(index) == block.count(index) for index in set(block)):
            raise ValueError(
                "Die letzte Kopie jeder ausgewählten Zelle muss erhalten bleiben")
        del sequence[position - 1:end_position]
    elif action == "repeat_block":
        if (position not in range(1, len(sequence) + 1) or
                type(end_position) is not int or
                end_position not in range(position, len(sequence) + 1)):
            raise ValueError("Bitte einen gültigen Bildblock von Start bis Ende auswählen")
        if (type(destination_position) is not int or
                destination_position not in range(len(sequence) + 1)):
            raise ValueError("Bitte eine gültige Einfügeposition für den Bildblock auswählen")
        if type(repetitions) is not int or repetitions < 1:
            raise ValueError("Bitte mindestens eine zusätzliche Blockkopie angeben")
        block = sequence[position - 1:end_position]
        # Temporary PNG staging and the pixel gallery are deliberately bounded;
        # this is an editor-resource guard, not a native SCUMM-v6 frame limit.
        if len(block) * repetitions > 2048 - len(sequence):
            raise ValueError(
                "Maximal 2048 Abspielbilder je Sprite-Sheet-Import im Editor "
                "(temporäres Staging-Limit, keine SCUMM-v6-Grenze)")
        sequence[destination_position:destination_position] = block * repetitions
    elif action == "copy_block":
        if (position not in range(1, len(sequence) + 1) or
                type(end_position) is not int or
                end_position not in range(position, len(sequence) + 1)):
            raise ValueError("Bitte einen gültigen Bildblock von Start bis Ende auswählen")
        if (type(destination_position) is not int or
                destination_position not in range(len(sequence) + 1)):
            raise ValueError("Bitte eine gültige Einfügeposition für den Bildblock auswählen")
        block = sequence[position - 1:end_position]
        sequence[destination_position:destination_position] = block
    else:
        raise ValueError("Unbekannte Bearbeitung der Sprite-Sheet-Abspielsequenz")
    return ",".join(str(index + 1) for index in sequence)


def change_dialogue_png_sprite_sheet_repetition(
        count: int, skipped: list[int] | tuple[int, ...] | None,
        repeats: dict[int, int] | None, selected: int | None, step: int
        ) -> dict[int, int]:
    """Change a selected source cell's consecutive play count, minimum one."""
    excluded = _dialogue_png_sprite_skipped(tuple((0, 0, 1, 1) for _ in range(count)), skipped)
    counts = dict(_dialogue_png_sprite_repeat_counts(count, repeats))
    if type(selected) is not int or selected not in range(count) or selected in excluded:
        raise ValueError("Bitte zuerst eine übernommene Sprite-Sheet-Zelle auswählen")
    if type(step) is not int or step not in (-1, 1):
        raise ValueError("Ungültige Sprite-Sheet-Wiederholung")
    amount = max(1, counts.get(selected, 1) + step)
    if amount == 1:
        counts.pop(selected, None)
    else:
        counts[selected] = amount
    return counts


def dialogue_png_sprite_sheet_order(count: int,
                                     cell_order: list[int] | tuple[int, ...] | None
                                     ) -> tuple[int, ...]:
    """Validate a full permutation so skipped cells retain their position on restore."""
    if type(count) is not int or count < 1:
        raise ValueError("Das Sprite-Sheet benötigt mindestens eine Zelle")
    if cell_order is not None and not isinstance(cell_order, (list, tuple)):
        raise ValueError("Die Sprite-Sheet-Abspielreihenfolge passt nicht mehr zum Raster")
    indexes = tuple(range(count)) if cell_order is None or len(cell_order) == 0 else tuple(cell_order)
    if (len(indexes) != count or any(type(i) is not int for i in indexes) or
            set(indexes) != set(range(count))):
        raise ValueError("Die Sprite-Sheet-Abspielreihenfolge passt nicht mehr zum Raster")
    return indexes


def move_dialogue_png_sprite_sheet_cell(count: int,
                                        cell_order: list[int] | tuple[int, ...] | None,
                                        skipped: list[int] | tuple[int, ...] | None,
                                        selected: int | None, step: int
                                        ) -> tuple[int, ...]:
    """Move an included source cell among included positions; keep exclusions stable."""
    sequence = list(dialogue_png_sprite_sheet_order(count, cell_order))
    excluded = _dialogue_png_sprite_skipped(tuple((0, 0, 1, 1) for _ in range(count)), skipped)
    included = [index for index in sequence if index not in excluded]
    if type(selected) is not int or selected not in included:
        raise ValueError("Bitte zuerst eine übernommene Sprite-Sheet-Zelle auswählen")
    if step not in (-1, 1):
        raise ValueError("Die Sprite-Sheet-Zelle kann nur eine Position bewegt werden")
    position = included.index(selected)
    destination = position + step
    if destination not in range(len(included)):
        return tuple(sequence)
    other = included[destination]
    first, second = sequence.index(selected), sequence.index(other)
    sequence[first], sequence[second] = sequence[second], sequence[first]
    return tuple(sequence)


def _dialogue_png_sprite_skipped(boxes: tuple[tuple[int, int, int, int], ...],
                                 skipped: list[int] | tuple[int, ...] | None) -> set[int]:
    if skipped is None:
        return set()
    if (not isinstance(skipped, (list, tuple)) or
            any(type(index) is not int or index not in range(len(boxes)) for index in skipped) or
            len(set(skipped)) != len(skipped)):
        raise ValueError("Die ausgewählten Sprite-Sheet-Zellen passen nicht mehr zum Raster")
    return set(skipped)


def stage_dialogue_png_sprite_sheet(
        paths: list[str] | tuple[str, ...] | None,
        order: list[int] | tuple[int, ...] | None,
        sheet_path: str | None, columns: int | float, rows: int | float,
        margin_x: int | float = 0, margin_y: int | float = 0,
        gap_x: int | float = 0, gap_y: int | float = 0,
        skipped: list[int] | tuple[int, ...] | None = None,
        cell_order: list[int] | tuple[int, ...] | None = None,
        repeats: dict[int, int] | None = None,
        timeline: str | None = None
        ) -> tuple[tuple[str, ...], tuple[int, ...]]:
    """Append selected tiles in preview order, preserving existing staged exclusions."""
    originals = tuple(paths or ())
    included_indexes = (tuple(range(len(originals))) if order is None else tuple(order))
    if originals:
        dialogue_png_batch_order(originals, order)
    elif included_indexes:
        raise ValueError("Die PNG-Reihenfolge passt nicht mehr zur Dateiauswahl")
    pixels, boxes = _dialogue_png_sprite_sheet_cells(
        sheet_path, columns, rows, margin_x, margin_y, gap_x, gap_y)
    excluded = _dialogue_png_sprite_skipped(boxes, skipped)
    expanded = dialogue_png_sprite_sheet_sequence(
        len(boxes), skipped, cell_order, repeats, timeline)
    if len(excluded) == len(boxes):
        raise ValueError("Bitte mindestens eine Sprite-Sheet-Zelle für den Import auswählen")
    destination = Path(tempfile.mkdtemp(prefix="adventure-studio-sprite-sheet-"))
    tiles = []
    seen: dict[int, int] = {}
    for index in expanded:
        box = boxes[index]
        row, column = divmod(index, int(columns))
        seen[index] = seen.get(index, 0) + 1
        suffix = "" if seen[index] == 1 else f"_repeat{seen[index]}"
        tile = destination / f"{Path(sheet_path).stem}_r{row + 1}_c{column + 1}{suffix}.png"
        pixels.crop(box).save(tile)
        tiles.append(str(tile))
    indexes = (*included_indexes, *range(len(originals), len(originals) + len(tiles)))
    return (*originals, *tiles), indexes


def dialogue_png_sprite_sheet_animation_preview(
        sheet_path: str | None, columns: int | float, rows: int | float,
        duration_ms: int | float, destination: Path,
        margin_x: int | float = 0, margin_y: int | float = 0,
        gap_x: int | float = 0, gap_y: int | float = 0,
        skipped: list[int] | tuple[int, ...] | None = None,
        cell_order: list[int] | tuple[int, ...] | None = None,
        repeats: dict[int, int] | None = None,
        timeline: str | None = None) -> Path:
    """Play only selected sheet rectangles in native import order; no staging writes."""
    from PIL import Image

    if (type(duration_ms) not in (int, float) or not isfinite(duration_ms) or
            int(duration_ms) != duration_ms or not 40 <= duration_ms <= 2000):
        raise ValueError("Vorschau-Framezeit muss zwischen 40 und 2000 Millisekunden liegen")
    pixels, boxes = _dialogue_png_sprite_sheet_cells(
        sheet_path, columns, rows, margin_x, margin_y, gap_x, gap_y)
    included = dialogue_png_sprite_sheet_sequence(
        len(boxes), skipped, cell_order, repeats, timeline)
    if not included:
        raise ValueError("Bitte mindestens eine Sprite-Sheet-Zelle für die Vorschau auswählen")
    width, height = boxes[0][2] - boxes[0][0], boxes[0][3] - boxes[0][1]
    rendered = []
    for index in included:
        frame = pixels.crop(boxes[index])
        canvas = Image.new("RGB", (width, height), (36, 40, 48))
        canvas.paste(frame, (0, 0), frame)
        rendered.append(canvas)
    destination.parent.mkdir(parents=True, exist_ok=True)
    rendered[0].save(destination, format="GIF", save_all=True,
                     append_images=rendered[1:], duration=int(duration_ms),
                     loop=0, optimize=False, disposal=2)
    return destination


def replace_dialogue_png_batch_frame(paths: list[str] | tuple[str, ...] | None,
                                     order: list[int] | tuple[int, ...] | None,
                                     selected: int | None,
                                     replacement: str | None) -> tuple[str, ...]:
    """Replace one included upload, keeping all source indexes and exclusions stable."""
    included = dialogue_png_batch_order(paths, order)
    if type(selected) is not int or selected not in range(len(included)):
        raise ValueError("Bitte zuerst ein PNG-Frame in der Importauswahl auswählen")
    if not isinstance(replacement, str) or not replacement or Path(replacement).suffix.lower() != ".png":
        raise ValueError("Bitte eine neue PNG-Datei als Ersatz auswählen")
    source_index = selected if order is None else order[selected]
    updated = list(paths)
    updated[source_index] = replacement
    return tuple(updated)


def move_dialogue_png_batch_frame(paths: list[str] | tuple[str, ...] | None,
                                  order: list[int] | tuple[int, ...] | None,
                                  selected: int | None, step: int
                                  ) -> tuple[tuple[int, ...], int]:
    """Move one selected upload while preserving valid inclusion indexes."""
    ordered = dialogue_png_batch_order(paths, order)
    indexes = list(range(len(ordered))) if order is None else list(order)
    if type(selected) is not int or selected not in range(len(indexes)):
        raise ValueError("Bitte zuerst ein PNG-Frame auswählen")
    if step not in (-1, 1):
        raise ValueError("Ungültige Verschieberichtung")
    destination = selected + step
    if destination in range(len(indexes)):
        indexes[selected], indexes[destination] = indexes[destination], indexes[selected]
        return tuple(indexes), destination
    return tuple(indexes), selected


def remove_dialogue_png_batch_frame(paths: list[str] | tuple[str, ...] | None,
                                    order: list[int] | tuple[int, ...] | None,
                                    selected: int | None
                                    ) -> tuple[tuple[int, ...], int | None]:
    """Exclude one staged PNG without re-uploading or touching project JSON."""
    ordered = dialogue_png_batch_order(paths, order)
    if type(selected) is not int or selected not in range(len(ordered)):
        raise ValueError("Bitte zuerst ein PNG-Frame auswählen")
    indexes = list(range(len(paths))) if order is None else list(order)
    indexes.pop(selected)
    return tuple(indexes), min(selected, len(indexes) - 1) if indexes else None


def dialogue_png_batch_excluded(paths: list[str] | tuple[str, ...] | None,
                                order: list[int] | tuple[int, ...] | None
                                ) -> tuple[tuple[str, int], ...]:
    """Offer only staged files not already present in the import sequence."""
    if not paths:
        return ()
    dialogue_png_batch_order(paths, order)
    included = set(range(len(paths))) if order is None else set(order)
    return tuple((f"{index + 1}. {Path(path).name}", index)
                 for index, path in enumerate(paths) if index not in included)


def restore_dialogue_png_batch_frame(paths: list[str] | tuple[str, ...] | None,
                                     order: list[int] | tuple[int, ...] | None,
                                     excluded_index: int | None
                                     ) -> tuple[tuple[int, ...], int]:
    """Reinclude a staged PNG at the end without changing other uploads."""
    included = dialogue_png_batch_order(paths, order)
    excluded = {index for _name, index in dialogue_png_batch_excluded(paths, order)}
    if type(excluded_index) is not int or excluded_index not in excluded:
        raise ValueError("Bitte zuerst ein ausgeschlossenes PNG-Frame auswählen")
    indexes = list(range(len(paths))) if order is None else list(order)
    indexes.append(excluded_index)
    return tuple(indexes), len(included)


def dialogue_png_batch_preview(raw: str | None, line_id: str | None,
                               paths: list[str] | tuple[str, ...] | None,
                               order: list[int] | tuple[int, ...] | None = None,
                               frame_ids: dict[int, str] | None = None) -> str:
    """Show the exact ordered native frame IDs before one batch import click."""
    if not paths:
        return "Noch keine PNG-Dateien ausgewählt"
    try:
        included = dialogue_png_batch_order(paths, order)
        if not included:
            return "Alle PNG-Dateien aus der Importauswahl entfernt; bitte neue Dateien auswählen"
        entries = dialogue_png_batch_entries(paths, order, frame_ids)
    except ValueError as error:
        return str(error)
    existing = set(dialogue_speaking_frames(raw, line_id)) if raw and line_id else set()
    return "\n".join(f"{i}. {Path(path).name} → {frame_id}"
                     + (" (existiert bereits!)" if frame_id in existing else "")
                     for i, (path, frame_id) in enumerate(entries, 1))


def dialogue_png_batch_thumbnails(paths: list[str] | tuple[str, ...] | None,
                                  order: list[int] | tuple[int, ...] | None = None,
                                  frame_ids: dict[int, str] | None = None
                                  ) -> list[tuple[str, str]]:
    """Display actual uploaded pixels in exactly the prospective COST order."""
    if not paths:
        return []
    included = dialogue_png_batch_order(paths, order)
    return [(path, f"{position}. {dialogue_png_batch_selected_frame_id(paths, order, position - 1, frame_ids)}")
            for position, path in enumerate(included, 1)]


def dialogue_png_batch_image_diagnostics(
        raw: str | None, line_id: str | None, direction: str | None,
        paths: list[str] | tuple[str, ...] | None, target: str | None,
        ending_ticks: int | float = 12, reset_to_stand: bool = True,
        order: list[int] | tuple[int, ...] | None = None,
        frame_ids: dict[int, str] | None = None
        ) -> tuple[list[tuple[str, str]], str]:
    """Locate per-PNG import errors using the real native frame import path."""
    if not paths:
        return [], "Noch keine PNG-Dateien ausgewählt"
    included = dialogue_png_batch_order(paths, order)
    if not included:
        return [], "Die Importauswahl enthält keine Bilder"
    if not raw or not line_id:
        return dialogue_png_batch_thumbnails(paths, order, frame_ids), "Bitte eine Dialogzeile wählen"
    updated = raw
    gallery = []
    failures = []
    indexes = tuple(range(len(paths))) if order is None else tuple(order)
    for position, (path, source_index) in enumerate(zip(included, indexes), 1):
        try:
            default_id = _dialogue_png_batch_entries((path,))[0][1]
            frame_id = frame_ids.get(source_index, default_id) if frame_ids else default_id
            _dialogue_png_batch_entries((path,), (frame_id,))
            updated = import_dialogue_png_frame(updated, line_id, direction,
                                                path, frame_id, target,
                                                ending_ticks, reset_to_stand)
            caption = f"{position}. {frame_id}"
        except (ValueError, OSError) as error:
            caption = f"{position}. {Path(path).name} ⚠️"
            failures.append(f"{position}. {Path(path).name}: {error}")
        gallery.append((path, caption))
    return gallery, ("\n".join(failures) if failures else
                     "Keine bildbezogenen Konflikte erkannt")


def dialogue_png_batch_frame_preview(
        paths: list[str] | tuple[str, ...] | None,
        order: list[int] | tuple[int, ...] | None,
        selected: int | None,
        frame_ids: dict[int, str] | None = None) -> tuple[str | None, str]:
    """Show the chosen staged frame and its position without importing it."""
    if not paths:
        return None, "Noch keine PNG-Dateien ausgewählt"
    included = dialogue_png_batch_order(paths, order)
    if not included:
        return None, "Die Importauswahl enthält keine Bilder"
    if type(selected) is not int or selected not in range(len(included)):
        return None, "Bitte ein PNG in der Importauswahl auswählen"
    frame_id = dialogue_png_batch_selected_frame_id(paths, order, selected, frame_ids)
    return included[selected], (f"Bild {selected + 1} von {len(included)} · "
                                f"{frame_id} · noch nicht importiert")


def step_dialogue_png_batch_frame(
        paths: list[str] | tuple[str, ...] | None,
        order: list[int] | tuple[int, ...] | None,
        selected: int | None, step: int) -> int:
    """Navigate one position in the staged sequence, never wrap silently."""
    included = dialogue_png_batch_order(paths, order)
    if type(step) is not int or step not in (-1, 1):
        raise ValueError("Ungültige Bildnavigation")
    if type(selected) is not int or selected not in range(len(included)):
        raise ValueError("Bitte zuerst ein PNG-Frame auswählen")
    return max(0, min(len(included) - 1, selected + step))


def dialogue_png_batch_animation_preview(
        paths: list[str] | tuple[str, ...] | None,
        order: list[int] | tuple[int, ...] | None,
        duration_ms: int | float, destination: Path,
        frame_ids: dict[int, str] | None = None) -> Path:
    """Animate the staged, unsaved PNG order; never mutate the native project."""
    from PIL import Image

    if (type(duration_ms) not in (int, float) or int(duration_ms) != duration_ms
            or not 40 <= duration_ms <= 2000):
        raise ValueError("Vorschau-Framezeit muss zwischen 40 und 2000 Millisekunden liegen")
    included = dialogue_png_batch_order(paths, order)
    # Use the same filenames/IDs validation as the actual atomic import.
    dialogue_png_batch_entries(paths, order, frame_ids)
    frames = []
    for path in included:
        with Image.open(path) as source:
            if source.format != "PNG":
                raise ValueError(f"Keine PNG-Datei: {Path(path).name}")
            frames.append(source.convert("RGBA"))
    width = max(frame.width for frame in frames)
    height = max(frame.height for frame in frames)
    rendered = []
    for frame in frames:
        canvas = Image.new("RGB", (width, height), (36, 40, 48))
        canvas.paste(frame, ((width - frame.width) // 2,
                             (height - frame.height) // 2), frame)
        rendered.append(canvas)
    destination.parent.mkdir(parents=True, exist_ok=True)
    rendered[0].save(destination, format="GIF", save_all=True,
                     append_images=rendered[1:], duration=int(duration_ms),
                     loop=0, optimize=False, disposal=2)
    return destination


def import_dialogue_png_batch(raw: str, line_id: str, direction: str,
                              paths: list[str] | tuple[str, ...] | None, target: str,
                              ending_ticks: int | float = 12,
                              reset_to_stand: bool = True,
                              order: list[int] | tuple[int, ...] | None = None,
                              frame_ids: dict[int, str] | None = None) -> str:
    """Import all PNGs in selection order, committing only the final valid JSON."""
    entries = dialogue_png_batch_entries(paths, order, frame_ids)
    document = parse_document(raw)
    selected = _dialogue_animation_targets(document).get(line_id)
    if selected is None:
        raise ValueError("Bitte eine native Sprecher-Dialogzeile auswählen")
    actor = next(item for item in document.actors if item.id == selected[1])
    costume = next(item for item in document.costumes if item.name == actor.costume)
    known = {frame.id for frame in costume.frames}
    if any(frame_id in known for _path, frame_id in entries):
        raise ValueError("Mindestens eine PNG-Frame-ID existiert bereits in dieser Costume")
    updated = raw
    for path, frame_id in entries:
        try:
            updated = import_dialogue_png_frame(updated, line_id, direction, path,
                                                frame_id, target, ending_ticks, reset_to_stand)
        except (ValueError, OSError) as error:
            raise ValueError(f"{Path(path).name}: {error}") from error
    return updated


def dialogue_png_batch_preflight(raw: str | None, line_id: str | None,
                                 direction: str | None,
                                 paths: list[str] | tuple[str, ...] | None,
                                 target: str | None, ending_ticks: int | float = 12,
                                 reset_to_stand: bool = True,
                                 order: list[int] | tuple[int, ...] | None = None,
                                 frame_ids: dict[int, str] | None = None
                                 ) -> tuple[bool, str]:
    """Check the real atomic import in memory before exposing its commit action."""
    if not raw or not line_id:
        return False, "Bitte zuerst eine native Sprecher-Dialogzeile auswählen"
    try:
        included = dialogue_png_batch_order(paths, order)
        if not included:
            return False, "Die Importauswahl ist leer; bitte PNGs aufnehmen"
        import_dialogue_png_batch(raw, line_id, direction, paths, target,
                                  ending_ticks, reset_to_stand, order, frame_ids)
    except (ValueError, OSError) as error:
        return False, f"Import blockiert: {error}"
    return True, f"Importbereit: {len(included)} PNG-Frame(s) für {target} · {direction}"


def dialogue_ending_timeline_preview(raw: str, line_id: str, direction: str,
                                     duration_ms: int | float, destination: Path) -> Path:
    """Editor-only GIF of an authored native ending sequence."""
    document = parse_document(raw)
    target = _dialogue_animation_targets(document).get(line_id)
    cue = next((item for item in document.dialogue_animation_cues
                if item.line_id == line_id), None)
    if target is None or cue is None or cue.ending_animation is None:
        raise ValueError("Bitte zuerst eine Abschlussgeste für diese Dialogzeile speichern")
    actor = next(item for item in document.actors if item.id == target[1])
    return render_costume_preview(raw, actor.costume, cue.ending_animation,
                                  direction, duration_ms, destination)


def edit_dialogue_animation_phases(raw: str, line_id: str,
                                  start_delay_ticks: int | float,
                                  minimum_animation_ticks: int | float) -> str:
    """Keep the authored gesture active for native script ticks, not UI ms."""
    document = parse_document(raw)
    cue = next((item for item in document.dialogue_animation_cues
                if item.line_id == line_id), None)
    if cue is None:
        raise ValueError("Bitte zuerst eine Sprechfolge für diese Dialogzeile zuweisen")
    for label, ticks in (("Vorlauf", start_delay_ticks),
                         ("Mindestlaufzeit", minimum_animation_ticks)):
        if (type(ticks) not in (int, float) or int(ticks) != ticks or ticks < 0):
            raise ValueError(f"{label} benötigt eine nichtnegative ganze Zahl nativer Ticks")
    updated = replace(cue, start_delay_ticks=int(start_delay_ticks),
                      minimum_animation_ticks=int(minimum_animation_ticks))
    return _checked(replace(document, dialogue_animation_cues=tuple(
        updated if item.line_id == line_id else item
        for item in document.dialogue_animation_cues)))


def dialogue_speaking_frame_selection(raw: str, line_id: str | None
                                      ) -> tuple[tuple[str, ...], str | None]:
    """Resolve the saved line-specific pose to its PNG frame for the editor.

    Native COST animations may contain several frames, direction-dependent
    frames or commands. In those cases no single PNG can be truthfully
    preselected; the explicit Costume-animation selector remains available.
    """
    document = parse_document(raw)
    target = _dialogue_animation_targets(document).get(line_id)
    if target is None:
        return (), None
    actor = next(item for item in document.actors if item.id == target[1])
    costume = next(item for item in document.costumes if item.name == actor.costume)
    frames = tuple(frame.id for frame in costume.frames)
    cue = next((item for item in document.dialogue_animation_cues
                if item.line_id == line_id), None)
    animation = next((item for item in costume.animations
                      if cue is not None and item.name == cue.animation), None)
    if animation is None or not animation.directions:
        return frames, None
    commands = {direction.commands for direction in animation.directions}
    if len(commands) != 1:
        return frames, None
    commands_for_pose = next(iter(commands))
    selected = (commands_for_pose[0] if len(commands_for_pose) == 1
                and commands_for_pose[0] in frames else None)
    return frames, selected


def dialogue_speaking_frame_preview(raw: str | None, line_id: str | None,
                                    frame_id: str | None):
    """Preview the selected NPC's actual indexed frame, not a running animation."""
    if not raw or not line_id or not frame_id:
        return None
    document = parse_document(raw)
    target = _dialogue_animation_targets(document).get(line_id)
    if target is None:
        return None
    actor = next(item for item in document.actors if item.id == target[1])
    return render_costume_frame(raw, actor.costume, frame_id)


def dialogue_direction_animation_preview(raw: str | None, line_id: str | None,
                                         animation_name: str | None, direction: str):
    """Show one authored COST animation frame for the selected actor direction.

    This does not approximate a multi-frame native timeline or override the
    line's saved cue. A direction can have its own distinct frame.
    """
    names = {"N": "Nord", "E": "Ost", "S": "Süd", "W": "West"}
    if direction not in names:
        raise ValueError("Bitte eine gültige Blickrichtung (N, E, S, W) wählen")
    if not raw or not line_id:
        return None, "Bitte zuerst eine Sprecher-Dialogzeile wählen"
    document = parse_document(raw)
    target = _dialogue_animation_targets(document).get(line_id)
    if target is None:
        return None, "Die gewählte Dialogzeile hat keinen nativen Sprecher"
    if not animation_name:
        return None, "Keine Costume-Sprechanimation dieser Dialogzeile ausgewählt"
    actor = next(item for item in document.actors if item.id == target[1])
    costume = next(item for item in document.costumes if item.name == actor.costume)
    animation = next((item for item in costume.animations
                      if item.name == animation_name and item.index is not None
                      and item.index >= 24), None)
    if animation is None:
        return None, "Keine indizierte Sprecheranimation dieser Figur ausgewählt"
    selected = next((item for item in animation.directions
                     if item.direction == direction), None)
    if selected is None:
        return None, f"{animation_name}: keine Animation für {names[direction]}"
    if len(selected.commands) != 1:
        return None, (f"{animation_name} · {names[direction]}: "
                      "mehrere Frames/Kommandos – keine statische Einzelbildvorschau")
    frame_id = selected.commands[0]
    if frame_id not in {frame.id for frame in costume.frames}:
        return None, (f"{animation_name} · {names[direction]}: "
                      "COST-Kommando statt PNG-Frame – keine Einzelbildvorschau")
    # Give the directional view a separate native-pixel card with a direction
    # label. Its image bytes deliberately differ from the uniform PNG picker
    # preview: Gradio may otherwise concurrently rewrite the same cached
    # image file while both independent output components are streaming.
    from PIL import Image, ImageDraw

    frame_preview = render_costume_frame(raw, costume.name, frame_id)
    card = Image.new("RGB", (304, 320), (36, 40, 48))
    card.paste(frame_preview, (24, 40))
    ImageDraw.Draw(card).text((24, 14), f"{names[direction]} · {animation.name}",
                              fill=(240, 240, 240))
    return (card,
            f"{animation_name} · {names[direction]} · Frame {frame_id} "
            "(native Costume-Palette, statische Editor-Vorschau)")


def dialogue_speaking_frames(raw: str, line_id: str | None) -> tuple[str, ...]:
    """Offer only imported frames belonging to the selected native speaker."""
    return dialogue_speaking_frame_selection(raw, line_id)[0]


def dialogue_speaking_sequence_selection(raw: str, line_id: str | None,
                                         direction: str | None = None) -> str:
    """Show saved native frames, either uniformly or for one direction."""
    document = parse_document(raw)
    target = _dialogue_animation_targets(document).get(line_id)
    if target is None:
        return ""
    cue = next((item for item in document.dialogue_animation_cues
                if item.line_id == line_id), None)
    if cue is None:
        return ""
    actor = next(item for item in document.actors if item.id == target[1])
    costume = next(item for item in document.costumes if item.name == actor.costume)
    animation = next((item for item in costume.animations if item.name == cue.animation), None)
    if animation is None or {entry.direction for entry in animation.directions} != {"N", "E", "S", "W"}:
        return ""
    if direction is not None and direction not in ("N", "E", "S", "W"):
        raise ValueError("Bitte eine gültige Blickrichtung N/E/S/W auswählen")
    commands = {entry.commands for entry in animation.directions
                if direction is None or entry.direction == direction}
    frames = {frame.id for frame in costume.frames}
    if len(commands) != 1:
        return ""
    sequence = next(iter(commands))
    return ", ".join(sequence) if all(command in frames for command in sequence) else ""


def dialogue_speaking_draft_save_status(
        raw: str | None, line_id: str | None, direction: str,
        frame_ids: str | None) -> str:
    """Compare unsaved editor frames to this line's persisted native direction."""
    if not raw or not line_id:
        return "Bitte eine Sprecher-Dialogzeile auswählen"
    document = parse_document(raw)
    if _dialogue_animation_targets(document).get(line_id) is None:
        return "Bitte eine Sprecher-Dialogzeile auswählen"
    persisted = dialogue_speaking_sequence_selection(raw, line_id, direction)
    saved_frames = tuple(item.strip() for item in persisted.split(",")) if persisted else ()
    draft_frames = (tuple(item.strip() for item in frame_ids.split(","))
                    if isinstance(frame_ids, str) and frame_ids.strip() else ())
    if draft_frames == saved_frames:
        return "Sprechfolge entspricht dem gespeicherten Stand"
    return "Ungespeicherte Änderungen an der Sprechfolge"


def switch_dialogue_speaking_draft(
        raw: str | None, line_id: str | None, direction: str,
        current_sequence: str | None, session: dict | None) -> tuple[str, dict]:
    """Select the target's session draft without assigning another line's text."""
    previous = dict(session or {})
    drafts = dict(previous.get("drafts", {}))
    target = (parse_document(raw).id, line_id, direction) if raw and line_id else None
    old_target = previous.get("target")
    if old_target and old_target != target and raw and old_target[0] == parse_document(raw).id:
        saved_old = dialogue_speaking_sequence_selection(raw, old_target[1], old_target[2])
        old_value = current_sequence or ""
        if tuple(part.strip() for part in old_value.split(",")) == tuple(
                part.strip() for part in saved_old.split(",")):
            drafts.pop(old_target, None)
        else:
            drafts[old_target] = old_value
    saved_next = (dialogue_speaking_sequence_selection(raw, line_id, direction)
                  if target else "")
    # A saved edit invalidates its session copy; other directions stay intact.
    if target in drafts and tuple(part.strip() for part in drafts[target].split(",")) == tuple(
            part.strip() for part in saved_next.split(",")):
        drafts.pop(target)
    return drafts.get(target, saved_next), {**previous, "target": target, "drafts": drafts}


def record_dialogue_speaking_draft(
        raw: str | None, line_id: str | None, direction: str,
        sequence: str | None, session: dict | None) -> dict:
    """Store an explicit editor edit under its current target, never a prior one."""
    updated = dict(session or {})
    drafts = dict(updated.get("drafts", {}))
    if raw and line_id:
        target = (parse_document(raw).id, line_id, direction)
        saved = dialogue_speaking_sequence_selection(raw, line_id, direction)
        value = sequence or ""
        if tuple(part.strip() for part in value.split(",")) == tuple(
                part.strip() for part in saved.split(",")):
            drafts.pop(target, None)
        else:
            drafts[target] = value
        updated["target"] = target
    updated["drafts"] = drafts
    return updated


def has_unsaved_dialogue_speaking_drafts(
        raw: str | None, line_id: str | None, direction: str,
        sequence: str | None, session: dict | None) -> bool:
    """Include the currently edited field when checking a project switch."""
    return bool(unsaved_dialogue_speaking_draft_targets(
        raw, line_id, direction, sequence, session))


def unsaved_dialogue_speaking_draft_targets(
        raw: str | None, line_id: str | None, direction: str,
        sequence: str | None, session: dict | None) -> tuple[str, ...]:
    """Name the actual unsaved line/direction pairs in a stable author order."""
    return tuple(label for label, _line, _direction in
                 unsaved_dialogue_speaking_draft_entries(
                     raw, line_id, direction, sequence, session))


def unsaved_dialogue_speaking_draft_entries(
        raw: str | None, line_id: str | None, direction: str,
        sequence: str | None, session: dict | None) -> tuple[tuple[str, str, str], ...]:
    """Return labelled unsaved destinations without parsing UI display text."""
    if not raw:
        return ()
    document_id = parse_document(raw).id
    current = record_dialogue_speaking_draft(raw, line_id, direction, sequence, session)
    drafts = current["drafts"]
    names = dict((key, label) for label, key in dialogue_animation_lines(raw))
    directions = {"N": "Nord", "E": "Ost", "S": "Süd", "W": "West"}
    result = []
    for target_id, label in names.items():
        for facing, facing_name in directions.items():
            target = (document_id, target_id, facing)
            if target not in drafts:
                continue
            saved = dialogue_speaking_sequence_selection(raw, target_id, facing)
            changed = tuple(part.strip() for part in drafts[target].split(","))
            persisted = tuple(part.strip() for part in saved.split(","))
            if changed != persisted:
                result.append((f"{label} · {facing_name} ({target_id})",
                               target_id, facing))
    return tuple(result)


def discard_dialogue_speaking_draft(raw: str, line_id: str, direction: str) -> str:
    """Return the persisted line/direction frames, discarding only UI edits."""
    document = parse_document(raw)
    if _dialogue_animation_targets(document).get(line_id) is None:
        raise ValueError("Bitte zuerst eine Sprecher-Dialogzeile auswählen")
    return dialogue_speaking_sequence_selection(raw, line_id, direction)


def discard_selected_dialogue_speaking_draft(
        raw: str | None, line_id: str | None, direction: str,
        sequence: str | None, session: dict | None,
        selected_line: str, selected_direction: str) -> tuple[str, dict]:
    """Discard exactly one listed session draft, preserving the current editor target."""
    allowed = {(target_id, facing) for _, target_id, facing in
               unsaved_dialogue_speaking_draft_entries(
                   raw, line_id, direction, sequence, session)}
    if (selected_line, selected_direction) not in allowed:
        raise ValueError("Der gewählte Entwurf ist nicht mehr ungespeichert")
    updated = record_dialogue_speaking_draft(raw, line_id, direction, sequence, session)
    drafts = dict(updated["drafts"])
    target = (parse_document(raw).id, selected_line, selected_direction)
    drafts.pop(target)
    updated["drafts"] = drafts
    if line_id == selected_line and direction == selected_direction:
        return dialogue_speaking_sequence_selection(raw, selected_line, selected_direction), updated
    return sequence or "", updated


def dialogue_speaking_timeline(raw: str, line_id: str | None, direction: str):
    """Show the selected line's actual native COST direction, in frame order."""
    if direction not in ("N", "E", "S", "W"):
        raise ValueError("Bitte eine gültige Blickrichtung N/E/S/W auswählen")
    document = parse_document(raw)
    target = _dialogue_animation_targets(document).get(line_id)
    if target is None:
        return [], (), ()
    actor = next(item for item in document.actors if item.id == target[1])
    costume = next(item for item in document.costumes if item.name == actor.costume)
    cue = next((item for item in document.dialogue_animation_cues
                if item.line_id == line_id), None)
    steps = ()
    images = []
    if cue is not None:
        animation = next((item for item in costume.animations
                          if item.name == cue.animation), None)
        selected = next((item for item in animation.directions
                         if item.direction == direction), None) if animation else None
        if selected is not None:
            steps = selected.commands
            images = costume_timeline_images(raw, costume.name, cue.animation, direction)
    return images, tuple((f"{index + 1}. {step}", index)
                         for index, step in enumerate(steps)), tuple(frame.id for frame in costume.frames)


def edit_dialogue_speaking_timeline(raw: str, line_id: str, direction: str,
                                   step_number: int | float | None, operation: str,
                                   frame_id: str | None = None,
                                   reset_to_stand: bool = True) -> str:
    """Edit one line/facing's PNG frame order using its existing COST slot."""
    _, steps, available = dialogue_speaking_timeline(raw, line_id, direction)
    if not available:
        raise ValueError("Bitte eine native Sprecher-Dialogzeile mit PNG-Costume auswählen")
    saved = dialogue_speaking_sequence_selection(raw, line_id, direction)
    if steps and not saved:
        raise ValueError("Diese Animation enthält native Kommandos; bitte die Costume-Timeline verwenden")
    sequence = [part.strip() for part in saved.split(",")] if saved else []
    if operation == "Anhängen":
        if frame_id not in available:
            raise ValueError("Bitte ein vorhandenes PNG-Frame zum Anhängen auswählen")
        sequence.append(frame_id)
    else:
        if (type(step_number) not in (int, float) or int(step_number) != step_number
                or not 0 <= int(step_number) < len(sequence)):
            raise ValueError("Bitte einen gültigen Sprechframe-Schritt auswählen")
        index = int(step_number)
        if operation == "Entfernen":
            if len(sequence) == 1:
                raise ValueError("Eine native Sprechfolge benötigt mindestens ein PNG-Frame")
            sequence.pop(index)
        elif operation in ("Nach links", "Nach rechts"):
            other = index + (-1 if operation == "Nach links" else 1)
            if not 0 <= other < len(sequence):
                raise ValueError("Sprechframe ist bereits am Rand der Folge")
            sequence[index], sequence[other] = sequence[other], sequence[index]
        else:
            raise ValueError("Unbekannte Sprech-Timeline-Aktion")
    return assign_dialogue_direction_speaking_sequence(
        raw, line_id, direction, ", ".join(sequence), reset_to_stand)


def dialogue_speaking_timeline_preview(raw: str, line_id: str,
                                       direction: str, duration_ms: int | float,
                                       destination: Path) -> Path:
    """Render the saved NPC line as an editor GIF; ScummVM owns native timing."""
    document = parse_document(raw)
    target = _dialogue_animation_targets(document).get(line_id)
    if target is None:
        raise ValueError("Bitte eine native Sprecher-Dialogzeile auswählen")
    cue = next((item for item in document.dialogue_animation_cues
                if item.line_id == line_id), None)
    if cue is None:
        raise ValueError("Bitte zuerst eine Sprechfolge für diese Dialogzeile speichern")
    actor = next(item for item in document.actors if item.id == target[1])
    return render_costume_preview(raw, actor.costume, cue.animation,
                                  direction, duration_ms, destination)


def dialogue_speaking_template_choices(raw: str | None) -> list[str]:
    """Read persisted template names, including after a project reimport."""
    if not raw:
        return []
    return [template.name for template in
            parse_document(raw).speaking_sequence_templates]


def save_dialogue_speaking_template(
        raw: str, line_id: str, name: str, frame_ids: str) -> str:
    """Persist a validated named sequence as optional native-project authoring data."""
    label = name.strip() if isinstance(name, str) else ""
    if not label or len(label) > 80:
        raise ValueError("Vorlagenname muss zwischen 1 und 80 Zeichen enthalten")
    document = parse_document(raw)
    if any(template.name.casefold() == label.casefold()
           for template in document.speaking_sequence_templates):
        raise ValueError("Eine Sprechfolgenvorlage mit diesem Namen existiert bereits")
    target = _dialogue_animation_targets(document).get(line_id)
    if target is None:
        raise ValueError("Bitte zuerst eine Sprecher-Dialogzeile auswählen")
    if not isinstance(frame_ids, str) or not frame_ids.strip():
        raise ValueError("Bitte zuerst eine Sprechfolge eingeben")
    sequence = tuple(item.strip() for item in frame_ids.split(","))
    actor = next(item for item in document.actors if item.id == target[1])
    costume = next(item for item in document.costumes if item.name == actor.costume)
    available = {frame.id for frame in costume.frames}
    if any(not item or item not in available for item in sequence):
        raise ValueError("Die Vorlage darf nur vorhandene PNG-Frames enthalten")
    return _checked(replace(document, speaking_sequence_templates=(
        *document.speaking_sequence_templates,
        SpeakingSequenceTemplate(label, costume.name, sequence))))


def dialogue_speaking_template_preview(
        raw: str | None, line_id: str | None, name: str | None
        ) -> tuple[str, bool]:
    """Describe one saved template and its target compatibility before applying."""
    if not raw or not name:
        return "Bitte eine gespeicherte Vorlage auswählen", False
    document = parse_document(raw)
    template = next((item for item in document.speaking_sequence_templates
                     if item.name == name), None)
    if template is None:
        return "Die ausgewählte Vorlage ist im Projekt nicht mehr vorhanden", False
    target = _dialogue_animation_targets(document).get(line_id)
    actor = next((item for item in document.actors
                  if target is not None and item.id == target[1]), None)
    compatible = actor is not None and actor.costume == template.costume
    if actor is None:
        assessment = "Ziel: Bitte eine Sprecher-Dialogzeile auswählen"
    elif not compatible:
        assessment = (f"Ziel: nicht kompatibel (ausgewählte Costume: "
                      f"{actor.costume})")
    else:
        assessment = "Ziel: kompatibel – kann auf diese Dialogzeile angewendet werden"
    frames = "\n".join(f"{index}. {frame}" for index, frame
                        in enumerate(template.frames, start=1))
    return (f"Vorlage: {template.name}\nCostume: {template.costume}\n"
            f"Abspielbilder: {len(template.frames)}\n"
            f"Frame-Reihenfolge:\n{frames}\n{assessment}"), compatible


def dialogue_speaking_draft_step_preview(
        raw: str | None, line_id: str | None, frame_ids: str | None,
        step_index: int | float | None):
    """Preview the actual Costume pixels of one unsaved numbered step."""
    if not raw or not line_id or step_index is None:
        return None
    if not isinstance(frame_ids, str) or not frame_ids.strip():
        return None
    sequence = tuple(item.strip() for item in frame_ids.split(","))
    if (type(step_index) not in (int, float) or not isfinite(step_index)
            or int(step_index) != step_index or not 0 <= int(step_index) < len(sequence)):
        raise ValueError("Bitte einen gültigen Sprechschritt auswählen")
    if not sequence[int(step_index)]:
        raise ValueError("Der gewählte Sprechschritt hat keine Frame-ID")
    return dialogue_speaking_frame_preview(raw, line_id, sequence[int(step_index)])


def edit_dialogue_speaking_draft(
        raw: str, line_id: str, frame_ids: str, operation: str,
        frame_id: str | None = None, step_index: int | float | None = None
        ) -> tuple[str, int | None]:
    """Edit only the visible speaking draft; never persist a costume or cue."""
    document = parse_document(raw)
    target = _dialogue_animation_targets(document).get(line_id)
    if target is None:
        raise ValueError("Bitte zuerst eine Sprecher-Dialogzeile auswählen")
    actor = next(item for item in document.actors if item.id == target[1])
    costume = next(item for item in document.costumes if item.name == actor.costume)
    available = {frame.id for frame in costume.frames}
    if not isinstance(frame_ids, str):
        raise ValueError("Bitte eine gültige Sprechfolge eingeben")
    sequence = [part.strip() for part in frame_ids.split(",")] if frame_ids.strip() else []
    if any(not part or part not in available for part in sequence):
        raise ValueError("Die Sprechfolge darf nur vorhandene PNG-Frames enthalten")
    if operation == "Hinzufügen":
        if frame_id not in available:
            raise ValueError("Bitte einen vorhandenen PNG-Frame auswählen")
        sequence.append(frame_id)
        selected = len(sequence) - 1
    else:
        if (type(step_index) not in (int, float) or not isfinite(step_index)
                or int(step_index) != step_index
                or not 0 <= int(step_index) < len(sequence)):
            raise ValueError("Bitte einen vorhandenen Sprechschritt auswählen")
        selected = int(step_index)
        if operation == "Duplizieren":
            sequence.insert(selected + 1, sequence[selected])
            selected += 1
        elif operation in ("Davor einfügen", "Danach einfügen"):
            if frame_id not in available:
                raise ValueError("Bitte einen vorhandenen PNG-Frame auswählen")
            selected += int(operation == "Danach einfügen")
            sequence.insert(selected, frame_id)
        elif operation == "Ersetzen":
            if frame_id not in available:
                raise ValueError("Bitte einen vorhandenen PNG-Frame auswählen")
            sequence[selected] = frame_id
        elif operation == "Entfernen":
            sequence.pop(selected)
            selected = min(selected, len(sequence) - 1) if sequence else None
        elif operation in ("Nach oben", "Nach unten"):
            other = selected + (-1 if operation == "Nach oben" else 1)
            if not 0 <= other < len(sequence):
                raise ValueError("Sprechschritt ist bereits am Rand")
            sequence[selected], sequence[other] = sequence[other], sequence[selected]
            selected = other
        else:
            raise ValueError("Unbekannte Sprechentwurf-Aktion")
    return ", ".join(sequence), selected


def dialogue_speaking_draft_animation_preview(
        raw: str, line_id: str, frame_ids: str,
        frame_duration_ms: int | float, destination: Path) -> Path:
    """Preview the unsaved speaking input with native Costume pixels, read-only."""
    document = parse_document(raw)
    target = _dialogue_animation_targets(document).get(line_id)
    if target is None:
        raise ValueError("Bitte zuerst eine Sprecher-Dialogzeile auswählen")
    if not isinstance(frame_ids, str) or not frame_ids.strip():
        raise ValueError("Bitte zuerst eine Sprechfolge eingeben")
    actor = next(item for item in document.actors if item.id == target[1])
    sharing = [item.id for item in document.actors
               if item.id != actor.id and item.costume == actor.costume]
    if sharing:
        raise ValueError("Die Costume wird auch von anderen Figuren verwendet: "
                         + ", ".join(sharing) + ". Bitte zuerst eine eigene Costume zuweisen")
    costume = next(item for item in document.costumes if item.name == actor.costume)
    frames = tuple(part.strip() for part in frame_ids.split(","))
    known = {frame.id for frame in costume.frames}
    if any(not frame or frame not in known for frame in frames):
        raise ValueError("Die Sprechfolge darf nur vorhandene PNG-Frames enthalten")
    return render_costume_frame_sequence_preview(
        raw, costume.name, frames, frame_duration_ms, destination)


def dialogue_speaking_template_animation_preview(
        raw: str, line_id: str, name: str, frame_duration_ms: int | float,
        destination: Path) -> Path:
    """Play the saved template's real costume pixels, without assigning it."""
    # Use the same target/Costume guard as the editable-template and apply flows.
    load_dialogue_speaking_template_for_editing(raw, line_id, name)
    document = parse_document(raw)
    template = next(item for item in document.speaking_sequence_templates
                    if item.name == name)
    return render_costume_frame_sequence_preview(
        raw, template.costume, template.frames, frame_duration_ms,
        destination)


def load_dialogue_speaking_template_for_editing(
        raw: str, line_id: str, name: str) -> str:
    """Read one validated project template into an editable sequence, without saving."""
    document = parse_document(raw)
    template = next((item for item in document.speaking_sequence_templates
                     if item.name == name), None)
    if template is None:
        raise ValueError("Bitte eine gespeicherte Sprechfolgenvorlage auswählen")
    target = _dialogue_animation_targets(document).get(line_id)
    if target is None:
        raise ValueError("Bitte zuerst eine Sprecher-Dialogzeile auswählen")
    actor = next(item for item in document.actors if item.id == target[1])
    if actor.costume != template.costume:
        raise ValueError("Die Vorlage gehört zu einer anderen Costume; "
                         "bitte eine Dialogzeile derselben Costume auswählen")
    return ", ".join(template.frames)


def update_dialogue_speaking_template(
        raw: str, line_id: str, name: str, frame_ids: str) -> str:
    """Replace a persisted template's frames without editing assigned animations."""
    document = parse_document(raw)
    current = next((item for item in document.speaking_sequence_templates
                    if item.name == name), None)
    if current is None:
        raise ValueError("Bitte eine vorhandene Sprechfolgenvorlage auswählen")
    target = _dialogue_animation_targets(document).get(line_id)
    if target is None:
        raise ValueError("Bitte zuerst eine Sprecher-Dialogzeile auswählen")
    actor = next(item for item in document.actors if item.id == target[1])
    if actor.costume != current.costume:
        raise ValueError("Die Vorlage gehört zu einer anderen Costume; "
                         "bitte eine Dialogzeile derselben Costume auswählen")
    if not isinstance(frame_ids, str) or not frame_ids.strip():
        raise ValueError("Bitte zuerst eine Sprechfolge eingeben")
    sequence = tuple(item.strip() for item in frame_ids.split(","))
    costume = next(item for item in document.costumes if item.name == actor.costume)
    available = {frame.id for frame in costume.frames}
    if any(not frame or frame not in available for frame in sequence):
        raise ValueError("Die Vorlage darf nur vorhandene PNG-Frames enthalten")
    updated = tuple(replace(item, frames=sequence) if item.name == name else item
                    for item in document.speaking_sequence_templates)
    return _checked(replace(document, speaking_sequence_templates=updated))


def rename_dialogue_speaking_template(
        raw: str, line_id: str, name: str, new_name: str) -> str:
    """Rename one persisted template without altering any native speaking cues."""
    document = parse_document(raw)
    current = next((item for item in document.speaking_sequence_templates
                    if item.name == name), None)
    if current is None:
        raise ValueError("Bitte eine vorhandene Sprechfolgenvorlage auswählen")
    label = new_name.strip() if isinstance(new_name, str) else ""
    if not 1 <= len(label) <= 80:
        raise ValueError("Vorlagenname muss zwischen 1 und 80 Zeichen enthalten")
    if any(item.name.casefold() == label.casefold() and item.name != name
           for item in document.speaking_sequence_templates):
        raise ValueError("Eine Sprechfolgenvorlage mit diesem Namen existiert bereits")
    updated = tuple(replace(item, name=label) if item.name == name else item
                    for item in document.speaking_sequence_templates)
    return _checked(replace(document, speaking_sequence_templates=updated))


def delete_dialogue_speaking_template(
        raw: str, line_id: str, name: str) -> str:
    """Remove only the named authoring preset; keep assigned COST animations."""
    document = parse_document(raw)
    if name not in {item.name for item in document.speaking_sequence_templates}:
        raise ValueError("Bitte eine vorhandene Sprechfolgenvorlage auswählen")
    updated = tuple(item for item in document.speaking_sequence_templates
                    if item.name != name)
    return _checked(replace(document, speaking_sequence_templates=updated))


def apply_dialogue_speaking_template(
        raw: str, line_id: str, name: str,
        reset_to_stand: bool = True) -> str:
    """Apply a project template through the ordinary native per-line authoring path."""
    document = parse_document(raw)
    template = next((entry for entry in document.speaking_sequence_templates
                     if entry.name == name), None)
    if template is None:
        raise ValueError("Bitte eine gespeicherte Sprechfolgenvorlage auswählen")
    target = _dialogue_animation_targets(document).get(line_id)
    if target is None:
        raise ValueError("Bitte eine native Sprecher-Dialogzeile auswählen")
    actor = next(item for item in document.actors if item.id == target[1])
    if actor.costume != template.costume:
        raise ValueError("Die Vorlage gehört zu einer anderen Costume; "
                         "bitte eine Dialogzeile derselben Costume auswählen")
    return assign_dialogue_speaking_sequence(
        raw, line_id, ", ".join(template.frames), reset_to_stand)


def assign_dialogue_speaking_sequence(raw: str, line_id: str, frame_ids: str,
                                      reset_to_stand: bool = True,
                                      direction: str | None = None) -> str:
    """Save one NPC line's own native looping COST frames, without global edits."""
    document = parse_document(raw)
    target = _dialogue_animation_targets(document).get(line_id)
    if target is None:
        raise ValueError("Bitte eine native Sprecher-Dialogzeile auswählen")
    if direction is not None and direction not in ("N", "E", "S", "W"):
        raise ValueError("Bitte eine gültige Blickrichtung N/E/S/W auswählen")
    actor = next(item for item in document.actors if item.id == target[1])
    sharing = [item.id for item in document.actors
               if item.id != actor.id and item.costume == actor.costume]
    if sharing:
        raise ValueError("Die Costume wird auch von anderen Figuren verwendet: "
                         + ", ".join(sharing) + ". Bitte zuerst eine eigene Costume zuweisen")
    costume = next(item for item in document.costumes if item.name == actor.costume)
    if not isinstance(frame_ids, str) or not frame_ids.strip():
        raise ValueError("Bitte eine Folge importierter PNG-Frames eingeben")
    sequence = tuple(item.strip() for item in frame_ids.split(","))
    available = {frame.id for frame in costume.frames}
    if any(not item or item not in available for item in sequence):
        raise ValueError("Die Sprechfolge darf nur vorhandene PNG-Frames enthalten")
    # Stable per-line identity allows re-editing, independent of the selected frames.
    name = "line_" + sha1(line_id.encode("utf-8")).hexdigest()[:12]
    previous = next((item for item in costume.animations if item.name == name), None)
    if any(cue.line_id != line_id and cue.animation == name
           for cue in document.dialogue_animation_cues):
        raise ValueError("Der native Animationsslot gehört bereits zu einer anderen Dialogzeile")
    if previous is None:
        occupied = {item.index for item in costume.animations if item.index is not None}
        index = next((slot for slot in range(28, 253, 4) if slot not in occupied), None)
        if index is None:
            raise ValueError("Keine freien nativen Costume-Animationsslots für Sprechfolgen")
    else:
        if previous.index is None or previous.index < 28:
            raise ValueError("Vorhandene Dialoganimation verwendet einen reservierten Animationsslot")
        index = previous.index
    if direction is None:
        previous_directions = {item.direction: item for item in previous.directions} if previous else {}
        directions = tuple(replace(previous_directions[facing], commands=sequence, loop=True)
                           if facing in previous_directions else CostumeDirection(facing, sequence, True)
                           for facing in ("N", "E", "S", "W"))
    else:
        if previous is not None:
            base = previous
        else:
            cue = next((item for item in document.dialogue_animation_cues
                        if item.line_id == line_id), None)
            base_name = cue.animation if cue else "gesture"
            base = next((item for item in costume.animations
                         if item.name == base_name), None)
        if base is None or {item.direction for item in base.directions} != {"N", "E", "S", "W"}:
            raise ValueError("Die Sprechfolge benötigt eine bestehende Animation mit vier Blickrichtungen")
        directions = tuple(replace(item, commands=sequence, loop=True)
                           if item.direction == direction else item
                           for item in base.directions)
    animation = CostumeAnimation(name, directions, index)
    updated_costume = replace(costume, animations=tuple(
        item for item in costume.animations if item.name != name) + (animation,))
    updated = canonical_json(replace(document, costumes=tuple(
        updated_costume if item.name == costume.name else item for item in document.costumes)))
    return edit_dialogue_animation(updated, line_id, name, reset_to_stand)


def assign_dialogue_direction_speaking_sequence(raw: str, line_id: str,
                                                direction: str, frame_ids: str,
                                                reset_to_stand: bool = True) -> str:
    """Author one facing of one NPC line without changing the other channels."""
    return assign_dialogue_speaking_sequence(raw, line_id, frame_ids,
                                             reset_to_stand, direction)


def save_all_dialogue_speaking_drafts(
        raw: str | None, line_id: str | None, direction: str,
        sequence: str | None, session: dict | None) -> tuple[str, str, dict, int]:
    """Atomically save all changed line/facing drafts using the native writer."""
    if not raw:
        raise ValueError("Bitte zuerst ein natives Projekt laden")
    entries = unsaved_dialogue_speaking_draft_entries(
        raw, line_id, direction, sequence, session)
    if not entries:
        raise ValueError("Keine ungespeicherten Sprechfolgenentwürfe vorhanden")
    updated_session = record_dialogue_speaking_draft(
        raw, line_id, direction, sequence, session)
    draft_values = updated_session["drafts"]
    document_id = parse_document(raw).id
    updated_raw = raw
    for label, target_line, facing in entries:
        cue = next((item for item in parse_document(updated_raw).dialogue_animation_cues
                    if item.line_id == target_line), None)
        reset = cue.reset_to_stand if cue else True
        try:
            updated_raw = assign_dialogue_direction_speaking_sequence(
                updated_raw, target_line, facing,
                draft_values[(document_id, target_line, facing)], reset)
        except ValueError as error:
            raise ValueError(f"Sprechfolge {label} nicht gespeichert: {error}") from error
    drafts = dict(draft_values)
    for _, target_line, facing in entries:
        drafts.pop((document_id, target_line, facing))
    updated_session = {**updated_session, "drafts": drafts}
    active_sequence = (dialogue_speaking_sequence_selection(
        updated_raw, line_id, direction) if line_id else "")
    return updated_raw, active_sequence, updated_session, len(entries)


def assign_dialogue_speaking_frame(raw: str, line_id: str, frame_id: str,
                                   reset_to_stand: bool = True) -> str:
    """Author a speaker's imported PNG pose and bind it to a dialogue line in one edit."""
    document = parse_document(raw)
    target = _dialogue_animation_targets(document).get(line_id)
    if target is None:
        raise ValueError("Bitte eine native Sprecher-Dialogzeile auswählen")
    actor = next(item for item in document.actors if item.id == target[1])
    sharing = [item.id for item in document.actors
               if item.id != actor.id and item.costume == actor.costume]
    if sharing:
        raise ValueError("Die Costume wird auch von anderen Figuren verwendet: "
                         + ", ".join(sharing) + ". Bitte zuerst eine eigene Costume zuweisen")
    costume = next(item for item in document.costumes if item.name == actor.costume)
    if frame_id not in {frame.id for frame in costume.frames}:
        raise ValueError("Bitte ein vorhandenes Costume-Frame als Sprechpose wählen")

    gesture = next((item for item in costume.animations if item.name == "gesture"), None)
    gesture_users = {
        cue.line_id for cue in document.dialogue_animation_cues
        if cue.animation == "gesture"
        and (speaker := _dialogue_animation_targets(document).get(cue.line_id)) is not None
        and next(item for item in document.actors if item.id == speaker[1]).costume == costume.name
    }
    if gesture is None or not gesture_users or gesture_users == {line_id}:
        # The first assignment may replace an unused legacy gesture, while
        # another line's active gesture must never be overwritten.
        updated = set_costume_speaking_pose(raw, actor.costume, frame_id)
        return edit_dialogue_animation(updated, line_id, "gesture", reset_to_stand)

    if all(direction.commands == (frame_id,) for direction in gesture.directions):
        return edit_dialogue_animation(raw, line_id, "gesture", reset_to_stand)

    # A second line must not replace the first line's global talk_start/gesture.
    # Keep a stable animation per imported frame, reusing it on later lines.
    name = "pose_" + frame_id
    previous = next((item for item in costume.animations if item.name == name), None)
    if previous is not None:
        if any(direction.commands != (frame_id,) for direction in previous.directions):
            raise ValueError("Die vorhandene Sprechpose hat einen anderen Frame-Inhalt")
        return edit_dialogue_animation(raw, line_id, name, reset_to_stand)

    occupied = {animation.index for animation in costume.animations if animation.index is not None}
    index = next((slot for slot in range(28, 253, 4) if slot not in occupied), None)
    if index is None:
        raise ValueError("Keine freien nativen Costume-Animationsslots für weitere Sprechposen")
    animation = CostumeAnimation(name, tuple(
        CostumeDirection(direction, (frame_id,), True)
        for direction in ("N", "E", "S", "W")), index)
    updated_costume = replace(costume, animations=(*costume.animations, animation))
    updated = canonical_json(replace(document, costumes=tuple(
        updated_costume if item.name == costume.name else item for item in document.costumes)))
    return edit_dialogue_animation(updated, line_id, name, reset_to_stand)


def edit_dialogue_animation(raw: str, line_id: str, animation: str | None,
                            reset_to_stand: bool = True) -> str:
    document = parse_document(raw)
    if type(reset_to_stand) is not bool:
        raise ValueError("Die Standpose-Einstellung muss aktiviert oder deaktiviert sein")
    target = _dialogue_animation_targets(document).get(line_id)
    if target is None:
        raise ValueError("Bitte eine native Sprecher-Dialogzeile auswählen")
    # Slot 24 is the historic gesture channel mirrored by talk_start. A
    # directional sheet can have a separate, real signal in that slot while
    # retaining normal speaking. Bind a distinct extra channel in this case
    # instead of replacing its speaking frames or rejecting the visible choice.
    if animation is not None and reset_to_stand:
        actor = next(item for item in document.actors if item.id == target[1])
        costume = next(item for item in document.costumes if item.name == actor.costume)
        gesture = next((item for item in costume.animations if item.name == animation), None)
        talk = next((item for item in costume.animations
                     if item.name == "talk_start" and item.index == 16), None)
        if gesture is not None and gesture.index == 24 and talk is not None:
            speech_commands = {entry.direction: entry.commands for entry in talk.directions}
            if any(speech_commands.get(entry.direction) != entry.commands
                   for entry in gesture.directions):
                compatible = next((item for item in costume.animations
                                   if item.index is not None and item.index >= 28
                                   and item.directions == gesture.directions), None)
                if compatible is None:
                    used = {item.index for item in costume.animations if item.index is not None}
                    index = next((slot for slot in range(28, 253, 4) if slot not in used), None)
                    if index is None:
                        raise ValueError("Keine freien nativen Costume-Animationsslots für die Geste")
                    base_name = gesture.name + "_dialogue"
                    name = base_name
                    suffix = 2
                    while any(item.name == name for item in costume.animations):
                        name = f"{base_name}_{suffix}"
                        suffix += 1
                    compatible = replace(gesture, name=name, index=index)
                    updated = replace(costume, animations=(*costume.animations, compatible))
                    document = replace(document, costumes=tuple(
                        updated if item.name == costume.name else item for item in document.costumes))
                animation = compatible.name
    cues = {cue.line_id: cue for cue in document.dialogue_animation_cues}
    if animation is None:
        cues.pop(line_id, None)
    else:
        previous = cues.get(line_id)
        cues[line_id] = (replace(previous, animation=animation,
                                reset_to_stand=reset_to_stand)
                         if previous is not None else
                         DialogueAnimationCue(line_id, target[0], animation, reset_to_stand))
    return _checked(replace(document, dialogue_animation_cues=tuple(
        cues[key] for key in sorted(cues))))


def edit_dialogue_voice(raw: str, line_id: str, language: str,
                        sound_id: str | None, remove: bool = False) -> str:
    """Assign a room VOC to an NPC line or to one selected language."""
    document = parse_document(raw)
    lines = dict((identity, label) for label, identity in dialogue_voice_lines(raw))
    if line_id not in lines:
        raise ValueError("Bitte eine vorhandene Dialogzeile auswählen")
    room = next(room for room in document.rooms
                if line_id.startswith(f"room.{room.name.lower()}."))
    if ".object." in line_id:
        speaker, _, index = line_id.split(".object.", 1)[1].split(".")
        rule = next((rule for rule in room.talk_rules if rule.legacy_opening_keys
                     and rule.speaker_id.lower() == speaker),None)
        if rule is not None:
            source = rule.opening_lines[int(index)]
        else:
            hotspot=next(h for h in room.hotspots if h.id.lower()==speaker)
            source=hotspot.talk_lines[int(index)]
    else:
        rest = line_id.split(".dialogue.", 1)[1].split(".")
        rule = room.talk_rules[int(rest.pop(0))]
        stage = rule.stages[int(rest[1])] if rest[0] == "stage" else rule
        if rest[0] == "stage":
            rest = rest[2:]
        if rest[0] == "opening":
            source=stage.opening_lines[int(rest[1])]
        else:
            choice=stage.choices[int(rest[1])]
            source=choice.caption if rest[2]=="caption" else choice.reply_lines[int(rest[3])]
    cues = {cue.line_id: cue for cue in document.dialogue_voice_cues}
    existing = cues.get(line_id)
    if language == document.default_voice_language:
        if remove:
            cues.pop(line_id, None)
        else:
            cues[line_id] = DialogueVoiceCue(line_id, source, sound_id,
                                            existing.variants if existing else ())
    else:
        if existing is None:
            raise ValueError("Zuerst die Aufnahme der Standardsprache zuordnen")
        variants = dict(existing.variants)
        if remove:
            if language not in variants:
                raise ValueError("Sprachaufnahme existiert nicht")
            del variants[language]
        else:
            variants[language] = sound_id
        cues[line_id] = replace(existing, variants=tuple(sorted(variants.items())))
    return _checked(replace(document, dialogue_voice_cues=tuple(cues[key] for key in sorted(cues))))


def set_default_voice_language(raw: str, language: str) -> str:
    """Choose the project's initial native spoken language."""
    return _checked(replace(parse_document(raw), default_voice_language=language))


def edit_voice_variant(raw: str, identity: str, step_number: int,
                       language: str, sound_id: str | None, subtitle: str | None,
                       remove: bool = False) -> str:
    """Add/replace or remove one translation on a selected spoken sequence step."""
    document = parse_document(raw)
    sequences = list(document.interaction_sequences)
    index = next((i for i, item in enumerate(sequences) if _identity(item) == identity), None)
    if index is None or type(step_number) is not int or not 0 <= step_number < len(sequences[index].steps):
        raise ValueError("Bitte eine bestehende Sprachzeile auswählen")
    steps = list(sequences[index].steps)
    voice = steps[step_number]
    if not isinstance(voice, VoiceLineStep) or voice.thought:
        raise ValueError("Der gewählte Schritt ist keine gesprochene Zeile")
    variants = {item.language: item for item in voice.variants}
    if remove:
        if language not in variants:
            raise ValueError("Sprachvariante existiert nicht")
        del variants[language]
    else:
        previous = variants.get(language)
        if previous is not None and previous.native_mouth_ticks and previous.sound_id != sound_id:
            raise ValueError("Vor einem Wechsel des VOC bitte die Mundmarken der Sprachvariante entfernen.")
        variants[language] = VoiceVariant(language, sound_id, subtitle,
                                          previous.native_mouth_ticks if previous is not None else None)
    steps[step_number] = replace(voice, variants=tuple(variants[key] for key in sorted(variants)))
    sequences[index] = replace(sequences[index], steps=tuple(steps))
    return _checked(replace(document, interaction_sequences=tuple(sequences)))


def _story_ending_identity(sequence):
    return sequence.room,sequence.hotspot_id,sequence.verb


def _continued_story_finale(finale, story, native, rooms):
    """Keep authored staging only for a real reward-gated chapter continuation."""
    if finale.verb != "Use" or not finale.hotspot_id.startswith("DoorLocal"):
        return None
    old_puzzle = next((p for p in story.puzzles if p.scene_id == finale.room
                       and f"DoorLocal{p.id}" == finale.hotspot_id), None)
    goal = next(p for p in story.puzzles if p.id == story.final_puzzle_id)
    chapters = {s.id: s.chapter_id for s in story.scenes}
    previous_rooms = {r.name: r for r in native.rooms}
    if (old_puzzle is None or old_puzzle.opens_scene_id is not None
            or goal.scene_id in previous_rooms or chapters[goal.scene_id] == chapters[finale.room]):
        return None
    room = next((r for r in rooms if r.name == finale.room), None)
    if room is None:
        return None
    old = resolve_sequence_use_rule(previous_rooms[finale.room].use_rules, finale)
    new = resolve_sequence_use_rule(room.use_rules, finale)
    reward = set(new.reward_items) - set(old.reward_items)
    # The old inventory Use branch, including response and open effects, is
    # unchanged. Its new gift must actually gate a scene in the new chapter.
    if (old.authored or new.authored or not reward or replace(new, reward_items=old.reward_items) != old
            or not any(p.opens_scene_id is not None and p.opens_scene_id not in previous_rooms
                       and chapters[p.opens_scene_id] == chapters[goal.scene_id]
                       and reward & set(p.requires) for p in story.puzzles)):
        return None
    # A promoted ending without any staging needs no empty Use override.
    if finale.steps == (EndGameStep(),):
        return ()
    return (replace(finale, steps=finale.steps[:-1], story_finale=False,
                    use_item_id=old.item_id),)


def _merged_story_sequences(generated, authored, story, native, rooms):
    authored=tuple(item for item in authored if not item.story_generated)
    finales=[item for item in authored if item.story_finale]
    if finales:
        if len(finales)!=1:
            raise ValueError("Nur eine Story-Schlussregie ist möglich.")
        finale=finales[0]
        matches=[item for item in generated if item.story_generated
                 and _story_ending_identity(item)==_story_ending_identity(finale)]
        if len(matches)==1:
            generated=tuple(item for item in generated if item!=matches[0])
        elif not matches:
            continuation=_continued_story_finale(finale,story,native,rooms)
            if continuation is None:
                raise ValueError("Die Schlussregie gehört zu einem anderen Spielziel. Bitte zuerst die bisherige Schlussregie zurücksetzen.")
            authored=tuple(step for item in authored for step in (continuation if item is finale else (item,)))
        else:
            raise ValueError("Die Schlussregie muss zu einem eindeutigen Spielziel gehören.")
    return (*generated,*authored)


def _story_reward_rules(document):
    for room in document.rooms:
        for rule in room.use_rules:
            if not rule.authored and rule.reward_items and rule.destination_room is None:
                yield room, rule, f"{room.name}|{rule.target_id}|Use|item:{rule.item_id}"


def story_reward_staging_choices(raw):
    """The actual guarded Story milestone, including its source and reward."""
    if not raw:
        return ()
    document = parse_document(raw)
    labels = {f"{room.name}::{item.id}": item.label for room in document.rooms for item in room.hotspots}
    def label(room, ref):
        return labels.get(ref if "::" in ref else f"{room.name}::{ref}", ref)
    return tuple((f"{room.name}: {label(room, rule.target_id)} – "
                  f"benötigt {', '.join(label(room, x) for x in (rule.item_id, *rule.requires_inventory))}; "
                  f"übergibt {', '.join(label(room, x) for x in rule.reward_items)}",
                  identity) for room, rule, identity in _story_reward_rules(document))


def stage_story_reward(raw, selection, text):
    """Open an existing milestone's guarded Use or start its editable staging."""
    document = parse_document(raw)
    chosen = next(((room, rule) for room, rule, identity in _story_reward_rules(document)
                   if identity == selection), None)
    if chosen is None:
        raise ValueError("Bitte eine vorhandene Story-Rätselbelohnung wählen.")
    room, rule = chosen
    existing = [item for item in document.interaction_sequences
                if item.room == room.name and item.hotspot_id == rule.target_id and item.verb == "Use"
                and resolve_sequence_use_rule(room.use_rules, item) == rule]
    if existing:
        if len(existing) != 1 or existing[0].story_generated:
            raise ValueError("Bitte die vorhandene Regievariante im Interaktionseditor wählen.")
        return raw, _identity(existing[0])
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Bitte die erste gesprochene Zeile der Kapitelregie eingeben.")
    line = VoiceLineStep(None, text.strip(), None, placement=room.story_subtitles)
    sequence = InteractionSequence(room.name, rule.target_id, "Use", (line,), use_item_id=rule.item_id)
    updated = _checked(replace(document, interaction_sequences=(*document.interaction_sequences, sequence)))
    return updated, selection


def promote_story_finale(raw: str) -> str:
    """Let the author stage the existing local ending without losing its goal."""
    document=parse_document(raw)
    if any(item.story_finale for item in document.interaction_sequences):
        return raw
    candidates=[item for item in document.interaction_sequences
                if item.story_generated and item.verb in ("Use","Open")]
    if len(candidates)!=1:
        raise ValueError("Bitte zuerst ein örtliches Story-Spielziel übernehmen.")
    target=candidates[0]
    return _checked(replace(document,interaction_sequences=tuple(
        replace(item,story_generated=False,story_finale=True) if item==target else item
        for item in document.interaction_sequences)))


def reset_story_finale(story_raw: str, native_raw: str) -> str:
    """Explicitly restore the protected default ending, discarding its staging."""
    document=parse_document(native_raw)
    finales=[item for item in document.interaction_sequences if item.story_finale]
    if not finales:
        return native_raw
    story=parse_story_document(story_raw)
    widths={room.name:room.geometry.room_width for room in document.rooms if room.authored_background}
    derived=compile_story_to_scumm(story,room_widths=widths)
    target=next((item for item in derived.interaction_sequences if item.story_generated
                 and _story_ending_identity(item)==_story_ending_identity(finales[0])),None)
    if target is None:
        raise ValueError("Bitte zuerst das ursprüngliche Spielziel wieder wählen.")
    return _checked(replace(document,interaction_sequences=tuple(
        target if item.story_finale else item for item in document.interaction_sequences)))


def _rebind_story_use_source(old_rule, rules, sequence):
    """Preserve stages for an unambiguous swap of already-required inventory.

    Story owns the physical input order; an author may make the tool the
    primary operand instead of merely carrying it. Do not silently move a
    stage to another puzzle, an authored rule, or a different success effect.
    """
    if old_rule.authored or old_rule.consume_item:
        return None  # Swapping a consumed item changes the actual effect.
    complete_inventory = {old_rule.item_id, *old_rule.requires_inventory}
    candidates = [rule for rule in rules
                  if not rule.authored and rule.item_id in old_rule.requires_inventory
                  and old_rule.item_id in rule.requires_inventory
                  and {rule.item_id, *rule.requires_inventory} == complete_inventory
                  and replace(rule, item_id=old_rule.item_id,
                              requires_inventory=old_rule.requires_inventory,
                              response=old_rule.response) == old_rule]
    if len(candidates) != 1:
        return None
    # The explicit old source must have genuinely disappeared. If an
    # independently usable rule still owns it, keep that stage unambiguous.
    if sequence.use_item_id is not None and any(
            rule.target_id == old_rule.target_id and rule.item_id == old_rule.item_id
            for rule in rules):
        return None
    candidate = candidates[0]
    # A legacy implicit source remains valid only if still unambiguous.
    if sequence.use_item_id is None and sum(
            rule.target_id == old_rule.target_id for rule in rules) != 1:
        return None
    return replace(sequence, use_item_id=(candidate.item_id
                   if sequence.use_item_id is not None else None))


def compose_story_project(story_raw: str, native_raw: str | None = None) -> str:
    """Combine current authored Story rooms with typed native Actor and verb actions.

    The Story owns room identity and generated interactions. Explicitly authored
    backgrounds and supported native assets/actions are carried across; all references are validated
    against the freshly compiled Story rooms before a project is returned.
    """
    story = parse_story_document(story_raw)
    if native_raw is None:
        return canonical_json(compile_story_to_scumm(story))
    native = parse_document(native_raw)
    from .studio_scene_asset import validate_scene_assets, story_without_bound_scene_assets
    validate_scene_assets(story,native.rooms)
    # A Story edit changes narrative, not the already authored canvas.
    # Compile placements against those actual dimensions before merging
    # native artwork, so moving a finale cannot implicitly resize its rooms.
    room_widths = {room.name: room.geometry.room_width for room in native.rooms
                   if room.authored_background}
    project = compile_story_to_scumm(story_without_bound_scene_assets(story), room_widths=room_widths,
                                     classic_presentation=native.classic_presentation)
    music_by_room = {room.name: room.music_id for room in native.rooms}
    native_by_room = {room.name: room for room in native.rooms}
    story_items = {(item.scene_id, item.id) for item in story.items if item.role != "crafted"}
    explicit_item_positions = {placement.item_id for placement in story.placements}
    if any(r.music_id is not None and r.name not in {item.name for item in project.rooms}
           for r in native.rooms):
        raise ValueError("Story removed room with authored music")
    if any(r.authored_background and r.name not in {item.name for item in project.rooms}
           for r in native.rooms):
        raise ValueError("Story removed room with authored background")
    if any(any(h.authored_exit_position or h.arrival_position is not None or h.arrival_object is not None or h.authored_exit_connection or h.shared_room_route is not None for h in r.hotspots)
           and r.name not in {item.name for item in project.rooms} for r in native.rooms):
        raise ValueError("Story removed room with authored exit position")
    if any(any(rule.consume_item or rule.authored for rule in r.use_rules)
           and r.name not in {item.name for item in project.rooms} for r in native.rooms):
        raise ValueError("Story removed room with authored Use rule or consumption")
    mask_fields = (
        "object_zplane_pixels", "object_zplane2_pixels",
        "object_zplane3_pixels", "object_zplane4_pixels",
        "open_object_zplane_pixels", "open_object_zplane2_pixels",
        "open_object_zplane3_pixels", "open_object_zplane4_pixels",
        "third_object_zplane_pixels", "third_object_zplane2_pixels", "third_object_zplane3_pixels",
        "third_object_zplane4_pixels",
    )

    def reject_removed_hotspot(room, removed):
        if removed.parent_id is not None or any(h.parent_id == removed.id for h in room.hotspots):
            raise ValueError(f"Story removed object with visibility dependency: {room.name}/{removed.id}")
        if removed.authored_exit_position or removed.arrival_position is not None or removed.arrival_object is not None or removed.authored_exit_connection or removed.shared_room_route is not None:
            raise ValueError(f"Story removed authored exit: {room.name}/{removed.id}")
        if removed.authored_hotspot_position or removed.approach_direction is not None:
            raise ValueError(f"Story removed positioned or oriented native hotspot: {room.name}/{removed.id}")
        if removed.image_walk_points:
            raise ValueError(f"Story removed object with image walk points: {room.name}/{removed.id}")
        if removed.initial_image_state is not None:
            raise ValueError(f"Story removed object with an authored starting image: {room.name}/{removed.id}")
        if removed.initial_object_classes:
            raise ValueError(f"Story removed object with initial properties: {room.name}/{removed.id}")
        if removed.authored_sprite:
            raise ValueError(f"Story removed native IM01 target: {room.name}/{removed.id}")
        if removed.object_background_key is not None:
            raise ValueError(f"Story removed keyed object image: {room.name}/{removed.id}")
        if removed.indexed_sprite_states:
            raise ValueError(f"Story removed exact indexed object images: {room.name}/{removed.id}")
        if removed.third_sprite_pixels is not None:
            raise ValueError(f"Story removed native IM03 target: {room.name}/{removed.id}")
        if (removed.open_sprite_pixels is not None and removed.exit_destination is None
                and not any(r.target_id == removed.id for r in room.use_rules)):
            raise ValueError(f"Story removed native IM02 target: {room.name}/{removed.id}")
        if any(getattr(removed, field) is not None for field in mask_fields):
            raise ValueError(f"Story removed native object Z-mask target: {room.name}/{removed.id}")

    room_names = {room.name for room in project.rooms}
    for room in native.rooms:
        if room.name not in room_names and (
                room.walkboxes or room.zplanes or room.box_routes
                or room.scale_slots is not None or room.scale_curves
                or room.camera_cues or room.palette_cycles or room.palette_sets
                or room.room_trns_index is not None or room.story_subtitles is not None or (room.ego_start_x, room.ego_start_y) != (60, 100)):
            raise ValueError(f"Story removed room with authored layout: {room.name}")
        if room.name not in room_names:
            for removed in room.hotspots:
                reject_removed_hotspot(room, removed)
    # New Story objects start as generated placeholders. A detailed authored
    # game can already occupy its native palette; its paintings must not be
    # recolored just to reserve colors for placeholders. Reuse an existing
    # common, non-animated slot when the generated palette cannot be appended.
    dynamic = ({i for r in native.rooms for c in r.palette_cycles for i in range(c.first,c.last+1)}
               | {i for r in native.rooms for p in r.palette_sets for i,_ in p.changes} | {0,255})
    if native.classic_presentation is not None:
        dynamic.update(color.index for color in native.classic_presentation.colors)
    for steps in (*(seq.steps for seq in native.interaction_sequences),
                  *((*cue.steps, *cue.on_cancel) for cue in native.room_cues)):
        for action in walk_cue_actions(steps):
            if isinstance(action, (RoomLight, RoomPaletteTransition)):
                dynamic.update(range(action.first, action.last+1))
            elif isinstance(action, RoomColor):
                dynamic.add(action.index)
            elif isinstance(action, RoomPaletteTransfer):
                dynamic.add(action.target)
    common_slots = tuple(i for i in range(1,min(len(r.palette) for r in native.rooms))
                         if i not in dynamic and all(r.palette[i]==native.rooms[0].palette[i] for r in native.rooms))
    rooms = []
    authored_sequences = list(native.interaction_sequences)
    for room in project.rooms:
        previous = native_by_room.get(room.name)
        if previous is not None and previous.authored_background:
            if room.geometry != previous.geometry:
                if replace(previous.geometry, room_width=room.geometry.room_width) != room.geometry:
                    raise ValueError(f"Story changed authored background geometry: {room.name}")
                validate_background_width(room.geometry.room_width, previous.geometry.room_width)
            palette = (*previous.palette, *dict.fromkeys(
                rgb for rgb in room.palette if rgb not in previous.palette))
            if len(palette) > 256:
                palette = previous.palette
                if not common_slots:
                    raise ValueError(f"{room.name}: Keine gemeinsamen statischen Palettenfarben für neue Story-Objekte verfügbar.")
            indices = {rgb: i for i, rgb in reversed(tuple(enumerate(palette)))}
            mapping = bytes(indices[rgb] if rgb in indices else min(common_slots,
                key=lambda slot: (sum((a-b)**2 for a,b in zip(rgb,palette[slot])),slot)) for rgb in room.palette)
            hotspots = tuple(replace(h, **{
                field: bytes(mapping[i] for i in getattr(h, field))
                for field in ("sprite_pixels", "open_sprite_pixels", "third_sprite_pixels")
                if getattr(h, field) is not None}) for h in room.hotspots)
            room = replace(room, geometry=previous.geometry, pixels=previous.pixels, palette=palette,
                           hotspots=hotspots, palette_cycles=previous.palette_cycles,
                           authored_background=True)
        elif previous is not None and previous.palette_cycles:
            if any(room.palette[cycle.first:cycle.last + 1] != previous.palette[cycle.first:cycle.last + 1]
                   for cycle in previous.palette_cycles):
                raise ValueError(f"Story änderte Palettenplätze eines vorhandenen Farbzyklus: {room.name}")
            room = replace(room, palette_cycles=previous.palette_cycles)
        if previous is not None and previous.palette_sets:
            if any(index >= len(room.palette) or room.palette[index] != previous.palette[index]
                   for variant in previous.palette_sets for index, _ in variant.changes):
                raise ValueError(f"Story änderte Farbplätze eines vorhandenen Palettensatzes: {room.name}")
            room = replace(room, palette_sets=previous.palette_sets)
        if previous is not None and previous.room_trns_index is not None:
            room = replace(room,room_trns_index=previous.room_trns_index)
        if previous is not None and previous.story_subtitles is not None:
            room = replace(room, story_subtitles=previous.story_subtitles)
        zplanes = previous.zplanes if previous is not None else ()
        if previous is not None and (zplanes or previous.walkboxes) and (
                room.geometry.room_width != previous.geometry.room_width or
                room.geometry.room_height != previous.geometry.room_height):
            raise ValueError(f"Raum-Z-Maske/Walkbox für {room.name} passt nicht mehr zur Story-Raumgröße")
        # The Story owns hotspot identity, interactions and sprites. Preserve
        # only compatible native per-image occlusion masks: silently dropping
        # Studio-authored per-image Z-planes would change exported gameplay.
        native_hotspots = {h.id: h for h in previous.hotspots} if previous is not None else {}
        direct = direct_answer_ids(room)
        old_direct = direct_answer_ids(previous) if previous is not None else set()
        authored_hotspots = []
        for hotspot in room.hotspots:
            old_hotspot = native_hotspots.pop(hotspot.id, None)
            if old_hotspot is None:
                if hotspot.id in direct:
                    hotspot = replace(hotspot, sprite_pixels=render_room_answer(room, hotspot))
                authored_hotspots.append(hotspot)
                continue
            # A direct answer's bitmap is the visible text, not independent
            # artwork. Rebuild when its authored text/layout changes; preserve
            # unchanged imported graphics and reject loss of special resources.
            if (hotspot.id in direct or hotspot.id in old_direct) and (
                    (hotspot.id in direct) != (hotspot.id in old_direct) or
                    hotspot.id in direct and (hotspot.description, hotspot.width, hotspot.height) !=
                    (old_hotspot.description, old_hotspot.width, old_hotspot.height)):
                if (old_hotspot.object_background_key is not None or old_hotspot.image_walk_points
                        or old_hotspot.open_sprite_pixels is not None or old_hotspot.third_sprite_pixels is not None
                        or old_hotspot.extra_image_states or any(getattr(old_hotspot, f) is not None for f in mask_fields)):
                    raise ValueError(f"Antwort {room.name}/{hotspot.id} besitzt zusätzliche Bildressourcen; vor Layoutwechsel prüfen.")
                if hotspot.id in direct:
                    hotspot = replace(hotspot, sprite_pixels=render_room_answer(room, hotspot))
                old_hotspot = replace(old_hotspot, authored_sprite=False, indexed_sprite_states=(),
                                      authored_hotspot_position=False)
            elif hotspot.id in direct and not old_hotspot.authored_sprite:
                hotspot = replace(hotspot, sprite_pixels=render_room_answer(room, hotspot))
            if old_hotspot.pickup_text is not None:
                if not hotspot.pickup:
                    raise ValueError(f"{room.name}/{hotspot.id}: Aufheben-Text braucht einen aufnehmbaren Gegenstand.")
                hotspot = replace(hotspot, pickup_text=old_hotspot.pickup_text)
            if old_hotspot.use_miss_text is not None:
                hotspot = replace(hotspot, use_miss_text=old_hotspot.use_miss_text)

            # Existing painted Story items without explicit Story placements
            # already have a concrete native location. A legacy saved room
            # may be wider than its old generated layout. Recomputing its
            # automatic position during a no-op save moves the artwork/click
            # target. Preserve that existing position; an explicit Story
            # placement remains authoritative (unless a native image
            # footprint intentionally owns the position below).
            if (previous.authored_background and old_hotspot.authored_sprite
                    and (room.name, hotspot.id) in story_items
                    and hotspot.id not in explicit_item_positions):
                hotspot = replace(hotspot, x=old_hotspot.x, y=old_hotspot.y)

            if old_hotspot.authored_image_bounds:
                if (hotspot.id in direct or hotspot.pickup != old_hotspot.pickup
                        or hotspot.sprite_pixels is None
                        or (hotspot.exit_destination != old_hotspot.exit_destination
                            and not (old_hotspot.authored_exit_connection and hotspot.exit_destination is None))):
                    raise ValueError(f"Story änderte das Objekt mit eigener Bildfläche: {room.name}/{hotspot.id}")
                # A reviewed entire footprint owns the native click area. Later
                # native position edits still work; do not silently shrink
                # the artwork back to generated Story fixture dimensions.
                hotspot = replace(hotspot, x=old_hotspot.x, y=old_hotspot.y,
                                  width=old_hotspot.width, height=old_hotspot.height,
                                  authored_image_bounds=True,
                                  authored_hotspot_position=old_hotspot.authored_hotspot_position)

            key = old_hotspot.object_background_key
            if key is not None:
                if (hotspot.sprite_pixels is None
                        or (hotspot.width, hotspot.height) != (old_hotspot.width, old_hotspot.height)):
                    raise ValueError(f"Story changed keyed object image: {room.name}/{hotspot.id}")
                if (key < len(previous.palette) and
                        (key >= len(room.palette) or previous.palette[key] != room.palette[key])):
                    raise ValueError(f"Story changed keyed palette index {key}: {room.name}/{hotspot.id}")
                hotspot = replace(hotspot, object_background_key=key)

            indexed_states = old_hotspot.indexed_sprite_states
            if indexed_states:
                if ((hotspot.width, hotspot.height) != (old_hotspot.width, old_hotspot.height)
                        or hotspot.sprite_pixels is None):
                    raise ValueError(f"Story changed an exact indexed object image: {room.name}/{hotspot.id}")
                hotspot = replace(hotspot, indexed_sprite_states=indexed_states)

            def saved_sprite_indices(pixels, image_state):
                if key is not None or image_state in indexed_states:
                    from .scumm_object_background_key import preserve_keyed_sprite_indices

                    try:
                        return preserve_keyed_sprite_indices(pixels, previous.palette, room.palette)
                    except ValueError as exc:
                        raise ValueError(f"{room.name}/{hotspot.id} IM0{image_state}: {exc}") from exc
                palette = {rgb: i for i, rgb in reversed(tuple(enumerate(room.palette)))}
                return bytes(palette[previous.palette[i]] for i in pixels)

            if old_hotspot.authored_sprite:
                if ((hotspot.width, hotspot.height, hotspot.pickup) !=
                        (old_hotspot.width, old_hotspot.height, old_hotspot.pickup)
                        or hotspot.sprite_pixels is None):
                    raise ValueError(f"Story changed native IM01 target: {room.name}/{hotspot.id}")
                try:
                    sprite = saved_sprite_indices(old_hotspot.sprite_pixels, 1)
                except KeyError as error:
                    raise ValueError(f"Story removed native IM01 palette color: {room.name}/{hotspot.id}") from error
                hotspot = replace(hotspot, sprite_pixels=sprite, authored_sprite=True)
            if (old_hotspot.authored_hotspot_position
                    and (room.name, hotspot.id) not in story_items):
                hotspot = replace(hotspot, x=old_hotspot.x, y=old_hotspot.y, authored_hotspot_position=True)
            if old_hotspot.initial_object_classes:
                hotspot = replace(hotspot, initial_object_classes=old_hotspot.initial_object_classes)
            if old_hotspot.approach_direction is not None:
                hotspot = replace(hotspot, approach_direction=old_hotspot.approach_direction)
            if old_hotspot.parent_id is not None:
                hotspot = replace(hotspot, parent_id=old_hotspot.parent_id, parent_state=old_hotspot.parent_state)
            if old_hotspot.authored_exit_connection:
                if hotspot.exit_destination is not None:
                    raise ValueError(f"Story replaced free exit object: {room.name}/{hotspot.id}")
                hotspot = replace(hotspot, exit_destination=old_hotspot.exit_destination,
                                  authored_exit_connection=True)
            if old_hotspot.shared_room_route is not None:
                if hotspot.exit_destination is None:
                    raise ValueError(f"Story entfernte ein gemeinsames Raumziel: {room.name}/{hotspot.id}")
                hotspot = replace(hotspot, shared_room_route=old_hotspot.shared_room_route)
            if (old_hotspot.authored_exit_position or old_hotspot.arrival_position is not None
                    or old_hotspot.arrival_object is not None):
                if hotspot.exit_destination != old_hotspot.exit_destination:
                    raise ValueError(f"Story changed authored exit destination: {room.name}/{hotspot.id}")
                hotspot = replace(hotspot, arrival_position=old_hotspot.arrival_position,
                                  arrival_object=old_hotspot.arrival_object)
                if old_hotspot.authored_exit_position:
                    hotspot = replace(hotspot, x=old_hotspot.x, y=old_hotspot.y,
                                      authored_exit_position=True)
            if old_hotspot.open_sprite_pixels is not None and (hotspot.open_sprite_pixels is None or 2 in indexed_states):
                existing_native_state = (hotspot.open_sprite_pixels is not None
                                         and hotspot.exit_destination == old_hotspot.exit_destination
                                         and any(r.target_id == hotspot.id for r in room.use_rules)
                                         == any(r.target_id == old_hotspot.id for r in previous.use_rules))
                restricted_target = (hotspot.pickup or hotspot.exit_destination is not None
                                     or hotspot.talk_lines
                                     or any(r.speaker_id == hotspot.id for r in room.talk_rules)
                                     or any(r.target_id == hotspot.id for r in room.use_rules)
                                     or any(r.target_id == old_hotspot.id for r in previous.use_rules)
                                     or old_hotspot.exit_destination is not None)
                if ((hotspot.width, hotspot.height) != (old_hotspot.width, old_hotspot.height)
                        or hotspot.sprite_pixels is None or (restricted_target and not existing_native_state)):
                    raise ValueError(f"Story changed native IM02 target: {room.name}/{hotspot.id}")
                try:
                    opened = saved_sprite_indices(old_hotspot.open_sprite_pixels, 2)
                except KeyError as error:
                    raise ValueError(f"Story removed native IM02 palette color: {room.name}/{hotspot.id}") from error
                hotspot = replace(hotspot, open_sprite_pixels=opened)
            masks = {field: getattr(old_hotspot, field) for field in mask_fields
                     if getattr(old_hotspot, field) is not None}
            if masks:
                if ((hotspot.width, hotspot.height) !=
                        (old_hotspot.width, old_hotspot.height)):
                    raise ValueError(
                        f"Story changed native object Z-mask dimensions: {room.name}/{hotspot.id}")
                if any(len(pixels) != hotspot.width * hotspot.height
                       for pixels in masks.values()):
                    raise ValueError(
                        f"Native object Z-mask dimensions invalid: {room.name}/{hotspot.id}")
                hotspot = replace(hotspot, **masks)
            if old_hotspot.third_sprite_pixels is not None:
                if ((hotspot.width, hotspot.height) != (old_hotspot.width, old_hotspot.height)
                        or hotspot.sprite_pixels is None or hotspot.open_sprite_pixels is None):
                    raise ValueError(f"Story changed native IM03 target: {room.name}/{hotspot.id}")
                # Preserve the authored image's exact colors across palette reordering.
                try:
                    third = saved_sprite_indices(old_hotspot.third_sprite_pixels, 3)
                except KeyError as error:
                    raise ValueError(f"Story removed native IM03 palette color: {room.name}/{hotspot.id}") from error
                hotspot = replace(hotspot, third_sprite_pixels=third)
            if old_hotspot.extra_image_states:
                try:
                    extras = tuple(replace(image, pixels=saved_sprite_indices(image.pixels, number))
                                   for number, image in enumerate(old_hotspot.extra_image_states, 4))
                except KeyError as error:
                    raise ValueError(f"Story removed native object image palette color: {room.name}/{hotspot.id}") from error
                hotspot = replace(hotspot, extra_image_states=extras)
            if old_hotspot.image_walk_points:
                hotspot = replace(hotspot, image_walk_points=old_hotspot.image_walk_points)
            if old_hotspot.initial_image_state is not None:
                hotspot = replace(hotspot, initial_image_state=old_hotspot.initial_image_state)
            authored_hotspots.append(hotspot)
        for removed in native_hotspots.values():
            if removed.id in old_direct:
                removed = replace(removed, authored_sprite=False, indexed_sprite_states=())
            reject_removed_hotspot(previous, removed)
        # Story regenerates its inventory rules. Preserve the Studio-native gate
        # only when the same item still opens the same local door. Otherwise
        # reject a stale binding instead of silently losing gameplay.
        native_gates = {rule.target_id: rule for rule in previous.use_rules
                        if rule.unlock_walkbox is not None} if previous is not None else {}
        native_consumptions = {rule.target_id: rule.item_id for rule in previous.use_rules
                               if rule.consume_item and not rule.authored} if previous is not None else {}
        story_rules = []
        for rule in room.use_rules:
            consumed = native_consumptions.pop(rule.target_id, None)
            if consumed is not None:
                if consumed != rule.item_id:
                    raise ValueError(f"Story changed native Use consumption source: {room.name}/{rule.target_id}")
                rule = replace(rule, consume_item=True)
            old = native_gates.pop(rule.target_id, None)
            if old is not None:
                if (old.item_id != rule.item_id or not rule.open_target
                        or rule.hide_target or rule.destination_room is not None):
                    raise ValueError(f"Story changed native walkbox gate action: {room.name}/{rule.target_id}")
                rule = replace(rule, unlock_walkbox=old.unlock_walkbox,
                               reversible_walkbox=old.reversible_walkbox)
            story_rules.append(rule)
        if native_gates:
            raise ValueError(f"Story removed native walkbox gate target: {room.name}/{sorted(native_gates)}")
        if native_consumptions:
            raise ValueError(f"Story removed native Use consumption target: {room.name}/{sorted(native_consumptions)}")
        # Explicit native Use rules survive regeneration; collisions and stale
        # source/target references are rejected by the normal document validator.
        if previous is not None:
            story_rules.extend(rule for rule in previous.use_rules if rule.authored)
            for sequence_index, sequence in enumerate(native.interaction_sequences):
                if sequence.story_generated or sequence.room != room.name:
                    continue
                if sequence.verb == "WalkTo":
                    old_exit = next(h for h in previous.hotspots if h.id == sequence.hotspot_id)
                    new_exit = next((h for h in authored_hotspots if h.id == sequence.hotspot_id), None)
                    if new_exit is None or new_exit.exit_destination != old_exit.exit_destination:
                        raise ValueError(f"Story changed guarded exit: {room.name}/{sequence.hotspot_id}")
                if sequence.verb != "Use":
                    continue
                old_rule = resolve_sequence_use_rule(previous.use_rules, sequence)
                try:
                    new_rule = resolve_sequence_use_rule(story_rules, sequence)
                except ValueError:
                    new_rule = None
                if new_rule is not None and (new_rule.item_id, new_rule.requires_inventory) == (
                        old_rule.item_id, old_rule.requires_inventory):
                    continue
                rebound = _rebind_story_use_source(old_rule, story_rules, sequence)
                if rebound is None:
                    raise ValueError(f"Story changed native Use sequence requirements: {room.name}/{sequence.hotspot_id}")
                authored_sequences[sequence_index] = rebound
        # A stationary existing room must not regain synthetic movement
        # on Story sync merely because its camera cue list is empty.
        # Geometry changes still use the regenerated default unless a
        # native camera plan explicitly controls movement.
        preserve_demo_walk = previous is not None and (
            bool(previous.camera_cues)
            or (previous.geometry == room.geometry and previous.demo_walk_to_x is None))
        rooms.append(replace(room, music_id=music_by_room.get(room.name), zplanes=zplanes,
                             music_start_on_entry=previous.music_start_on_entry if previous is not None else True,
                             hotspots=tuple(authored_hotspots),
                             walkboxes=previous.walkboxes if previous is not None else (),
                             box_routes=previous.box_routes if previous is not None else (),
                             box_matrix_bytes=previous.box_matrix_bytes if previous is not None else None,
                             native_boxedit=previous.native_boxedit if previous is not None else None,
                             scale_slots=previous.scale_slots if previous is not None else None,
                             scale_curves=previous.scale_curves if previous is not None else (),
                             camera_cues=previous.camera_cues if previous is not None else (),
                             demo_walk_to_x=(previous.demo_walk_to_x if preserve_demo_walk
                                             else room.demo_walk_to_x),
                             demo_walk_to_y=(previous.demo_walk_to_y if preserve_demo_walk
                                             else room.demo_walk_to_y),
                             ego_start_x=previous.ego_start_x if previous is not None else 60,
                             ego_start_y=previous.ego_start_y if previous is not None else 100,
                             use_rules=tuple(story_rules)))
    # Story can introduce a distinct new speaker while retaining every
    # already-authored Actor and costume. The generated default is needed
    # for the new speaker until the author adopts an original costume.
    known_costumes={c.name.casefold() for c in native.costumes}
    known_actors={a.id.casefold() for a in native.actors}
    costumes=(*native.costumes,*(c for c in project.costumes if c.name.casefold() not in known_costumes))
    actors=(*native.actors,*(a for a in project.actors if a.id.casefold() not in known_actors))
    composed = replace(project, rooms=tuple(rooms),
                       costumes=costumes, actors=actors,
                       ego_costume=native.ego_costume, custom_charset=native.custom_charset,
                       alternate_charset=native.alternate_charset,
                       animation_rules=native.animation_rules,
                       animation_input_rules=native.animation_input_rules,
                       animation_triggers=native.animation_triggers,
                       interaction_sequences=_merged_story_sequences(project.interaction_sequences,authored_sequences,story,native,rooms),
                       music_assets=native.music_assets,
                       sound_assets=native.sound_assets,
                       device_sound_assets=native.device_sound_assets,
                       room_cues=native.room_cues,
                       inventory_layout=native.inventory_layout, starting_inventory=native.starting_inventory,
                       starting_inventory_owners=native.starting_inventory_owners,
                       cursor_appearance=native.cursor_appearance,
                       verb_icons=native.verb_icons, custom_verbs=native.custom_verbs,
                       classic_action_labels=native.classic_action_labels,
                       cursor_action_order=native.cursor_action_order,
                       shared_room_routes=native.shared_room_routes,
                       state_lists=native.state_lists, state_grids=native.state_grids,
                       object_classes=native.object_classes, named_calculations=native.named_calculations,
                       checkpoint_music_modes=native.checkpoint_music_modes, music_groups=native.music_groups,
                       default_voice_language=native.default_voice_language,
                       dialogue_voice_cues=native.dialogue_voice_cues)
    composed = replace(composed, dialogue_animation_cues=native.dialogue_animation_cues,
                       speaking_sequence_templates=native.speaking_sequence_templates)
    validate_scene_assets(story,composed.rooms)
    from .scumm_project import reconcile_changed_voice_cues
    return canonical_json(reconcile_changed_voice_cues(composed))


NAMED_CALCULATION_KIND = "Benannte Berechnung anwenden"


def save_named_calculation(raw, identifier, label, inputs, expression, zero_divisor_result=None):
    document = parse_document(raw)
    items = list(document.named_calculations)
    if identifier is None:
        occupied = {item.id for item in items}
        number = 1
        while f"Formula{number}" in occupied:
            number += 1
        identifier = f"Formula{number}"
        items.append(NamedCalculation(identifier, label, inputs, expression, zero_divisor_result))
    else:
        index = next((index for index, item in enumerate(items) if item.id == identifier), None)
        if index is None:
            raise ValueError("Bitte eine vorhandene Berechnung wählen.")
        if items[index].inputs != inputs and _formula_in_use(document, identifier):
            raise ValueError("Diese Berechnung wird verwendet. Zum Ändern der Eingaben zuerst eine neue Berechnung anlegen.")
        items[index] = NamedCalculation(identifier, label, inputs, expression, zero_divisor_result)
    return _checked(replace(document, named_calculations=tuple(items))), identifier


def _formula_in_use(document, identifier):
    return any(isinstance(step, CalculateWithNamedFormula) and step.calculation_id == identifier
               for scene in document.interaction_sequences for step in walk_cue_actions(scene.steps))


def remove_named_calculation(raw, identifier):
    document = parse_document(raw)
    items = tuple(item for item in document.named_calculations if item.id != identifier)
    if len(items) == len(document.named_calculations):
        raise ValueError("Bitte eine vorhandene Berechnung wählen.")
    if _formula_in_use(document, identifier):
        raise ValueError("Diese Berechnung wird noch in einer Interaktion verwendet.")
    return _checked(replace(document, named_calculations=items))


def save_shared_room_route(raw, route_id, label, initial_room):
    document = parse_document(raw)
    routes = document.shared_room_routes
    label = label.strip() if isinstance(label, str) else ""
    if route_id is None:
        occupied = {route.id for route in routes}
        number = 1
        while f"RoomRoute{number}" in occupied:
            number += 1
        route_id = f"RoomRoute{number}"
        routes = (*routes, SharedRoomRoute(route_id, label, initial_room))
    else:
        if all(route.id != route_id for route in routes):
            raise ValueError("Bitte ein vorhandenes gemeinsames Raumziel wählen.")
        routes = tuple(SharedRoomRoute(route_id, label, initial_room) if route.id == route_id else route
                       for route in routes)
    return _checked(replace(document, shared_room_routes=routes)), route_id


def assign_shared_room_route(raw, room_name, hotspot_id, route_id):
    document = parse_document(raw)
    room = next((item for item in document.rooms if item.name == room_name), None)
    if room is None or all(h.id != hotspot_id or h.exit_destination is None for h in room.hotspots):
        raise ValueError("Bitte einen vorhandenen Raumausgang wählen.")
    doors = tuple(replace(h, shared_room_route=route_id) if h.id == hotspot_id else h for h in room.hotspots)
    rooms = tuple(replace(item, hotspots=doors) if item.name == room_name else item for item in document.rooms)
    return _checked(replace(document, rooms=rooms))


_KEEP_ACTION_LABEL_KEY = object()


def save_custom_verb(raw, identifier, label, x, y, key=None, *, centered=None,
                     catalog_key=_KEEP_ACTION_LABEL_KEY):
    """Update an action label/layout without rebinding its interactions."""
    from .scumm_custom_verbs import CustomVerb

    document = parse_document(raw)
    if identifier is None:
        previous = {verb.id for verb in document.custom_verbs}
        number = 0
        while f"ASCustomVerb{number}" in previous:
            number += 1
        identifier = f"ASCustomVerb{number}"
        verbs = (*document.custom_verbs, CustomVerb(identifier, label, x, y, key,
                                                  False if centered is None else centered,
                                                  None if catalog_key is _KEEP_ACTION_LABEL_KEY else catalog_key))
    else:
        if all(verb.id != identifier for verb in document.custom_verbs):
            raise ValueError("Bitte eine vorhandene eigene Spielaktion wählen.")
        verbs = tuple(CustomVerb(identifier, label, x, y, key, verb.centered if centered is None else centered,
                                 verb.catalog_key if catalog_key is _KEEP_ACTION_LABEL_KEY else catalog_key)
                      if verb.id == identifier else verb for verb in document.custom_verbs)
    return _checked(replace(document, custom_verbs=verbs)), identifier


def remove_custom_verb(raw, identifier):
    document = parse_document(raw)
    if identifier not in {verb.id for verb in document.custom_verbs}:
        raise ValueError("Bitte eine vorhandene eigene Spielaktion wählen.")
    if any(seq.verb == identifier or any(isinstance(step, (ActionBarPositionStep, ActionBarSlotStep, RoomActionImageStep, SampleActionPositionStep, ApplyCaptionValueStep)) and step.verb == identifier
                                         for step in seq.steps)
           for seq in document.interaction_sequences):
        raise ValueError("Entferne zuerst die Interaktionen dieser Spielaktion.")
    if any(cue.unhandled_action_verb == identifier for cue in document.room_cues):
        raise ValueError("Entferne zuerst die spielweite Rückmeldung für diese Spielaktion.")
    return _checked(replace(document,
        custom_verbs=tuple(verb for verb in document.custom_verbs if verb.id != identifier),
        cursor_action_order=tuple(verb for verb in document.cursor_action_order if verb != identifier)))


def save_state_list(raw, identifier, label, values, *, byte_storage=False):
    """Edit a typed project-wide list; the validated document owns its references."""
    from .scumm_state_lists import StateList

    document = parse_document(raw)
    label = label.strip() if isinstance(label, str) else ""
    if not isinstance(values, (tuple, list)) or any(
            type(value) not in (int, float) or not isfinite(value) or int(value) != value
            for value in values):
        raise ValueError("Jeder Listenplatz braucht einen ganzzahligen Startwert.")
    initial = tuple(map(int, values))
    lists = list(document.state_lists)
    if identifier is None:
        ids = {item.id for item in lists}
        number = 1
        while f"List{number}" in ids:
            number += 1
        identifier = f"List{number}"
        lists.append(StateList(identifier, label, initial, byte_storage))
    else:
        index = next((i for i, item in enumerate(lists) if item.id == identifier), None)
        if index is None:
            raise ValueError("Wähle eine vorhandene Werteliste.")
        lists[index] = StateList(identifier, label, initial, byte_storage)
    return _checked(replace(document, state_lists=tuple(lists))), identifier


def remove_state_list(raw, identifier):
    document = parse_document(raw)
    lists = tuple(item for item in document.state_lists if item.id != identifier)
    if lists == document.state_lists:
        raise ValueError("Wähle eine vorhandene Werteliste.")
    return _checked(replace(document, state_lists=lists))


def save_state_grid(raw, identifier, label, rows, *, byte_storage=False):
    from .scumm_state_grid import StateGrid

    document = parse_document(raw)
    label = label.strip() if isinstance(label, str) else ""
    if not isinstance(rows, (tuple, list)) or any(not isinstance(row, (tuple, list)) or any(
            type(value) not in (int, float) or not isfinite(value) or int(value) != value
            for value in row) for row in rows):
        raise ValueError("Jede Tabellenzelle braucht einen ganzzahligen Startwert.")
    values = tuple(tuple(map(int, row)) for row in rows)
    grids = list(document.state_grids)
    if identifier is None:
        ids = {item.id for item in grids}
        number = 1
        while f"Grid{number}" in ids:
            number += 1
        identifier = f"Grid{number}"
        grids.append(StateGrid(identifier, label, values, byte_storage))
    else:
        index = next((i for i, item in enumerate(grids) if item.id == identifier), None)
        if index is None:
            raise ValueError("Bitte eine vorhandene Wertetabelle wählen.")
        grids[index] = StateGrid(identifier, label, values, byte_storage)
    return _checked(replace(document, state_grids=tuple(grids))), identifier


def remove_state_grid(raw, identifier):
    document = parse_document(raw)
    grids = tuple(item for item in document.state_grids if item.id != identifier)
    if grids == document.state_grids:
        raise ValueError("Bitte eine vorhandene Wertetabelle wählen.")
    return _checked(replace(document, state_grids=grids))


COPY_GAME_VALUE_KIND = "Wert übernehmen"
CAPTURE_CUE_VALUE_KIND = "Spielwert vom Ablaufstart übernehmen"


ROOM_CUE_START = "Hintergrundablauf starten"
ROOM_CUE_STOP = "Hintergrundablauf stoppen"
ROOM_CUE_WAIT = "Auf Hintergrundablauf warten"
SCRIPT_CACHE_LABELS = {
    "load": "Hintergrundablauf vorladen",
    "lock": "Hintergrundablauf im Speicher halten",
    "unlock": "Speicherschutz für Hintergrundablauf lösen",
    "nuke": "Hintergrundablauf zur Speicherfreigabe vormerken",
}
ROOM_CUE_NAMES = {"start": ROOM_CUE_START, "stop": ROOM_CUE_STOP, "wait": ROOM_CUE_WAIT,
                  **SCRIPT_CACHE_LABELS}
ROOM_CUE_KINDS = tuple(ROOM_CUE_NAMES.values())
SOUND_EFFECT_LABELS = {
    "load": "Sound vorladen", "start": "Sound starten", "stop": "Sound stoppen",
    "lock": "Sound im Speicher halten", "unlock": "Sound-Speicherschutz aufheben",
    "nuke": "Sound für Speicherfreigabe vormerken",
}
SOUND_EFFECT_KINDS = tuple(SOUND_EFFECT_LABELS.values())
ROOM_PRELOAD_KIND = "Raum vorladen"
ROOM_PROTECTION_LABELS = {"lock": "Raum im Speicher halten", "unlock": "Raum-Speicherschutz aufheben"}
ROOM_EVICTION_HINT_KIND = "Raum zur Freigabe vormerken"
ROOM_CACHE_KINDS = (ROOM_PRELOAD_KIND, *ROOM_PROTECTION_LABELS.values(), ROOM_EVICTION_HINT_KIND)


def _room_cue_index(document, room, cue_id):
    return next((i for i, cue in enumerate(document.room_cues)
                 if (cue.room, cue.id) == (room, cue_id)), None)


def save_room_cue(raw: str, room: str, cue_id: str | None, label: str, *,
                  start_on_entry: bool | None = None, scope: str | None = None,
                  start_on_game: bool | None = None, start_on_exit: bool | None = None,
                  start_on_inventory_update: bool | None = None, save_load_trigger: str | None = None,
                  inventory_update_item: str | None = None,
                  start_on_unhandled_action: bool | None = None, scene_boundary_trigger: str | None = None,
                  unhandled_action_verb: str | None = None, zone_trigger=None,
                  continue_during_scene: bool | None = None,
                  allow_parallel_starts: bool | None = None, handoff_to: str | None = None,
                  repetitions: int | None = None, repeat_until_stopped: bool | None = None) -> tuple[str, str]:
    """Save the name and trigger without changing the existing cue identity."""
    document = parse_document(raw)
    label = label.strip() if isinstance(label, str) else ""
    if not label or any(cue.room == room and cue.id != cue_id
                        and cue.label.casefold() == label.casefold() for cue in document.room_cues):
        raise ValueError("Gib dem Hintergrundablauf einen eindeutigen Namen in diesem Raum.")
    settings = {} if start_on_entry is None else {"start_on_entry": start_on_entry}
    if start_on_game is not None:
        settings["start_on_game"] = start_on_game
    if start_on_exit is not None:
        settings["start_on_exit"] = start_on_exit
    if start_on_inventory_update is not None:
        settings["start_on_inventory_update"] = start_on_inventory_update
    if inventory_update_item is not None:
        settings["inventory_update_item"] = None if inventory_update_item == "" else inventory_update_item
    elif start_on_inventory_update is False:
        settings["inventory_update_item"] = None
    if save_load_trigger is not None:
        settings["save_load_trigger"] = None if save_load_trigger == "" else save_load_trigger
    if start_on_unhandled_action is not None:
        settings["start_on_unhandled_action"] = start_on_unhandled_action
    if unhandled_action_verb is not None:
        settings["unhandled_action_verb"] = None if unhandled_action_verb == "" else unhandled_action_verb
    elif start_on_unhandled_action is False:
        settings["unhandled_action_verb"] = None
    if scene_boundary_trigger is not None:
        settings["scene_boundary_trigger"] = None if scene_boundary_trigger == "" else scene_boundary_trigger
    if zone_trigger is not None:
        settings["zone_trigger"] = None if zone_trigger == "" else zone_trigger
    if continue_during_scene is not None:
        settings["continue_during_scene"] = continue_during_scene
    if allow_parallel_starts is not None:
        settings["allow_parallel_starts"] = allow_parallel_starts
    if scope is not None:
        settings["scope"] = scope
    if handoff_to is not None:
        settings["handoff_to"] = handoff_to or None
    if repetitions is not None:
        settings["repetitions"] = repetitions
    if repeat_until_stopped is not None:
        settings["repeat_until_stopped"] = repeat_until_stopped
    cues = list(document.room_cues)
    if cue_id is None:
        game = scope == "game"
        prefix = "GameCue" if game else "Cue"
        occupied = {cue.id for cue in cues if game or cue.room == room or cue.scope == "game"}
        number = 1
        while f"{prefix}{number}" in occupied:
            number += 1
        cue_id = f"{prefix}{number}"
        cues.append(RoomCue(room, cue_id, label, (), **settings))
    else:
        index = _room_cue_index(document, room, cue_id)
        if index is None:
            raise ValueError("Wähle einen vorhandenen Hintergrundablauf in diesem Raum.")
        cues[index] = replace(cues[index], label=label, **settings)
    return _checked(replace(document, room_cues=tuple(cues))), cue_id


def set_room_cue_result(raw, room, cue_id, value):
    """Change only the named routine's result source; None means no result."""
    document = parse_document(raw)
    index = _room_cue_index(document, room, cue_id)
    if index is None:
        raise ValueError("Wähle einen vorhandenen Hintergrundablauf in diesem Raum.")
    cues = list(document.room_cues)
    cues[index] = replace(cues[index], result_value=value)
    return _checked(replace(document, room_cues=tuple(cues)))


def remove_room_cue(raw: str, room: str, cue_id: str) -> str:
    document = parse_document(raw)
    index = _room_cue_index(document, room, cue_id)
    if index is None:
        raise ValueError("Wähle einen vorhandenen Hintergrundablauf in diesem Raum.")
    cue = document.room_cues[index]
    from .scumm_cue_handoff import cue_handoff_targets
    dependent = next((source for source in document.room_cues if source != cue and source.handoff_to == cue.id
                      and cue in cue_handoff_targets(source, (cue,))), None)
    if dependent is not None:
        raise ValueError(f"Entferne zuerst die Übergabe aus „{dependent.label}“ an „{cue.label}“.")
    if cue.scope == "game":
        actor = next((item for item in document.actors if cue.id in (item.talk_cue, item.walk_cue)), None)
        if actor is not None:
            raise ValueError(f"Entferne zuerst den Verweis auf „{cue.label}“ in der Figur {actor.id}.")
    for sequence in document.interaction_sequences:
        if sequence.room != room and cue.scope != "game":
            continue
        guard = sequence.condition_native
        if ((guard is not None and guard.kind == ROOM_CUE_RUNNING and guard.subject == cue_id)
                or any(isinstance(step, RoomCueStep) and step.cue_id == cue_id for step in sequence.steps)):
            raise ValueError(f"Entferne zuerst den Verweis auf „{cue.label}“ in {sequence.hotspot_id} / {sequence.verb}.")
    return _checked(replace(document, room_cues=(*document.room_cues[:index], *document.room_cues[index+1:])))


WAIT_ACTOR_REDRAW_KIND = "Auf sichtbare Änderung der Figur warten"
CUE_ACTOR_ACTIONS = ("Actor laufen lassen", "Auf Actor warten", WAIT_ACTOR_REDRAW_KIND, "Figur anhalten")


def edit_room_cue_action(raw, room, cue_id, section, operation, position=None, *,
                         kind=None, target_id=None, amount=None, x=None, y=None, subtitle=None, source=None, comparison="==",
                         branch_path=(), calculation_right=None):
    """Edit the chosen ordered action list without changing other cue data."""
    document = parse_document(raw)
    index = _room_cue_index(document, room, cue_id)
    if index is None:
        raise ValueError("Wähle einen vorhandenen Hintergrundablauf in diesem Raum.")
    if section not in ("steps", "on_cancel"):
        raise ValueError("Wähle, wann die Aktionen ausgeführt werden.")
    cue = document.room_cues[index]
    def cue_form_step(previous=None):
        if kind in (ROOM_CUE_START, ROOM_CUE_WAIT, ROOM_CUE_STOP):
            step = _build_step(kind, None, None, target_id, amount, x, y, None, subtitle)
            if isinstance(previous, RoomCueStep) and (step.cue_id, step.operation) == (previous.cue_id, previous.operation):
                step = replace(step, argument_bindings=previous.argument_bindings,
                               result_target=previous.result_target, await_result=previous.await_result)
            return step
        if kind in CUE_REPEAT_ACTIONS:
            return CueRepeatAction(CUE_REPEAT_ACTIONS[kind])
        if kind == CALCULATE_GAME_VALUE_KIND:
            return calculation_from_form(target_id, source, comparison, calculation_right, cue_frame=True)
        if kind in CUE_TEMPORARY_LABELS:
            mode = CUE_TEMPORARY_LABELS[kind]
            if mode == "publish":
                if not isinstance(source, str) or not source or not isinstance(target_id, str) or not target_id:
                    raise ValueError("Bitte einen temporären Wert und einen Spielwert wählen.")
                return CueTemporaryValue(source, mode, target_id.removeprefix("var:").strip())
            if not isinstance(target_id, str) or not target_id.strip():
                raise ValueError("Bitte einen temporären Ablaufwert wählen oder benennen.")
            name = target_id.strip()
            if mode == "start-value":
                if not isinstance(source, str) or not source.startswith("var:"):
                    raise ValueError("Bitte den zu übernehmenden Startwert wählen.")
                return CueTemporaryValue(name, mode, source[4:])
            if type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
                raise ValueError("Bitte eine ganze Zahl wählen.")
            return CueTemporaryValue(name, mode, int(amount))
        if kind == ROOM_NOTICE_KIND:
            return RoomNoticeStep(subtitle if subtitle is not None else "")
        if kind == DIALOGUE_WAIT_KIND:
            return WaitForActiveMessage()
        if kind == DIALOGUE_STOP_KIND:
            return StopActiveMessage()
        if kind == CASES_CUE_KIND:
            return cue_cases_from_form(cue_operand_from_form(target_id), subtitle, previous)
        if kind in CUE_ACTOR_ACTIONS:
            return _build_step(kind, target_id, None, None, amount, x, y, None, subtitle)
        if kind not in (CONTINUE_CUE_KIND, BRANCH_CUE_KIND):
            return _build_step(kind, source, None, target_id, amount, x, y, None, subtitle)
        return decision_from_form(kind, target_id, source, amount, comparison, previous,
                                  allow_flag=True)

    actions = edit_action_tree(getattr(cue, section), branch_path, operation, position, kind, cue_form_step)
    updated = replace(cue, **{section: actions})
    cues = (*document.room_cues[:index], updated, *document.room_cues[index+1:])
    return _checked(replace(document, room_cues=cues))


def decision_from_form(kind, target, source, amount, comparison, previous, *, allow_flag=False):
    flag = puzzle_flag_form_value(target) if allow_flag else None
    if flag is not None:
        flag_target, right = flag
        left, comparison = flag_target[4:], "=="
    else:
        left = cue_operand_from_form(target)
        if source in (None, "literal"):
            if type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
                raise ValueError("Eine ganze Zahl oder einen Vergleichswert wählen.")
            right = int(amount)
        else:
            right = cue_operand_from_form(source)
    if kind == BRANCH_CUE_KIND:
        if isinstance(previous, BranchCue):
            return replace(previous, name=left, operator=comparison, value=right)
        return BranchCue(left, comparison, right)
    return ContinueCueIf(left, comparison, right)


def edit_action_tree(current, path, operation, position, kind, make_step):
    actions = list(current)
    if path:
        ((index, arm), *rest) = path
        if type(index) is not int or not 0 <= index < len(actions):
            raise ValueError("Wähle einen vorhandenen Zweig.")
        branch = actions[index]
        if isinstance(branch, CueCases):
            actions[index] = branch.edit_arm(
                arm, lambda steps: edit_action_tree(steps, rest, operation, position, kind, make_step))
        elif isinstance(branch, BranchCue) and arm in ("when_true", "when_false"):
            children = edit_action_tree(getattr(branch, arm), rest, operation, position, kind, make_step)
            actions[index] = replace(branch, **{arm: children})
        else:
            raise ValueError("Wähle einen vorhandenen Zweig.")
    elif operation == "append":
        actions.append(make_step())
    elif type(position) is not int or not 0 <= position < len(actions):
        raise ValueError("Wähle einen vorhandenen Schritt.")
    elif operation == "replace":
        action = actions[position]
        if isinstance(action, BranchCue) and (action.when_true or action.when_false) and kind != BRANCH_CUE_KIND:
            raise ValueError("Entferne zuerst die Zweigschritte, bevor du den Schritttyp änderst.")
        if isinstance(action, CueCases) and kind != CASES_CUE_KIND and any(
                steps for _, _, steps in action.arm_lists()):
            raise ValueError("Entferne zuerst die Fallaktionen, bevor du den Schritttyp änderst.")
        actions[position] = make_step(action)
    elif operation == "remove":
        actions.pop(position)
    elif operation in ("up", "down"):
        target = position + (-1 if operation == "up" else 1)
        if 0 <= target < len(actions):
            actions[position], actions[target] = actions[target], actions[position]
    else:
        raise ValueError("Unbekannte Schrittbearbeitung.")
    return tuple(actions)


def _native_condition_label(predicate: RuntimePredicate, room_cue_label: str | None = None, class_labels=None) -> str:
    if isinstance(predicate, DistancePredicate):
        end = predicate.right
        target = end.resource if end.resource is not None else f"Raumpunkt {end.point}"
        return f"Abstand: {predicate.subject} zu {target} {predicate.operator} {predicate.value}"
    if isinstance(predicate, InventoryPositionPredicate):
        owner = predicate.owner or "Spielfigur"
        item = "leer" if predicate.subject == EMPTY_INVENTORY_POSITION else predicate.subject
        return f"Inventar von {owner}: Platz {predicate.value} {predicate.operator} {item}"
    if isinstance(predicate, InventoryCountPredicate):
        label = "Inventaranzahl" if predicate.owner is None else f"Inventaranzahl von {predicate.owner}"
        return f"{label} {predicate.operator} {predicate.value}"
    if isinstance(predicate, ActorFacingPredicate):
        return f"{predicate.subject} blickt nach {ACTOR_FACING_LABELS[predicate.direction]}"
    if isinstance(predicate, ObjectClassPredicate):
        if predicate.class_id == UNTOUCHABLE_CLASS:
            return f"{predicate.subject} ist {'unanklickbar' if predicate.want else 'anklickbar'}"
        name = (class_labels or {}).get(predicate.class_id, f"Objektklasse {predicate.class_id}")
        return f"{predicate.subject} {'hat' if predicate.want else 'hat nicht'} {name}"
    if isinstance(predicate, ActorAnimationCountPredicate):
        return f"{predicate.subject}: Animationsmarker {predicate.operator} {predicate.value}"
    if isinstance(predicate, ActorLayerPredicate):
        return f"{predicate.subject}: {predicate.label} {predicate.operator} {predicate.value}"
    if isinstance(predicate, RoomPositionPredicate):
        resource, axis, _ = ROOM_POSITION[predicate.kind]
        label = "Raum" if resource == "actor" else "Anlaufpunkt"
        return f"{predicate.subject}: {label}-{axis.upper()} {predicate.operator} {predicate.value}"
    if predicate.kind == INVENTORY_POSSESSED:
        holder = "" if predicate.owner is None else f" von {predicate.owner}"
        return f"{predicate.subject} {'im Inventar' if predicate.want else 'nicht im Inventar'}{holder}"
    if isinstance(predicate, ActorCurrentAnimationPredicate):
        state = "aktiv" if predicate.want else "nicht aktiv"
        return f"{predicate.subject}: {predicate.costume} / {predicate.animation} {state}"
    if isinstance(predicate, ActorCostumePredicate):
        return f"{predicate.subject} trägt {'nicht ' if not predicate.want else ''}{predicate.costume}"
    if predicate.kind == GEOMETRIC_WALKBOX:
        place = "innerhalb" if predicate.want else "nicht innerhalb"
        return f"Actor {predicate.subject} {place} von Laufbereich {predicate.box_index}"
    if predicate.kind == ASSIGNED_WALKBOX:
        return f"Actor {predicate.subject} {'auf' if predicate.want else 'nicht auf'} Laufbox {predicate.box_index}"
    if predicate.kind == ACTOR_MOVING:
        return f"{predicate.subject} {'in Bewegung' if predicate.want else 'steht'} im Raum"
    if predicate.kind == ACTIVE_PLAYER:
        label = "ursprüngliche Spielfigur" if predicate.subject == ORIGINAL_PLAYER else predicate.subject
        return f"Gesteuerte Figur ist {'nicht ' if not predicate.want else ''}{label}"
    if predicate.kind == ACTOR_IN_ROOM:
        location = f" {predicate.target_room}" if predicate.target_room is not None else ""
        return f"Actor {predicate.subject} {'im Raum' if predicate.want else 'nicht im Raum'}{location}"
    if predicate.kind == ROOM_OBJECT_MEMBERSHIP_KIND:
        return f"{predicate.subject} im aktuellen Raum {'geladen' if predicate.want else 'nicht geladen'}"
    if predicate.kind == ROOM_OBJECT_SCRIPT_RUNNING:
        return f"Objektablauf von {predicate.subject} {'läuft' if predicate.want else 'läuft nicht'}"
    if predicate.kind == ROOM_CUE_RUNNING:
        return f"{room_cue_label or predicate.subject} {'läuft' if predicate.want else 'läuft nicht'}"
    return f"Sound {predicate.subject} {'aktiv' if predicate.want else 'aus'}"


def sequence_choices(raw: str) -> tuple[tuple[str, str], ...]:
    document = parse_document(raw)
    from .scumm_state_lists import state_cell_label
    cue_labels = {(room.name, cue.id): cue.label for room in document.rooms
                  for cue in available_room_cues(document.room_cues, room.name)}
    list_labels = {item.id: item.label for item in document.state_lists}
    list_labels.update({f"grid:{item.id}": item.label for item in document.state_grids})
    from .scumm_project import OBJECT_FALLBACK_LABEL, OBJECT_FALLBACK_VERB
    verb_labels = {item.id: item.label for item in document.custom_verbs}
    verb_labels[OBJECT_FALLBACK_VERB] = OBJECT_FALLBACK_LABEL

    def target_label(target):
        return (state_cell_label(target[4:], list_labels) or target
                if target.startswith("var:") else target)

    def comparison_label(value):
        if isinstance(value, tuple):
            return ", ".join(str(comparison_label(entry)) for entry in value) or "(keine Werte)"
        if isinstance(value, str) and value.startswith("var:"):
            return state_cell_label(value[4:], list_labels) or f"Variable {value[4:]}"
        return value

    from .scumm_condition_groups import fold_condition_rows

    def comparison_text(operator, value):
        label = "ist einer von" if operator == "one_of" else operator
        return f"{label} {comparison_label(value)}"

    def describe_comparison(target, operator, value):
        if target.startswith("var:flag:"):
            return f"Spielmarke {puzzle_flag_label(target[4:])} {'gesetzt' if value else 'nicht gesetzt'}"
        return f"{target_label(target)} {comparison_text(operator, value)}"

    def describe(item):
        if item.condition_variable is not None:
            if is_puzzle_flag(item.condition_variable):
                primary = describe_comparison("var:" + item.condition_variable,
                                              item.condition_operator, item.condition_state)
            else:
                label = state_cell_label(item.condition_variable, list_labels) or f"Variable {item.condition_variable}"
                primary = f"{label} {comparison_text(item.condition_operator, item.condition_state)}"
        elif item.condition_hotspot_id is not None:
            primary = f"{item.condition_hotspot_id}={item.condition_state}"
        elif item.condition_native is not None:
            primary = _native_condition_label(item.condition_native,
                                              cue_labels.get((item.room, item.condition_native.subject)),
                                              {entry.slot: entry.label for entry in document.object_classes})
        else:
            primary = None
        if item.additional_conditions:
            rows = [(join, describe_comparison(target, operator, value))
                    for join, target, operator, value in item.condition_tail]
            expression = fold_condition_rows(primary, rows, item.condition_groups,
                lambda join, left, right: f"({left} {'UND' if join == 'and' else 'ODER'} {right})")
            guard = f" [wenn {expression[1:-1]}]"
        else:
            guard = f" [wenn {primary}]" if primary is not None else " [sonst/immer]"
            if item.condition_second_target is not None:
                comparison = describe_comparison(item.condition_second_target,
                                                item.condition_second_operator, item.condition_second_value)
                guard += f" {item.condition_join.upper()} {comparison}"
        return (f"{item.room} / {item.hotspot_id} / {verb_labels.get(item.verb, item.verb)}" + guard
                + (f" UND Inventar: {', '.join(item.requires_inventory)}" if item.requires_inventory else "")
                + (f" [Quelle: {item.use_item_id}]" if item.use_item_id is not None else "")
                + (" · Story-Schlussregie" if item.story_finale else ""))

    return tuple((describe(item), _identity(item))
                 for item in document.interaction_sequences if not item.story_generated)


def sequence_steps(raw: str, identity: str) -> tuple[str, ...]:
    document = parse_document(raw)
    sequence = next((item for item in document.interaction_sequences
                     if _identity(item) == identity), None)
    if sequence is None:
        return ()
    labels = {cue.id: cue.label for cue in available_room_cues(document.room_cues, sequence.room)}
    list_labels = {item.id: item.label for item in document.state_lists}
    list_labels.update({f"grid:{item.id}": item.label for item in document.state_grids})
    verb_labels = {verb.id: verb.label for verb in document.custom_verbs}
    route_labels = {route.id: route.label for route in document.shared_room_routes}
    class_labels = {entry.slot: entry.label for entry in document.object_classes}
    return tuple(f"Objekt {step.hotspot_id}: {class_labels[step.class_id]} {'setzen' if step.enabled else 'entfernen'}"
                 if isinstance(step, ObjectClassStep) and step.class_id in class_labels else
                 f"{ROOM_CUE_NAMES[step.operation]}: {labels[step.cue_id]}"
                 + (f", höchstens {step.timeout_seconds} s" if step.operation == "wait" else "")
                 if isinstance(step, RoomCueStep) else _describe(step, list_labels, verb_labels, route_labels) for step in sequence.steps)


def sequence_condition_form(document: GameDocument, identity: str | None) -> tuple:
    """Return one saved visual condition snapshot, independent of edited action steps."""
    sequence = next((item for item in document.interaction_sequences if _identity(item) == identity), None)
    if sequence is None:
        return (None, 0, "==", None, 0, "==", "and")
    operator = sequence.condition_operator
    if isinstance(sequence.condition_native, (InventoryCountPredicate, InventoryPositionPredicate, RoomPositionPredicate, ActorAnimationCountPredicate, ActorLayerPredicate, DistancePredicate)):
        target, state, operator = (native_predicate_target(sequence.condition_native),
                                   sequence.condition_native.value, sequence.condition_native.operator)
    elif isinstance(sequence.condition_native, ObjectClassPredicate):
        target, state = native_predicate_target(sequence.condition_native), sequence.condition_native.class_id
        if any(entry.slot == state for entry in document.object_classes):
            target = named_object_class_condition_target(target, state)
    elif isinstance(sequence.condition_native, ActorFacingPredicate):
        target, state = native_predicate_target(sequence.condition_native), 1
    elif sequence.condition_native is not None:
        target = native_predicate_target(sequence.condition_native)
        state = int(sequence.condition_native.want)
    elif sequence.condition_variable is not None:
        target, state = "var:" + sequence.condition_variable, sequence.condition_state
    else:
        target, state = sequence.condition_hotspot_id, sequence.condition_state or 0
    return (target, state, operator, sequence.condition_second_target,
            0 if sequence.condition_second_value is None else sequence.condition_second_value,
            sequence.condition_second_operator, sequence.condition_join)


def sequence_condition_groups(document: GameDocument, identity: str | None) -> tuple:
    sequence = next((item for item in document.interaction_sequences if _identity(item) == identity), None)
    return sequence.condition_groups if sequence else ()


def sequence_additional_conditions(document: GameDocument, identity: str | None) -> tuple:
    sequence = next((item for item in document.interaction_sequences if _identity(item) == identity), None)
    return sequence.additional_conditions if sequence else ()


def sequence_condition_fields(raw: str, identity: str | None) -> tuple[str | None, int | str]:
    return sequence_condition_form(parse_document(raw), identity)[:2]


def interaction_fallback_context(raw, identity):
    from .scumm_project import allows_unmatched_interaction_fallback

    if not raw or not identity:
        return None
    document = parse_document(raw)
    selected = next((item for item in document.interaction_sequences
                     if not item.story_generated and _identity(item) == identity), None)
    if selected is None or not allows_unmatched_interaction_fallback(selected.verb):
        return None
    key = selected.room, selected.hotspot_id, selected.verb
    group = tuple(item for item in document.interaction_sequences if not item.story_generated
                  and (item.room, item.hotspot_id, item.verb) == key)
    if not all(item.has_condition for item in group):
        return None  # An explicit Sonst/Immer already handles all remaining cases.
    return key, tuple(_identity(item) for item in group), any(item.fallback_when_unmatched for item in group)


def set_interaction_fallback(raw, identity, enabled, loaded):
    current = interaction_fallback_context(raw, identity)
    if current is None or current != loaded or type(enabled) is not bool:
        raise ValueError("Die Zustandsvarianten haben sich geändert. Bitte erneut auswählen.")
    document = parse_document(raw)
    selected = frozenset(current[1])
    sequences = tuple(replace(item, fallback_when_unmatched=enabled)
                      if not item.story_generated and _identity(item) in selected else item
                      for item in document.interaction_sequences)
    return _checked(replace(document, interaction_sequences=sequences))


def sequence_skip_enabled(raw: str, identity: str | None) -> bool:
    sequence = next((item for item in parse_document(raw).interaction_sequences
                     if _identity(item) == identity), None)
    return sequence.skippable if sequence else False


def sequence_scene_input_context(raw: str | None, identity: str | None) -> tuple | None:
    if raw is None or identity is None:
        return None
    document = parse_document(raw)
    sequence = next((item for item in document.interaction_sequences if _identity(item) == identity), None)
    if sequence is None or sequence.story_generated:
        return None
    return document.id, identity, sequence.pause_background, sequence.block_input, sequence.hide_cursor


def set_sequence_scene_input(raw: str, identity: str, block_input: bool, hide_cursor: bool,
                             loaded: tuple | None, *, pause_background: bool | None = None) -> str:
    """Save temporary controls for the selected authored variant."""
    if (type(block_input) is not bool or type(hide_cursor) is not bool
            or pause_background is not None and type(pause_background) is not bool):
        raise ValueError("Interaction scene settings must be boolean")
    document = parse_document(raw)
    sequences = list(document.interaction_sequences)
    index = next((i for i, item in enumerate(sequences) if _identity(item) == identity), None)
    if index is None or sequences[index].story_generated:
        raise ValueError("Bitte einen selbst erstellten Interaktionsablauf auswählen")
    current = sequences[index]
    if loaded != (document.id, identity, current.pause_background, current.block_input, current.hide_cursor):
        raise ValueError("Bitte warten, bis die aktuelle Szenenbedienung geladen ist")
    sequences[index] = replace(current, block_input=block_input, hide_cursor=hide_cursor,
                               pause_background=current.pause_background if pause_background is None else pause_background)
    return _checked(replace(document, interaction_sequences=tuple(sequences)))


def sequence_playfield_context(raw: str | None, identity: str | None) -> tuple | None:
    if raw is None or identity is None:
        return None
    document = parse_document(raw)
    sequence = next((item for item in document.interaction_sequences if _identity(item) == identity), None)
    if sequence is None or sequence.story_generated:
        return None
    return document.id, identity, sequence.playfield_bounds


def set_sequence_playfield(raw: str, identity: str, top, bottom, loaded: tuple | None) -> str:
    """Save both boundaries for the selected authored scene; clear both for standard layout."""
    document = parse_document(raw)
    sequences = list(document.interaction_sequences)
    index = next((i for i, sequence in enumerate(sequences) if _identity(sequence) == identity), None)
    if index is None or sequences[index].story_generated:
        raise ValueError("Bitte einen selbst erstellten Interaktionsablauf auswählen.")
    current = sequences[index]
    if loaded != (document.id, identity, current.playfield_bounds):
        raise ValueError("Bitte warten, bis der Spielbereich der gewählten Szene angezeigt wird.")
    if top is None and bottom is None:
        bounds = None
    else:
        if any(type(value) not in (int, float) or not isfinite(value) or int(value) != value
               for value in (top, bottom)):
            raise ValueError("Spielbereich braucht beide Grenzen in ganzen Pixeln.")
        bounds = (int(top), int(bottom))
    sequences[index] = replace(current, playfield_bounds=bounds)
    return _checked(replace(document, interaction_sequences=tuple(sequences)))


def sequence_inventory_requirements(raw: str, identity: str | None) -> tuple[str, ...]:
    sequence = next((item for item in parse_document(raw).interaction_sequences
                     if _identity(item) == identity), None)
    return sequence.requires_inventory if sequence else ()


def set_sequence_inventory_requirements(raw: str, identity: str, required: list[str]) -> str:
    """Require native inventory ownership in addition to the WalkTo state guard."""
    document = parse_document(raw)
    if not isinstance(required, (list, tuple)) or any(not isinstance(ref, str) for ref in required):
        raise ValueError("Inventarbedingungen benötigen Gegenstands-IDs")
    index = next((i for i, item in enumerate(document.interaction_sequences)
                  if _identity(item) == identity), None)
    if index is None or document.interaction_sequences[index].verb != "WalkTo":
        raise ValueError("Bitte einen bewachten WalkTo-Ausgang wählen")
    sequences = list(document.interaction_sequences)
    sequences[index] = replace(sequences[index], requires_inventory=tuple(required))
    return _checked(replace(document, interaction_sequences=tuple(sequences)))


def set_sequence_skippable(raw: str, identity: str, enabled: bool) -> str:
    """Enable native Escape override with deterministic final object/Actor states."""
    document = parse_document(raw)
    index = next((i for i, item in enumerate(document.interaction_sequences)
                  if _identity(item) == identity), None)
    if index is None or type(enabled) is not bool:
        raise ValueError("Bitte eine Interaktion und gültige Skip-Einstellung wählen")
    sequences = list(document.interaction_sequences)
    sequences[index] = replace(sequences[index], skippable=enabled)
    return _checked(replace(document, interaction_sequences=tuple(sequences)))


def sequence_condition_operator(raw: str, identity: str | None) -> str:
    return sequence_condition_form(parse_document(raw), identity)[2]


def sequence_second_condition_fields(raw: str, identity: str | None) -> tuple:
    return sequence_condition_form(parse_document(raw), identity)[3:]


def _second_condition(target, value, operator, join):
    from .scumm_membership import membership_values
    if target is None:
        return dict(condition_second_target=None, condition_second_value=None,
                    condition_second_operator="==", condition_join="and")
    if operator == "one_of":
        if not isinstance(target, str) or not target.startswith("var:"):
            raise ValueError("»ist einer von« benötigt links einen Spielwert.")
        comparison = membership_values(value)
    elif isinstance(target, str) and target.startswith("var:") and isinstance(value, str) and value.startswith("var:"):
        comparison = value
    elif type(value) in (int, float) and isfinite(value) and int(value) == value:
        comparison = int(value)
    else:
        raise ValueError("Zweite Bedingung benötigt eine ganze Zahl oder einen Spielwert")
    return dict(condition_second_target=target, condition_second_value=comparison,
                condition_second_operator=operator, condition_join=join)


def _primary_condition(target: str | None, state, operator: str = "==", *, object_classes=()):
    if target is None:
        return dict(condition_hotspot_id=None, condition_variable=None, condition_state=None,
                    condition_operator="==", condition_native=None)
    if isinstance(target, str) and target.startswith(f"native:{ACTIVE_PLAYER}:"):
        _, _, selected = target.split(":", 2)
        actor, _, variant = selected.partition(":")
        if not actor or variant not in ("is", "is-not"):
            raise ValueError("Bitte eine Spielfigur des Projekts wählen.")
        return dict(condition_hotspot_id=None, condition_variable=None, condition_state=None,
                    condition_operator="==", condition_native=NativePredicate(ACTIVE_PLAYER, actor, variant == "is"))
    if isinstance(target, str) and target.startswith(f"native:{ROOM_OBJECT_MEMBERSHIP_KIND}:"):
        root, _, selected = target.rpartition(":")
        if selected not in ("loaded", "absent"):
            raise ValueError("Bitte wählen, ob das Objekt im Raum geladen sein soll.")
        subject = root.removeprefix(f"native:{ROOM_OBJECT_MEMBERSHIP_KIND}:")
        return dict(condition_hotspot_id=None, condition_variable=None, condition_state=None,
                    condition_operator="==", condition_native=NativePredicate(
                        ROOM_OBJECT_MEMBERSHIP_KIND, subject, selected == "loaded"))
    if operator == "one_of":
        from .scumm_membership import membership_values
        if not isinstance(target, str) or not target.startswith("var:"):
            raise ValueError("»ist einer von« benötigt links einen Spielwert.")
        return dict(condition_hotspot_id=None, condition_variable=target[4:],
                    condition_state=membership_values(state), condition_operator=operator, condition_native=None)
    if isinstance(target, str) and target.startswith((f"native:{ROOM_CUE_RUNNING}:",
                                                     f"native:{ROOM_OBJECT_SCRIPT_RUNNING}:")):
        root, _, selected = target.rpartition(":")
        if selected in ("running", "stopped"):
            target, state, operator = root, int(selected == "running"), "=="
    if isinstance(target, str) and target.startswith(f"native:{ACTOR_MOVING}:"):
        # The visual choices name the two states instead of asking for 0/1.
        operand, separator, motion = target.rpartition(":")
        if separator and motion in ("moving", "standing"):
            target, state, operator = operand, int(motion == "moving"), "=="
    if isinstance(target, str) and target.startswith(f"native:{ACTOR_FACING}:"):
        _, _, selected = target.split(":", 2)
        actor, _, direction = selected.partition(":")
        return dict(condition_hotspot_id=None, condition_variable=None, condition_state=None,
                    condition_operator="==", condition_native=ActorFacingPredicate(actor, direction))
    if isinstance(target, str) and target.startswith(f"native:{OBJECT_CLASS}:"):
        _, _, selected = target.split(":", 2)
        subject, _, mode = selected.partition(":")
        mode, sep, index = mode.partition("@")
        if sep:
            # limit: domain: UI token encodes an existing one- or two-digit NamedObjectClass.slot.
            if mode not in ("has", "lacks") or not index.isascii() or not index.isdecimal() or len(index) > 2:
                raise ValueError("Bitte eine vorhandene Objekteigenschaft wählen.")
            state = int(index)
            if not any(item.slot == state for item in object_classes):
                raise ValueError("Bitte eine vorhandene Objekteigenschaft wählen.")
        if mode not in ("untouchable", "clickable", "has", "lacks"):
            raise ValueError("Bitte ein Objekt und eine Objektklasse wählen.")
        if mode in ("untouchable", "clickable"):
            state = UNTOUCHABLE_CLASS
        if type(state) not in (int, float) or not isfinite(state) or int(state) != state:
            raise ValueError("Objektklasse benötigt eine ganze Klassen-ID.")
        predicate = ObjectClassPredicate(subject, int(state), mode in ("untouchable", "has"))
        return dict(condition_hotspot_id=None, condition_variable=None, condition_state=None,
                    condition_operator="==", condition_native=predicate)
    if isinstance(target, str) and target.startswith("var:") and isinstance(state, str) and state.startswith("var:"):
        return dict(condition_hotspot_id=None, condition_variable=target[4:], condition_state=state,
                    condition_operator=operator, condition_native=None)
    if type(state) not in (int, float) or not isfinite(state) or int(state) != state:
        raise ValueError("Bedingung benötigt einen ganzzahligen Wert")
    if not isinstance(target, str):
        raise ValueError("Bedingung benötigt eine gültige Ressourcen-ID")
    if target.startswith(DISTANCE_PREFIX):
        return dict(condition_hotspot_id=None, condition_variable=None, condition_state=None,
                    condition_operator="==", condition_native=parse_relative_distance(target, operator, int(state)))
    base, separator, owner = target.partition(INVENTORY_OWNER_SUFFIX)
    if is_inventory_condition(base):
        if separator and not owner:
            raise ValueError("Für die Inventarbedingung eine vorhandene Figur wählen.")
        if base == INVENTORY_COUNT_TARGET:
            predicate = InventoryCountPredicate(operator, int(state), owner or None)
        elif base.startswith(INVENTORY_POSITION_PREFIX):
            predicate = InventoryPositionPredicate(base.removeprefix(INVENTORY_POSITION_PREFIX),
                                                   operator, int(state), owner or None)
        else:
            if state not in (0, 1) or operator != "==":
                raise ValueError("Die Besitzprüfung benötigt 0 (nein) oder 1 (ja).")
            predicate = NativePredicate(INVENTORY_POSSESSED, base.split(":", 2)[2], bool(state), owner=owner or None)
        return dict(condition_hotspot_id=None, condition_variable=None, condition_state=None,
                    condition_operator="==", condition_native=predicate)
    for prefix, predicate in ((ACTOR_LAYER_PREFIX, ActorLayerPredicate),
                              (ACTOR_ELEVATION_PREFIX, ActorElevationPredicate),
                              (ACTOR_SCALE_X_PREFIX, ActorCurrentScalePredicate)):
        if target.startswith(prefix):
            return dict(condition_hotspot_id=None, condition_variable=None, condition_state=None,
                        condition_operator="==",
                        condition_native=predicate(target.removeprefix(prefix), operator, int(state)))
    if target.startswith(ACTOR_ANIMATION_COUNT_PREFIX):
        subject = target.removeprefix(ACTOR_ANIMATION_COUNT_PREFIX)
        return dict(condition_hotspot_id=None, condition_variable=None, condition_state=None,
                    condition_operator="==", condition_native=ActorAnimationCountPredicate(subject, operator, int(state)))
    if target.startswith(ROOM_POSITION_PREFIXES):
        _, kind, subject = target.split(":", 2)
        return dict(condition_hotspot_id=None, condition_variable=None, condition_state=None,
                    condition_operator="==", condition_native=RoomPositionPredicate(kind, subject, operator, int(state)))
    if target.startswith("native:"):
        fields = target.split(":", 2)
        if len(fields) != 3 or state not in (0, 1) or operator != "==":
            raise ValueError("Native Bedingung benötigt eine Ressource und 0 (nein) oder 1 (ja)")
        _, kind, subject = fields
        if kind == ACTOR_CURRENT_ANIMATION:
            parts = subject.split(":")
            if len(parts) != 3 or not all(parts):
                raise ValueError("Bitte Figur, Kostüm und Animation wählen.")
            return dict(condition_hotspot_id=None, condition_variable=None, condition_state=None,
                        condition_operator="==", condition_native=ActorCurrentAnimationPredicate(*parts, bool(state)))
        if kind == ACTOR_COSTUME:
            actor, separator, costume = subject.partition(":")
            if not separator or not actor or not costume:
                raise ValueError("Bitte eine Figur und ein Kostüm wählen.")
            return dict(condition_hotspot_id=None, condition_variable=None, condition_state=None,
                        condition_operator="==", condition_native=ActorCostumePredicate(actor, costume, bool(state)))
        if kind == ACTOR_IN_ROOM:
            actor, separator, room = subject.partition(":")
            if separator and not room:
                raise ValueError("Bitte einen Zielraum für den Figurenaufenthalt wählen.")
            return dict(condition_hotspot_id=None, condition_variable=None, condition_state=None,
                        condition_operator="==", condition_native=NativePredicate(
                            kind, actor, bool(state), target_room=room if separator else None))
        box_index = None
        if kind in WALKBOX_PREDICATES:
            subject, separator, box = subject.partition(":")
            if not separator or not re.fullmatch(r"[1-9][0-9]*", box):
                raise ValueError("Bitte eine Laufbox des Interaktionsraums wählen")
            box_index = int(box)
        return dict(condition_hotspot_id=None, condition_variable=None, condition_state=None,
                    condition_operator="==", condition_native=NativePredicate(kind, subject, bool(state), box_index))
    if target.startswith("var:"):
        return dict(condition_hotspot_id=None, condition_variable=target[4:], condition_state=int(state),
                    condition_operator=operator, condition_native=None)
    return dict(condition_hotspot_id=target, condition_variable=None, condition_state=int(state),
                condition_operator="==", condition_native=None)


def set_sequence_condition(raw: str, identity: str, hotspot_id: str | None,
                           state: int | float | str | tuple[int, ...] | None, operator: str = "==",
                           second_target: str | None = None, second_value: int | str | tuple[int, ...] = 0,
                           second_operator: str = "==", join: str = "and", *,
                           additional_conditions=None, condition_groups=None) -> str:
    """Set or clear a native guard; foreign objects use Room::Object references."""
    document = parse_document(raw)
    index = next((i for i, item in enumerate(document.interaction_sequences)
                  if _identity(item) == identity), None)
    if index is None:
        raise ValueError("Bitte eine vorhandene Interaktion wählen")
    sequences = list(document.interaction_sequences)
    sequences[index] = replace(sequences[index], **_primary_condition(hotspot_id, state, operator, object_classes=document.object_classes),
                               **_second_condition(second_target, second_value, second_operator, join),
                               additional_conditions=(sequences[index].additional_conditions
                                                      if additional_conditions is None else tuple(additional_conditions)),
                               condition_groups=(sequences[index].condition_groups if condition_groups is None
                                                 else tuple(condition_groups)))
    return _checked(replace(document, interaction_sequences=tuple(sequences)))


def duplicate_sequence_variant(raw: str, identity: str, hotspot_id: str | None,
                               state: int | float | str | tuple[int, ...] | None, operator: str = "==",
                               second_target: str | None = None, second_value: int | str | tuple[int, ...] = 0,
                               second_operator: str = "==", join: str = "and", *,
                               additional_conditions=None, condition_groups=None) -> str:
    """Copy the selected action sequence as an independently editable state branch."""
    document = parse_document(raw)
    original = next((item for item in document.interaction_sequences
                     if _identity(item) == identity), None)
    if original is None:
        raise ValueError("Bitte eine vorhandene Interaktion wählen")
    if hotspot_id is None:
        raise ValueError("Alternative benötigt eine ausdrückliche Bedingung")
    variant = replace(original, **_primary_condition(hotspot_id, state, operator, object_classes=document.object_classes),
                      **_second_condition(second_target, second_value, second_operator, join),
                      additional_conditions=(original.additional_conditions
                                             if additional_conditions is None else tuple(additional_conditions)),
                      condition_groups=(original.condition_groups if condition_groups is None
                                        else tuple(condition_groups)))
    return _checked(replace(document, interaction_sequences=(*document.interaction_sequences, variant)))


def _identity(sequence: InteractionSequence) -> str:
    rows = "".join(
        f"|{join}|{target}|{operator}|{value}" for join, target, operator, value in sequence.additional_conditions)
    groups = "".join(f"|group:{start}:{stop}" for start, stop in sequence.condition_groups)
    return _base_identity(sequence) + rows + groups


def _base_identity(sequence: InteractionSequence) -> str:
    base = f"{sequence.room}|{sequence.hotspot_id}|{sequence.verb}"
    if sequence.use_item_id is not None:
        base += f"|item:{sequence.use_item_id}"
    if sequence.condition_native is not None:
        predicate = sequence.condition_native
        if isinstance(predicate, (InventoryCountPredicate, InventoryPositionPredicate, RoomPositionPredicate, ActorAnimationCountPredicate, ActorLayerPredicate, DistancePredicate)):
            base += f"|{native_predicate_target(predicate)}|{predicate.value}|{predicate.operator}"
        elif isinstance(predicate, ObjectClassPredicate):
            base += f"|{native_predicate_target(predicate)}|{predicate.class_id}"
        elif isinstance(predicate, ActorFacingPredicate):
            base += f"|{native_predicate_target(predicate)}"
        else:
            base += f"|{native_predicate_target(predicate)}|{int(predicate.want)}"
        if sequence.condition_second_target is not None:
            base += f"|{sequence.condition_join}|{sequence.condition_second_target}|{sequence.condition_second_operator}|{sequence.condition_second_value}"
        return base
    if sequence.condition_second_target is not None:
        first = "var:" + sequence.condition_variable if sequence.condition_variable is not None else sequence.condition_hotspot_id
        return f"{base}|{first}|{sequence.condition_state}|{sequence.condition_operator}|{sequence.condition_join}|{sequence.condition_second_target}|{sequence.condition_second_operator}|{sequence.condition_second_value}"
    if sequence.condition_variable is not None:
        suffix = "" if sequence.condition_operator == "==" else f"|{sequence.condition_operator}"
        return f"{base}|var:{sequence.condition_variable}|{sequence.condition_state}{suffix}"
    return (base if sequence.condition_hotspot_id is None else
            f"{base}|{sequence.condition_hotspot_id}|{sequence.condition_state}")


STOP_ACTOR_KIND = "Figur anhalten"
WAIT_ACTOR_DRAW_IDLE_KIND = "Begrenzt auf freien Zeichenstatus warten"
WAIT_ANIMATION_MARKER_KIND = "Auf Animationsmarker warten"
WAIT_ROOM_OBJECT_KIND = "Auf Objektablauf warten"


def _describe(step: ScreenFadeStep | ScreenTransitionStep | ScreenShakeStep | AnimateActorStep | DelayStep | ObjectStateStep | SetGameVariableStep | ObjectClassStep | MoveObjectStep | RenameObjectStep | MoveActorStep | WalkActorStep | WalkActorTargetStep | FaceActorTargetStep | PlaceActorAtObjectStep | WaitActorStep | WaitAnimationMarkerStep | FaceActorStep | ActorResetStep | QueuedActorTurnStep | ActorTurnPolicyStep | ActorScaleStep | ActorWalkPaceStep | ActorAnimationCadenceStep | ActorPaletteStep | ActorDrawLayerStep | ActorTalkColorStep | ActorTalkPositionStep | ActorZClipStep | RoomColor | RoomLight | RoomCycleSpeed | RoomPaletteSwitch, list_labels=None, verb_labels=None, route_labels=None) -> str:
    if isinstance(step, RoomCueStep):
        if step.await_result:
            from .scumm_cue_condition import local_cue_value

            name = (list_labels or {}).get(step.cue_id, step.cue_id)
            return f"Auf {name} warten · Ergebnis in {local_cue_value(step.result_target) or step.result_target}"
        wait = f" · höchstens {step.timeout_seconds} s" if step.operation == "wait" else ""
        return f"{ROOM_CUE_NAMES[step.operation]}: {(list_labels or {}).get(step.cue_id, step.cue_id)}{wait}"
    if isinstance(step, AnimateActorStep):
        return f"Actor {step.actor_id}: {step.animation}"
    if isinstance(step, DelayStep):
        return f"Warten: {step.seconds} s"
    if isinstance(step, WaitScriptUpdates):
        return f"Spielbilder warten: {step.frames}"
    if isinstance(step, StopRoomObjectStep):
        return f"{step.object_id}: laufende Objektaktion abbrechen"
    if isinstance(step, StartRoomObjectStep):
        return f"{step.object_id}: {SCREEN_VERBS[step.verb]} auslösen"
    if isinstance(step, TimedObjectStateStep):
        return f"Zeitfenster {step.hotspot_id}: {step.active_state} → {step.expired_state} nach {step.seconds} s"
    if isinstance(step, SavedActorPositionStep):
        motion = "laufen lassen" if step.walk else "setzen"
        return f"{step.actor_id}: gespeicherte Position ({step.x_value}, {step.y_value}) · {motion}"
    if isinstance(step, MoveActorStep):
        return f"Actor {step.actor_id}: zu ({step.x}, {step.y}) setzen"
    if isinstance(step, TransferActorZClipStep):
        return f"Actor {step.actor_id}: nach {step.room} ({step.x}, {step.y}), Z-Clipping {step.plane}"
    if isinstance(step, WalkActorStep):
        return f"Actor {step.actor_id}: zu ({step.x}, {step.y}) laufen lassen"
    if isinstance(step, WalkActorTargetStep):
        ending = "" if step.target_kind == "object" else f" (Versatz: {step.distance or 'automatisch'})"
        return f"{step.actor_id} zu {step.target_id} laufen lassen{ending}"
    if isinstance(step, FaceActorTargetStep):
        return f"{step.actor_id} zu {step.target_id} drehen"
    if isinstance(step, PlaceActorAtObjectStep):
        return f"{step.actor_id} bei {step.target_id} platzieren"
    if isinstance(step, ActorResetStep):
        return f"{step.actor_id} · {next(label for label, mode in ACTOR_RESET_MODES if mode == step.mode)}"
    if isinstance(step, QueuedActorTurnStep):
        return f"{step.actor_id} · {TURN_FIGURE_KIND} ({step.direction})"
    if isinstance(step, ActorPathPolicyStep):
        return f"{step.kind}: {step.actor_id}"
    if isinstance(step, ActorTurnPolicyStep):
        kind = RELEASE_FIGURE_FACING_KIND if step.enabled else HOLD_FIGURE_FACING_KIND
        return f"{step.actor_id} · {kind}"
    if isinstance(step, ActorLeaveStep):
        return f"Figur {step.actor_id} aus der Szene nehmen"
    if isinstance(step, StopActorStep):
        return f"Figur {step.actor_id} anhalten"
    if isinstance(step, WaitActorStep):
        if step.event == "redraw":
            return f"{step.actor_id} · {WAIT_ACTOR_REDRAW_KIND}"
        return f"Auf Actor {step.actor_id} warten"
    if isinstance(step, WaitRoomObjectStep):
        return f"Auf Objektablauf von {step.object_id} warten, höchstens {step.timeout_seconds} s"
    if isinstance(step, WaitActorDrawIdleStep):
        return f"{step.actor_id} · Zeichenstatus → {step.name} (max. {step.updates} Aktualisierungen)"
    if isinstance(step, WaitAnimationMarkerStep):
        return f"Auf {step.actor_id} warten: Marker {step.marker}, höchstens {step.timeout_seconds} s"
    if isinstance(step, SwitchPlayerStep):
        return f"{SWITCH_PLAYER_KIND}: " + ("ursprüngliche Spielfigur" if step.actor_id == ORIGINAL_PLAYER else step.actor_id)
    if isinstance(step, FollowActorCameraStep):
        return CAMERA_FOLLOW_EGO_KIND if step.actor_id is None else f"Kamera folgt Actor {step.actor_id}"
    if isinstance(step, CameraScrollRangeStep):
        return CAMERA_RELEASE_KIND if step.left is None else f"{CAMERA_BOUND_KIND}: X {step.left} bis {step.right}"
    if isinstance(step, PanCameraStep):
        return (f"Kamera zu gemerktem X schwenken: {step.x}" if isinstance(step.x, str)
                else f"Kamera zu X={step.x}")
    if isinstance(step, SetCameraStep):
        if isinstance(step.x, str):
            return f"Kamera direkt zu gemerktem X: {step.x}"
        return f"Kamera direkt zu X={step.x}"
    if isinstance(step, WaitCameraStep):
        return "Auf Kamera warten"
    if isinstance(step, ActorZClipStep):
        return f"Actor {step.actor_id}: Z-Clipping {'Raumprofil' if step.plane == -1 else step.plane or 'automatisch'}"
    if isinstance(step, ActorMovementAnimationStep):
        role = "Laufanimation" if step.role == "walk" else "Ruheanimation"
        return f"{role} für {step.actor_id}: {step.animation}"
    if isinstance(step, ActorWalkPaceStep):
        return f"Actor {step.actor_id}: Lauftempo X {step.x}, Y {step.y}"
    if isinstance(step, ActorAnimationCadenceStep):
        return f"Actor {step.actor_id}: Animationsrhythmus {step.ticks} Ticks"
    if isinstance(step, ActorScaleStep):
        scale = ("Walkbox-Perspektive" if step.scale is None else f"feste Größe {step.scale}/255")
        return f"Actor {step.actor_id}: {scale}"
    if isinstance(step, ActorCostumeStep):
        return f"{step.actor_id}: Kostüm wechseln zu {step.costume}"
    if isinstance(step, CostumePreloadStep):
        return f"{COSTUME_PRELOAD_KIND}: {step.costume}"
    if isinstance(step, CostumeProtectionStep):
        return f"{COSTUME_PROTECTION_LABELS[step.operation]}: {step.costume}"
    if isinstance(step, CostumeEvictionHintStep):
        return f"{COSTUME_EVICTION_HINT_KIND}: {step.costume}"
    if isinstance(step, ActorPaletteStep):
        color = f"→ Raumfarbe {step.color}" if step.color is not None else "wiederherstellen"
        if step.color == CLASSIC_ACTOR_SHADOW_COLOR:
            color = "→ nativer Schatten (13)"
        return f"Actor {step.actor_id}: Kostümfarbe {step.slot} {color}"
    if isinstance(step, ActorShadowStep):
        return f"{ACTOR_SHADOW_ON_KIND if step.enabled else ACTOR_SHADOW_OFF_KIND}: {step.actor_id}"
    if isinstance(step, ActorDrawLayerStep):
        return f"Zeichenreihenfolge {step.actor_id}: {step.layer}"
    if isinstance(step, ActorElevationStep):
        return f"Figurenhöhe {step.actor_id}: {step.height:+d} Pixel"
    if isinstance(step, ActorTalkColorStep):
        return f"Actor {step.actor_id}: Sprechfarbe {step.color}"
    if isinstance(step, ActorTalkPositionStep):
        return f"Actor {step.actor_id}: Sprechtext bei ({step.x}, {step.y}) relativ zum Actor"
    if isinstance(step, FaceActorStep):
        return f"Actor {step.actor_id}: Richtung {step.direction}"
    if isinstance(step, PickupObjectStep):
        return f"Inventar: {step.hotspot_id} aufnehmen"
    if isinstance(step, InventoryHandoffStep):
        return f"{step.hotspot_id} " + (f"an {step.actor_id} geben" if step.to_actor else f"von {step.actor_id} zurückholen")
    if isinstance(step, CombineInventoryStep):
        return f"Inventar: zu {step.result_id} kombinieren"
    if isinstance(step, RemapSharedRoomRouteStep):
        return f"Raumziel {(route_labels or {}).get(step.route_id, step.route_id)} → {step.room}"
    if isinstance(step, ChangeRoomStep):
        return f"Raumwechsel: {step.room}"
    if isinstance(step, RoomPreloadStep):
        return f"{ROOM_PRELOAD_KIND}: {step.room}"
    if isinstance(step, RoomProtectionStep):
        return f"{ROOM_PROTECTION_LABELS[step.operation]}: {step.room}"
    if isinstance(step, RoomEvictionHintStep):
        return f"{ROOM_EVICTION_HINT_KIND}: {step.room}"
    if isinstance(step, AuthoredPlayerCommand):
        return f"{AUTHORED_PLAYER_VERBS[step.verb]}: {step.target} (Spieleraktion)"
    if isinstance(step, WaitForActiveMessage):
        return DIALOGUE_WAIT_KIND
    if isinstance(step, StopActiveMessage):
        return DIALOGUE_STOP_KIND
    if isinstance(step, QueuedGameActionStep):
        return step.label
    if isinstance(step, TextCharsetColorsStep):
        return TEXT_CHARSET_COLORS_KIND
    if isinstance(step, TextCharsetStep):
        if step.operation == "release":
            return TEXT_CHARSET_RELEASE_KIND
        return TEXT_CHARSET_PRELOAD_KIND if step.operation == "preload" else TEXT_CHARSET_LABELS[step.choice]
    if isinstance(step, GameplayControlStep):
        return GAMEPLAY_CONTROL_LABELS[step.operation]
    if isinstance(step, PauseGameStep):
        return PAUSE_GAME_KIND
    if isinstance(step, RestartGameStep):
        return RESTART_GAME_KIND
    if isinstance(step, ScreenOverlayStep):
        return f"{SCREEN_OVERLAY_KIND}: {step.label}, {step.seconds} s bei ({step.x}, {step.y})"
    if isinstance(step, ObjectImageCursorStep):
        return f"Mauszeiger: {step.object_id} · Klickpunkt {step.x}, {step.y}"
    if isinstance(step, RestoreProjectCursorStep):
        return RESTORE_PROJECT_CURSOR
    if isinstance(step, PlayfieldCursorStep):
        return f"{CAPTURE_PLAYFIELD_CURSOR}: {step.first} – {step.second}, Klickpunkt {step.hotspot}"
    if isinstance(step, DrawScreenRectangleStep):
        if step.palette_index is None:
            return f"{RESTORE_SCREEN_RECTANGLE_KIND}: {step.first} – {step.second}"
        return f"{DRAW_SCREEN_RECTANGLE_KIND}: {step.first} – {step.second}, Farbe {step.palette_index}"
    if isinstance(step, ScriptedCheckpointStep):
        return f"{CHECKPOINT_LABELS[step.operation]}: {step.slot}"
    if isinstance(step, EndGameStep):
        return "Spiel beenden"
    if isinstance(step, ScreenFadeStep):
        return f"Bild {'einblenden' if step.direction == 'in' else 'ausblenden'}: Effekt {step.effect}"
    if isinstance(step, ScreenTransitionStep):
        return f"Raumwechsel: einblenden {step.incoming}, ausblenden {step.outgoing}"
    if isinstance(step, ScreenShakeStep):
        return "Bildschirmwackeln starten" if step.operation == "start" else "Bildschirmwackeln stoppen"
    if isinstance(step, RoomPaletteTransition):
        return (f"Raumpalette überblenden: {step.name or 'Grundpalette'}, "
                f"Farbplätze {step.first}–{step.last}, {step.seconds:g} s")
    if isinstance(step, RoomPaletteSwitch):
        return f"Raumpalette: {step.name or 'Grundpalette'}"
    if isinstance(step, RoomCycleSpeed):
        ticks = native_cycle_ticks(step.speed)
        label = f"{ticks} Ticks (Wert {step.speed})" if ticks else "anhalten"
        return f"Farbzyklus {step.name}: {label}"
    if isinstance(step, RoomColor):
        return f"Raumfarbe: Platz {step.index} → #{bytes(step.rgb).hex()}"
    if isinstance(step, RoomPaletteTransfer):
        arrow = "→" if step.operation == "copy" else "↔"
        return f"{ROOM_PALETTE_TRANSFER_LABELS[step.operation]}: Platz {step.source} {arrow} {step.target}"
    if isinstance(step, RoomShadowStep):
        source = "alle" if step.source_window is None else f"{step.source_window[0]}–{step.source_window[1]}"
        return (f"{ROOM_SHADOW_KIND}: Vergleich {step.first_color}–{step.last_color}, "
                f"{step.red}, {step.green}, {step.blue}; betroffen: {source}")
    if isinstance(step, RoomLight):
        return f"Raumlicht: Plätze {step.first}–{step.last}, Faktoren {step.red}/{step.green}/{step.blue}"
    if isinstance(step, StopOtherScriptsStep):
        return STOP_OTHER_SCRIPTS_KIND
    if isinstance(step, StopAllMusicStep):
        return STOP_ALL_MUSIC_KIND
    if isinstance(step, ClearMusicQueueStep):
        return CLEAR_MUSIC_QUEUE_KIND
    if isinstance(step, QueueMusicStartStep):
        return f"{QUEUE_MUSIC_KIND}: {step.source}, Schlag {step.beat} → {step.music_id}"
    if isinstance(step, SampleMusicQueueStep):
        return f"{MUSIC_QUEUE_VALUE_KIND}: {MUSIC_QUEUE_QUERIES[step.query][0]} → {step.name}"
    if isinstance(step, ReadMasterMusicLevelStep):
        return f"{MASTER_MUSIC_LEVEL_READ}: {step.name}"
    if isinstance(step, MusicPlaybackStep):
        unit = {"tempo": " %", "pitch": " Halbtöne", "pan": "", "priority": "", "branch_hook": ""}[step.operation]
        return f"{MUSIC_PLAYBACK_ACTIONS[step.operation]}: {step.music_id} · {step.value}{unit}"
    if isinstance(step, MusicPartStep):
        level = f" · {step.percent} %" if step.percent is not None else ""
        return f"{MUSIC_PART_ACTIONS[step.operation]}: {part_label(step.music_id, step.channel)}{level}"
    if isinstance(step, AssignMusicGroupStep):
        return f"{ASSIGN_MUSIC_GROUP}: {step.music_id}"
    if isinstance(step, SetMusicGroupLevelStep):
        return f"{SET_MUSIC_GROUP_LEVEL}: {step.percent} %"
    if isinstance(step, SetMusicGroupCapacityStep):
        return f"{SET_MUSIC_GROUP_CAPACITY}: {step.capacity or 8}"
    if isinstance(step, SetMasterMusicLevelStep):
        return f"{MASTER_MUSIC_LEVEL_SET}: {step.value}"
    if isinstance(step, SampleMusicStatusStep):
        return f"{MUSIC_STATUS_VALUE_KIND}: {step.music_id} → {step.name}"
    if isinstance(step, MusicCueStep):
        label = "Musik starten" if step.operation == "start" else "Musik stoppen"
        if step.operation == "stop" and step.music_id is None:
            return "Musik und Spieltöne stoppen"
        return f"{label}: {step.music_id}" if step.music_id is not None else label
    if isinstance(step, MusicPositionStep):
        label = f"{MUSIC_POSITION_LABELS[step.operation]} {step.beat}"
        return f"{label}: {step.music_id}" if step.music_id is not None else label
    if isinstance(step, MusicLoopStep):
        return f"Musikphrase: Schlag {step.first_beat} bis vor {step.after_beat}, {step.repetitions} Wiederholungen"
    if isinstance(step, ClearMusicLoopStep):
        return MUSIC_LOOP_CLEAR_KIND
    if isinstance(step, MusicLevelStep):
        label = f"Musiklautstärke auf {step.percent} % ({step.centiseconds / 100:g} s)"
        return f"{label}: {step.music_id}" if step.music_id is not None else label
    if isinstance(step, SoundEffectStep):
        return f"Sound {step.sound_id}: {SOUND_EFFECT_LABELS[step.operation].removeprefix('Sound').lstrip(' -')}"
    if isinstance(step, VerbSnapshotStep):
        return f"{VERB_SNAPSHOT_LABELS[step.operation]} {step.bank}: " + ", ".join(SCREEN_VERBS.get(v, v) for v in step.verbs)
    if isinstance(step, RoomActionImageStep):
        name = (verb_labels or {}).get(step.verb, step.verb)
        return (f"{ACTION_ROOM_IMAGE_KIND}: {step.object_id} → {name}" if step.object_id is not None
                else f"{RESTORE_ACTION_LABEL_KIND}: {name}")
    if isinstance(step, ActionBarPositionStep):
        name = (verb_labels or {}).get(step.verb, step.verb)
        position = f" (X {step.x}, Y {step.y})" if step.operation == "move" else ""
        return f"{ACTION_BAR_POSITION_LABELS[step.operation]}: {name}{position}"
    if isinstance(step, ActionBarSlotStep):
        return f"{ACTION_BAR_SLOT_LABELS[step.operation]}: {(verb_labels or {}).get(step.verb, step.verb)}"
    if isinstance(step, CopyGlyphCodeStep):
        source = step.source
        key = source.identifier if source.row is None else f"grid:{source.identifier}"
        chosen = (list_labels or {}).get(key, source.identifier)
        suffix = "" if source.row is None else f" · Zeile {source.row}"
        return f"Textwert {step.name} aus {chosen}{suffix} übernehmen"
    if isinstance(step, SetCaptionValueStep):
        return f"{CAPTION_SET_KIND}: {step.name}"
    if isinstance(step, ClearCaptionValueStep):
        return f"{CAPTION_CLEAR_KIND}: {step.name}"
    if isinstance(step, ApplyCaptionValueStep):
        label = SCREEN_VERBS.get(step.verb, (verb_labels or {}).get(step.verb, step.verb))
        return f"{label} beschriften mit {step.name}"
    if isinstance(step, VerbPresentationStep):
        changes = ([f"Name: {step.label}"] if step.label is not None else [])
        if step.key is not None:
            changes.append(f"Taste: {key_for_form(step.key)}")
        if step.availability is not None:
            changes.append(VERB_AVAILABILITY_LABELS[step.availability])
        if step.background_index is not None:
            changes.append(f"Texthintergrund: Palettenplatz {step.background_index}")
        name = SCREEN_VERBS.get(step.verb, (verb_labels or {}).get(step.verb, step.verb))
        return f"Spielverb {name}: " + ", ".join(changes)
    if isinstance(step, CueTemporaryValue):
        label = next(name for name, operation in CUE_TEMPORARY_LABELS.items() if operation == step.operation)
        return f"{label}: {step.name} → {step.value}" if step.operation == "publish" else f"{label}: {step.name} ({step.value})"
    if isinstance(step, CueCases):
        values = ", ".join(str(case.value) for case in step.cases)
        return f"Nach {cue_operand_description(step.name)} verzweigen: {values + ' / ' if values else ''}Sonst"
    if isinstance(step, (BranchCue, ContinueCueIf)):
        condition = step.describe()
        return (f"Wenn {condition} · dann / sonst" if isinstance(step, BranchCue)
                else f"{CONTINUE_CUE_KIND} {condition}")
    if isinstance(step, CueRepeatAction):
        return step.label
    if isinstance(step, RoomNoticeStep):
        position = f" ({step.x}, {step.y})" if step.x is not None else ""
        if step.presentation in TEXT_DEFAULT_MODES:
            label = "Bildtextvorgabe" if step.presentation == "raster-layout" else "Gemeinsame Textvorgabe"
            return f"{label}{position}: " + ("zentriert" if step.alignment == "center" else "linksbündig")
        kind = {"notice": "Raummeldung", "raster": "Bildtext", "modal": "Bestätigung",
                "debug": "Testmarke"}[step.presentation]
        value = step.caption_name or step.value_name
        content = step.text if value is None else f"{step.text}[{value}]{step.suffix}"
        if step.parts:
            content = "".join(part.value if part.kind == "text" else f"[{part.value}]" for part in step.parts)
        response = f" → {step.response_name}" if step.response_name is not None else ""
        return f"{kind}{position}: {content}{response}" + (" · vorübergehend" if not step.imprint else "")
    if isinstance(step, VoiceLineStep):
        point = f" bei ({step.placement.x}, {step.placement.y})" if step.placement is not None else ""
        if step.thought:
            return f"Gedanke ({step.actor_id or 'Spielfigur'}{point}): {step.text}"
        native = (f"native Sprachzeile ({len(step.native_mouth_ticks)} Mundmarken)"
                  if step.native_mouth_ticks is not None else "Sprachzeile")
        return (f"{native} {step.sound_id or 'ohne VOC'} ({step.actor_id or 'Ego'}{point}): {step.text}"
                + (" [" + ", ".join(item.language for item in step.variants) + "]"
                   if step.variants else ""))
    if isinstance(step, ShuffleStateListStep):
        label = (list_labels or {}).get(step.list_id, step.list_id)
        return f"{label}: Plätze {step.first} bis {step.last} mischen"
    if isinstance(step, HeldKeySample):
        key = next((name for name, code in HELD_KEY_NAMES.items() if code == step.code), None)
        return f"{HELD_KEY_ACTION}: {key or 'Unbenannte Spieltaste'} → {step.name}"
    if isinstance(step, SetActorApproachWidthStep):
        return f"{step.actor_id} · Annäherungsbreite = {step.width}"
    if isinstance(step, SampleActorApproachWidthStep):
        return f"{step.actor_id} · Annäherungsbreite → {step.name}"
    if isinstance(step, ActorLocalReadStep):
        return f"{step.ref.actor} · Platz {step.ref.slot} → {step.name}"
    if isinstance(step, ActorLocalWriteStep):
        return f"{step.ref.actor} · Platz {step.ref.slot} = {step.value}"
    if isinstance(step, SampleGameStateStep):
        return f"Spielzustand {step.source} → {step.name}"
    if isinstance(step, SampleRoomBoxStep):
        label = next(name for name, query_kind in ROOM_BOX_ACTIONS.items() if query_kind is step.query.kind)
        point = f" ({step.query.point[0]}, {step.query.point[1]})" if step.query.point else ""
        box = f" · Laufbereich {step.query.box}" if step.query.box is not None else ""
        return label + point + box + f" → {step.name}"
    if isinstance(step, SampleActorAtPoint):
        actor = "beliebige Figur" if step.actor == ANY_ACTOR else step.actor
        return f"{ACTOR_AT_POINT_KIND}: {actor} ({step.x}, {step.y}) → {step.name}"
    if isinstance(step, SamplePlayfieldPixelStep):
        return f"Bildschirmfarbe bei ({step.x}, {step.y}) → {step.name}"
    if isinstance(step, SamplePaletteColorStep):
        return f"Passender Palettenplatz für #{bytes(step.rgb).hex()} → {step.name}"
    if isinstance(step, SampleActionPositionStep):
        title = SCREEN_VERBS.get(step.verb, (verb_labels or {}).get(step.verb, step.verb))
        return f"{title} · {ACTION_POSITION_AXES[step.axis][0]} → {step.name}"
    if isinstance(step, SampleScreenActionStep):
        return f"Spielaktion unter dem Mauszeiger → {step.name}"
    if isinstance(step, SampleCalendarValueStep):
        return f"{CALENDAR_PARTS[step.part][0]} der lokalen Spieluhr → {step.name}"
    if isinstance(step, SampleRoomPositionStep):
        if step.axis == "direction":
            return f"Objektausrichtung von {step.subject} in {step.name} speichern"
        measure = OBJECT_IMAGE_MEASURES[step.axis] if step.subject_kind == "object-image" else f"{step.axis.upper()}-Position"
        return f"{measure} von {step.subject} in {step.name} speichern"
    if isinstance(step, CalculateWithNamedFormula):
        return f"{NAMED_CALCULATION_KIND} → {step.target}"
    if isinstance(step, CalculateGameValueStep):
        left, right, result = (cue_operand_description(v) for v in (step.left, step.right, step.name))
        return f"{CALCULATE_GAME_VALUE_KIND}: {left} {step.operator} {right} → {result}"
    if isinstance(step, MeasureGameValueGapStep):
        if step.point is not None:
            return f"Abstand: ({step.left}, {step.right}) zu ({step.point[0]}, {step.point[1]}) → {step.name}"
        return f"{GAME_VALUE_GAP_KIND}: {step.left} / {step.right} → {step.name}"
    if isinstance(step, SelectGameValueStep):
        return f"{CHOICE_GAME_VALUE_KIND}: {step.index} → {step.name}"
    if isinstance(step, SetGameVariableStep):
        if is_puzzle_flag(step.name):
            return f"Spielmarke {puzzle_flag_label(step.name)} {'setzen' if step.value else 'zurücksetzen'}"
        from .scumm_state_lists import state_cell_label
        value = state_cell_label(step.name, list_labels) or f"Spielvariable {step.name}"
        if isinstance(step.value, str):
            source = state_cell_label(step.value, list_labels) or f"Spielvariable {step.value}"
            timing = " vom Ablaufstart" if step.capture_at_cue_start else ""
            return f"{value}: Wert aus {source}{timing} übernehmen"
        if step.random_upper is not None:
            return f"{value}: Zufallswert von {step.value} bis {step.random_upper}"
        return (f"{value}: Änderung {step.value:+d}" if step.relative
                else f"{value} = {step.value}")
    if isinstance(step, ObjectClassStep):
        return f"Objekt {step.hotspot_id}: Klasse {step.class_id} {'setzen' if step.enabled else 'entfernen'}"
    if isinstance(step, RemovePlacedPropStep):
        return f"{REMOVE_PLACED_PROP_KIND}: {step.target}"
    if isinstance(step, StampRoomObjectStep):
        position = "am aktuellen Ort" if step.position is None else f"bei {step.position}"
        return f"{STAMP_ROOM_OBJECT}: {step.hotspot_id}, Bild {step.rendered_state} {position}"
    if isinstance(step, MoveObjectStep):
        return f"Objekt {step.hotspot_id}: zu ({step.x}, {step.y}) setzen (Bildzustand 1)"
    if isinstance(step, RenameActorStep):
        return f"Figur {step.actor_id}: Name „{step.name}“"
    if isinstance(step, RenameObjectStep):
        return f"Objekt {step.hotspot_id}: Name „{step.name}“"
    return f"Objekt {step.hotspot_id}: Zustand {step.state}"


def object_rename_target_choices(document: GameDocument, room_name: str) -> tuple[tuple[str, str], ...]:
    """Show authors their room labels while keeping every target distinct."""
    room = next((room for room in document.rooms if room.name == room_name), None)
    if room is None:
        return ()
    objects = [(obj.label.strip() or obj.id, obj.id) for obj in room.hotspots]
    counts = Counter(label for label, _ in objects)
    used = {label for label, count in counts.items() if count == 1}
    choices = []
    for label, object_id in objects:
        if counts[label] > 1:
            label = f"{label} ({object_id})"
            while label in used:
                label = f"{label} ({object_id})"
            used.add(label)
        choices.append((label, object_id))
    return tuple(choices)


def project_choices(raw: str, room_name: str | None = None) -> tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]:
    document = parse_document(raw)
    rooms = tuple(room.name for room in document.rooms)
    room = next((room for room in document.rooms if room.name == room_name), document.rooms[0])
    objects = tuple(hotspot.id for hotspot in room.hotspots)
    actors = tuple(actor.id for actor in document.actors if actor.room == room.name)
    return rooms, objects, actors


def actor_animations(raw: str, actor_id: str | None, *, movement_role=False) -> tuple[str, ...]:
    document = parse_document(raw)
    actor = next((actor for actor in document.actors if actor.id == actor_id), None)
    if actor is None:
        return ()
    costume = next(costume for costume in document.costumes if costume.name == actor.costume)
    if movement_role:
        return tuple(animation.name for animation in movement_animation_choices(costume))
    return tuple(animation.name for animation in costume.animations
                 if animation.index is not None
                 and actor.direction in {direction.direction for direction in animation.directions})



def actor_palette_form_summary(raw, room_name, actor_id, costume_slot, room_slot):
    document = parse_document(raw)
    room = next((r for r in document.rooms if r.name == room_name), None)
    actor = next((a for a in document.actors if a.id == actor_id), None)
    if room is None or actor is None:
        return "Wähle zuerst den Raum und einen Actor."
    costume = next(c for c in document.costumes if c.name == actor.costume)
    used = sorted({slot for frame in costume.frames for slot in frame.pixels} - {0})
    colors = {slot: costume.palette[costume.palette_first + slot] for slot in used}

    def hex_color(rgb):
        return "#" + "".join(f"{channel:02X}" for channel in rgb)

    if costume_slot not in colors:
        if not used:
            return "Dieses Kostüm enthält keine sichtbare Farbe."
        available = ", ".join(f"{slot} ({hex_color(colors[slot])})" for slot in used)
        return f"Benutzte Kostümplätze: {available}."
    rgb = colors[costume_slot]
    original = f"Kostümplatz {int(costume_slot)} ({hex_color(rgb)})"
    aliases = [str(slot) for slot, color in colors.items() if slot != costume_slot and color == rgb]
    if room_slot == -1:
        target = "Originalfarbe wiederherstellen"
    elif room_slot == CLASSIC_ACTOR_SHADOW_COLOR:
        target = "nativer Schatten (13), nicht die RGB-Farbe des Raumplatzes"
    elif type(room_slot) in (int, float) and isfinite(room_slot) and room_slot == int(room_slot) \
            and 0 <= room_slot < min(255, len(room.palette)):
        target = f"Raumplatz {int(room_slot)} ({hex_color(room.palette[int(room_slot)])} in der Grundpalette)"
    else:
        target = "Wähle einen vorhandenen Raumplatz oder −1 zum Wiederherstellen."
    note = f" Gleiche Farbplätze ändern sich mit: {', '.join(aliases)}." if aliases else ""
    return f"{original} → {target.rstrip('.')}.{note}"

def palette_action_from_form(kind, amount, x, y, value):
    def integer(number, label):
        if type(number) is int:
            return number
        if type(number) is float and number.is_integer():
            return int(number)
        raise ValueError(f"{label} muss eine ganze Zahl sein.")

    if kind == ROOM_COLOR_KIND:
        if not isinstance(value, str) or not re.fullmatch(r"#?[0-9a-fA-F]{6}", value.strip()):
            raise ValueError("Raumfarbe als Hexwert eingeben, z. B. #c81efa.")
        return RoomColor(integer(amount, "Palettenplatz"), *bytes.fromhex(value.strip().lstrip("#")))
    if kind in ROOM_PALETTE_TRANSFER_LABELS.values():
        operation = next(key for key, label in ROOM_PALETTE_TRANSFER_LABELS.items() if label == kind)
        return RoomPaletteTransfer(operation, integer(x, "Quellplatz"), integer(y, "Zielplatz"))
    if kind == ROOM_BRIGHTNESS_KIND:
        factors = (integer(amount, "Lichtfaktor"),) * 3
    elif kind == ROOM_TINT_KIND:
        if not isinstance(value, str) or not re.fullmatch(r"[0-9]+\s*,\s*[0-9]+\s*,\s*[0-9]+", value.strip()):
            raise ValueError("Drei ganze Rot-, Grün- und Blaufaktoren eingeben, z. B. 128, 64, 255.")
        factors = tuple(int(part) for part in value.split(","))
    else:
        raise ValueError("Unbekannte Aktion für die Raumpalette.")
    return RoomLight(integer(x, "Erster Palettenplatz"), integer(y, "Letzter Palettenplatz"), *factors)


def render_room_palette_action_preview(raw, room_name, kind, amount, x, y, value):
    """Compare background pixels on the original palette, without saving a change."""
    from PIL import Image

    action = palette_action_from_form(kind, amount, x, y, value)
    room = next((item for item in parse_document(raw).rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen.")
    art = Image.frombytes("P", (room.geometry.room_width, room.geometry.room_height), room.pixels)
    art.putpalette([channel for rgb in room.palette for channel in rgb])
    before = art.convert("RGB")
    changed = apply_palette_action(room.palette, room.palette, action)
    art.putpalette([channel for rgb in changed for channel in rgb])
    return before, art.convert("RGB")


def _build_step(kind: str, actor_id: str | None, animation: str | None,
                target_id: str | None, amount: int | float | None,
                x: int | float | None, y: int | float | None,
                direction: str | None, subtitle: str | tuple | None = None, *, rectangle_corner=None, snapshot_verbs=None,
                overlay_path=None, previous_overlay=None, capture_hotspot=None, raster_imprint=True, text_right=None,
                shadow_source=SHADOW_SOURCE_UNCHANGED):
    if kind in VERB_SNAPSHOT_LABELS.values():
        if type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
            raise ValueError("Ein Menüsatz braucht eine ganze Nummer von 1 bis 255.")
        operation = next(op for op, label in VERB_SNAPSHOT_LABELS.items() if label == kind)
        return VerbSnapshotStep(operation, tuple(snapshot_verbs or ()), int(amount))
    if kind == SCREEN_OVERLAY_KIND:
        if any(type(n) not in (int, float) or not isfinite(n) or int(n) != n for n in (x, y, amount)):
            raise ValueError("Bildposition und Anzeigedauer benötigen ganze Zahlen.")
        x, y, seconds = map(int, (x, y, amount))
        if overlay_path:
            return import_screen_overlay(overlay_path, x, y, seconds)
        if isinstance(previous_overlay, ScreenOverlayStep):
            return replace(previous_overlay, x=x, y=y, seconds=seconds)
        raise ValueError("Bitte ein PNG-Bild zum Einblenden wählen.")
    if kind == OBJECT_IMAGE_CURSOR:
        values = (0 if x is None else x, 0 if y is None else y, 255 if amount is None else amount)
        if any(type(n) not in (int, float) or not isfinite(n) or int(n) != n for n in values):
            raise ValueError("Klickpunkt und Transparenzfarbe müssen ganze Zahlen sein.")
        return ObjectImageCursorStep(target_id, *map(int, values))
    if kind == RESTORE_PROJECT_CURSOR:
        return RestoreProjectCursorStep()
    if kind == CAPTURE_PLAYFIELD_CURSOR:
        corners = (x, y, *(rectangle_corner or (None, None)))
        hotspot = (0, 0) if capture_hotspot is None else capture_hotspot
        color = 255 if amount is None else amount
        if any(type(n) not in (int, float) or not isfinite(n) or int(n) != n
               for n in (*corners, *hotspot, color)):
            raise ValueError("Für Bildecken, Klickpunkt und Transparenzfarbe ganze Zahlen eingeben.")
        return PlayfieldCursorStep(tuple(map(int, corners[:2])), tuple(map(int, corners[2:])),
                                   tuple(map(int, hotspot)), int(color))
    if kind in (DRAW_SCREEN_RECTANGLE_KIND, RESTORE_SCREEN_RECTANGLE_KIND):
        corners = (x, y, *(rectangle_corner or (None, None)))
        if any(type(value) not in (int, float) or not isfinite(value) or int(value) != value
               for value in corners):
            raise ValueError("Für beide Bildecken ganze Koordinaten eingeben.")
        if kind == RESTORE_SCREEN_RECTANGLE_KIND:
            return DrawScreenRectangleStep(tuple(map(int, corners[:2])), tuple(map(int, corners[2:])), None)
        if type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
            raise ValueError("Einen ganzen Farbindex eingeben.")
        return DrawScreenRectangleStep(tuple(map(int, corners[:2])), tuple(map(int, corners[2:])), int(amount))
    if kind in ROOM_CUE_KINDS:
        if not isinstance(target_id, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", target_id):
            raise ValueError("Wähle einen Hintergrundablauf in diesem Raum.")
        operation = next(key for key, name in ROOM_CUE_NAMES.items() if name == kind)
        if operation == "wait":
            if type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
                raise ValueError("Die maximale Wartezeit braucht ganze Sekunden.")
            step = RoomCueStep(target_id, operation, int(amount))
        else:
            step = RoomCueStep(target_id, operation)
    elif kind in MOVEMENT_ANIMATION_KINDS:
        step = ActorMovementAnimationStep(actor_id, animation, MOVEMENT_ANIMATION_KINDS[kind])
    elif kind == STOP_ROOM_OBJECT_KIND:
        step = StopRoomObjectStep(target_id)
    elif kind == START_ROOM_OBJECT_KIND:
        if not isinstance(target_id, str) or ":" not in target_id:
            raise ValueError("Bitte eine vorhandene Objektaktion wählen.")
        step = StartRoomObjectStep(*target_id.split(":", 1))
    elif kind == "Actor animieren":
        step = AnimateActorStep(actor_id, animation)
    elif kind in (ROOM_PALETTE_SWITCH_KIND, ROOM_PALETTE_TRANSITION_KIND):
        if not isinstance(target_id, str) or not target_id.startswith("palette:"):
            raise ValueError("Einen Palettensatz oder die Grundpalette als Ziel auswählen.")
        name = target_id[8:] or None
        if kind == ROOM_PALETTE_TRANSITION_KIND:
            if any(type(value) not in (int, float) or not isfinite(value) or int(value) != value for value in (x, y)):
                raise ValueError("Ersten und letzten Farbplatz als ganze Zahlen eingeben.")
            step = RoomPaletteTransition(name, int(x), int(y), palette_transition_frames(amount))
        else:
            step = RoomPaletteSwitch(name)
    elif kind == ROOM_CYCLE_SPEED_KIND:
        if not isinstance(target_id, str) or not target_id.startswith("cycle:"):
            raise ValueError("Vorhandenen Farbzyklus als Ziel auswählen.")
        if type(amount) is not int and (type(amount) is not float or not amount.is_integer()):
            raise ValueError("Die native Zyklusgeschwindigkeit braucht eine ganze Zahl.")
        step = RoomCycleSpeed(target_id[6:], int(amount))
    elif kind == ROOM_SHADOW_KIND:
        if not isinstance(subtitle, str) or not re.fullmatch(r"[0-9]+\s*,\s*[0-9]+\s*,\s*[0-9]+", subtitle.strip()):
            raise ValueError("Drei ganze Schattenfaktoren eingeben, z. B. 128, 128, 128.")
        if any(type(n) not in (int, float) or not isfinite(n) or int(n) != n for n in (x, y)):
            raise ValueError("Bitte den ersten und letzten Palettenplatz wählen.")
        if shadow_source is SHADOW_SOURCE_UNCHANGED:
            shadow_source = previous_overlay.source_window if isinstance(previous_overlay, RoomShadowStep) else None
        step = RoomShadowStep(*(int(part) for part in subtitle.split(",")), int(x), int(y), shadow_source)
    elif kind in ROOM_PALETTE_ACTION_KINDS:
        step = palette_action_from_form(kind, amount, x, y, subtitle)
    elif kind == SHUFFLE_STATE_LIST_KIND:
        if not isinstance(target_id, str) or not target_id:
            raise ValueError("Wähle eine Werteliste zum Mischen.")
        if any(type(n) not in (int, float) or not isfinite(n) or int(n) != n for n in (amount, x)):
            raise ValueError("Ganze Listenplätze von Anfang bis Ende wählen.")
        step = ShuffleStateListStep(target_id, int(amount), int(x))
    elif kind in SAVED_ACTOR_POSITION_KINDS:
        if not all(isinstance(value, str) and value.startswith("var:") for value in (target_id, animation)):
            raise ValueError("Für die gespeicherte Position einen X- und Y-Spielwert wählen.")
        step = SavedActorPositionStep(actor_id, target_id[4:], animation[4:],
                                      walk=kind == WALK_TO_SAVED_POSITION_KIND)
    elif kind == STOP_ALL_MUSIC_KIND:
        step = StopAllMusicStep()
    elif kind == STOP_OTHER_SCRIPTS_KIND:
        step = StopOtherScriptsStep()
    elif kind == CLEAR_MUSIC_QUEUE_KIND:
        step = ClearMusicQueueStep()
    elif kind == QUEUE_MUSIC_KIND:
        if type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
            raise ValueError("Bitte einen ganzen Schlag wählen.")
        step = QueueMusicStartStep(actor_id, target_id, int(amount))
    elif kind == MUSIC_QUEUE_VALUE_KIND:
        query = next((key for key, (label, _) in MUSIC_QUEUE_QUERIES.items() if label == actor_id), None)
        if query is None or not isinstance(target_id, str) or not target_id.startswith("var:"):
            raise ValueError("Bitte eine Abfrage zur Musikvormerkung und einen Zielwert wählen.")
        step = SampleMusicQueueStep(target_id[4:], query)
    elif kind == MASTER_MUSIC_LEVEL_READ:
        if not isinstance(target_id, str) or not target_id.startswith("var:"):
            raise ValueError("Bitte einen Spielwert zum Speichern des Musik-Gesamtpegels wählen.")
        step = ReadMasterMusicLevelStep(target_id[4:])
    elif kind in MUSIC_PLAYBACK_ACTIONS.values():
        if type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
            raise ValueError("Bitte einen ganzen Wert eingeben.")
        operation = next(key for key, label in MUSIC_PLAYBACK_ACTIONS.items() if label == kind)
        step = MusicPlaybackStep(target_id, operation, int(amount))
    elif kind in MUSIC_PART_ACTIONS.values():
        channel, sep, music = (target_id or "").partition(":")
        if not sep or channel not in {str(n) for n in range(16)} or not music:
            raise ValueError("Bitte einen vorhandenen MIDI-Kanal wählen.")
        operation = next(key for key, label in MUSIC_PART_ACTIONS.items() if label == kind)
        if operation == "level":
            if type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
                raise ValueError("Bitte die Lautstärke als ganze Prozentzahl eingeben.")
            amount = int(amount)
        else:
            amount = None
        step = MusicPartStep(music, int(channel), operation, amount)
    elif kind in MUSIC_GROUP_ACTIONS:
        group = target_group(target_id)
        if kind == ASSIGN_MUSIC_GROUP:
            if not actor_id:
                raise ValueError("Bitte ein vorhandenes MIDI-Musikstück wählen.")
            step = AssignMusicGroupStep(group, actor_id)
        elif type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
            raise ValueError("Bitte eine ganze Zahl eingeben.")
        elif kind == SET_MUSIC_GROUP_LEVEL:
            step = SetMusicGroupLevelStep(group, int(amount))
        else:
            step = SetMusicGroupCapacityStep(group, int(amount))
    elif kind == MASTER_MUSIC_LEVEL_SET:
        if isinstance(target_id, str) and target_id.startswith("var:"):
            step = SetMasterMusicLevelStep(target_id[4:])
        elif target_id == "fixed" and type(amount) in (int, float) and isfinite(amount) and int(amount) == amount:
            step = SetMasterMusicLevelStep(int(amount))
        else:
            raise ValueError("Bitte einen festen Pegel zwischen 0 und 127 oder einen vorhandenen Spielwert wählen.")
    elif kind == MUSIC_STATUS_VALUE_KIND:
        if not actor_id:
            raise ValueError("Bitte ein vorhandenes Musikstück wählen.")
        if not target_id or not target_id.startswith("var:"):
            raise ValueError("Bitte einen Spielwert zum Speichern des Musikstatus wählen.")
        step = SampleMusicStatusStep(target_id[4:], actor_id)
    elif kind == HELD_KEY_ACTION:
        if not isinstance(target_id, str) or not target_id.startswith("var:"):
            raise ValueError("Bitte einen Ziel-Spielwert wählen.")
        if not isinstance(actor_id, str) or actor_id not in HELD_KEY_NAMES:
            raise ValueError("Bitte eine benannte Spieltaste wählen.")
        step = HeldKeySample(target_id[4:], HELD_KEY_NAMES[actor_id])
    elif kind == ACTOR_APPROACH_WIDTH_SET:
        if type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
            raise ValueError("Bitte eine ganze Annäherungsbreite eingeben.")
        step = SetActorApproachWidthStep(actor_id, int(amount))
    elif kind == ACTOR_APPROACH_WIDTH_READ:
        if not isinstance(target_id, str) or not target_id.startswith("var:"):
            raise ValueError("Bitte einen Ziel-Spielwert wählen.")
        step = SampleActorApproachWidthStep(actor_id, target_id[4:])
    elif kind in (ACTOR_VALUE_READ_KIND, ACTOR_VALUE_SET_KIND):
        if type(x) not in (int, float) or not isfinite(x) or int(x) != x:
            raise ValueError("Bitte einen ganzen Figurenplatz wählen.")
        ref = ActorLocalValue(actor_id, int(x))
        if kind == ACTOR_VALUE_READ_KIND:
            if not isinstance(target_id, str) or not target_id.startswith("var:"):
                raise ValueError("Bitte einen Ziel-Spielwert wählen.")
            step = ActorLocalReadStep(ref, target_id[4:])
        else:
            if type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
                raise ValueError("Bitte einen ganzzahligen Figurenwert eingeben.")
            step = ActorLocalWriteStep(ref, int(amount))
    elif kind == GAME_STATE_VALUE_KIND:
        if not isinstance(target_id, str) or not target_id.startswith("var:"):
            raise ValueError("Bitte einen Ziel-Spielwert wählen.")
        step = SampleGameStateStep(target_id[4:], actor_id)
    elif kind in ROOM_BOX_ACTIONS:
        if not isinstance(target_id, str) or not target_id.startswith("var:"):
            raise ValueError("Bitte einen Ziel-Spielwert wählen.")
        mode = ROOM_BOX_ACTIONS[kind]
        point = None
        if mode is not RoomBoxQueryKind.ATTRIBUTES:
            if any(type(n) not in (int, float) or not isfinite(n) or int(n) != n for n in (x, y)):
                raise ValueError("Bitte zwei ganze Raumkoordinaten eingeben.")
            point = (int(x), int(y))
        step = SampleRoomBoxStep(target_id[4:], RoomBoxQuery(mode, point, actor_id))
    elif kind == ACTOR_AT_POINT_KIND:
        if not isinstance(target_id, str) or not target_id.startswith("var:"):
            raise ValueError("Bitte einen Ziel-Spielwert wählen.")
        if any(type(n) not in (int, float) or not isfinite(n) or int(n) != n for n in (x, y)):
            raise ValueError("Bitte zwei ganze Raumkoordinaten eingeben.")
        step = SampleActorAtPoint(target_id[4:], int(x), int(y), actor_id or ANY_ACTOR)
    elif kind == PLAYFIELD_PIXEL_VALUE:
        if not isinstance(target_id, str) or not target_id.startswith("var:"):
            raise ValueError("Bitte einen Ziel-Spielwert wählen.")
        if any(type(n) not in (int, float) or not isfinite(n) or int(n) != n for n in (x, y)):
            raise ValueError("Bitte für den Bildpunkt ganze Pixelkoordinaten eingeben.")
        step = SamplePlayfieldPixelStep(target_id[4:], int(x), int(y))
    elif kind == PALETTE_LOOKUP_KIND:
        if not isinstance(target_id, str) or not target_id.startswith("var:"):
            raise ValueError("Bitte einen Ziel-Spielwert wählen.")
        try:
            rgb = tuple(bytes.fromhex((subtitle or "").removeprefix("#")))
        except ValueError as error:
            raise ValueError("Bitte eine gültige Suchfarbe wählen.") from error
        step = SamplePaletteColorStep(target_id[4:], rgb)
    elif kind == ACTION_POSITION_KIND:
        if not isinstance(actor_id, str) or ":" not in actor_id:
            raise ValueError("Bitte eine Spielaktion und deren Koordinate wählen.")
        if not isinstance(target_id, str) or not target_id.startswith("var:"):
            raise ValueError("Bitte einen Ziel-Spielwert wählen.")
        verb, axis = actor_id.split(":", 1)
        step = SampleActionPositionStep(target_id[4:], verb, axis)
    elif kind == SCREEN_ACTION_VALUE_KIND:
        if not isinstance(target_id, str) or not target_id.startswith("var:"):
            raise ValueError("Bitte einen Ziel-Spielwert wählen.")
        step = SampleScreenActionStep(target_id[4:])
    elif kind == CALENDAR_VALUE_KIND:
        if not isinstance(target_id, str) or not target_id.startswith("var:"):
            raise ValueError("Bitte einen Ziel-Spielwert wählen.")
        step = SampleCalendarValueStep(target_id[4:], actor_id)
    elif kind == OBJECT_DIRECTION_VALUE_KIND:
        if not (isinstance(actor_id, str) and isinstance(target_id, str) and target_id.startswith("var:")):
            raise ValueError("Raumobjekt und Zielwert auswählen.")
        step = SampleRoomPositionStep(target_id[4:], "object", "direction", actor_id)
    elif kind == ROOM_POSITION_VALUE_KIND:
        if not (isinstance(actor_id, str) and actor_id.count(":") == 2
                and isinstance(target_id, str) and target_id.startswith("var:")):
            raise ValueError("Quellposition und Zielwert auswählen.")
        step = SampleRoomPositionStep(target_id[4:], *actor_id.split(":"))
    elif kind == NAMED_CALCULATION_KIND:
        if not isinstance(target_id, str) or not target_id.startswith("var:"):
            raise ValueError("Bitte einen Ziel-Spielwert wählen.")
        step = CalculateWithNamedFormula(actor_id, target_id[4:], tuple(subtitle or ()))
    elif kind == CALCULATE_GAME_VALUE_KIND:
        step = calculation_from_form(target_id, actor_id, subtitle, animation)
    elif kind in (GAME_VALUE_GAP_KIND, ROOM_POINT_DISTANCE_KIND):
        keys = (target_id, actor_id, animation)
        if not all(isinstance(item, str) and item.startswith("var:") for item in keys):
            raise ValueError("Beide Spielwerte und den Zielwert auswählen.")
        point = None
        if kind == ROOM_POINT_DISTANCE_KIND:
            if any(type(v) not in (int, float) or not isfinite(v) or v != int(v) for v in (x, y)):
                raise ValueError("Für den festen Raumpunkt ganze X- und Y-Koordinaten wählen.")
            point = (int(x), int(y))
        step = MeasureGameValueGapStep(*(key[4:] for key in keys), point)
    elif kind == CHOICE_GAME_VALUE_KIND:
        if not all(isinstance(item, str) and item.startswith("var:") for item in (actor_id, target_id)):
            raise ValueError("Auswahl und Zielwert wählen.")
        from .scumm_membership import membership_text, membership_values
        try:
            values = membership_values(subtitle) if isinstance(subtitle, tuple) else membership_text(subtitle or "")
        except ValueError as exc:
            raise ValueError(f"Werte für die Auswahl: {exc}") from exc
        if amount is not None and not (isinstance(amount, str) and amount.startswith("var:")):
            if type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
                raise ValueError("Der Ersatzwert benötigt eine ganze Zahl oder einen Spielwert.")
            amount = int(amount)
        step = SelectGameValueStep(target_id[4:], actor_id[4:], values, amount)
    elif kind in (COPY_GAME_VALUE_KIND, CAPTURE_CUE_VALUE_KIND):
        if not all(isinstance(item, str) and item.startswith("var:") for item in (actor_id, target_id)):
            raise ValueError("Quell- und Zielwert zum Übernehmen wählen.")
        step = SetGameVariableStep(target_id[4:], actor_id[4:], capture_at_cue_start=kind == CAPTURE_CUE_VALUE_KIND)
    elif kind in PUZZLE_FLAG_ACTIONS:
        if not isinstance(target_id, str) or not target_id.strip():
            raise ValueError("Bitte eine Spielmarke wählen oder benennen.")
        step = SetGameVariableStep(puzzle_flag_reference(target_id), int(kind == PUZZLE_FLAG_SET))
    elif kind in ("Spielvariable setzen", "Spielvariable ändern", "Spielvariable zufällig setzen"):
        if not isinstance(target_id, str) or not target_id.startswith("var:"):
            raise ValueError("Variable als var:Name im Zielfeld eingeben")
        if type(amount) not in (int, float) or int(amount) != amount:
            raise ValueError("Variablenwert muss ganzzahlig sein")
        if kind == "Spielvariable zufällig setzen":
            if type(x) not in (int, float) or not isfinite(x) or int(x) != x:
                raise ValueError("Der größte Zufallswert muss ganzzahlig sein.")
            step = SetGameVariableStep(target_id[4:], int(amount), random_upper=int(x))
        else:
            step = SetGameVariableStep(target_id[4:], int(amount), kind == "Spielvariable ändern")
    elif kind in ("Objektklasse setzen", "Objektklasse entfernen", "Objekt anklickbar", "Objekt unanklickbar"):
        if kind in ("Objekt anklickbar", "Objekt unanklickbar"):
            step = ObjectClassStep(target_id, 32, kind == "Objekt unanklickbar")
        else:
            if type(amount) not in (int, float) or int(amount) != amount:
                raise ValueError("Objektklasse muss eine ganze Zahl sein")
            step = ObjectClassStep(target_id, int(amount), kind == "Objektklasse setzen")
    elif kind == ACTOR_RENAME_KIND:
        step = RenameActorStep(actor_id, subtitle)
    elif kind == "Objekt umbenennen":
        step = RenameObjectStep(target_id, subtitle)
    elif kind == REMOVE_PLACED_PROP_KIND:
        step = RemovePlacedPropStep(target_id)
    elif kind == STAMP_ROOM_OBJECT:
        values = (amount,) if x is None and y is None else (amount, x, y)
        if any(type(n) not in (int, float) or not isfinite(n) or int(n) != n for n in values):
            raise ValueError("Bitte einen ganzen Bildzustand und entweder beide oder keine Koordinaten eingeben.")
        step = StampRoomObjectStep(target_id, int(amount), None if len(values) == 1 else (int(x), int(y)))
    elif kind == "Objekt versetzen":
        if any(type(value) not in (int, float) or int(value) != value for value in (x, y)):
            raise ValueError("Objektposition benötigt ganzzahlige X/Y-Pixelwerte")
        step = MoveObjectStep(target_id, int(x), int(y))
    elif kind == "Objektzustand setzen":
        if amount is None or type(amount) not in (int, float) or int(amount) != amount:
            raise ValueError("Objektzustand muss eine ganze Zahl sein")
        step = ObjectStateStep(target_id, int(amount))
    elif kind == "Gegenstand aufnehmen":
        step = PickupObjectStep(target_id)
    elif kind in INVENTORY_HANDOFF_KINDS:
        step = InventoryHandoffStep(target_id, actor_id, kind == INVENTORY_GIVE_KIND)
    elif kind == "Inventar kombinieren":
        step = CombineInventoryStep(target_id)
    elif kind == REMAP_SHARED_ROOM_ROUTE_KIND:
        step = RemapSharedRoomRouteStep(actor_id, target_id)
    elif kind == "Raum wechseln":
        step = ChangeRoomStep(target_id)
    elif kind == ROOM_PRELOAD_KIND:
        step = RoomPreloadStep(target_id)
    elif kind in ROOM_PROTECTION_LABELS.values():
        operation = next(op for op, label in ROOM_PROTECTION_LABELS.items() if label == kind)
        step = RoomProtectionStep(target_id, operation)
    elif kind == ROOM_EVICTION_HINT_KIND:
        step = RoomEvictionHintStep(target_id)
    elif kind == AUTHORED_PLAYER_COMMAND_KIND:
        step = AuthoredPlayerCommand(actor_id, target_id)
    elif kind == DIALOGUE_WAIT_KIND:
        raise ValueError("Auf Dialog wartet nur ein Schritt im laufenden Hintergrundablauf.")
    elif kind in (label for label, _ in QUEUED_GAME_ACTIONS.values()):
        step = QueuedGameActionStep(next(op for op, (label, _) in QUEUED_GAME_ACTIONS.items() if label == kind))
    elif kind == TEXT_CHARSET_COLORS_KIND:
        step = TextCharsetColorsStep.from_text(subtitle)
    elif kind == TEXT_CHARSET_RELEASE_KIND:
        step = TextCharsetStep("alternate", "release")
    elif kind == TEXT_CHARSET_PRELOAD_KIND:
        step = TextCharsetStep("alternate", "preload")
    elif kind in TEXT_CHARSET_LABELS.values():
        step = TextCharsetStep(next(choice for choice, label in TEXT_CHARSET_LABELS.items() if label == kind))
    elif kind in GAMEPLAY_CONTROL_LABELS.values():
        step = GameplayControlStep(next(op for op, label in GAMEPLAY_CONTROL_LABELS.items() if label == kind))
    elif kind in PLAY_MENU_KINDS:
        step = PauseGameStep() if kind == PAUSE_GAME_KIND else RestartGameStep()
    elif kind in CHECKPOINT_LABELS.values():
        if type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
            raise ValueError("Zwischenstand benötigt eine ganze Nummer von 0 bis 255.")
        step = ScriptedCheckpointStep(next(op for op, label in CHECKPOINT_LABELS.items() if label == kind),
                                      int(amount))
    elif kind == "Spiel beenden":
        step = EndGameStep()
    elif kind in ("Bild einblenden", "Bild ausblenden"):
        if type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
            raise ValueError("Der Ein-/Ausblendeffekt benötigt eine ganze native Effekt-Nummer")
        step = ScreenFadeStep("in" if kind == "Bild einblenden" else "out", int(amount))
    elif kind == "Raumwechsel-Effekte einstellen":
        if any(type(value) not in (int, float) or not isfinite(value) or int(value) != value
               for value in (x, y)):
            raise ValueError("Ein- und Ausblendeffekt des Raumwechsels müssen ganze Zahlen sein")
        step = ScreenTransitionStep(int(x), int(y))
    elif kind in ("Bildschirmwackeln starten", "Bildschirmwackeln stoppen"):
        step = ScreenShakeStep("start" if kind == "Bildschirmwackeln starten" else "stop")
    elif kind == "Musik starten":
        step = MusicCueStep("start", target_id)
    elif kind == "Musik stoppen":
        step = MusicCueStep("stop", target_id)
    elif kind == MUSIC_LEVEL_KIND:
        from decimal import Decimal
        if type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
            raise ValueError("Musiklautstärke als ganze Prozentzahl angeben.")
        if type(x) not in (int, float) or not isfinite(x):
            raise ValueError("Überblendzeit in Sekunden angeben (0 = sofort).")
        centiseconds = Decimal(str(x)) * 100
        if centiseconds != int(centiseconds):
            raise ValueError("Überblendzeit in Sekunden mit höchstens zwei Nachkommastellen angeben.")
        step = MusicLevelStep(int(amount), int(centiseconds), target_id)
    elif kind == MUSIC_LOOP_KIND:
        if any(type(value) not in (int, float) or not isfinite(value) or int(value) != value
               for value in (amount, x, y)):
            raise ValueError("Musikphrase benötigt ganze Schläge und eine ganze Wiederholungszahl.")
        step = MusicLoopStep(int(amount), int(x), int(y))
    elif kind == MUSIC_LOOP_CLEAR_KIND:
        step = ClearMusicLoopStep()
    elif kind in MUSIC_POSITION_KINDS:
        if type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
            raise ValueError("Die Musikposition benötigt einen ganzen Schlag.")
        step = MusicPositionStep(next(op for op, label in MUSIC_POSITION_LABELS.items() if label == kind),
                                 int(amount), target_id)
    elif kind in SOUND_EFFECT_KINDS:
        step = SoundEffectStep(target_id, next(op for op, label in SOUND_EFFECT_LABELS.items() if label == kind))
    elif kind in (ACTION_ROOM_IMAGE_KIND, RESTORE_ACTION_LABEL_KIND):
        if not isinstance(target_id, str) or not target_id.startswith("verb:"):
            raise ValueError("Bitte eine eigene Spielaktion wählen.")
        if kind == ACTION_ROOM_IMAGE_KIND and not actor_id:
            raise ValueError("Bitte ein vorhandenes Objektbild wählen.")
        step = RoomActionImageStep(target_id[5:], actor_id if kind == ACTION_ROOM_IMAGE_KIND else None)
    elif kind in ACTION_BAR_POSITION_LABELS.values():
        if not isinstance(target_id, str) or not target_id.startswith("verb:"):
            raise ValueError("Bitte eine eigene Spielaktion in der Aktionsleiste wählen.")
        operation = next(op for op, label in ACTION_BAR_POSITION_LABELS.items() if label == kind)
        if operation == "move":
            if any(type(value) not in (int, float) or not isfinite(value) or int(value) != value for value in (x, y)):
                raise ValueError("Bitte X und Y als ganze Zahlen eingeben.")
            step = ActionBarPositionStep(operation, target_id[5:], int(x), int(y))
        else:
            step = ActionBarPositionStep(operation, target_id[5:])
    elif kind in ACTION_BAR_SLOT_LABELS.values():
        if not isinstance(target_id, str) or not target_id.startswith("verb:"):
            raise ValueError("Bitte eine eigene Spielaktion in der Aktionsleiste wählen.")
        step = ActionBarSlotStep(next(op for op, label in ACTION_BAR_SLOT_LABELS.items() if label == kind),
                                 target_id[5:])
    elif kind == CAPTION_SET_KIND:
        step = SetCaptionValueStep(target_id, subtitle if subtitle is not None else "")
    elif kind == CAPTION_COPY_KIND:
        step = CopyGlyphCodeStep(GlyphCodeSource.from_selection(actor_id), target_id)
    elif kind == CAPTION_CLEAR_KIND:
        step = ClearCaptionValueStep(target_id)
    elif kind == CAPTION_APPLY_KIND:
        if not isinstance(target_id, str) or not target_id.startswith("verb:"):
            raise ValueError("Bitte eine vorhandene Spielaktion wählen.")
        step = ApplyCaptionValueStep(target_id[5:], actor_id)
    elif kind == VERB_PRESENTATION_KIND:
        if not isinstance(target_id, str) or not target_id.startswith("verb:"):
            raise ValueError("Bitte ein vorhandenes Spielverb wählen.")
        # The form uses the first otherwise unused numeric field for the palette slot.
        step = VerbPresentationStep(target_id[5:], (subtitle or "").strip() or None,
                                    key_from_form(direction), amount if isinstance(amount, str) else None, x)
    elif kind in ROOM_NOTICE_KINDS:
        if any(value is not None and (type(value) not in (int, float)
               or not isfinite(value) or int(value) != value) for value in (x, y)):
            raise ValueError("Die Position benötigt ganze Pixelkoordinaten.")
        mode = ROOM_NOTICE_KINDS[kind]
        clip = amount if mode == "raster" else text_right if mode in ("notice", *TEXT_DEFAULT_MODES) else None
        if clip is not None and (type(clip) not in (int, float) or not isfinite(clip) or int(clip) != clip):
            raise ValueError("Die rechte Textgrenze benötigt eine ganze Pixelkoordinate.")
        visible_layout = mode in ("notice", "raster", *TEXT_DEFAULT_MODES)
        align = direction if visible_layout and direction not in (None, "S", "default") else None
        if mode in TEXT_DEFAULT_MODES and align is None:
            align = "left"
        color = None
        if visible_layout and target_id not in (None, "text-default"):
            if not isinstance(target_id, str) or re.fullmatch(r"color:\d{1,3}", target_id) is None:
                raise ValueError("Bitte einen vorhandenen Palettenplatz oder Standard wählen.")
            color = int(target_id.split(":", 1)[1])
        value_name = caption_name = None
        if mode == "notice" and actor_id is not None:
            if isinstance(actor_id, str) and actor_id.startswith("caption:"):
                caption_name = actor_id.removeprefix("caption:")
            elif isinstance(actor_id, str) and actor_id.startswith("var:"):
                value_name = actor_id.removeprefix("var:")
            else:
                raise ValueError("Wähle einen Spiel- oder Textwert für die Raummeldung.")
        response = (target_id.removeprefix("var:").strip() or None
                    if mode == "modal" and isinstance(target_id, str) else None)
        parts = subtitle if isinstance(subtitle, tuple) and mode == "notice" else ()
        step = RoomNoticeStep("" if parts or subtitle is None else subtitle,
                              None if x is None else int(x), None if y is None else int(y),
                              mode, align, None if clip is None else int(clip),
                              value_name, (animation or "") if (value_name is not None or caption_name is not None) else "",
                              raster_imprint, color, response, caption_name, parts)
    elif kind in ("Gesprochene Zeile", THOUGHT_KIND):
        thought = kind == THOUGHT_KIND
        step = VoiceLineStep(None if thought else target_id or None, subtitle, actor_id,
                             thought=thought, placement=SpeechPlacement.from_form(x, y, direction, text_right))
    elif kind == "Objekt-Zeitfenster starten":
        if any(type(value) not in (int, float) or int(value) != value for value in (amount, x, y)):
            raise ValueError("Zeitfenster benötigt ganze Sekunden und aktive/abgelaufene Bildzustände")
        step = TimedObjectStateStep(target_id, int(amount), int(x), int(y))
    elif kind == FRAME_WAIT_KIND:
        if type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
            raise ValueError("Spielbilder brauchen eine ganze Zahl.")
        step = WaitScriptUpdates(int(amount))
    elif kind == "Warten":
        if amount is None or type(amount) not in (int, float) or int(amount) != amount:
            raise ValueError("Wartezeit muss eine ganze Zahl sein")
        step = DelayStep(int(amount))
    elif kind == "Actor-Raumtransfer mit Z-Clipping":
        if any(type(value) not in (int, float) or int(value) != value for value in (x, y, amount)):
            raise ValueError("Actor-Transfer benötigt ganze Koordinaten und Z-Ebene")
        step = TransferActorZClipStep(actor_id, target_id, int(x), int(y), int(amount))
    elif kind in ("Actor versetzen", "Actor laufen lassen"):
        if (type(x) not in (int, float) or type(y) not in (int, float)
                or int(x) != x or int(y) != y):
            raise ValueError("Actor-Ziel benötigt ganze Pixelkoordinaten")
        step = (MoveActorStep(actor_id, int(x), int(y)) if kind == "Actor versetzen"
                else WalkActorStep(actor_id, int(x), int(y)))
    elif kind in WALK_TARGET_KINDS:
        distance = 0 if kind == WALK_TO_OBJECT_KIND or amount is None else amount
        if type(distance) not in (int, float) or not isfinite(distance) or int(distance) != distance:
            raise ValueError("Der Versatz für das Figurenziel benötigt eine ganze Zahl.")
        step = WalkActorTargetStep(actor_id, "actor" if kind == WALK_TO_ACTOR_KIND else "object",
                                   target_id, int(distance))
    elif kind in FACE_TARGET_KINDS:
        step = FaceActorTargetStep(actor_id, "actor" if kind == FACE_ACTOR_KIND else "object", target_id)
    elif kind == PLACE_OBJECT_KIND:
        step = PlaceActorAtObjectStep(actor_id, target_id)
    elif kind == ACTOR_LEAVE_KIND:
        step = ActorLeaveStep(actor_id)
    elif kind == STOP_ACTOR_KIND:
        step = StopActorStep(actor_id)
    elif kind == ACTOR_RESET_KIND:
        step = ActorResetStep(actor_id, target_id if target_id is not None else "keep_heading")
    elif kind == TURN_FIGURE_KIND:
        step = QueuedActorTurnStep(actor_id, direction)
    elif kind in ACTOR_PATH_KINDS:
        step = ActorPathPolicyStep(actor_id, kind == ACTOR_FOLLOW_PATH_KIND)
    elif kind in (HOLD_FIGURE_FACING_KIND, RELEASE_FIGURE_FACING_KIND):
        step = ActorTurnPolicyStep(actor_id, kind == RELEASE_FIGURE_FACING_KIND)
    elif kind in ("Auf Actor warten", WAIT_ACTOR_REDRAW_KIND):
        step = WaitActorStep(actor_id, "redraw" if kind == WAIT_ACTOR_REDRAW_KIND else "movement")
    elif kind == WAIT_ROOM_OBJECT_KIND:
        if type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
            raise ValueError("Die maximale Wartezeit braucht ganze Sekunden.")
        step = WaitRoomObjectStep(target_id, int(amount))
    elif kind == WAIT_ACTOR_DRAW_IDLE_KIND:
        if not isinstance(target_id, str) or not target_id.startswith("var:"):
            raise ValueError("Bitte einen Ziel-Spielwert für den Zeichenstatus wählen.")
        if type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
            raise ValueError("Die Frist braucht eine ganze Zahl von Spielaktualisierungen.")
        step = WaitActorDrawIdleStep(actor_id, int(amount), target_id[4:])
    elif kind == WAIT_ANIMATION_MARKER_KIND:
        if type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
            raise ValueError("Animationsmarker benötigen eine ganze Zahl.")
        if type(x) not in (int, float) or not isfinite(x) or int(x) != x:
            raise ValueError("Die maximale Wartezeit braucht ganze Sekunden.")
        step = WaitAnimationMarkerStep(actor_id, int(amount), int(x))
    elif kind == SWITCH_PLAYER_KIND:
        step = SwitchPlayerStep(actor_id)
    elif kind == CAMERA_FOLLOW_EGO_KIND:
        step = FollowActorCameraStep(None)
    elif kind == "Kamera folgt Actor":
        if not actor_id:
            raise ValueError("Bitte eine Figur wählen.")
        step = FollowActorCameraStep(actor_id)
    elif kind in CAMERA_SAVED_KINDS:
        if not isinstance(target_id, str) or not target_id.startswith("var:"):
            raise ValueError("Wähle einen X-Spielwert für die Kamera.")
        step = (PanCameraStep if kind == CAMERA_SAVED_PAN_KIND else SetCameraStep)(target_id[4:])
    elif kind == CAMERA_BOUND_KIND:
        if any(type(edge) not in (int, float) or not isfinite(edge) or int(edge) != edge for edge in (x, y)):
            raise ValueError("Für den Kamerabereich zwei ganze X-Koordinaten wählen.")
        step = CameraScrollRangeStep(int(x), int(y))
    elif kind == CAMERA_RELEASE_KIND:
        step = CameraScrollRangeStep()
    elif kind in CAMERA_POSITION_KINDS:
        if type(x) not in (int, float) or not isfinite(x) or int(x) != x:
            raise ValueError("Kamera-X benötigt eine ganze Pixelkoordinate")
        step = (PanCameraStep if kind == CAMERA_PAN_KIND else SetCameraStep)(int(x))
    elif kind == "Auf Kamera warten":
        step = WaitCameraStep()
    elif kind in (ACTOR_SHADOW_ON_KIND, ACTOR_SHADOW_OFF_KIND):
        step = ActorShadowStep(actor_id, kind == ACTOR_SHADOW_ON_KIND)
    elif kind == ACTOR_DRAW_LAYER_KIND:
        if type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
            raise ValueError("Die Zeichenreihenfolge braucht eine ganze Zahl.")
        step = ActorDrawLayerStep(actor_id, int(amount))
    elif kind == ACTOR_ELEVATION_KIND:
        if type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
            raise ValueError("Die Höhe braucht eine ganze Pixelzahl.")
        step = ActorElevationStep(actor_id, int(amount))
    elif kind == "Actor Z-Clipping":
        if type(amount) not in (int, float) or int(amount) != amount:
            raise ValueError("Z-Ebene muss eine ganze Zahl sein")
        step = ActorZClipStep(actor_id, int(amount))
    elif kind == ACTOR_WALK_PACE_KIND:
        if any(type(n) not in (int, float) or not isfinite(n) or int(n) != n for n in (x, y)):
            raise ValueError("X- und Y-Schrittweiten müssen ganzzahlig sein.")
        step = ActorWalkPaceStep(actor_id, int(x), int(y))
    elif kind == ACTOR_ANIM_CADENCE_KIND:
        if type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
            raise ValueError("Die native Zahl der Animationsticks muss ganzzahlig sein.")
        step = ActorAnimationCadenceStep(actor_id, int(amount))
    elif kind in ACTOR_SCALE_KINDS:
        if kind == ACTOR_WALKBOX_SCALE_KIND:
            step = ActorScaleStep(actor_id, None)
        else:
            if type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
                raise ValueError("Die native Figurengröße muss ganzzahlig sein.")
            step = ActorScaleStep(actor_id, int(amount))
    elif kind == ACTOR_COSTUME_CHANGE_KIND:
        step = ActorCostumeStep(actor_id, target_id)
    elif kind == COSTUME_PRELOAD_KIND:
        step = CostumePreloadStep(target_id)
    elif kind in COSTUME_PROTECTION_LABELS.values():
        operation = next(op for op, label in COSTUME_PROTECTION_LABELS.items() if label == kind)
        step = CostumeProtectionStep(target_id, operation)
    elif kind == COSTUME_EVICTION_HINT_KIND:
        step = CostumeEvictionHintStep(target_id)
    elif kind == ACTOR_PALETTE_KIND:
        if any(type(n) not in (int, float) or not isfinite(n) or n != int(n) for n in (amount, x)):
            raise ValueError("Kostüm- und Raumfarbe brauchen ganzzahlige Palettenplätze.")
        step = ActorPaletteStep(actor_id, int(amount), None if x == -1 else int(x))
    elif kind == "Actor Sprechfarbe":
        if type(amount) not in (int, float) or int(amount) != amount:
            raise ValueError("Sprechfarbe muss ein ganzzahliger Palettenindex sein")
        step = ActorTalkColorStep(actor_id, int(amount))
    elif kind == "Actor Sprechtext-Position":
        if any(type(value) not in (int, float) or int(value) != value for value in (x, y)):
            raise ValueError("Sprechtext-Position benötigt ganzzahlige X/Y-Offsets")
        step = ActorTalkPositionStep(actor_id, int(x), int(y))
    elif kind == "Actor drehen":
        step = FaceActorStep(actor_id, direction)
    else:
        raise ValueError("Unbekannter Aktionstyp")
    return step


def _resolve_action_box(document, room, kind, choice):
    if kind not in ROOM_BOX_ACTIONS:
        return choice
    if ROOM_BOX_ACTIONS[kind] is RoomBoxQueryKind.FIND:
        return None
    from .studio_walkbox_predicate_choices import walkbox_condition_choices
    for _, candidate in walkbox_condition_choices(document, room):
        if candidate == choice:
            return int(candidate.split(":")[1])
    raise ValueError("Bitte den Laufbereich im aktuellen Raum erneut auswählen.")


def create_music_group(raw: str, label: str) -> str:
    document = parse_document(raw)
    return _checked(replace(document, music_groups=add_music_group(document.music_groups, label)))


def _append_before_final_end(sequence,step):
    if sequence.story_finale:
        if isinstance(step,EndGameStep):
            raise ValueError("Das Story-Spielende ist bereits vorhanden.")
        return (*sequence.steps[:-1],step,sequence.steps[-1])
    return (*sequence.steps,step)


def append_sequence_step(raw: str, room: str, hotspot_id: str, verb: str,
                         kind: str, actor_id: str | None, animation: str | None,
                         target_id: str | None, amount: int | float | None,
                         x: int | float | None = None, y: int | float | None = None,
                         direction: str | None = None, subtitle: str | tuple | None = None,
                         condition_target: str | None = None, condition_state: int | float | str | tuple[int, ...] | None = None,
                         use_item_id: str | None = None, *, condition_operator: str = "==", rectangle_corner=None,
                         snapshot_verbs=None, overlay_path=None, capture_hotspot=None, raster_imprint=True,
                         text_right=None, shadow_source=SHADOW_SOURCE_UNCHANGED) -> str:
    """Append a step or create a sequence; TalkTo and WalkTo need an atomic guard."""
    document = parse_document(raw)
    if verb not in INTERACTION_SEQUENCE_VERBS and not any(item.id == verb for item in document.custom_verbs):
        raise ValueError("Unbekannte Spielaktion.")
    if verb == "Use" and condition_target is not None:
        raise ValueError("Use-Zustandsbedingung nach Anlage über die Sequenzbedingung setzen")
    if verb != "Use" and use_item_id is not None:
        raise ValueError("Inventarquelle nur bei Use wählen")
    actor_id = _resolve_action_box(document, room, kind, actor_id)
    target_id, amount = resolve_named_object_class_action(document, kind, target_id, amount)
    step = _build_step(kind, actor_id, animation, target_id, amount, x, y, direction, subtitle,
                       rectangle_corner=rectangle_corner, snapshot_verbs=snapshot_verbs, overlay_path=overlay_path,
                       capture_hotspot=capture_hotspot, raster_imprint=raster_imprint, text_right=text_right,
                       shadow_source=shadow_source)
    key = (room, hotspot_id, verb)
    sequences = list(document.interaction_sequences)
    index = next((index for index, item in enumerate(sequences)
                  if (item.room, item.hotspot_id, item.verb) == key
                  and item.use_item_id == use_item_id
                  and not item.has_condition), None)
    if verb in ("TalkTo", "WalkTo"):
        if not condition_target or condition_state is None:
            raise ValueError(f"{verb} benötigt eine ausdrückliche Zustandsbedingung")
        sequences.append(InteractionSequence(room, hotspot_id, verb, (step,),
                                             **_primary_condition(condition_target, condition_state, condition_operator,
                                                                  object_classes=document.object_classes)))
    elif index is None:
        sequences.append(InteractionSequence(room, hotspot_id, verb, (step,), use_item_id=use_item_id))
    else:
        sequences[index] = replace(sequences[index], steps=_append_before_final_end(sequences[index],step))
    return _checked(replace(document, interaction_sequences=tuple(sequences)))


def bind_use_sequence(raw: str, identity: str, item_id: str | None = None) -> str:
    """Make an existing unique legacy Use binding explicit without changing its source."""
    document = parse_document(raw)
    sequence = next((item for item in document.interaction_sequences if _identity(item) == identity), None)
    if sequence is None or sequence.verb != "Use" or sequence.story_generated:
        raise ValueError("Bitte eine authorierte Use-Sequenz wählen")
    room = next(r for r in document.rooms if r.name == sequence.room)
    rule = resolve_sequence_use_rule(room.use_rules, sequence)
    if item_id is not None and item_id != rule.item_id:
        raise ValueError("Die bestehende Use-Quelle darf nicht umgebunden werden")
    sequences = tuple(replace(item, use_item_id=rule.item_id) if item == sequence else item
                      for item in document.interaction_sequences)
    return _checked(replace(document, interaction_sequences=sequences))


def append_selected_sequence_step(raw: str, identity: str, kind: str,
                                  actor_id: str | None, animation: str | None,
                                  target_id: str | None, amount: int | float | None,
                                  x: int | float | None = None, y: int | float | None = None,
                                  direction: str | None = None, subtitle: str | tuple | None = None, *, rectangle_corner=None,
                                  snapshot_verbs=None, overlay_path=None, capture_hotspot=None, raster_imprint=True,
                                  text_right=None, shadow_source=SHADOW_SOURCE_UNCHANGED) -> str:
    """Append to an existing guarded or unguarded variant, preserving its trigger."""
    document = parse_document(raw)
    index = next((i for i, sequence in enumerate(document.interaction_sequences)
                  if _identity(sequence) == identity), None)
    if index is None:
        raise ValueError("Bitte eine vorhandene Interaktion wählen")
    actor_id = _resolve_action_box(document, document.interaction_sequences[index].room, kind, actor_id)
    target_id, amount = resolve_named_object_class_action(document, kind, target_id, amount)
    step = _build_step(kind, actor_id, animation, target_id, amount, x, y, direction, subtitle,
                       rectangle_corner=rectangle_corner, snapshot_verbs=snapshot_verbs, overlay_path=overlay_path,
                       capture_hotspot=capture_hotspot, raster_imprint=raster_imprint, text_right=text_right,
                       shadow_source=shadow_source)
    sequences = list(document.interaction_sequences)
    sequences[index] = replace(sequences[index], steps=_append_before_final_end(sequences[index],step))
    return _checked(replace(document, interaction_sequences=tuple(sequences)))


INTERACTION_BRANCH_VALUE_KINDS = ("Spielvariable setzen", "Spielvariable ändern",
                                  "Spielvariable zufällig setzen", COPY_GAME_VALUE_KIND,
                                  CALCULATE_GAME_VALUE_KIND, "Objektzustand setzen", "Warten", FRAME_WAIT_KIND)


def edit_interaction_value_decision(raw, identity, path, operation, position=None, *,
                                    kind=None, target=None, source=None, amount=None,
                                    comparison="==", right=None, random_upper=None, cases_text=None):
    document = parse_document(raw)
    sequence = next((item for item in document.interaction_sequences
                     if not item.story_generated and _identity(item) == identity), None)
    if sequence is None:
        raise ValueError("Bitte eine vorhandene Interaktion wählen.")

    def form(previous=None):
        if kind == BRANCH_CUE_KIND:
            return decision_from_form(kind, target, source, amount, comparison, previous)
        if kind == CASES_CUE_KIND:
            return cue_cases_from_form(cue_operand_from_form(target), cases_text, previous)
        if path and kind in INTERACTION_BRANCH_VALUE_KINDS:
            if kind == CALCULATE_GAME_VALUE_KIND:
                return calculation_from_form(target, source, comparison, right)
            return _build_step(kind, source, None, target, amount, random_upper, None, None, None)
        raise ValueError("Bitte eine Wertentscheidung oder einen Wertschritt im Zweig wählen.")

    if operation != "append" and not path and (type(position) is not int
            or not 0 <= position < len(sequence.steps) or not isinstance(sequence.steps[position], (BranchCue, CueCases))):
        raise ValueError("Bitte eine vorhandene Wertentscheidung wählen.")
    if sequence.story_finale and not path and operation=="append":
        steps=(*edit_action_tree(sequence.steps[:-1],path,operation,position,kind,form),sequence.steps[-1])
    else:
        steps = edit_action_tree(sequence.steps, path, operation, position, kind, form)
    return _checked(replace(document, interaction_sequences=tuple(
        replace(item, steps=steps) if item == sequence else item for item in document.interaction_sequences)))


def replace_sequence_step(raw: str, identity: str, step_number: int | float | None,
                          kind: str, actor_id: str | None, animation: str | None,
                          target_id: str | None, amount: int | float | None,
                          x: int | float | None = None, y: int | float | None = None,
                          direction: str | None = None, subtitle: str | tuple | None = None, *, rectangle_corner=None,
                          snapshot_verbs=None, overlay_path=None, capture_hotspot=None, raster_imprint=True,
                          text_right=None, shadow_source=SHADOW_SOURCE_UNCHANGED) -> str:
    """Edit an existing action in place without changing its order or trigger."""
    document = parse_document(raw)
    if step_number is None or type(step_number) not in (int, float) or int(step_number) != step_number:
        raise ValueError("Bitte einen Schritt wählen")
    sequences = list(document.interaction_sequences)
    index = next((i for i, item in enumerate(sequences) if _identity(item) == identity), None)
    if index is None:
        raise ValueError("Bitte eine vorhandene Interaktion wählen")
    steps = list(sequences[index].steps)
    selected = int(step_number)
    if not 0 <= selected < len(steps):
        raise ValueError("Schritt existiert nicht")
    if sequences[index].story_finale and isinstance(steps[selected],EndGameStep):
        raise ValueError("Das Story-Spielende bleibt der letzte Schritt.")
    if isinstance(steps[selected], (BranchCue, CueCases)):
        raise ValueError("Bitte die Wertentscheidung in ihrem eigenen Abschnitt bearbeiten.")
    actor_id = _resolve_action_box(document, sequences[index].room, kind, actor_id)
    target_id, amount = resolve_named_object_class_action(document, kind, target_id, amount)
    replacement = _build_step(kind, actor_id, animation, target_id, amount, x, y, direction, subtitle,
                              rectangle_corner=rectangle_corner, snapshot_verbs=snapshot_verbs,
                              overlay_path=overlay_path, previous_overlay=steps[selected], capture_hotspot=capture_hotspot,
                              raster_imprint=raster_imprint, text_right=text_right, shadow_source=shadow_source)
    original = steps[selected]
    if (isinstance(original, RoomCueStep) and
            isinstance(replacement, RoomCueStep) and replacement.operation == original.operation
            and replacement.cue_id == original.cue_id):
        replacement = replace(replacement, argument_bindings=original.argument_bindings,
                              result_target=original.result_target, await_result=original.await_result)
    if isinstance(steps[selected], VoiceLineStep) and isinstance(replacement, VoiceLineStep):
        original = steps[selected]
        if replacement.thought and original.variants:
            raise ValueError("Entferne vor dem Wechsel zu einem Gedanken die vorhandenen Sprachvarianten.")
        if original.native_mouth_ticks and replacement.thought:
            raise ValueError("Entferne vor dem Wechsel zu einem Gedanken die vorhandenen Mundmarken.")
        if original.native_mouth_ticks and original.sound_id != replacement.sound_id:
            raise ValueError("Vor einem Wechsel des VOC bitte die Mundmarken der Sprachzeile entfernen.")
        marks = original.native_mouth_ticks if replacement.sound_id is not None else None
        replacement = replace(replacement, variants=original.variants, native_mouth_ticks=marks)
    steps[selected] = replacement
    sequences[index] = replace(sequences[index], steps=tuple(steps))
    return _checked(replace(document, interaction_sequences=tuple(sequences)))


def _cue_start_selection(document, identity, number):
    sequence = next((item for item in document.interaction_sequences if _identity(item) == identity), None)
    if (sequence is None or type(number) not in (int, float) or not isfinite(number)
            or int(number) != number or not 0 <= number < len(sequence.steps)):
        return None
    step = sequence.steps[int(number)]
    if not isinstance(step, RoomCueStep) or step.operation != "start":
        return None
    cue = next(item for item in available_room_cues(document.room_cues, sequence.room) if item.id == step.cue_id)
    return sequence, step, room_cue_inputs(cue)


def cue_start_form(raw, identity, number):
    """Only show inputs declared by the selected saved start step."""
    if raw and identity and number is not None:
        document = parse_document(raw)
        selected = _cue_start_selection(document, identity, number)
        if selected and selected[2]:
            _, step, inputs = selected
            return inputs, step.argument_bindings, game_variable_names(document)
    return (), (), ()


def set_cue_start_input(raw, identity, number, name, source, amount):
    """Choose one input override, or return it to the routine's default."""
    document = parse_document(raw)
    selected = _cue_start_selection(document, identity, number)
    if not selected or name not in selected[2]:
        raise ValueError("Bitte eine vorhandene Eingabe des gewählten Startschritts auswählen.")
    sequence, step, inputs = selected
    bindings = dict(step.argument_bindings)
    if source == "default":
        bindings.pop(name, None)
    elif source == "number":
        if type(amount) not in (int, float) or not isfinite(amount) or int(amount) != amount:
            raise ValueError("Bitte eine ganze Zahl als Startwert angeben.")
        bindings[name] = int(amount)
    elif isinstance(source, str) and source in {f"var:{key}" for key in game_variable_names(document)}:
        bindings[name] = source
    else:
        raise ValueError("Bitte eine feste Zahl oder einen vorhandenen Spielwert auswählen.")
    steps = list(sequence.steps)
    steps[int(number)] = replace(step, argument_bindings=tuple((key, bindings[key]) for key in inputs if key in bindings))
    return _checked(replace(document, interaction_sequences=tuple(
        replace(item, steps=tuple(steps)) if item == sequence else item for item in document.interaction_sequences)))


def cue_result_form(raw, identity, number):
    """Offer the existing result destination with the timing implied by the target."""
    from .scumm_cue_result import validate_awaited_result, validate_immediate_result

    if not raw or not identity:
        return None
    document = parse_document(raw)
    selected = _cue_start_selection(document, identity, number)
    if not selected:
        return None
    sequence, step, _ = selected
    cue = next(item for item in available_room_cues(document.room_cues, sequence.room) if item.id == step.cue_id)
    try:
        if sequence.skippable:
            validate_awaited_result(cue)
            return cue.label, step.result_target, game_variable_names(document), True
        validate_immediate_result(cue)
        needs_wait = step.await_result
    except ValueError:
        try:
            validate_awaited_result(cue)
        except ValueError:
            return None
        needs_wait = True
    return cue.label, step.result_target, game_variable_names(document), needs_wait


def set_cue_result_target(raw, identity, number, value):
    """Bind the chosen start step to its existing normal game value."""
    document = parse_document(raw)
    selected = _cue_start_selection(document, identity, number)
    if selected is None or value is not None and value not in game_variable_names(document):
        raise ValueError("Wähle den vorhandenen Startschritt und einen vorhandenen Spielwert.")
    sequence, step, _ = selected
    form = cue_result_form(raw, identity, number) if value is not None else None
    if value is not None and form is None:
        raise ValueError("Dieser Startschritt kann hier kein Ergebnis liefern.")
    steps = list(sequence.steps)
    steps[int(number)] = replace(step, result_target=value, await_result=bool(form and form[3]))
    sequences = tuple(replace(item, steps=tuple(steps)) if item == sequence else item
                      for item in document.interaction_sequences)
    return _checked(replace(document, interaction_sequences=sequences))


def sequence_step_fields(raw: str, identity: str | None, step_number: int | float | None) -> tuple:
    """Load an authored step back into the existing action form."""
    empty = ("Actor animieren", None, None, None, 1, 320, 100, "S", "")
    if not identity or step_number is None:
        return empty
    document = parse_document(raw)
    sequence = next((item for item in document.interaction_sequences
                     if _identity(item) == identity), None)
    if sequence is None or int(step_number) not in range(len(sequence.steps)):
        return empty
    step = sequence.steps[int(step_number)]
    fields = _step_fields(step)
    if (isinstance(step, ObjectClassStep) and fields[0] in OBJECT_CLASS_ACTIONS
            and any(entry.slot == step.class_id for entry in document.object_classes)):
        return (*fields[:3], named_object_class_action_target(step.hotspot_id, step.class_id), *fields[4:])
    if isinstance(step, SampleRoomBoxStep) and step.query.box is not None:
        from .studio_walkbox_predicate_choices import walkbox_condition_choices
        choice = next((v for _, v in walkbox_condition_choices(document, sequence.room)
                       if int(v.split(":")[1]) == step.query.box), None)
        return (fields[0], choice, *fields[2:])
    return fields


def _step_fields(step):
    if isinstance(step, CueTemporaryValue):
        label = next(name for name, operation in CUE_TEMPORARY_LABELS.items() if operation == step.operation)
        if step.operation == "publish":
            source, target, amount = step.name, "var:" + step.value, None
        elif step.operation == "start-value":
            source, target, amount = "var:" + step.value, step.name, None
        else:
            source, target, amount = None, step.name, step.value
        return (label, source, None, target, amount, None, None, "S", "")
    if isinstance(step, CueCases):
        return (CASES_CUE_KIND, None, None, cue_operand_to_form(step.name), None, None, None, None,
                ", ".join(str(case.value) for case in step.cases))
    if isinstance(step, CueRepeatAction):
        return (step.label, None, None, None, None, None, None, None)
    if isinstance(step, (BranchCue, ContinueCueIf)):
        source, amount = ((cue_operand_to_form(step.value), None) if isinstance(step.value, str) else ("literal", step.value))
        target = puzzle_flag_form_target(cue_operand_to_form(step.name), step.value)
        return (BRANCH_CUE_KIND if isinstance(step, BranchCue) else CONTINUE_CUE_KIND,
                source, None, target, amount, None, None, step.operator, "")
    if isinstance(step, AuthoredPlayerCommand):
        return (AUTHORED_PLAYER_COMMAND_KIND, step.verb, None, step.target, None, None, None, "S")
    if isinstance(step, (WaitForActiveMessage, StopActiveMessage)):
        kind = DIALOGUE_WAIT_KIND if isinstance(step, WaitForActiveMessage) else DIALOGUE_STOP_KIND
        return (kind, None, None, None, None, 320, 100, "S")
    if isinstance(step, QueuedGameActionStep):
        return (step.label, None, None, None, None, None, None, "S")
    if isinstance(step, ActorMovementAnimationStep):
        label = next(name for name, role in MOVEMENT_ANIMATION_KINDS.items() if role == step.role)
        return (label, step.actor_id, step.animation, None, 1, 320, 100, "S")
    if isinstance(step, AnimateActorStep):
        return ("Actor animieren", step.actor_id, step.animation, None, 1, 320, 100, "S")
    if isinstance(step, MoveActorStep):
        return ("Actor versetzen", step.actor_id, None, None, 1, step.x, step.y, "S")
    if isinstance(step, TransferActorZClipStep):
        return ("Actor-Raumtransfer mit Z-Clipping", step.actor_id, None, step.room, step.plane, step.x, step.y, "S")
    if isinstance(step, WalkActorStep):
        return ("Actor laufen lassen", step.actor_id, None, None, 1, step.x, step.y, "S")
    if isinstance(step, WalkActorTargetStep):
        kind = WALK_TO_ACTOR_KIND if step.target_kind == "actor" else WALK_TO_OBJECT_KIND
        return (kind, step.actor_id, None, step.target_id, step.distance, 0, 0, "S")
    if isinstance(step, FaceActorTargetStep):
        kind = FACE_ACTOR_KIND if step.target_kind == "actor" else FACE_OBJECT_KIND
        return (kind, step.actor_id, None, step.target_id, 0, 0, 0, "S")
    if isinstance(step, PlaceActorAtObjectStep):
        return (PLACE_OBJECT_KIND, step.actor_id, None, step.target_id, 0, 0, 0, "S")
    if isinstance(step, ActorResetStep):
        return (ACTOR_RESET_KIND, step.actor_id, None, step.mode, None, None, None, "S")
    if isinstance(step, QueuedActorTurnStep):
        return (TURN_FIGURE_KIND, step.actor_id, None, None, None, None, None, step.direction)
    if isinstance(step, ActorPathPolicyStep):
        return (step.kind, step.actor_id, None, None, None, None, None, "S")
    if isinstance(step, ActorTurnPolicyStep):
        kind = RELEASE_FIGURE_FACING_KIND if step.enabled else HOLD_FIGURE_FACING_KIND
        return (kind, step.actor_id, None, None, None, None, None, "S")
    if isinstance(step, ActorLeaveStep):
        return (ACTOR_LEAVE_KIND, step.actor_id, None, None, None, None, None, "S")
    if isinstance(step, StopActorStep):
        return (STOP_ACTOR_KIND, step.actor_id, None, None, 1, 320, 100, "S")
    if isinstance(step, WaitActorStep):
        kind = WAIT_ACTOR_REDRAW_KIND if step.event == "redraw" else "Auf Actor warten"
        return (kind, step.actor_id, None, None, 1, 320, 100, "S")
    if isinstance(step, WaitRoomObjectStep):
        return (WAIT_ROOM_OBJECT_KIND, None, None, step.object_id, step.timeout_seconds, 0, 0, "S")
    if isinstance(step, WaitActorDrawIdleStep):
        return (WAIT_ACTOR_DRAW_IDLE_KIND, step.actor_id, None, "var:" + step.name, step.updates, None, None, "S")
    if isinstance(step, WaitAnimationMarkerStep):
        return (WAIT_ANIMATION_MARKER_KIND, step.actor_id, None, None, step.marker, step.timeout_seconds, 0, "S")
    if isinstance(step, SwitchPlayerStep):
        return (SWITCH_PLAYER_KIND, step.actor_id, None, None, 1, 320, 100, "S")
    if isinstance(step, FollowActorCameraStep):
        kind = CAMERA_FOLLOW_EGO_KIND if step.actor_id is None else "Kamera folgt Actor"
        return (kind, step.actor_id, None, None, 1, 320, 100, "S")
    if isinstance(step, CameraScrollRangeStep):
        kind = CAMERA_RELEASE_KIND if step.left is None else CAMERA_BOUND_KIND
        return (kind, None, None, None, None, step.left, step.right, "S")
    if isinstance(step, PanCameraStep):
        if isinstance(step.x, str):
            return (CAMERA_SAVED_PAN_KIND, None, None, "var:" + step.x, None, None, None, "S")
        return (CAMERA_PAN_KIND, None, None, None, 1, step.x, 100, "S")
    if isinstance(step, SetCameraStep):
        if isinstance(step.x, str):
            return (CAMERA_SAVED_POSITION_KIND, None, None, "var:" + step.x, None, None, None, "S")
        return (CAMERA_SET_KIND, None, None, None, 1, step.x, 100, "S")
    if isinstance(step, WaitCameraStep):
        return ("Auf Kamera warten", None, None, None, 1, 320, 100, "S")
    if isinstance(step, ActorShadowStep):
        return (ACTOR_SHADOW_ON_KIND if step.enabled else ACTOR_SHADOW_OFF_KIND,
                step.actor_id, None, None, None, None, None, "S")
    if isinstance(step, ActorDrawLayerStep):
        return (ACTOR_DRAW_LAYER_KIND, step.actor_id, None, None, step.layer, 0, 0, "S")
    if isinstance(step, ActorElevationStep):
        return (ACTOR_ELEVATION_KIND, step.actor_id, None, None, step.height, 0, 0, "S")
    if isinstance(step, ActorZClipStep):
        return ("Actor Z-Clipping", step.actor_id, None, None, step.plane, 320, 100, "S")
    if isinstance(step, ActorWalkPaceStep):
        return (ACTOR_WALK_PACE_KIND, step.actor_id, None, None, 1, step.x, step.y, "S")
    if isinstance(step, ActorAnimationCadenceStep):
        return (ACTOR_ANIM_CADENCE_KIND, step.actor_id, None, None, step.ticks, 0, 0, "S")
    if isinstance(step, ActorScaleStep):
        if step.scale is None:
            return (ACTOR_WALKBOX_SCALE_KIND, step.actor_id, None, None, 255, 0, 0, "S")
        return (ACTOR_FIXED_SCALE_KIND, step.actor_id, None, None, step.scale, 0, 0, "S")
    if isinstance(step, ActorCostumeStep):
        return (ACTOR_COSTUME_CHANGE_KIND, step.actor_id, None, step.costume, 0, 0, 0, "S")
    if isinstance(step, CostumePreloadStep):
        return (COSTUME_PRELOAD_KIND, None, None, step.costume, 0, 0, 0, "S")
    if isinstance(step, CostumeProtectionStep):
        return (COSTUME_PROTECTION_LABELS[step.operation], None, None, step.costume, 0, 0, 0, "S")
    if isinstance(step, CostumeEvictionHintStep):
        return (COSTUME_EVICTION_HINT_KIND, None, None, step.costume, 0, 0, 0, "S")
    if isinstance(step, ActorPaletteStep):
        return (ACTOR_PALETTE_KIND, step.actor_id, None, None, step.slot,
                -1 if step.color is None else step.color, 0, "S")
    if isinstance(step, ActorTalkColorStep):
        return ("Actor Sprechfarbe", step.actor_id, None, None, step.color, 0, 0, "S")
    if isinstance(step, ActorTalkPositionStep):
        return ("Actor Sprechtext-Position", step.actor_id, None, None, 1, step.x, step.y, "S")
    if isinstance(step, FaceActorStep):
        return ("Actor drehen", step.actor_id, None, None, 1, 320, 100, step.direction)
    if isinstance(step, RoomCueStep):
        return (ROOM_CUE_NAMES[step.operation], None, None, step.cue_id,
                step.timeout_seconds or 0, 0, 0, "S")
    if isinstance(step, WaitScriptUpdates):
        return (FRAME_WAIT_KIND, None, None, None, step.frames, 320, 100, "S")
    if isinstance(step, DelayStep):
        return ("Warten", None, None, None, step.seconds, 320, 100, "S")
    if isinstance(step, StopRoomObjectStep):
        return (STOP_ROOM_OBJECT_KIND, None, None, step.object_id, 0, 0, 0, "S")
    if isinstance(step, StartRoomObjectStep):
        return (START_ROOM_OBJECT_KIND, None, None, f"{step.object_id}:{step.verb}", 0, 0, 0, "S")
    if isinstance(step, TimedObjectStateStep):
        return ("Objekt-Zeitfenster starten", None, None, step.hotspot_id, step.seconds,
                step.active_state, step.expired_state, "S")
    if isinstance(step, PickupObjectStep):
        return ("Gegenstand aufnehmen", None, None, step.hotspot_id, 1, 320, 100, "S")
    if isinstance(step, InventoryHandoffStep):
        kind = INVENTORY_GIVE_KIND if step.to_actor else INVENTORY_RETURN_KIND
        return (kind, step.actor_id, None, step.hotspot_id, 1, 320, 100, "S")
    if isinstance(step, CombineInventoryStep):
        return ("Inventar kombinieren", None, None, step.result_id, 1, 320, 100, "S")
    if isinstance(step, RemapSharedRoomRouteStep):
        return (REMAP_SHARED_ROOM_ROUTE_KIND, step.route_id, None, step.room, None, 0, 0, "S")
    if isinstance(step, ChangeRoomStep):
        return ("Raum wechseln", None, None, step.room, 1, 320, 100, "S")
    if isinstance(step, RoomPreloadStep):
        return (ROOM_PRELOAD_KIND, None, None, step.room, 1, 320, 100, "S")
    if isinstance(step, RoomProtectionStep):
        return (ROOM_PROTECTION_LABELS[step.operation], None, None, step.room, 1, 320, 100, "S")
    if isinstance(step, RoomEvictionHintStep):
        return (ROOM_EVICTION_HINT_KIND, None, None, step.room, 1, 320, 100, "S")
    if isinstance(step, VerbSnapshotStep):
        return (VERB_SNAPSHOT_LABELS[step.operation], None, None, None, step.bank,
                None, None, "S", "", step.verbs)
    if isinstance(step, ScreenOverlayStep):
        return (SCREEN_OVERLAY_KIND, None, None, None, step.seconds, step.x, step.y,
                "S", step.label, step.symbol)
    if isinstance(step, ObjectImageCursorStep):
        return (OBJECT_IMAGE_CURSOR, None, None, step.object_id, step.transparent, step.x, step.y, "S")
    if isinstance(step, RestoreProjectCursorStep):
        return (RESTORE_PROJECT_CURSOR, None, None, None, None, None, None, "S")
    if isinstance(step, PlayfieldCursorStep):
        return (CAPTURE_PLAYFIELD_CURSOR, None, None, None, step.transparent,
                *step.first, "S", "", *step.second, *step.hotspot)
    if isinstance(step, DrawScreenRectangleStep):
        kind = RESTORE_SCREEN_RECTANGLE_KIND if step.palette_index is None else DRAW_SCREEN_RECTANGLE_KIND
        return (kind, None, None, None, step.palette_index, *step.first, "S", "", *step.second)
    if isinstance(step, ScriptedCheckpointStep):
        return (CHECKPOINT_LABELS[step.operation], None, None, None, step.slot, None, None, "S")
    if isinstance(step, TextCharsetColorsStep):
        return (TEXT_CHARSET_COLORS_KIND, None, None, None, None, None, None, "S", step.text())
    if isinstance(step, (PauseGameStep, RestartGameStep, GameplayControlStep, TextCharsetStep)):
        return (_describe(step), None, None, None, None, None, None, "S")
    if isinstance(step, EndGameStep):
        return ("Spiel beenden", None, None, None, 1, 320, 100, "S")
    if isinstance(step, ScreenFadeStep):
        return ("Bild einblenden" if step.direction == "in" else "Bild ausblenden",
                None, None, None, step.effect, 320, 100, "S")
    if isinstance(step, ScreenTransitionStep):
        return ("Raumwechsel-Effekte einstellen", None, None, None, 1, step.incoming, step.outgoing, "S")
    if isinstance(step, ScreenShakeStep):
        return (_describe(step), None, None, None, 1, 320, 100, "S")
    if isinstance(step, RoomPaletteTransition):
        return (ROOM_PALETTE_TRANSITION_KIND, None, None, "palette:" + (step.name or ""),
                step.seconds, step.first, step.last, "S", "")
    if isinstance(step, RoomPaletteSwitch):
        return (ROOM_PALETTE_SWITCH_KIND, None, None, "palette:" + (step.name or ""), 1, 0, 0, "S", "")
    if isinstance(step, RoomCycleSpeed):
        return (ROOM_CYCLE_SPEED_KIND, None, None, "cycle:" + step.name, step.speed, 0, 0, "S", "")
    if isinstance(step, RoomColor):
        return (ROOM_COLOR_KIND, None, None, None, step.index, 0, 0, "S", "#" + bytes(step.rgb).hex())
    if isinstance(step, RoomPaletteTransfer):
        return (ROOM_PALETTE_TRANSFER_LABELS[step.operation], None, None, None, None,
                step.source, step.target, "S", "")
    if isinstance(step, RoomShadowStep):
        return (ROOM_SHADOW_KIND, None, None, None, None, step.first_color, step.last_color, "S",
                f"{step.red}, {step.green}, {step.blue}",
                *(tuple(map(str, step.source_window)) if step.source_window else ("", "")))
    if isinstance(step, RoomLight):
        if step.red == step.green == step.blue:
            return (ROOM_BRIGHTNESS_KIND, None, None, None, step.red, step.first, step.last, "S", "")
        return (ROOM_TINT_KIND, None, None, None, 255, step.first, step.last, "S",
                ", ".join(map(str, step.rgb)))
    if isinstance(step, MusicCueStep):
        return ("Musik starten" if step.operation == "start" else "Musik stoppen",
                None, None, step.music_id, 1, 320, 100, "S")
    if isinstance(step, MusicPositionStep):
        return (MUSIC_POSITION_LABELS[step.operation],
                None, None, step.music_id, step.beat, 320, 100, "S")
    if isinstance(step, MusicLoopStep):
        return (MUSIC_LOOP_KIND, None, None, None, step.repetitions, step.first_beat, step.after_beat, "S")
    if isinstance(step, ClearMusicLoopStep):
        return (MUSIC_LOOP_CLEAR_KIND, None, None, None, 1, 1, 3, "S")
    if isinstance(step, MusicLevelStep):
        return (MUSIC_LEVEL_KIND, None, None, step.music_id, step.percent, step.centiseconds / 100, 100, "S")
    if isinstance(step, SoundEffectStep):
        return (SOUND_EFFECT_LABELS[step.operation], None, None, step.sound_id, 1, 320, 100, "S")
    if isinstance(step, RoomActionImageStep):
        return (ACTION_ROOM_IMAGE_KIND if step.object_id is not None else RESTORE_ACTION_LABEL_KIND,
                step.object_id, None, "verb:" + step.verb, None, None, None, "S")
    if isinstance(step, ActionBarPositionStep):
        return (ACTION_BAR_POSITION_LABELS[step.operation], None, None, "verb:" + step.verb,
                None, step.x, step.y, "S")
    if isinstance(step, ActionBarSlotStep):
        return (ACTION_BAR_SLOT_LABELS[step.operation], None, None, "verb:" + step.verb,
                None, None, None, "S")
    if isinstance(step, CopyGlyphCodeStep):
        return (CAPTION_COPY_KIND, step.source.selection, None, step.name, None, None, None, "S")
    if isinstance(step, SetCaptionValueStep):
        return (CAPTION_SET_KIND, None, None, step.name, None, None, None, "S", step.text)
    if isinstance(step, ClearCaptionValueStep):
        return (CAPTION_CLEAR_KIND, None, None, step.name, None, None, None, "S")
    if isinstance(step, ApplyCaptionValueStep):
        return (CAPTION_APPLY_KIND, step.name, None, "verb:" + step.verb, None, None, None, "S")
    if isinstance(step, VerbPresentationStep):
        return (VERB_PRESENTATION_KIND, None, None, "verb:" + step.verb,
                step.availability, step.background_index, None, key_for_form(step.key), step.label or "")
    if isinstance(step, RoomNoticeStep):
        target = (f"var:{step.response_name}" if step.response_name is not None else
                  f"color:{step.color_index}" if step.color_index is not None else None)
        source = ("caption:" + step.caption_name if step.caption_name is not None else
                  "var:" + step.value_name if step.value_name is not None else None)
        return (step.action_kind, source,
                step.suffix or None, target,
                step.clip_right, step.x, step.y, step.alignment or "S", step.text,
                *((step.parts,) if step.parts else (False,) if not step.imprint else ()))
    if isinstance(step, VoiceLineStep):
        placement = step.placement
        point = (placement.x, placement.y, placement.alignment) if placement else (320, 100, "S")
        return (THOUGHT_KIND if step.thought else "Gesprochene Zeile", step.actor_id, None, step.sound_id,
                1, *point, step.text,
                *((placement.clip_right,) if placement is not None and placement.clip_right is not None else ()))
    if isinstance(step, ShuffleStateListStep):
        return (SHUFFLE_STATE_LIST_KIND, None, None, step.list_id, step.first, step.last, None, "S")
    if isinstance(step, SavedActorPositionStep):
        kind = WALK_TO_SAVED_POSITION_KIND if step.walk else SAVED_ACTOR_POSITION_KIND
        return (kind, step.actor_id, "var:" + step.y_value, "var:" + step.x_value,
                None, None, None, "S")
    if isinstance(step, StopAllMusicStep):
        return (STOP_ALL_MUSIC_KIND, None, None, None, None, None, None, "S")
    if isinstance(step, StopOtherScriptsStep):
        return (STOP_OTHER_SCRIPTS_KIND, None, None, None, None, None, None, "S")
    if isinstance(step, ClearMusicQueueStep):
        return (CLEAR_MUSIC_QUEUE_KIND, None, None, None, None, None, None, "S")
    if isinstance(step, QueueMusicStartStep):
        return (QUEUE_MUSIC_KIND, step.source, None, step.music_id, step.beat, None, None, "S")
    if isinstance(step, SampleMusicQueueStep):
        return (MUSIC_QUEUE_VALUE_KIND, MUSIC_QUEUE_QUERIES[step.query][0], None, "var:" + step.name, None, None, None, "S")
    if isinstance(step, ReadMasterMusicLevelStep):
        return (MASTER_MUSIC_LEVEL_READ, None, None, "var:" + step.name, None, None, None, "S")
    if isinstance(step, MusicPlaybackStep):
        return (MUSIC_PLAYBACK_ACTIONS[step.operation], None, None, step.music_id,
                step.value, None, None, "S")
    if isinstance(step, MusicPartStep):
        return (MUSIC_PART_ACTIONS[step.operation], None, None, part_target(step.music_id, step.channel),
                step.percent, None, None, "S")
    if isinstance(step, AssignMusicGroupStep):
        return (ASSIGN_MUSIC_GROUP, step.music_id, None, group_target(step.group), None, None, None, "S")
    if isinstance(step, SetMusicGroupLevelStep):
        return (SET_MUSIC_GROUP_LEVEL, None, None, group_target(step.group), step.percent, None, None, "S")
    if isinstance(step, SetMusicGroupCapacityStep):
        return (SET_MUSIC_GROUP_CAPACITY, None, None, group_target(step.group), step.capacity or 8, None, None, "S")
    if isinstance(step, SetMasterMusicLevelStep):
        target, amount = (("var:" + step.value, None) if isinstance(step.value, str) else ("fixed", step.value))
        return (MASTER_MUSIC_LEVEL_SET, None, None, target, amount, None, None, "S")
    if isinstance(step, SampleMusicStatusStep):
        return (MUSIC_STATUS_VALUE_KIND, step.music_id, None, "var:" + step.name, None, None, None, "S")
    if isinstance(step, HeldKeySample):
        key = next((name for name, code in HELD_KEY_NAMES.items() if code == step.code), None)
        return (HELD_KEY_ACTION, key, None, "var:" + step.name, None, None, None, "S")
    if isinstance(step, SetActorApproachWidthStep):
        return (ACTOR_APPROACH_WIDTH_SET, step.actor_id, None, None, step.width, None, None, "S")
    if isinstance(step, SampleActorApproachWidthStep):
        return (ACTOR_APPROACH_WIDTH_READ, step.actor_id, None, "var:" + step.name, None, None, None, "S")
    if isinstance(step, ActorLocalReadStep):
        return (ACTOR_VALUE_READ_KIND, step.ref.actor, None, "var:" + step.name, None, step.ref.slot, None, "S")
    if isinstance(step, ActorLocalWriteStep):
        return (ACTOR_VALUE_SET_KIND, step.ref.actor, None, None, step.value, step.ref.slot, None, "S")
    if isinstance(step, SampleGameStateStep):
        return (GAME_STATE_VALUE_KIND, step.source, None, "var:" + step.name, None, None, None, "S")
    if isinstance(step, SampleRoomBoxStep):
        kind = next(name for name, mode in ROOM_BOX_ACTIONS.items() if mode is step.query.kind)
        x, y = step.query.point or (None, None)
        return (kind, None, None, "var:" + step.name, None, x, y, "S")
    if isinstance(step, SampleActorAtPoint):
        return (ACTOR_AT_POINT_KIND, step.actor, None, "var:" + step.name, None, step.x, step.y, "S")
    if isinstance(step, SamplePlayfieldPixelStep):
        return (PLAYFIELD_PIXEL_VALUE, None, None, "var:" + step.name, None, step.x, step.y, "S")
    if isinstance(step, SamplePaletteColorStep):
        return (PALETTE_LOOKUP_KIND, None, None, "var:" + step.name, None, None, None, "S", "#" + bytes(step.rgb).hex())
    if isinstance(step, SampleActionPositionStep):
        return (ACTION_POSITION_KIND, f"{step.verb}:{step.axis}", None, "var:" + step.name, None, None, None, "S")
    if isinstance(step, SampleScreenActionStep):
        return (SCREEN_ACTION_VALUE_KIND, None, None, "var:" + step.name, None, None, None, "S")
    if isinstance(step, SampleCalendarValueStep):
        return (CALENDAR_VALUE_KIND, step.part, None, "var:" + step.name, None, None, None, "S")
    if isinstance(step, SampleRoomPositionStep):
        if step.axis == "direction":
            return (OBJECT_DIRECTION_VALUE_KIND, step.subject, None, "var:" + step.name, None, None, None, "S")
        return (ROOM_POSITION_VALUE_KIND, f"{step.subject_kind}:{step.axis}:{step.subject}",
                None, "var:" + step.name, None, None, None, "S")
    if isinstance(step, CalculateWithNamedFormula):
        return (NAMED_CALCULATION_KIND, step.calculation_id, None, "var:" + step.target,
                None, None, None, "S", step.arguments)
    if isinstance(step, CalculateGameValueStep):
        return (CALCULATE_GAME_VALUE_KIND, str(step.left), str(step.right), step.form_target(),
                None, None, None, "S", step.operator)
    if isinstance(step, MeasureGameValueGapStep):
        kind = ROOM_POINT_DISTANCE_KIND if step.point is not None else GAME_VALUE_GAP_KIND
        return (kind, "var:" + step.left, "var:" + step.right, "var:" + step.name,
                None, *(step.point or (None, None)), "S")
    if isinstance(step, SelectGameValueStep):
        return (CHOICE_GAME_VALUE_KIND, "var:" + step.index, None, "var:" + step.name,
                step.fallback, None, None, "S", "\n".join(map(str, step.values)))
    if isinstance(step, SetGameVariableStep):
        if is_puzzle_flag(step.name):
            return (PUZZLE_FLAG_SET if step.value else PUZZLE_FLAG_CLEAR,
                    None, None, puzzle_flag_label(step.name), None, None, None, "S")
        if isinstance(step.value, str):
            kind = CAPTURE_CUE_VALUE_KIND if step.capture_at_cue_start else COPY_GAME_VALUE_KIND
            return kind, "var:" + step.value, None, "var:" + step.name, None, None, None, "S"
        if step.random_upper is not None:
            return ("Spielvariable zufällig setzen", None, None, "var:" + step.name,
                    step.value, step.random_upper, None, "S")
        return ("Spielvariable ändern" if step.relative else "Spielvariable setzen",
                None, None, "var:" + step.name, step.value, 320, 100, "S")
    if isinstance(step, ObjectClassStep):
        kind = ("Objekt unanklickbar" if step.enabled else "Objekt anklickbar") if step.class_id == 32 else (
            "Objektklasse setzen" if step.enabled else "Objektklasse entfernen")
        return (kind, None, None, step.hotspot_id, step.class_id, 320, 100, "S")
    if isinstance(step, RemovePlacedPropStep):
        return (REMOVE_PLACED_PROP_KIND, None, None, step.target, None, None, None, "S")
    if isinstance(step, StampRoomObjectStep):
        return (STAMP_ROOM_OBJECT, None, None, step.hotspot_id, step.state,
                *(step.position if step.position is not None else (None, None)), "S")
    if isinstance(step, MoveObjectStep):
        return ("Objekt versetzen", None, None, step.hotspot_id, 1, step.x, step.y, "S")
    if isinstance(step, RenameActorStep):
        return (ACTOR_RENAME_KIND, step.actor_id, None, None, None, None, None, "S", step.name)
    if isinstance(step, RenameObjectStep):
        return ("Objekt umbenennen", None, None, step.hotspot_id, 1, 320, 100, "S", step.name)
    return ("Objektzustand setzen", None, None, step.hotspot_id, step.state, 320, 100, "S")


def modify_sequence_step(raw: str, identity: str, step_number: int | float | None,
                         direction: str) -> str:
    """Move one authored step or remove it; deleting the last step removes its binding."""
    document = parse_document(raw)
    if step_number is None or type(step_number) not in (int, float) or int(step_number) != step_number:
        raise ValueError("Bitte einen Schritt wählen")
    sequences = list(document.interaction_sequences)
    index = next((i for i, item in enumerate(sequences) if _identity(item) == identity), None)
    if index is None:
        raise ValueError("Bitte eine vorhandene Interaktion wählen")
    steps = list(sequences[index].steps)
    selected = int(step_number)
    if not 0 <= selected < len(steps):
        raise ValueError("Schritt existiert nicht")
    if sequences[index].story_finale and (isinstance(steps[selected],EndGameStep)
            or direction=="Nach unten" and selected==len(steps)-2):
        raise ValueError("Das Story-Spielende bleibt der letzte Schritt.")
    if direction == "Entfernen":
        steps.pop(selected)
    elif direction in ("Nach oben", "Nach unten"):
        other = selected + (-1 if direction == "Nach oben" else 1)
        if not 0 <= other < len(steps):
            raise ValueError("Schritt ist bereits am Rand")
        steps[selected], steps[other] = steps[other], steps[selected]
    else:
        raise ValueError("Unbekannte Bearbeitung")
    if steps:
        sequences[index] = replace(sequences[index], steps=tuple(steps))
    else:
        sequences.pop(index)
    return _checked(replace(document, interaction_sequences=tuple(sequences)))


def _checked(document: GameDocument) -> str:
    encoded = canonical_json(document)
    parse_document(encoded)
    return encoded
