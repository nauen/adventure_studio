"""Versioned, declarative SCUMM project document and deterministic exporter.

No script strings or executable code are accepted from a project document.
The existing room compiler validates names, geometry, palette and references.
"""

from __future__ import annotations

import base64
import json
from itertools import chain
import re
import sys
import unicodedata
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from .scumm_music_loop import (ClearMusicLoopStep, MusicLoopStep, MusicPositionStep,
                               music_beat_coordinates, music_loop_arguments)
from .scumm_music_queue import ClearMusicQueueStep, QueueMusicStartStep, SampleMusicQueueStep, plan_queued_music
from .palette_animation import PaletteCycle
from .scumm_costume import (CostumeAnimation, CostumeAsset, CostumeDirection, CostumeLayerTrack,
                           CostumeFrame, validate_costume, write_costume_sources)
from .scumm_boxedit_compiler import NativeBoxeditLayout
from .scumm_actor_movement_animation import ActorMovementAnimationStep, movement_animation_index
from .scumm_actor_cadence import ActorAnimationCadenceStep, ActorWalkPaceStep
from .scumm_actor_reset import ActorResetStep
from .scumm_actor_leave import ActorLeaveStep
from .scumm_queued_actor_turn import ActorTurnPolicyStep, QueuedActorTurnStep
from .scumm_actor_scale import ActorScaleStep
from .scumm_actor_paths import ActorPathPolicyStep
from .scumm_actor_palette_mapping import (ActorPaletteStep, CLASSIC_ACTOR_SHADOW_COLOR,
                                          resolve_actor_palette_operands)
from .scumm_palette_transition import RoomPaletteTransition
from .scumm_room_routes import room_route_aliases
from .scumm_frame_wait import StopActiveMessage, WaitForActiveMessage, WaitScriptUpdates
from .scumm_room_palette_actions import RoomColor, RoomLight, RoomPaletteTransfer
from .scumm_room_shadow import ActorShadowStep, RoomShadowStep
from .scumm_room_cycle_speed import RoomCycleSpeed, cycle_speed_scummc
from .scumm_room_palette_sets import RoomPaletteSet, RoomPaletteSwitch, room_palette_set_index
from .scumm_room_transitions import room_transition_argument
from .scumm_classic_voice import check_voice_marks
from .scumm_speech_placement import SpeechPlacement
from .scumm_queued_game_actions import AuthoredPlayerCommand, QueuedGameActionStep
from .scumm_glyph_code_copy import CopyGlyphCodeStep, GlyphCodeSource
from .scumm_live_caption import CAPTION_STEP_TYPES, SetCaptionValueStep, ClearCaptionValueStep, ApplyCaptionValueStep, caption_value_names
from .scumm_room_notice import NoticePart, RoomNoticeStep
from .scumm_zone_trigger import WalkZoneTrigger
from .scumm_cue_cases import CueCase, CueCases
from .scumm_condition_groups import condition_group_spans, fold_condition_rows
from .scumm_cue_repeat import CueRepeatAction
from .scumm_cue_condition import BranchCue, ContinueCueIf, CueComparison, cue_call_values, local_cue_value, walk_cue_actions
from .scumm_cue_local_layout import CueLocalLayout, CueTemporaryValue
from .scumm_named_calculation import CalculateWithNamedFormula, NamedCalculation, calculation_symbol
from .scumm_value_calculation import CalculateGameValueStep
from .scumm_stamp_room_object import StampRoomObjectStep
from .scumm_action_room_image import RoomActionImageStep, verb_bitmap_position
from .scumm_actor_point_query import ANY_ACTOR, SampleActorAtPoint
from .scumm_playfield_pixel import SamplePlayfieldPixelStep
from .scumm_palette_lookup import SamplePaletteColorStep
from .scumm_player_switch import ORIGINAL_PLAYER, SwitchPlayerStep
from .scumm_game_state_sample import SampleGameStateStep, game_state_expression, game_state_source_choices, object_state_subject, sound_state_subject
from .scumm_room_box_queries import RoomBoxQuery, SampleRoomBoxStep
from .scumm_held_key import HeldKeySample
from .scumm_actor_local_value import ActorLocalValue, ActorLocalReadStep, ActorLocalWriteStep
from .scumm_actor_approach_width import SetActorApproachWidthStep, SampleActorApproachWidthStep
from .studio_screen_overlay import ScreenOverlayStep
from .scumm_room_object_start import (StartRoomObjectStep, StopRoomObjectStep,
                                     validate_room_object_start, validate_room_object_stop)
from .scumm_membership import ChoiceValue, intersect_domains, membership_ranges, membership_values
from .scumm_state_grid import StateGrid, dynamic_grid_cell, state_grid_cell, state_grid_symbol
from .scumm_state_lists import (ShuffleStateListStep, StateList, dynamic_state_list_cell,
                                state_list_cell, state_list_symbol)
from .scumm_custom_verbs import ActionBarPositionStep, ActionBarSlotStep, CustomVerb, validate_custom_verbs
from .scumm_action_position import SampleActionPositionStep
from .scumm_verb_presentation import (FALLBACK_GAME_VERBS, SCREEN_VERBS, VerbIconBinding, VerbPresentationStep,
                                     VerbSnapshotStep, validate_cursor_action_order, ClassicPresentation, decode_classic_presentation)
from .scumm_costume_sound import CostumeSoundBinding, costume_sound_table
from .scumm_music_stop_all import StopAllMusicStep
from .scumm_music_master_level import ReadMasterMusicLevelStep, SetMasterMusicLevelStep
from .scumm_music_playback import MusicPlaybackStep, music_jump_hook_ids
from .scumm_music_parts import MusicPartStep
from .studio_midi_tracks import midi_playing_channels
from .scumm_music_groups import (AssignMusicGroupStep, MusicGroup, MUSIC_GROUP_STEP_TYPES,
                                 SetMusicGroupCapacityStep, SetMusicGroupLevelStep)
from .scumm_direction import actor_facing_angle
from .scumm_proximity import DISTANCE_KIND, DistanceEndpoint, DistancePredicate
from .scumm_native_predicates import (ACTOR_ANIMATION_COUNT, ACTOR_LAYER, ACTOR_ELEVATION, ACTOR_SCALE_X, ACTOR_COSTUME, ACTOR_CURRENT_ANIMATION, ACTOR_FACING, ACTOR_MOVING, ACTOR_IN_ROOM, ACTIVE_PLAYER, ROOM_POSITION,
                                     ASSIGNED_WALKBOX, GEOMETRIC_WALKBOX, INVENTORY_COUNT, INVENTORY_POSSESSED, OBJECT_CLASS,
                                     ActorAnimationCountPredicate, ActorLayerPredicate, ActorElevationPredicate, ActorCurrentScalePredicate, ActorCostumePredicate, ActorCurrentAnimationPredicate, ActorFacingPredicate, ObjectClassPredicate,
                                     RoomPositionPredicate, InventoryCountPredicate, InventoryPositionPredicate, INVENTORY_POSITION, EMPTY_INVENTORY_POSITION, NativePredicate, RuntimePredicate,
                                     actor_animation_index, native_predicate_dict, native_predicate_source)
from .scumm_walk_target import FaceActorTargetStep, PlaceActorAtObjectStep, WalkActorTargetStep, validate_actor_target

from .scumm_cursor import CursorAppearance, ObjectImageCursorStep, PlayfieldCursorStep, RestoreProjectCursorStep, standard_project_cursor
from .scumm_assets import (AUTHORED_OBJECT_CLASS_SLOTS, DEFAULT_INVENTORY_LAYOUT, inventory_layout, CameraCue, CombineRule, ObjectImageState, RoomAsset, RoomHotspot, ScaleCurve, TalkChoice,
                           TalkRule, UseRule, Walkbox, ZPlane, _room_matrix_bytes, _validate, validate_exit_destination, validate_inventory_references, validate_combination_references, tracked_passages, write_game_sources, talk_opening_line_id)
from .targets import MAX_PROJECT_ROOMS, RoomGeometry, validate_project_room_count
from .studio_native_device_sound import (NativeDeviceSoundAsset, decode_device_sound, encode_device_sound,
                                        native_device_sound_files, validate_device_sound_targets)
from .scumm_charset_switch import TextCharsetColorsStep, TextCharsetStep
from .studio_native_charset_assignment import (NativeCharsetAssignment, encode_charset_assignment,
                                               decode_charset_assignment)


@dataclass(frozen=True)
class ActorAsset:
    """An authored native Actor symbol with an initial room placement."""

    id: str
    costume: str
    room: str
    x: int
    y: int
    direction: str = "S"
    display_name: str | None = None
    initial_animation: str | None = None
    initial_zclip: int = 0
    reset_zclip_on_room_entry: bool = False
    room_zclips: tuple[tuple[str, int], ...] = ()
    restore_profile_on_entry: bool = False
    talk_hotspot: str | None = None
    talk_cue: str | None = None
    walk_cue: str | None = None
    costume_sounds: tuple[CostumeSoundBinding, ...] = ()


@dataclass(frozen=True)
class ActorCountCondition:
    actor_id: str
    minimum_count: int


@dataclass(frozen=True)
class ObjectStateEffect:
    room: str
    hotspot_id: str
    state: int


@dataclass(frozen=True)
class AnimationRule:
    condition: ActorCountCondition
    effect: ObjectStateEffect


@dataclass(frozen=True)
class AnimationInputRule:
    """Branch on an object verb before/after a native costume COUNT marker."""

    actor_id: str
    room: str
    hotspot_id: str
    verb: str
    before_count: int
    on_time: ObjectStateEffect
    too_late: ObjectStateEffect


@dataclass(frozen=True)
class AnimationTrigger:
    """Replay a named native Costume animation through a room object's verb."""

    actor_id: str
    room: str
    hotspot_id: str
    verb: str
    animation: str


@dataclass(frozen=True)
class AnimateActorStep:
    actor_id: str
    animation: str


@dataclass(frozen=True)
class SetGameVariableStep:
    name: str
    value: int | str
    relative: bool = False
    random_upper: int | None = None
    capture_at_cue_start: bool = False

    def __post_init__(self):
        if self.random_upper is None:
            return
        if (self.relative or type(self.value) is not int or type(self.random_upper) is not int
                or not -32768 <= self.value <= self.random_upper <= 32767):
            raise ValueError("Zufallswerte brauchen zwei ganze SCUMM-Grenzen in aufsteigender Reihenfolge.")
        # The stock v6 opcodes draw one 15-bit value before reducing the
        # range, so any positions beyond the first 32,768 are unreachable.
        if self.random_upper - self.value > 32767:
            raise ValueError("Der native Zufallsbereich kann höchstens 32768 verschiedene Werte erreichen.")


VALUE_COMPARISON_OPERATORS = ("==", "!=", "<", "<=", ">", ">=", "one_of")
ComparisonValue = ChoiceValue | tuple[ChoiceValue, ...]


CHOICE_GAME_VALUE_KIND = "Wert anhand einer Auswahl setzen"
GAME_VALUE_GAP_KIND = "Abweichung zweier Spielwerte berechnen"
ROOM_POINT_DISTANCE_KIND = "Abstand zu einem Raumpunkt speichern"
ROOM_POSITION_VALUE_KIND = "Raumposition als Spielwert speichern"
OBJECT_DIRECTION_VALUE_KIND = "Objektausrichtung als Spielwert speichern"
OBJECT_IMAGE_MEASURES = {
    "x": "Bildkante links",
    "y": "Bildkante oben",
    "width": "Bildbreite",
    "height": "Bildhöhe",
}


@dataclass(frozen=True)
class SampleRoomPositionStep:
    name: str
    subject_kind: str
    axis: str
    subject: str

    def __post_init__(self):
        axes = {"actor": ("x", "y"), "object": ("x", "y", "direction"),
                "object-image": OBJECT_IMAGE_MEASURES}
        if (not isinstance(self.subject_kind, str) or not isinstance(self.axis, str) or self.axis not in axes.get(self.subject_kind, ())
                or not isinstance(self.subject, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", self.subject)):
            raise ValueError("Für die Position eine Figur, einen Anlaufpunkt oder eine Objekt-Bildeigenschaft wählen.")


CALENDAR_VALUE_KIND = "Datum oder Uhrzeit als Spielwert speichern"
CALENDAR_PARTS = {
    "year": ("Jahr", "VAR_TIMEDATE_YEAR + 1900"),
    "month": ("Monat", "VAR_TIMEDATE_MONTH + 1"),
    "day": ("Tag", "VAR_TIMEDATE_DAY"),
    "hour": ("Stunde", "VAR_TIMEDATE_HOUR"),
    "minute": ("Minute", "VAR_TIMEDATE_MINUTE"),
}


@dataclass(frozen=True)
class SampleCalendarValueStep:
    name: str
    part: str

    def __post_init__(self):
        if not isinstance(self.part, str) or self.part not in CALENDAR_PARTS:
            raise ValueError("Für Datum oder Uhrzeit Jahr, Monat, Tag, Stunde oder Minute wählen.")


SCREEN_ACTION_VALUE_KIND = "Spielaktion unter dem Mauszeiger speichern"


@dataclass(frozen=True)
class SampleScreenActionStep:
    name: str


MUSIC_STATUS_VALUE_KIND = "Musikstatus als Spielwert speichern"


@dataclass(frozen=True)
class SampleMusicStatusStep:
    name: str
    music_id: str


@dataclass(frozen=True)
class MeasureGameValueGapStep:
    name: str
    left: str
    right: str
    point: tuple[int, int] | None = None

    def __post_init__(self):
        if self.point is not None and (not isinstance(self.point, tuple) or len(self.point) != 2
                                       or any(type(v) is not int or v < 0 for v in self.point)):
            raise ValueError("Der feste Raumpunkt benötigt zwei ganze positive oder null Koordinaten.")


@dataclass(frozen=True)
class SelectGameValueStep:
    name: str
    index: str
    values: tuple[ChoiceValue, ...]
    fallback: ChoiceValue | None = None

    def __post_init__(self):
        if not isinstance(self.values, tuple):
            raise ValueError("Werte für die Auswahl brauchen eine geordnete Liste.")
        membership_values(self.values)
        if self.fallback is not None:
            membership_values((self.fallback,))


def game_variable_symbol(name: str) -> str:
    if not isinstance(name, str) or re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}", name) is None:
        raise ValueError("Game variable needs an ASCII identifier of 1 to 32 characters")
    return "ASGameVar_" + name


PUZZLE_FLAG_SET = "Spielmarke setzen"
PUZZLE_FLAG_CLEAR = "Spielmarke zurücksetzen"
PUZZLE_FLAG_ACTIONS = (PUZZLE_FLAG_SET, PUZZLE_FLAG_CLEAR)


def puzzle_flag_reference(label: str) -> str:
    from unicodedata import category, normalize
    from urllib.parse import quote

    if not isinstance(label, str):
        raise ValueError("Bitte eine Spielmarke wählen oder benennen.")
    name = normalize("NFC", label.strip())
    if not name or any(category(char) in ("Cc", "Cs") for char in name):
        raise ValueError("Bitte eine Spielmarke ohne Steuerzeichen benennen.")
    return "flag:" + quote(name, safe="")


def puzzle_flag_label(reference: str) -> str:
    from urllib.parse import unquote

    if not is_puzzle_flag(reference):
        raise ValueError("Bitte eine Spielmarke wählen.")
    name = unquote(reference[5:], errors="strict")
    if puzzle_flag_reference(name) != reference:
        raise ValueError("Die Spielmarke hat keinen gültigen Namen.")
    return name


def puzzle_flag_form_choices(document):
    return [(f"{puzzle_flag_label(reference)}: {'gesetzt' if bit else 'nicht gesetzt'}",
             f"mark:{bit}:{reference[5:]}")
            for reference in puzzle_flag_names(document) for bit in (1, 0)]


def puzzle_flag_form_target(target, value):
    if isinstance(target, str) and target.startswith("var:flag:"):
        return f"mark:{value}:{target[9:]}"
    return target


def puzzle_flag_form_value(target):
    if not isinstance(target, str) or not target.startswith("mark:"):
        return None
    _, bit, name = target.split(":", 2)
    reference = "flag:" + name
    puzzle_flag_symbol(reference)
    if bit not in ("0", "1"):
        raise ValueError("Spielmarke: gesetzt oder nicht gesetzt wählen.")
    return "var:" + reference, int(bit)


def is_puzzle_flag(name) -> bool:
    return isinstance(name, str) and name.startswith("flag:")


def puzzle_flag_symbol(name: str) -> str:
    from hashlib import sha256

    label = puzzle_flag_label(name)
    if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}", label):
        return "ASGameFlag_" + label
    return "ASGameFlag_U_" + sha256(label.encode("utf-8")).hexdigest()[:32]


def puzzle_flag_names(document: GameDocument) -> tuple[str, ...]:
    return tuple(sorted(name for name in authored_value_references(document) if is_puzzle_flag(name)))


def game_value_expression(name: str) -> str:
    if is_puzzle_flag(name):
        return puzzle_flag_symbol(name)
    grid = state_grid_cell(name)
    if grid is not None:
        key, row, column = grid
        return f"{state_grid_symbol(key)}[{row},{column}]"
    live_grid = dynamic_grid_cell(name)
    if live_grid is not None:
        key, *axes = live_grid
        row, column = (f"{game_variable_symbol(index)} - 1" if isinstance(index, str)
                       else str(index - 1) for index in axes)
        return f"{state_grid_symbol(key)}[{row},{column}]"
    dynamic = dynamic_state_list_cell(name)
    if dynamic is not None:
        key, variable = dynamic
        return f"{state_list_symbol(key)}[{game_variable_symbol(variable)} - 1]"
    cell = state_list_cell(name)
    return f"{state_list_symbol(cell[0])}[{cell[1]}]" if cell else game_variable_symbol(name)


def requires_ordered_value_commit(step) -> bool:
    if isinstance(step, (ObjectImageCursorStep, MusicPartStep, MusicPlaybackStep, *MUSIC_GROUP_STEP_TYPES)):
        return True
    if isinstance(step, ObjectStateStep) and step.is_remote:
        # A later read (or background write) must not be reordered by Escape.
        return True
    return isinstance(step, CAPTION_STEP_TYPES) or (isinstance(step, RoomCueStep) and step.operation in SCRIPT_CACHE_OPCODES) or isinstance(step, (BranchCue, CueCases, GameplayControlStep, RemapSharedRoomRouteStep, CalculateGameValueStep, CalculateWithNamedFormula, SelectGameValueStep, MeasureGameValueGapStep, ShuffleStateListStep, SampleGameStateStep, SampleRoomPositionStep, SampleRoomBoxStep, ActorLocalReadStep, ActorLocalWriteStep, SetActorApproachWidthStep, SampleActorApproachWidthStep, SampleCalendarValueStep, SampleScreenActionStep, SamplePaletteColorStep, SampleMusicStatusStep, SampleMusicQueueStep, ReadMasterMusicLevelStep, SetMasterMusicLevelStep, QueueMusicStartStep, ClearMusicQueueStep, StopAllMusicStep)) or (
        isinstance(step, SetGameVariableStep) and (step.random_upper is not None
                                                   or isinstance(step.value, str)
                                                   or dynamic_state_list_cell(step.name) is not None
                                                   or dynamic_grid_cell(step.name) is not None))


def relative_value_snapshot_names(steps) -> set[str]:
    """An absolute assignment anchors the Escape result without an entry snapshot."""
    assigned = {step.name for step in steps
                if isinstance(step, SetGameVariableStep) and not step.relative}
    return {step.name for step in steps
            if isinstance(step, SetGameVariableStep) and step.relative} - assigned


def game_value_snapshot(name: str) -> str:
    grid = state_grid_cell(name)
    if grid is not None:
        key, row, column = grid
        return f"ASBeforeGrid_{key}_{row}_{column}"
    cell = state_list_cell(name)
    return f"ASBeforeList_{cell[0]}_{cell[1]}" if cell else f"ASBefore_{name}"


@dataclass(frozen=True)
class ObjectClassStep:
    hotspot_id: str
    class_id: int
    enabled: bool


@dataclass(frozen=True)
class MoveObjectStep:
    hotspot_id: str
    x: int
    y: int


REMOVE_PLACED_PROP_KIND = "Eingesetzte Requisite entfernen"


@dataclass(frozen=True)
class RemovePlacedPropStep:
    target: str


ACTOR_RENAME_KIND = "Figur umbenennen"


@dataclass(frozen=True)
class RenameActorStep:
    actor_id: str
    name: str

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Der neue Figurenname darf nicht leer sein.")
        if any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in self.name):
            raise ValueError("Der Figurenname darf keine Steuerzeichen enthalten.")


@dataclass(frozen=True)
class RenameObjectStep:
    hotspot_id: str
    name: str


@dataclass(frozen=True)
class ObjectStateStep:
    hotspot_id: str
    state: int

    @property
    def is_remote(self) -> bool:
        return isinstance(self.hotspot_id, str) and "::" in self.hotspot_id


# A classic v6 script slot stores signed 32-bit delay ticks at 60 Hz.
MAX_NATIVE_DELAY_SECONDS = ((1 << 31) - 1) // 60


@dataclass(frozen=True)
class DelayStep:
    seconds: int

    def __post_init__(self):
        if type(self.seconds) is not int or not 1 <= self.seconds <= MAX_NATIVE_DELAY_SECONDS:
            raise ValueError(f"Warten benötigt 1 bis {MAX_NATIVE_DELAY_SECONDS} ganze Sekunden "
                             "(Timergrenze von SCUMM v6).")


# ScummC emits a signed 16-bit stack operand for a single numeric literal.
MAX_OBJECT_WINDOW_SECONDS = (1 << 15) - 1


@dataclass(frozen=True)
class TimedObjectStateStep:
    """Start a nonblocking, guarded room-local object-state transition."""
    hotspot_id: str
    seconds: int
    active_state: int
    expired_state: int


@dataclass(frozen=True)
class MoveActorStep:
    actor_id: str
    x: int
    y: int


SAVED_ACTOR_POSITION_KIND = "Figur an gespeicherte Position setzen"
WALK_TO_SAVED_POSITION_KIND = "Figur zu gespeicherter Position laufen lassen"
SAVED_ACTOR_POSITION_KINDS = (SAVED_ACTOR_POSITION_KIND, WALK_TO_SAVED_POSITION_KIND)


@dataclass(frozen=True)
class SavedActorPositionStep:
    actor_id: str
    x_value: str
    y_value: str
    walk: bool = False


@dataclass(frozen=True)
class TransferActorZClipStep:
    actor_id: str
    room: str
    x: int
    y: int
    plane: int


@dataclass(frozen=True)
class WalkActorStep:
    actor_id: str
    x: int
    y: int


@dataclass(frozen=True)
class FollowActorCameraStep:
    """Follow a named room Actor, or the current player when no fixed ID is stored."""
    actor_id: str | None

    @property
    def actor_symbol(self) -> str:
        return "VAR_EGO" if self.actor_id is None else self.actor_id


@dataclass(frozen=True)
class PanCameraStep:
    """Pan the genuine stock ScummVM camera to a fixed or a stored world X."""
    x: int | str


@dataclass(frozen=True)
class SetCameraStep:
    """Cut immediately to a fixed or a stored world X."""
    x: int | str


@dataclass(frozen=True)
class CameraScrollRangeStep:
    """Set a horizontal camera-center range, or restore the native room span."""
    left: int | None = None
    right: int | None = None

    def __post_init__(self):
        if self.left is None and self.right is None:
            return
        if type(self.left) is not int or type(self.right) is not int or not 0 <= self.left <= self.right:
            raise ValueError("Für den Kamerabereich zuerst die linke, dann die rechte X-Grenze wählen.")


@dataclass(frozen=True)
class WaitCameraStep:
    """Block the native sequence until the engine completes camera travel."""


@dataclass(frozen=True)
class StopActorStep:
    actor_id: str


@dataclass(frozen=True)
class WaitActorStep:
    actor_id: str
    event: str = "movement"

    def __post_init__(self):
        if self.event not in ("movement", "redraw"):
            raise ValueError("Für die Figur auf Bewegung oder Bildaktualisierung warten.")


@dataclass(frozen=True)
class WaitActorDrawIdleStep:
    actor_id: str
    updates: int
    name: str

    def __post_init__(self):
        if type(self.updates) is not int or not 1 <= self.updates <= 120:
            raise ValueError("Die Frist muss 1 bis 120 Spielaktualisierungen betragen.")
        game_variable_symbol(self.name)


def validate_timed_wait_seconds(seconds):
    # ScummC pushes the author-entered seconds as a signed literal.
    if type(seconds) is not int or not 1 <= seconds <= 32767:
        raise ValueError("Die maximale Wartezeit braucht 1 bis 32767 ganze Sekunden.")


@dataclass(frozen=True)
class WaitRoomObjectStep:
    object_id: str
    timeout_seconds: int

    def __post_init__(self):
        validate_timed_wait_seconds(self.timeout_seconds)


@dataclass(frozen=True)
class WaitAnimationMarkerStep:
    actor_id: str
    marker: int
    timeout_seconds: int

    def __post_init__(self):
        ActorAnimationCountPredicate(self.actor_id, ">=", self.marker)
        validate_timed_wait_seconds(self.timeout_seconds)


@dataclass(frozen=True)
class ActorZClipStep:
    actor_id: str
    plane: int  # -1 restores the authored room profile; 0 restores native walkbox clipping


ACTOR_DRAW_LAYER_KIND = "Zeichenreihenfolge der Figur ändern"


@dataclass(frozen=True)
class ActorDrawLayerStep:
    """Set the figure's draw order without changing its position or mask."""
    actor_id: str
    layer: int

    def __post_init__(self):
        # This version emits a single signed ScummC immediate. The engine
        # storage is wider; do not silently wrap an out-of-range literal.
        if type(self.layer) is not int or not -32768 <= self.layer <= 32767:
            raise ValueError("Die Zeichenreihenfolge braucht eine ganze Zahl von −32768 bis 32767.")


ACTOR_ELEVATION_KIND = "Figur anheben oder absenken"


@dataclass(frozen=True)
class ActorElevationStep:
    """Set the rendered height above the actor's unchanged floor position."""
    actor_id: str
    height: int

    def __post_init__(self):
        if type(self.height) is not int or not -32768 <= self.height <= 32767:
            raise ValueError("Die Höhe braucht eine ganze Pixelzahl von −32768 bis 32767.")

    def operation(self) -> str:
        return f"setActorElevation({self.height});"


@dataclass(frozen=True)
class ActorTalkColorStep:
    actor_id: str
    color: int


@dataclass(frozen=True)
class ActorTalkPositionStep:
    actor_id: str
    x: int
    y: int


@dataclass(frozen=True)
class FaceActorStep:
    actor_id: str
    direction: str


@dataclass(frozen=True)
class PickupObjectStep:
    hotspot_id: str


INVENTORY_GIVE_KIND = "Gegenstand an Figur geben"
INVENTORY_RETURN_KIND = "Gegenstand von Figur zurückholen"
INVENTORY_HANDOFF_KINDS = (INVENTORY_GIVE_KIND, INVENTORY_RETURN_KIND)


ACTOR_COSTUME_CHANGE_KIND = "Kostüm wechseln"
COSTUME_PRELOAD_KIND = "Kostüm vorladen"
COSTUME_PROTECTION_LABELS = {"lock": "Kostüm im Speicher halten", "unlock": "Kostüm-Speicherschutz aufheben"}
COSTUME_EVICTION_HINT_KIND = "Kostüm zur Freigabe vormerken"
COSTUME_CACHE_KINDS = (COSTUME_PRELOAD_KIND, *COSTUME_PROTECTION_LABELS.values(), COSTUME_EVICTION_HINT_KIND)


@dataclass(frozen=True)
class ActorCostumeStep:
    actor_id: str
    costume: str


@dataclass(frozen=True)
class CostumePreloadStep:
    costume: str


@dataclass(frozen=True)
class CostumeProtectionStep:
    costume: str
    operation: str


@dataclass(frozen=True)
class CostumeEvictionHintStep:
    costume: str


@dataclass(frozen=True)
class InventoryHandoffStep:
    hotspot_id: str
    actor_id: str
    to_actor: bool


@dataclass(frozen=True)
class CombineInventoryStep:
    result_id: str


@dataclass(frozen=True)
class ChangeRoomStep:
    room: str


@dataclass(frozen=True)
class RemapSharedRoomRouteStep:
    route_id: str
    room: str


@dataclass(frozen=True)
class RoomPreloadStep:
    room: str


@dataclass(frozen=True)
class RoomProtectionStep:
    room: str
    operation: str


@dataclass(frozen=True)
class RoomEvictionHintStep:
    room: str


@dataclass(frozen=True)
class EndGameStep:
    """Terminal native game completion."""


@dataclass(frozen=True)
class PauseGameStep:
    """Open the stock game pause and then continue the same action."""


@dataclass(frozen=True)
class RestartGameStep:
    """Terminal action: restart the stock game without deleting saves."""


STOP_OTHER_SCRIPTS_KIND = "Andere laufende Abläufe sofort beenden"


@dataclass(frozen=True)
class StopOtherScriptsStep:
    """Stop every other native script while the current one keeps running."""


GAMEPLAY_CONTROL_LABELS = {
    "input_off": "Spieleingabe sperren",
    "input_on": "Spieleingabe freigeben",
    "cursor_off": "Mauszeiger ausblenden",
    "cursor_on": "Mauszeiger einblenden",
    "hard_input_off": "Spieleingabe verbindlich sperren",
    "hard_input_on": "Spieleingabe verbindlich freigeben",
    "hard_cursor_off": "Mauszeiger verbindlich ausblenden",
    "hard_cursor_on": "Mauszeiger verbindlich einblenden",
}


@dataclass(frozen=True)
class GameplayControlStep:
    operation: str

    def __post_init__(self):
        if not isinstance(self.operation, str) or self.operation not in GAMEPLAY_CONTROL_LABELS:
            raise ValueError("Unbekannte Aktion für Spieleingabe oder Mauszeiger.")


@dataclass(frozen=True)
class ScriptedCheckpointStep:
    operation: str
    slot: int

    def __post_init__(self):
        # ScummVM v2.9.0 scumm.h: _saveLoadSlot is a byte.
        if self.operation not in ("save", "load") or type(self.slot) is not int or not 0 <= self.slot <= 255:
            raise ValueError("Zwischenstand benötigt eine ganze Nummer von 0 bis 255.")


@dataclass(frozen=True)
class DrawScreenRectangleStep:
    first: tuple[int, int]
    second: tuple[int, int]
    palette_index: int | None

    def __post_init__(self):
        if any(not isinstance(point, tuple) or len(point) != 2 or any(
                type(value) is not int or not -32768 <= value <= 32767 for value in point
        ) for point in (self.first, self.second)):
            raise ValueError("Für beide Bildecken je zwei ganze v6-Koordinaten eingeben.")
        if self.palette_index is not None and (type(self.palette_index) is not int
                                               or not 0 <= self.palette_index <= 255):
            raise ValueError("Für die Bildfläche einen Farbindex von 0 bis 255 wählen.")

    def scummc(self, playfield_bounds=None):
        color = self.palette_index
        if color is None:
            # ScummVM's background-copy path rejects a non-main virtual screen.
            top, bottom = playfield_bounds or (0, 144)
            if not all(top <= y < bottom for y in (self.first[1], self.second[1])):
                raise ValueError("Beide Bildecken müssen im aktiven Spielbild liegen, nicht im Menü oder Textrand.")
            color = -1
        points = ",".join(map(str, (*self.first, *self.second, color)))
        return f"drawBox({points});"


# Stock v6 accepts scrolling effects (130–133) only when revealing the image.
FADE_OUT_EFFECTS = frozenset((0, 1, 2, 3, 4, 5, 6, 128, 129, 134, 135))
FADE_IN_EFFECTS = FADE_OUT_EFFECTS | frozenset(range(130, 134))


@dataclass(frozen=True)
class ScreenFadeStep:
    direction: str
    effect: int


@dataclass(frozen=True)
class ScreenTransitionStep:
    incoming: int
    outgoing: int


@dataclass(frozen=True)
class ScreenShakeStep:
    operation: str  # start or stop native screen shake


@dataclass(frozen=True)
class MusicCueStep:
    operation: str  # start or stop
    music_id: str | None = None  # None keeps the original room-music action


MUSIC_LEVEL_KIND = "Musiklautstärke ändern"
MUSIC_MIX_KINDS = ("Musik starten", "Musik stoppen", MUSIC_LEVEL_KIND)


@dataclass(frozen=True)
class MusicLevelStep:
    percent: int
    centiseconds: int
    music_id: str | None = None

    def __post_init__(self):
        minimum = 0 if self.music_id is not None else 1
        if type(self.percent) is not int or not minimum <= self.percent <= 100:
            raise ValueError(f"Musiklautstärke: {minimum}–100 %.")
        if type(self.centiseconds) is not int or self.centiseconds < 0:
            raise ValueError("Überblendzeit: eine nichtnegative Dauer in Hundertstelsekunden.")
        # Stock v6 interpolates signed 32-bit delta × elapsed microseconds.
        # The current resource level can be any valid native level.
        largest_delta = max(self.native_volume, 127 - self.native_volume)
        maximum = 0x7FFFFFFF // (largest_delta * 10_000)
        if self.centiseconds > maximum:
            raise ValueError(f"Überblendzeit bei diesem Zielpegel höchstens {maximum / 100:g} Sekunden.")

    @property
    def native_volume(self) -> int:
        return (self.percent * 127 + 50) // 100


SOUND_EFFECT_OPERATIONS = ("load", "start", "stop", "lock", "unlock", "nuke")


@dataclass(frozen=True)
class SoundEffectStep:
    sound_id: str
    operation: str


@dataclass(frozen=True)
class VoiceVariant:
    language: str
    sound_id: str
    text: str
    native_mouth_ticks: tuple[int, ...] | None = None


def _voice_variant_json(variant: VoiceVariant) -> dict:
    item = dict(vars(variant))
    if variant.native_mouth_ticks is None:
        item.pop("native_mouth_ticks")
    return item


def _parse_voice_ticks(value):
    if value is None:
        return None
    if not isinstance(value, list):
        raise ValueError("Mundmarken müssen eine Liste von nativen Ticks sein.")
    ticks = tuple(value)
    check_voice_marks(ticks)
    return ticks


@dataclass(frozen=True)
class DialogueVoiceCue:
    line_id: str
    source_text: str
    sound_id: str
    variants: tuple[tuple[str, str], ...] = ()  # (ISO language, room VOC ID)


@dataclass(frozen=True)
class DialogueAnimationCue:
    line_id: str
    source_text: str
    animation: str
    reset_to_stand: bool = False
    start_delay_ticks: int = 1
    minimum_animation_ticks: int = 60
    ending_animation: str | None = None
    ending_animation_ticks: int = 0


@dataclass(frozen=True)
class VoiceLineStep:
    sound_id: str | None
    text: str
    actor_id: str | None = None
    variants: tuple[VoiceVariant, ...] = ()
    native_mouth_ticks: tuple[int, ...] | None = None
    thought: bool = False
    placement: SpeechPlacement | None = None


@dataclass(frozen=True)
class MusicAsset:
    id: str
    midi: bytes


@dataclass(frozen=True)
class SoundAsset:
    id: str
    room: str
    voc: bytes


SCRIPT_CACHE_OPCODES = {
    "load": "loadScript",
    "lock": "lockScript",
    "unlock": "unlockScript",
    "nuke": "nukeScript",
}


@dataclass(frozen=True)
class RoomCueStep:
    """Start, stop or boundedly await a local authored background cue."""
    cue_id: str
    operation: str
    timeout_seconds: int | None = None
    argument_bindings: tuple[tuple[str, int | str], ...] = ()
    result_target: str | None = None
    await_result: bool = False

    def __post_init__(self):
        if self.operation != "start" and self.argument_bindings != ():
            raise ValueError("Nur das Starten eines Hintergrundablaufs verwendet Startwerte.")
        if self.operation not in ("start", "stop", "wait", *SCRIPT_CACHE_OPCODES):
            raise ValueError("Unbekannte Aktion für den Hintergrundablauf.")
        if self.result_target is not None and (self.operation != "start"
                or not isinstance(self.result_target, str)
                or (local_cue_value(self.result_target) is None
                    and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}", self.result_target) is None)):
            raise ValueError("Für das Ergebnis einen Spielwert oder temporären Wert wählen.")
        if type(self.await_result) is not bool or (self.await_result and self.result_target is None):
            raise ValueError("Für das wartende Ergebnis ein Ziel wählen.")
        if self.operation == "wait":
            validate_timed_wait_seconds(self.timeout_seconds)
        elif self.timeout_seconds is not None:
            raise ValueError("Nur das Warten auf einen Hintergrundablauf benötigt eine Frist.")


RoomCueAction = RoomCueStep | CalculateGameValueStep | CueTemporaryValue | AuthoredPlayerCommand | QueuedGameActionStep | ContinueCueIf | CueRepeatAction | BranchCue | CueCases | DelayStep | WaitScriptUpdates | WaitForActiveMessage | StopActiveMessage | WalkActorStep | WaitActorStep | StopActorStep | ObjectStateStep | SoundEffectStep | RoomColor | RoomLight | RoomPaletteTransfer | RemapSharedRoomRouteStep | SetGameVariableStep | GameplayControlStep | RoomNoticeStep


@dataclass(frozen=True)
class RoomCue:
    """A named local script composed of existing typed Studio actions."""
    room: str
    id: str
    label: str
    steps: tuple[RoomCueAction, ...]
    on_cancel: tuple[RoomCueAction, ...] = ()
    start_on_entry: bool = False
    scope: str = "room"
    start_on_game: bool = False
    start_on_exit: bool = False
    continue_during_scene: bool = False
    allow_parallel_starts: bool = False
    handoff_to: str | None = None
    repetitions: int = 1
    repeat_until_stopped: bool = False
    start_on_inventory_update: bool = False
    save_load_trigger: str | None = None
    start_on_unhandled_action: bool = False
    scene_boundary_trigger: str | None = None
    unhandled_action_verb: str | None = None
    inventory_update_item: str | None = None
    zone_trigger: WalkZoneTrigger | None = None
    result_value: int | str | None = None

    @property
    def controls_gameplay(self) -> bool:
        return any(isinstance(step, GameplayControlStep) for step in walk_cue_actions((*self.steps, *self.on_cancel)))

    @property
    def native_start_flags(self) -> int:
        return int(self.continue_during_scene) | (2 if self.allow_parallel_starts else 0)


def available_room_cues(cues: tuple[RoomCue, ...], room: str) -> tuple[RoomCue, ...]:
    return tuple(cue for cue in cues if cue.room == room or cue.scope == "game")


def global_cue_symbol(cue: RoomCue) -> str:
    return f"{cue.room}::ASGlobalCue_{cue.id}"


# The pinned ScummC v6 target allocates local addresses 0x4000–0x400F.
SCUMMC_V6_CUE_INPUTS = 16


def room_cue_inputs(cue: RoomCue) -> tuple[str, ...]:
    """One native local per distinct authored source, in step order."""
    return tuple(dict.fromkeys(step.value for step in walk_cue_actions(cue.steps)
                               if isinstance(step, SetGameVariableStep) and step.capture_at_cue_start
                               or isinstance(step, CueTemporaryValue) and step.operation == "start-value"))


def room_cue_temporaries(cue: RoomCue) -> tuple[str, ...]:
    return tuple(dict.fromkeys(step.name for step in walk_cue_actions(cue.steps)
                               if isinstance(step, CueTemporaryValue) and step.operation != "publish"))


def room_cue_layout(cue: RoomCue, *, awaited: int = 0) -> CueLocalLayout:
    return CueLocalLayout(room_cue_inputs(cue), room_cue_temporaries(cue),
                          bool(cue.steps and cue.repetitions != 1 and not cue.repeat_until_stopped),
                          any(isinstance(step, RoomCueStep) and step.operation == "wait"
                              for step in walk_cue_actions(cue.steps)), awaited)


OBJECT_FALLBACK_VERB = "ASUnhandledObjectAction"
OBJECT_FALLBACK_LABEL = "Andere Objektaktionen"
INTERACTION_SEQUENCE_VERBS = ("Push", "Pull", "Open", "Close", "TalkTo", "Use", "WalkTo", "LookAt",
                              OBJECT_FALLBACK_VERB)
INTERACTION_SEQUENCE_CHOICES = (*INTERACTION_SEQUENCE_VERBS[:-1], (OBJECT_FALLBACK_LABEL, OBJECT_FALLBACK_VERB))


def allows_unmatched_interaction_fallback(verb):
    # LookAt/TalkTo/Use scripts own their fallback path. Guarded WalkTo can
    # give feedback when denied, but its original traversal remains guarded.
    from .scumm_verb_presentation import CUSTOM_VERB_ID
    return verb in ("Push", "Pull", "Open", "Close", "WalkTo") or CUSTOM_VERB_ID.fullmatch(verb) is not None


@dataclass(frozen=True)
class InteractionSequence:
    """Ordered native actions initiated by a room object verb."""

    room: str
    hotspot_id: str
    verb: str
    steps: tuple[TextCharsetColorsStep | TextCharsetStep | BranchCue | CueCases | AnimateActorStep | ObjectStateStep | SetGameVariableStep | CalculateGameValueStep | CalculateWithNamedFormula | SelectGameValueStep | MeasureGameValueGapStep | SampleGameStateStep | SampleRoomPositionStep | SampleRoomBoxStep | HeldKeySample | ActorLocalReadStep | ActorLocalWriteStep | SetActorApproachWidthStep | SampleActorApproachWidthStep | SampleCalendarValueStep | SampleScreenActionStep | SampleActionPositionStep | SamplePlayfieldPixelStep | SampleActorAtPoint | SamplePaletteColorStep | SampleMusicStatusStep | SampleMusicQueueStep | ReadMasterMusicLevelStep | SetMasterMusicLevelStep | MusicPartStep | MusicPlaybackStep | AssignMusicGroupStep | SetMusicGroupLevelStep | SetMusicGroupCapacityStep | QueueMusicStartStep | ClearMusicQueueStep | StopAllMusicStep | ShuffleStateListStep | ObjectClassStep | MoveObjectStep | StampRoomObjectStep | RemovePlacedPropStep | RenameObjectStep | RenameActorStep | DelayStep | WaitScriptUpdates | TimedObjectStateStep | MoveActorStep | SavedActorPositionStep | TransferActorZClipStep | WalkActorStep | WalkActorTargetStep | FaceActorTargetStep | PlaceActorAtObjectStep | StopActorStep | ActorLeaveStep | ActorResetStep | QueuedActorTurnStep | ActorTurnPolicyStep | ActorPathPolicyStep | WaitActorStep | WaitActorDrawIdleStep | WaitAnimationMarkerStep | WaitRoomObjectStep | FollowActorCameraStep | SwitchPlayerStep | PanCameraStep | SetCameraStep | CameraScrollRangeStep | WaitCameraStep | FaceActorStep | ActorScaleStep | ActorWalkPaceStep | ActorAnimationCadenceStep | ActorMovementAnimationStep | ActorPaletteStep | ActorCostumeStep | CostumePreloadStep | CostumeProtectionStep | CostumeEvictionHintStep | ActorDrawLayerStep | ActorShadowStep | ActorElevationStep | ActorTalkColorStep | ActorTalkPositionStep | ActorZClipStep | PickupObjectStep | InventoryHandoffStep | CombineInventoryStep | ChangeRoomStep | RemapSharedRoomRouteStep | RoomPreloadStep | RoomProtectionStep | RoomEvictionHintStep | EndGameStep | PauseGameStep | RestartGameStep | StopOtherScriptsStep | GameplayControlStep | ScriptedCheckpointStep | DrawScreenRectangleStep | PlayfieldCursorStep | ObjectImageCursorStep | RestoreProjectCursorStep | ScreenOverlayStep | ScreenFadeStep | ScreenTransitionStep | ScreenShakeStep | RoomColor | RoomLight | RoomShadowStep | RoomPaletteTransfer | RoomCycleSpeed | RoomPaletteSwitch | RoomPaletteTransition | MusicCueStep | MusicLevelStep | MusicLoopStep | ClearMusicLoopStep | MusicPositionStep | SoundEffectStep | VoiceLineStep | RoomCueStep | RoomNoticeStep | SetCaptionValueStep | CopyGlyphCodeStep | ClearCaptionValueStep | ApplyCaptionValueStep | VerbPresentationStep | VerbSnapshotStep | ActionBarPositionStep | ActionBarSlotStep | RoomActionImageStep | StartRoomObjectStep | StopRoomObjectStep, ...]
    condition_hotspot_id: str | None = None
    condition_state: ComparisonValue | None = None
    skippable: bool = False
    condition_variable: str | None = None
    condition_operator: str = "=="
    condition_second_target: str | None = None
    condition_second_value: ComparisonValue | None = None
    condition_second_operator: str = "=="
    condition_join: str = "and"
    requires_inventory: tuple[str, ...] = ()
    story_generated: bool = False  # derived from the Story final puzzle, not an authored override
    use_item_id: str | None = None  # explicit source of the native Use rule; None is legacy unique target
    condition_native: RuntimePredicate | None = None
    additional_conditions: tuple[tuple[str, str, str, ComparisonValue], ...] = ()
    block_input: bool = False
    hide_cursor: bool = False
    pause_background: bool = False
    playfield_bounds: tuple[int, int] | None = None
    condition_groups: tuple[tuple[int, int], ...] = ()
    fallback_when_unmatched: bool = False
    story_finale: bool = False  # an explicitly authored local Story ending, with its terminal step retained

    @property
    def condition_tail(self) -> tuple[tuple[str, str, str, ComparisonValue], ...]:
        """Additional comparisons following the primary condition, in author order."""
        if self.condition_second_target is None:
            return self.additional_conditions
        return ((self.condition_join, self.condition_second_target,
                 self.condition_second_operator, self.condition_second_value), *self.additional_conditions)

    @property
    def has_condition(self) -> bool:
        return any(value is not None for value in
                   (self.condition_hotspot_id, self.condition_variable, self.condition_native))


@dataclass(frozen=True)
class SpeakingSequenceTemplate:
    name: str
    costume: str
    frames: tuple[str, ...]


@dataclass(frozen=True)
class SharedRoomRoute:
    id: str
    label: str
    initial_room: str

    def __post_init__(self):
        if not isinstance(self.id, str) or re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", self.id) is None:
            raise ValueError("Das gemeinsame Raumziel braucht eine gültige Kennung.")
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("Das gemeinsame Raumziel braucht einen Namen.")
        if not isinstance(self.initial_room, str):
            raise ValueError("Bitte einen vorhandenen Start-Zielraum wählen.")


@dataclass(frozen=True)
class NamedObjectClass:
    slot: int
    label: str

    def __post_init__(self):
        if type(self.slot) is not int or self.slot not in AUTHORED_OBJECT_CLASS_SLOTS:
            raise ValueError("Die Objekteigenschaft braucht einen freien nativen Klassenplatz.")
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("Bitte einen Namen für die Objekteigenschaft eingeben.")
        object.__setattr__(self, "label", unicodedata.normalize("NFC", self.label.strip()))


@dataclass(frozen=True)
class GameDocument:
    id: str
    rooms: tuple[RoomAsset, ...]
    costumes: tuple[CostumeAsset, ...] = ()
    actors: tuple[ActorAsset, ...] = ()
    animation_rules: tuple[AnimationRule, ...] = ()
    animation_input_rules: tuple[AnimationInputRule, ...] = ()
    animation_triggers: tuple[AnimationTrigger, ...] = ()
    interaction_sequences: tuple[InteractionSequence, ...] = ()
    music_assets: tuple[MusicAsset, ...] = ()
    sound_assets: tuple[SoundAsset, ...] = ()
    default_voice_language: str = "en"
    dialogue_voice_cues: tuple[DialogueVoiceCue, ...] = ()
    dialogue_animation_cues: tuple[DialogueAnimationCue, ...] = ()
    speaking_sequence_templates: tuple[SpeakingSequenceTemplate, ...] = ()
    ego_costume: str | None = None
    custom_charset: NativeCharsetAssignment | None = None
    device_sound_assets: tuple[NativeDeviceSoundAsset, ...] = ()
    room_cues: tuple[RoomCue, ...] = ()
    inventory_layout: tuple[int, int] = DEFAULT_INVENTORY_LAYOUT
    state_lists: tuple[StateList, ...] = ()
    cursor_appearance: CursorAppearance | None = None
    verb_icons: tuple[VerbIconBinding, ...] = ()
    custom_verbs: tuple[CustomVerb, ...] = ()
    shared_room_routes: tuple[SharedRoomRoute, ...] = ()
    state_grids: tuple[StateGrid, ...] = ()
    cursor_action_order: tuple[str, ...] = ()
    starting_inventory: tuple[str, ...] = ()
    starting_inventory_owners: tuple[tuple[str, str], ...] = ()
    object_classes: tuple[NamedObjectClass, ...] = ()
    named_calculations: tuple[NamedCalculation, ...] = ()
    checkpoint_music_modes: tuple[tuple[int, str], ...] = ()
    alternate_charset: NativeCharsetAssignment | None = None
    music_groups: tuple[MusicGroup, ...] = ()
    classic_action_labels: tuple[tuple[str, str], ...] = ()
    classic_presentation: ClassicPresentation | None = None


def _only(data: object, allowed: set[str], required: set[str]) -> dict:
    if not isinstance(data, dict) or set(data) - allowed or required - set(data):
        raise ValueError(f"Invalid document fields: expected {sorted(allowed)}")
    return data


def _decode_pixels(encoded: object) -> bytes:
    if not isinstance(encoded, str):
        raise ValueError("Pixel data must be base64")
    try:
        return base64.b64decode(encoded, validate=True)
    except (ValueError, base64.binascii.Error) as error:
        raise ValueError("Invalid base64 pixel data") from error


def _encode_pixels(pixels: bytes | None) -> str | None:
    return base64.b64encode(pixels).decode("ascii") if pixels is not None else None


def authored_value_references(document: GameDocument) -> set[str]:
    steps = (step for block in document.interaction_sequences for step in walk_cue_actions(block.steps))
    from_cues = (step for cue in document.room_cues for step in walk_cue_actions((*cue.steps, *cue.on_cancel)))
    names = {cue.result_value for cue in document.room_cues
             if isinstance(cue.result_value, str) and local_cue_value(cue.result_value) is None}
    for step in chain(steps, from_cues):
        if isinstance(step, RoomCueStep):
            names.update(value[4:] for _, value in step.argument_bindings if isinstance(value, str) and value.startswith("var:"))
            if step.result_target is not None and local_cue_value(step.result_target) is None:
                names.add(step.result_target)
        elif isinstance(step, SetGameVariableStep):
            names.add(step.name)
            if isinstance(step.value, str):
                names.add(step.value)
        elif isinstance(step, CueTemporaryValue) and step.operation in ("start-value", "publish"):
            names.add(step.value)
        elif isinstance(step, (CueComparison, CueCases)):
            if local_cue_value(step.name) is None and game_state_expression(step.name) is None:
                names.add(step.name)
            if (isinstance(step, CueComparison) and isinstance(step.value, str)
                    and local_cue_value(step.value) is None and game_state_expression(step.value) is None):
                names.add(step.value)
        elif isinstance(step, SetMasterMusicLevelStep) and isinstance(step.value, str):
            names.add(step.value)
        elif isinstance(step, (CalculateGameValueStep, CalculateWithNamedFormula)):
            names.update(name for name in step.references() if local_cue_value(name) is None)
        elif isinstance(step, MeasureGameValueGapStep):
            names.update((step.name, step.left, step.right))
        elif isinstance(step, (WaitActorDrawIdleStep, SampleGameStateStep, SampleRoomPositionStep, SampleRoomBoxStep, HeldKeySample, ActorLocalReadStep, SampleActorApproachWidthStep, SampleCalendarValueStep, SampleScreenActionStep, SampleActionPositionStep,
                               SamplePlayfieldPixelStep, SampleActorAtPoint, SamplePaletteColorStep, SampleMusicStatusStep, SampleMusicQueueStep, ReadMasterMusicLevelStep)):
            names.add(step.name)
        elif isinstance(step, RoomNoticeStep):
            names.update(step.number_references())
        elif isinstance(step, SavedActorPositionStep):
            names.update((step.x_value, step.y_value))
        elif isinstance(step, (PanCameraStep, SetCameraStep)) and isinstance(step.x, str):
            names.add(step.x)
        elif isinstance(step, SelectGameValueStep):
            names.update((step.name, step.index))
            names.update(value[4:] for value in (*step.values, step.fallback) if isinstance(value, str))
    names.update(sequence.condition_variable for sequence in document.interaction_sequences
                 if sequence.condition_variable is not None)
    names.update(target[4:] for sequence in document.interaction_sequences
                 for _, target, _, _ in sequence.condition_tail if target.startswith("var:"))
    for sequence in document.interaction_sequences:
        for value in (sequence.condition_state, *(row[3] for row in sequence.condition_tail)):
            entries = value if isinstance(value, tuple) else (value,)
            names.update(entry[4:] for entry in entries if isinstance(entry, str))
    return names


def game_variable_names(document: GameDocument) -> tuple[str, ...]:
    def scalars(name):
        if cell := dynamic_grid_cell(name):
            return tuple(index for index in cell[1:] if isinstance(index, str))
        if dynamic := dynamic_state_list_cell(name):
            return (dynamic[1],)
        return () if state_list_cell(name) is not None or state_grid_cell(name) is not None else (name,)

    return tuple(sorted({scalar for name in authored_value_references(document) if not is_puzzle_flag(name)
                         for scalar in scalars(name)}))


def _step_dict(step) -> dict:
    return (
        {"type": "animate_actor", **vars(step)}
        if isinstance(step, AnimateActorStep)
        else {"type": "set_game_variable", "name": step.name, "value": step.value,
              **({"relative": True} if step.relative else {}),
              **({"random_upper": step.random_upper} if step.random_upper is not None else {}),
              **({"capture_at_cue_start": True} if step.capture_at_cue_start else {})}
        if isinstance(step, SetGameVariableStep)
        else {"type": "calculate_named_formula", "calculation_id": step.calculation_id,
              "target": step.target, "arguments": list(step.arguments)}
        if isinstance(step, CalculateWithNamedFormula)
        else {"type": "calculate_game_value", **vars(step)}
        if isinstance(step, CalculateGameValueStep)
        else {"type": "select_game_value", "name": step.name, "index": step.index, "values": list(step.values),
              **({"fallback": step.fallback} if step.fallback is not None else {})}
        if isinstance(step, SelectGameValueStep)
        else {"type": "measure_game_value_gap" if step.point is None else "measure_room_point_distance",
              "name": step.name, "left": step.left, "right": step.right,
              **({"point": list(step.point)} if step.point is not None else {})}
        if isinstance(step, MeasureGameValueGapStep)
        else {"type": "sample_action_position", **vars(step)}
        if isinstance(step, SampleActionPositionStep)
        else {"type": "sample_screen_action", **vars(step)}
        if isinstance(step, SampleScreenActionStep)
        else {"type": "sample_playfield_pixel", **vars(step)}
        if isinstance(step, SamplePlayfieldPixelStep)
        else {"type": "sample_actor_at_point", **vars(step)} if isinstance(step, SampleActorAtPoint)
        else {"type": "sample_palette_color", **vars(step)}
        if isinstance(step, SamplePaletteColorStep)
        else {"type": "sample_calendar_value", **vars(step)}
        if isinstance(step, SampleCalendarValueStep)
        else {"type": "sample_held_key", **vars(step)}
        if isinstance(step, HeldKeySample)
        else {"type": "sample_room_box", "name": step.name, "query": step.query.fields()}
        if isinstance(step, SampleRoomBoxStep)
        else {"type": "sample_game_state", **vars(step)}
        if isinstance(step, SampleGameStateStep)
        else {"type": "sample_room_position", **vars(step)}
        if isinstance(step, SampleRoomPositionStep)
        else {"type": "branch_cue", "name": step.name, "operator": step.operator, "value": step.value,
              "when_true": [_step_dict(child) for child in step.when_true],
              "when_false": [_step_dict(child) for child in step.when_false]}
        if isinstance(step, BranchCue)
        else {"type": "cue_cases", "name": step.name,
              "cases": [{"value": case.value, "steps": [_step_dict(child) for child in case.steps]}
                        for case in step.cases],
              "otherwise": [_step_dict(child) for child in step.otherwise]}
        if isinstance(step, CueCases)
        else {"type": "continue_cue_if", **vars(step)}
        if isinstance(step, ContinueCueIf)
        else {"type": "cue_repeat_action", "operation": step.operation}
        if isinstance(step, CueRepeatAction)
        else {"type": "set_master_music_level", **vars(step)}
        if isinstance(step, SetMasterMusicLevelStep)
        else {"type": "read_master_music_level", **vars(step)}
        if isinstance(step, ReadMasterMusicLevelStep)
        else {"type": "music_playback", **vars(step)}
        if isinstance(step, MusicPlaybackStep)
        else {"type": "music_part", **vars(step)}
        if isinstance(step, MusicPartStep)
        else {"type": "assign_music_group", **vars(step)}
        if isinstance(step, AssignMusicGroupStep)
        else {"type": "set_music_group_level", **vars(step)}
        if isinstance(step, SetMusicGroupLevelStep)
        else {"type": "set_music_group_capacity", **vars(step)}
        if isinstance(step, SetMusicGroupCapacityStep)
        else {"type": "sample_music_status", **vars(step)}
        if isinstance(step, SampleMusicStatusStep)
        else {"type": "sample_music_queue", **vars(step)}
        if isinstance(step, SampleMusicQueueStep)
        else {"type": "queue_music_start", **vars(step)}
        if isinstance(step, QueueMusicStartStep)
        else {"type": "set_caption_value", "name": step.name, "text": step.text}
        if isinstance(step, SetCaptionValueStep)
        else {"type": "copy_glyph_code", "name": step.name, "source": step.source.selection}
        if isinstance(step, CopyGlyphCodeStep)
        else {"type": "clear_caption_value", "name": step.name}
        if isinstance(step, ClearCaptionValueStep)
        else {"type": "apply_caption_value", "name": step.name, "verb": step.verb}
        if isinstance(step, ApplyCaptionValueStep)
        else {"type": "stop_all_music"}
        if isinstance(step, StopAllMusicStep)
        else {"type": "stop_other_scripts"}
        if isinstance(step, StopOtherScriptsStep)
        else {"type": "clear_music_queue"}
        if isinstance(step, ClearMusicQueueStep)
        else {"type": "shuffle_state_list", **vars(step)}
        if isinstance(step, ShuffleStateListStep)
        else {"type": "object_class", **vars(step)}
        if isinstance(step, ObjectClassStep)
        else {"type": "move_object", **vars(step)}
        if isinstance(step, MoveObjectStep)
        else {"type": "stamp_room_object", "hotspot_id": step.hotspot_id, "state": step.state,
              **({"position": list(step.position)} if step.position is not None else {})}
        if isinstance(step, StampRoomObjectStep)
        else {"type": "remove_placed_prop", **vars(step)} if isinstance(step, RemovePlacedPropStep)
        else {"type": "rename_actor", **vars(step)} if isinstance(step, RenameActorStep)
        else {"type": "rename_object", **vars(step)}
        if isinstance(step, RenameObjectStep)
        else {"type": "set_object_state", **vars(step)}
        if isinstance(step, ObjectStateStep)
        else {"type": "timed_object_state", **vars(step)}
        if isinstance(step, TimedObjectStateStep)
        else {"type": "move_actor", **vars(step)}
        if isinstance(step, MoveActorStep)
        else {"type": "walk_actor_to_saved_position" if step.walk else "place_actor_at_saved_position",
              "actor_id": step.actor_id, "x_value": step.x_value, "y_value": step.y_value}
        if isinstance(step, SavedActorPositionStep)
        else {"type": "transfer_actor_zclip", **vars(step)}
        if isinstance(step, TransferActorZClipStep)
        else {"type": "walk_actor", **vars(step)}
        if isinstance(step, WalkActorStep)
        else {"type": "walk_actor_to_target", **vars(step)}
        if isinstance(step, WalkActorTargetStep)
        else {"type": "face_actor_target", **vars(step)}
        if isinstance(step, FaceActorTargetStep)
        else {"type": "place_actor_at_object", **vars(step)}
        if isinstance(step, PlaceActorAtObjectStep)
        else {"type": "switch_player", **vars(step)}
        if isinstance(step, SwitchPlayerStep)
        else {"type": "follow_actor_camera", **vars(step)}
        if isinstance(step, FollowActorCameraStep)
        else {"type": "pan_camera_from_value" if isinstance(step.x, str) else "pan_camera", "x": step.x}
        if isinstance(step, PanCameraStep)
        else {"type": "set_camera_from_value" if isinstance(step.x, str) else "set_camera", "x": step.x}
        if isinstance(step, SetCameraStep)
        else {"type": "camera_scroll_range", **vars(step)}
        if isinstance(step, CameraScrollRangeStep)
        else {"type": "wait_camera"}
        if isinstance(step, WaitCameraStep)
        else {"type": "stop_actor", **vars(step)}
        if isinstance(step, StopActorStep)
        else {"type": "actor_leave", "actor_id": step.actor_id}
        if isinstance(step, ActorLeaveStep)
        else {"type": "actor_reset", "actor_id": step.actor_id,
              **({"mode": step.mode} if step.mode != "keep_heading" else {})}
        if isinstance(step, ActorResetStep)
        else {"type": "queued_actor_turn", **vars(step)}
        if isinstance(step, QueuedActorTurnStep)
        else {"type": "actor_turn_policy", **vars(step)}
        if isinstance(step, ActorTurnPolicyStep)
        else {"type": "actor_path_policy", **vars(step)}
        if isinstance(step, ActorPathPolicyStep)
        else {"type": "wait_actor", "actor_id": step.actor_id,
              **({"event": step.event} if step.event != "movement" else {})}
        if isinstance(step, WaitActorStep)
        else {"type": "wait_actor_draw_idle", **vars(step)}
        if isinstance(step, WaitActorDrawIdleStep)
        else {"type": "wait_animation_marker", **vars(step)}
        if isinstance(step, WaitAnimationMarkerStep)
        else {"type": "wait_room_object", **vars(step)}
        if isinstance(step, WaitRoomObjectStep)
        else {"type": "actor_zclip", **vars(step)}
        if isinstance(step, ActorZClipStep)
        else {"type": "start_room_object", **vars(step)}
        if isinstance(step, StartRoomObjectStep)
        else {"type": "stop_room_object", **vars(step)}
        if isinstance(step, StopRoomObjectStep)
        else {"type": "actor_draw_layer", **vars(step)}
        if isinstance(step, ActorDrawLayerStep)
        else {"type": "actor_local_read", **vars(step.ref), "name": step.name}
        if isinstance(step, ActorLocalReadStep)
        else {"type": "actor_approach_width_set", **vars(step)}
        if isinstance(step, SetActorApproachWidthStep)
        else {"type": "actor_approach_width_read", **vars(step)}
        if isinstance(step, SampleActorApproachWidthStep)
        else {"type": "actor_local_write", **vars(step.ref), "value": step.value}
        if isinstance(step, ActorLocalWriteStep)
        else {"type": "actor_shadow", **vars(step)} if isinstance(step, ActorShadowStep)
        else {"type": "actor_elevation", **vars(step)}
        if isinstance(step, ActorElevationStep)
        else {"type": "actor_movement_animation", **vars(step)}
        if isinstance(step, ActorMovementAnimationStep)
        else {"type": "actor_walk_pace", **vars(step)}
        if isinstance(step, ActorWalkPaceStep)
        else {"type": "actor_animation_cadence", **vars(step)}
        if isinstance(step, ActorAnimationCadenceStep)
        else {"type": "actor_scale", **vars(step)}
        if isinstance(step, ActorScaleStep)
        else {"type": "actor_palette", **vars(step)}
        if isinstance(step, ActorPaletteStep)
        else {"type": "actor_costume_change", **vars(step)}
        if isinstance(step, ActorCostumeStep)
        else {"type": "preload_costume", **vars(step)}
        if isinstance(step, CostumePreloadStep)
        else {"type": "costume_protection", **vars(step)}
        if isinstance(step, CostumeProtectionStep)
        else {"type": "costume_eviction_hint", **vars(step)}
        if isinstance(step, CostumeEvictionHintStep)
        else {"type": "actor_talk_color", **vars(step)}
        if isinstance(step, ActorTalkColorStep)
        else {"type": "actor_talk_position", **vars(step)}
        if isinstance(step, ActorTalkPositionStep)
        else {"type": "face_actor", **vars(step)}
        if isinstance(step, FaceActorStep)
        else {"type": "pickup_object", **vars(step)}
        if isinstance(step, PickupObjectStep)
        else {"type": "inventory_handoff", **vars(step)}
        if isinstance(step, InventoryHandoffStep)
        else {"type": "combine_inventory", **vars(step)}
        if isinstance(step, CombineInventoryStep)
        else {"type": "change_room", **vars(step)}
        if isinstance(step, ChangeRoomStep)
        else {"type": "remap_shared_room_route", **vars(step)}
        if isinstance(step, RemapSharedRoomRouteStep)
        else {"type": "preload_room", **vars(step)}
        if isinstance(step, RoomPreloadStep)
        else {"type": "room_protection", **vars(step)}
        if isinstance(step, RoomProtectionStep)
        else {"type": "room_eviction_hint", **vars(step)}
        if isinstance(step, RoomEvictionHintStep)
        else {"type": "end_game"}
        if isinstance(step, EndGameStep)
        else {"type": "authored_player_command", **vars(step)} if isinstance(step, AuthoredPlayerCommand)
        else {"type": "wait_for_active_message"} if isinstance(step, WaitForActiveMessage)
        else {"type": "stop_active_message"} if isinstance(step, StopActiveMessage)
        else {"type": "queued_game_action", "operation": step.operation} if isinstance(step, QueuedGameActionStep)
        else {"type": "gameplay_control", "operation": step.operation} if isinstance(step, GameplayControlStep)
        else {"type": "pause_game"} if isinstance(step, PauseGameStep)
        else {"type": "restart_game"} if isinstance(step, RestartGameStep)
        else {"type": "scripted_checkpoint", "operation": step.operation, "slot": step.slot} if isinstance(step, ScriptedCheckpointStep)
        else {"type": "text_charset_colors", "palette_indices": list(step.palette_indices)} if isinstance(step, TextCharsetColorsStep)
        else {"type": "text_charset", "choice": step.choice,
              **({"operation": step.operation} if step.operation != "select" else {})} if isinstance(step, TextCharsetStep)
        else {"type": "draw_screen_rectangle", "first": list(step.first), "second": list(step.second),
              "palette_index": step.palette_index} if isinstance(step, DrawScreenRectangleStep)
        else {"type": "playfield_cursor", "first": list(step.first), "second": list(step.second),
              "hotspot": list(step.hotspot), "transparent": step.transparent}
        if isinstance(step, PlayfieldCursorStep)
        else {"type": "object_image_cursor", **vars(step)} if isinstance(step, ObjectImageCursorStep)
        else {"type": "restore_project_cursor"} if isinstance(step, RestoreProjectCursorStep)
        else {"type": "screen_overlay", **vars(step), "rgba": _encode_pixels(step.rgba)}
        if isinstance(step, ScreenOverlayStep)
        else {"type": "screen_fade", **vars(step)}
        if isinstance(step, ScreenFadeStep)
        else {"type": "screen_transition", **vars(step)}
        if isinstance(step, ScreenTransitionStep)
        else {"type": "screen_shake", **vars(step)}
        if isinstance(step, ScreenShakeStep)
        else {"type": "room_color", **vars(step)}
        if isinstance(step, RoomColor)
        else {"type": "room_light", **vars(step)}
        if isinstance(step, RoomLight)
        else {"type": "room_shadow", **vars(step)} if isinstance(step, RoomShadowStep)
        else {"type": "room_palette_transfer", **vars(step)}
        if isinstance(step, RoomPaletteTransfer)
        else {"type": "room_cycle_speed", **vars(step)}
        if isinstance(step, RoomCycleSpeed)
        else {"type": "room_palette_switch", **vars(step)}
        if isinstance(step, RoomPaletteSwitch)
        else {"type": "room_palette_transition", **vars(step)}
        if isinstance(step, RoomPaletteTransition)
        else {"type": "music_cue", **{k: v for k, v in vars(step).items() if v is not None}}
        if isinstance(step, MusicCueStep)
        else {"type": "music_level", **{k: v for k, v in vars(step).items() if v is not None}}
        if isinstance(step, MusicLevelStep)
        else {"type": "music_loop", **vars(step)}
        if isinstance(step, MusicLoopStep)
        else {"type": "clear_music_loop"}
        if isinstance(step, ClearMusicLoopStep)
        else {"type": "music_position", **{k: v for k, v in vars(step).items() if v is not None}}
        if isinstance(step, MusicPositionStep)
        else {"type": "sound_effect", **vars(step)}
        if isinstance(step, SoundEffectStep)
        else {"type": "voice_line", "sound_id": step.sound_id,
              "text": step.text, "actor_id": step.actor_id,
              **({"thought": True} if step.thought else {}),
              **({"placement": {name: value for name, value in asdict(step.placement).items() if value is not None}} if step.placement is not None else {}),
              **({"native_mouth_ticks": step.native_mouth_ticks}
                 if step.native_mouth_ticks is not None else {}),
              **({"variants": [_voice_variant_json(item)
                               for item in step.variants]}
                 if step.variants else {})}
        if isinstance(step, VoiceLineStep)
        else {"type": "room_notice", "text": step.text,
              **({"presentation": step.presentation} if step.presentation != "notice" else {}),
              **({"x": step.x, "y": step.y} if step.x is not None else {}),
              **({"alignment": step.alignment} if step.alignment is not None else {}),
              **({"clip_right": step.clip_right} if step.clip_right is not None else {}),
              **({"value_name": step.value_name} if step.value_name is not None else {}),
              **({"caption_name": step.caption_name} if step.caption_name is not None else {}),
              **({"parts": [{"kind": item.kind, "value": item.value} for item in step.parts]} if step.parts else {}),
              **({"suffix": step.suffix} if step.suffix else {}),
              **({"imprint": False} if not step.imprint else {}),
              **({"color_index": step.color_index} if step.color_index is not None else {}),
              **({"response_name": step.response_name} if step.response_name is not None else {})}
        if isinstance(step, RoomNoticeStep)
        else {"type": "verb_snapshot", "operation": step.operation, "verbs": list(step.verbs), "bank": step.bank}
        if isinstance(step, VerbSnapshotStep)
        else {"type": "verb_presentation", "verb": step.verb,
              **({"label": step.label} if step.label is not None else {}),
              **({"key": step.key} if step.key is not None else {}),
              **({"availability": step.availability} if step.availability is not None else {}),
              **({"background_index": step.background_index} if step.background_index is not None else {})}
        if isinstance(step, VerbPresentationStep)
        else {"type": "action_bar_position", **vars(step)} if isinstance(step, ActionBarPositionStep)
        else {"type": "action_bar_slot", **vars(step)} if isinstance(step, ActionBarSlotStep)
        else {"type": "room_action_image", **vars(step)} if isinstance(step, RoomActionImageStep)
        else {"type": "room_cue", "cue_id": step.cue_id, "operation": step.operation,
              **({"timeout_seconds": step.timeout_seconds} if step.operation == "wait" else {}),
              **({"argument_bindings": [list(binding) for binding in step.argument_bindings]}
                 if step.argument_bindings else {}),
              **({"result_target": step.result_target} if step.result_target is not None else {}),
              **({"await_result": True} if step.await_result else {})}
        if isinstance(step, RoomCueStep)
        else {"type": "wait_script_updates", **vars(step)}
        if isinstance(step, WaitScriptUpdates)
        else {"type": "cue_temporary_value", **vars(step)}
        if isinstance(step, CueTemporaryValue)
        else {"type": "delay_seconds", **vars(step)}
    )


def document_dict(document: GameDocument) -> dict:
    _validate_document(document)
    return {
        "format_version": 1,
        "id": document.id,
        **({"checkpoint_music_modes": [{"slot": slot, "mode": mode}
                                         for slot, mode in sorted(document.checkpoint_music_modes)]}
           if document.checkpoint_music_modes else {}),
        **({"device_sound_assets": [encode_device_sound(asset) for asset in document.device_sound_assets]}
           if document.device_sound_assets else {}),
        **({"alternate_charset": encode_charset_assignment(document.alternate_charset)}
           if document.alternate_charset is not None else {}),
        **({"custom_charset": encode_charset_assignment(document.custom_charset)}
           if document.custom_charset is not None else {}),
        **({"ego_costume": document.ego_costume} if document.ego_costume is not None else {}),
        **({"speaking_sequence_templates": [
            {"name": template.name, "costume": template.costume,
             "frames": list(template.frames)}
            for template in document.speaking_sequence_templates]}
           if document.speaking_sequence_templates else {}),
        **({"costumes": [{
            "name": costume.name,
            "palette": [list(rgb) for rgb in costume.palette],
            "palette_first": costume.palette_first,
            "palette_last": costume.palette_last,
            **({"mirror_west": True} if costume.mirror_west else {}),
            **({"source_sheets":[list(entry) for entry in costume.source_sheets]} if costume.source_sheets else {}),
            **({"layer_order": list(costume.layer_order)} if costume.layer_order != ("body",) else {}),
            "frames": [{"id": frame.id, "width": frame.width, "height": frame.height,
                        "pixels": _encode_pixels(frame.pixels),
                        "offset_x": frame.offset_x, "offset_y": frame.offset_y,
                        **({"advance_x": frame.advance_x} if frame.advance_x else {}),
                        **({"advance_y": frame.advance_y} if frame.advance_y else {})}
                       for frame in costume.frames],
            "animations": [{"name": animation.name,
                            **({"index": animation.index} if animation.index is not None else {}),
                            "directions": [{"direction": direction.direction,
                                            "commands": list(direction.commands),
                                            "loop": direction.loop,
                                            **({"layers": [{"layer": track.layer, "commands": list(track.commands),
                                                            "loop": track.loop} for track in direction.layers]}
                                               if direction.layers else {})}
                                           for direction in animation.directions]}
                           for animation in costume.animations],
        } for costume in document.costumes]} if document.costumes else {}),
        **({"actors": [{"id": actor.id, "costume": actor.costume, "room": actor.room,
                       "x": actor.x, "y": actor.y, "direction": actor.direction,
                       **({"display_name": actor.display_name} if actor.display_name is not None else {}),
                       **({"initial_animation": actor.initial_animation} if actor.initial_animation is not None else {}),
                       **({"initial_zclip": actor.initial_zclip} if actor.initial_zclip else {}),
                       **({"reset_zclip_on_room_entry": True} if actor.reset_zclip_on_room_entry else {}),
                       **({"room_zclips": dict(actor.room_zclips)} if actor.room_zclips else {}),
                       **({"restore_profile_on_entry": True} if actor.restore_profile_on_entry else {}),
                       **({"talk_hotspot": actor.talk_hotspot} if actor.talk_hotspot is not None else {}),
                       **({"talk_cue": actor.talk_cue} if actor.talk_cue is not None else {}),
                       **({"walk_cue": actor.walk_cue} if actor.walk_cue is not None else {}),
                       **({"costume_sounds": [vars(item) for item in sorted(actor.costume_sounds, key=lambda b: b.slot)]}
                          if actor.costume_sounds else {})}
                      for actor in document.actors]} if document.actors else {}),
        **({"animation_rules": [{"condition": {"actor_id": rule.condition.actor_id,
                                               "minimum_count": rule.condition.minimum_count},
                                 "effect": {"room": rule.effect.room,
                                            "hotspot_id": rule.effect.hotspot_id,
                                            "state": rule.effect.state}}
                                for rule in document.animation_rules]} if document.animation_rules else {}),
        **({"animation_input_rules": [{"actor_id": rule.actor_id, "room": rule.room,
                                         "hotspot_id": rule.hotspot_id, "verb": rule.verb,
                                         "before_count": rule.before_count,
                                         "on_time": vars(rule.on_time),
                                         "too_late": vars(rule.too_late)}
                                        for rule in document.animation_input_rules]}
           if document.animation_input_rules else {}),
        **({"animation_triggers": [vars(trigger) for trigger in document.animation_triggers]}
           if document.animation_triggers else {}),
        **({"interaction_sequences": [{"room": sequence.room,
                                        "hotspot_id": sequence.hotspot_id,
                                        "verb": sequence.verb,
                                        **({"condition_hotspot_id": sequence.condition_hotspot_id,
                                            "condition_state": sequence.condition_state}
                                           if sequence.condition_hotspot_id is not None else {}),
                                        **({"condition_variable": sequence.condition_variable,
                                            "condition_state": sequence.condition_state}
                                           if sequence.condition_variable is not None else {}),
                                        **({"condition_native": native_predicate_dict(sequence.condition_native)}
                                           if sequence.condition_native is not None else {}),
                                        **({"condition_operator": sequence.condition_operator}
                                           if sequence.condition_operator != "==" else {}),
                                        **({"condition_second_target": sequence.condition_second_target,
                                            "condition_second_value": sequence.condition_second_value,
                                            "condition_second_operator": sequence.condition_second_operator,
                                            "condition_join": sequence.condition_join}
                                           if sequence.condition_second_target is not None else {}),
                                        **({"additional_conditions": [list(row) for row in sequence.additional_conditions]}
                                           if sequence.additional_conditions else {}),
                                        **({"condition_groups": [list(group) for group in sequence.condition_groups]}
                                           if sequence.condition_groups else {}),
                                        **({"requires_inventory": list(sequence.requires_inventory)}
                                           if sequence.requires_inventory else {}),
                                        **({"skippable": True} if sequence.skippable else {}),
                                        **({"fallback_when_unmatched": True} if sequence.fallback_when_unmatched else {}),
                                        **({"block_input": True} if sequence.block_input else {}),
                                        **({"hide_cursor": True} if sequence.hide_cursor else {}),
                                        **({"pause_background": True} if sequence.pause_background else {}),
                                        **({"playfield_bounds": sequence.playfield_bounds} if sequence.playfield_bounds is not None else {}),
                                        **({"story_generated": True} if sequence.story_generated else {}),
                                        **({"story_finale": True} if sequence.story_finale else {}),
                                        **({"use_item_id": sequence.use_item_id} if sequence.use_item_id is not None else {}),
                                        "steps": [_step_dict(step) for step in sequence.steps]}
                                       for sequence in document.interaction_sequences]}
           if document.interaction_sequences else {}),
        **({"room_cues": [
            {"room": cue.room, "id": cue.id, "label": cue.label,
             "steps": [_step_dict(step) for step in cue.steps],
             "on_cancel": [_step_dict(step) for step in cue.on_cancel],
             **({"start_on_entry": True} if cue.start_on_entry else {}),
             **({"start_on_game": True} if cue.start_on_game else {}),
             **({"start_on_exit": True} if cue.start_on_exit else {}),
             **({"start_on_inventory_update": True} if cue.start_on_inventory_update else {}),
             **({"inventory_update_item": cue.inventory_update_item} if cue.inventory_update_item is not None else {}),
             **({"save_load_trigger": cue.save_load_trigger} if cue.save_load_trigger is not None else {}),
             **({"start_on_unhandled_action": True} if cue.start_on_unhandled_action else {}),
             **({"unhandled_action_verb": cue.unhandled_action_verb} if cue.unhandled_action_verb is not None else {}),
             **({"scene_boundary_trigger": cue.scene_boundary_trigger} if cue.scene_boundary_trigger is not None else {}),
             **({"zone_trigger": {"edge": cue.zone_trigger.edge, "box": cue.zone_trigger.box,
                                  **({"actor": cue.zone_trigger.actor} if cue.zone_trigger.actor is not None else {})}}
                if cue.zone_trigger is not None else {}),
             **({"continue_during_scene": True} if cue.continue_during_scene else {}),
             **({"allow_parallel_starts": True} if cue.allow_parallel_starts else {}),
             **({"handoff_to": cue.handoff_to} if cue.handoff_to is not None else {}),
             **({"repetitions": cue.repetitions} if cue.repetitions != 1 else {}),
             **({"result_value": cue.result_value} if cue.result_value is not None else {}),
             **({"repeat_until_stopped": True} if cue.repeat_until_stopped else {}),
             **({"scope": cue.scope} if cue.scope != "room" else {})}
            for cue in document.room_cues]} if document.room_cues else {}),
        **({"state_lists": [{"id": item.id, "label": item.label, "values": list(item.values),
                            **({"byte_storage": True} if item.byte_storage else {})}
                            for item in document.state_lists]} if document.state_lists else {}),
        **({"named_calculations": [{"id": item.id, "label": item.label, "inputs": list(item.inputs),
                                   "expression": item.expression,
                                   **({"zero_divisor_result": item.zero_divisor_result}
                                      if item.zero_divisor_result is not None else {})}
                                  for item in document.named_calculations]} if document.named_calculations else {}),
        **({"state_grids": [{"id": item.id, "label": item.label, "values": [list(row) for row in item.values],
                            **({"byte_storage": True} if item.byte_storage else {})}
                            for item in document.state_grids]} if document.state_grids else {}),
        **({"starting_inventory": list(document.starting_inventory)} if document.starting_inventory else {}),
        **({"starting_inventory_owners": dict(document.starting_inventory_owners)}
           if document.starting_inventory_owners else {}),
        **({"inventory_layout": list(document.inventory_layout)}
           if document.inventory_layout != DEFAULT_INVENTORY_LAYOUT else {}),
        **({"cursor_appearance": {
            "width": document.cursor_appearance.width, "height": document.cursor_appearance.height,
            "pixels": _encode_pixels(document.cursor_appearance.pixels),
            "x": document.cursor_appearance.x, "y": document.cursor_appearance.y,
            "transparent": document.cursor_appearance.transparent,
        }} if document.cursor_appearance is not None else {}),
        **({"verb_icons": [{"verb": icon.verb, "item_id": icon.item_id}
                           for icon in sorted(document.verb_icons, key=lambda x: x.verb)]}
           if document.verb_icons else {}),
        **({"cursor_action_order": list(document.cursor_action_order)} if document.cursor_action_order else {}),
        **({"classic_action_labels": [list(item) for item in document.classic_action_labels]}
           if document.classic_action_labels else {}),
        **({"classic_presentation": asdict(document.classic_presentation)}
           if document.classic_presentation is not None else {}),
        **({"custom_verbs": [{"id": verb.id, "label": verb.label, "x": verb.x, "y": verb.y,
                              **({"key": verb.key} if verb.key is not None else {}),
                              **({"centered": True} if verb.centered else {}),
                              **({"catalog_key": verb.catalog_key} if verb.catalog_key is not None else {})}
                             for verb in document.custom_verbs]} if document.custom_verbs else {}),
        **({"object_classes": [vars(item) for item in document.object_classes]} if document.object_classes else {}),
        **({"shared_room_routes": [vars(route) for route in document.shared_room_routes]}
           if document.shared_room_routes else {}),
        **({"music_groups": [vars(item) for item in document.music_groups]} if document.music_groups else {}),
        **({"music_assets": [{"id": asset.id, "midi": _encode_pixels(asset.midi)}
                              for asset in document.music_assets]}
           if document.music_assets else {}),
        **({"sound_assets": [{"id": asset.id, "room": asset.room,
                               "voc": _encode_pixels(asset.voc)}
                              for asset in document.sound_assets]}
           if document.sound_assets else {}),
        **({"default_voice_language": document.default_voice_language}
           if document.default_voice_language != "en" else {}),
        **({"dialogue_voice_cues": [{"line_id": cue.line_id, "source_text": cue.source_text,
                                    "sound_id": cue.sound_id,
                                    **({"variants": [{"language": language, "sound_id": sound}
                                                       for language, sound in cue.variants]}
                                       if cue.variants else {})}
                                   for cue in document.dialogue_voice_cues]}
           if document.dialogue_voice_cues else {}),
        **({"dialogue_animation_cues": [{"line_id": cue.line_id,
                                         "source_text": cue.source_text,
                                         "animation": cue.animation,
                                         **({"reset_to_stand": True} if cue.reset_to_stand else {}),
                                         **({"start_delay_ticks": cue.start_delay_ticks}
                                            if cue.start_delay_ticks != 1 else {}),
                                         **({"minimum_animation_ticks": cue.minimum_animation_ticks}
                                            if cue.minimum_animation_ticks != 60 else {}),
                                         **({"ending_animation": cue.ending_animation,
                                             "ending_animation_ticks": cue.ending_animation_ticks}
                                            if cue.ending_animation is not None else {})}
                                        for cue in document.dialogue_animation_cues]}
           if document.dialogue_animation_cues else {}),
        "rooms": [{
            "name": room.name,
            "geometry": {"width": room.geometry.room_width, "height": room.geometry.room_height,
                         "viewport_width": room.geometry.viewport_width,
                         "viewport_height": room.geometry.viewport_height},
            "pixels": _encode_pixels(room.pixels),
            "palette": [list(rgb) for rgb in room.palette],
            **({"authored_background": True} if room.authored_background else {}),
            **({"zplanes": [{"index": plane.index, "pixels": _encode_pixels(plane.pixels)}
                            for plane in room.zplanes]} if room.zplanes else {}),
            **({"walkboxes": [{"corners": [list(point) for point in box.corners],
                                "mask": box.mask, "flags": box.flags, "scale": box.scale,
                                **({"scale_slot": box.scale_slot} if box.scale_slot is not None else {}),
                                **({"name_bytes": _encode_pixels(box.name_bytes)} if box.name_bytes else {})}
                               for box in room.walkboxes]} if room.walkboxes else {}),
            **({"box_routes": [[target for target in row] for row in room.box_routes]}
               if room.box_routes else {}),
            **({"box_matrix_bytes": _encode_pixels(matrix)}
               if (matrix := _room_matrix_bytes(room)) is not None else {}),
            **({"native_boxedit": {"reserved_zero": _encode_pixels(room.native_boxedit.reserved_zero),
                                   "trailing_order": [tag.decode("ascii") for tag in room.native_boxedit.trailing_order]}}
               if room.native_boxedit is not None else {}),
            **({"scale_slots": _encode_pixels(room.scale_slots)}
               if room.scale_slots is not None else {}),
            **({"scale_curves": [{"slot": c.slot, "scale1": c.scale1,
                                  "y1": c.y1, "scale2": c.scale2, "y2": c.y2}
                                 for c in room.scale_curves]} if room.scale_curves else {}),
            **({"demo_walk_to_y": room.demo_walk_to_y}
               if room.demo_walk_to_y is not None else {}),
            **({"ego_start_x": room.ego_start_x} if room.ego_start_x != 60 else {}),
            **({"ego_start_y": room.ego_start_y} if room.ego_start_y != 100 else {}),
            **({"camera_cues": [{"operation": cue.operation,
                                  **({"x": cue.x} if cue.x is not None else {}),
                                  **({"ticks": cue.ticks} if cue.ticks is not None else {})}
                                 for cue in room.camera_cues]} if room.camera_cues else {}),
            "hotspots": [{"id": h.id, "label": h.label, "description": h.description,
                          "x": h.x, "y": h.y, "width": h.width, "height": h.height,
                          "pickup": h.pickup, "sprite_pixels": _encode_pixels(h.sprite_pixels),
                          "open_sprite_pixels": _encode_pixels(h.open_sprite_pixels),
                          **({"authored_sprite": True} if h.authored_sprite else {}),
                          **({"initial_image_state": h.initial_image_state} if h.initial_image_state is not None else {}),
                          **({"image_walk_points": [list(point) for point in h.image_walk_points]}
                             if h.image_walk_points else {}),
                          **({"authored_hotspot_position": True} if h.authored_hotspot_position else {}),
                          **({"authored_image_bounds": True} if h.authored_image_bounds else {}),
                          **({"object_background_key": h.object_background_key}
                             if h.object_background_key is not None else {}),
                          **({"parent_id": h.parent_id, "parent_state": h.parent_state}
                             if h.parent_id is not None else {}),
                          **({"indexed_sprite_states": list(h.indexed_sprite_states)}
                             if h.indexed_sprite_states else {}),
                          **({"extra_image_states": [{"pixels": _encode_pixels(image.pixels),
                                                    **({"masks": [_encode_pixels(mask) for mask in image.masks]}
                                                       if image.masks else {})}
                                                   for image in h.extra_image_states]}
                             if h.extra_image_states else {}),
                          **({"third_sprite_pixels": _encode_pixels(h.third_sprite_pixels)}
                             if h.third_sprite_pixels is not None else {}),
                          **({"third_object_zplane_pixels": _encode_pixels(h.third_object_zplane_pixels)}
                             if h.third_object_zplane_pixels is not None else {}),
                          **({"third_object_zplane2_pixels": _encode_pixels(h.third_object_zplane2_pixels)}
                             if h.third_object_zplane2_pixels is not None else {}),
                          **({"third_object_zplane3_pixels": _encode_pixels(h.third_object_zplane3_pixels)}
                             if h.third_object_zplane3_pixels is not None else {}),
                          **({"third_object_zplane4_pixels": _encode_pixels(h.third_object_zplane4_pixels)}
                             if h.third_object_zplane4_pixels is not None else {}),
                          "exit_destination": h.exit_destination,
                          **({"shared_room_route": h.shared_room_route} if h.shared_room_route is not None else {}),
                          **({"return_of": h.return_of} if h.return_of is not None else {}),
                          **({"authored_exit_position": True} if h.authored_exit_position else {}),
                          **({"authored_exit_connection": True} if h.authored_exit_connection else {}),
                          **({"arrival_position": list(h.arrival_position)} if h.arrival_position is not None else {}),
                          **({"arrival_object": h.arrival_object} if h.arrival_object is not None else {}),
                          **({"approach_direction": h.approach_direction} if h.approach_direction is not None else {}),
                          **({"initial_object_classes": list(h.initial_object_classes)} if h.initial_object_classes else {}),
                          **({"object_zplane_pixels": _encode_pixels(h.object_zplane_pixels)}
                             if h.object_zplane_pixels is not None else {}),
                          **({"open_object_zplane_pixels": _encode_pixels(h.open_object_zplane_pixels)}
                             if h.open_object_zplane_pixels is not None else {}),
                          **({"object_zplane2_pixels": _encode_pixels(h.object_zplane2_pixels)}
                             if h.object_zplane2_pixels is not None else {}),
                          **({"open_object_zplane2_pixels": _encode_pixels(h.open_object_zplane2_pixels)}
                             if h.open_object_zplane2_pixels is not None else {}),
                          **({"object_zplane3_pixels": _encode_pixels(h.object_zplane3_pixels)}
                             if h.object_zplane3_pixels is not None else {}),
                          **({"open_object_zplane3_pixels": _encode_pixels(h.open_object_zplane3_pixels)}
                             if h.open_object_zplane3_pixels is not None else {}),
                          **({"object_zplane4_pixels": _encode_pixels(h.object_zplane4_pixels)}
                             if h.object_zplane4_pixels is not None else {}),
                          **({"open_object_zplane4_pixels": _encode_pixels(h.open_object_zplane4_pixels)}
                             if h.open_object_zplane4_pixels is not None else {}),
                          **({"talk_rewards": list(h.talk_rewards)} if h.talk_rewards else {}),
                          **({"talk_lines": list(h.talk_lines)} if h.talk_lines else {}),
                          **({"pickup_text": h.pickup_text} if h.pickup_text is not None else {}),
                          **({"use_miss_text": h.use_miss_text} if h.use_miss_text is not None else {}),
                          **({"talk_actor_lines": list(h.talk_actor_lines)}
                             if h.talk_actor_lines else {}),
                          **({"talk_face_directions": list(h.talk_face_directions)}
                             if h.talk_face_directions else {})} for h in room.hotspots],
            "use_rules": [{"item_id": r.item_id, "target_id": r.target_id,
                           "response": r.response, "hide_target": r.hide_target,
                           "destination_room": r.destination_room, "open_target": r.open_target,
                           "requires_inventory": list(r.requires_inventory),
                           **({"unlock_walkbox": r.unlock_walkbox} if r.unlock_walkbox is not None else {}),
                           **({"reversible_walkbox": True} if r.reversible_walkbox else {}),
                           **({"consume_item": True} if r.consume_item else {}),
                           **({"authored": True} if r.authored else {}),
                           **({"reward_items": list(r.reward_items)} if r.reward_items else {})}
                          for r in room.use_rules],
            "demo_walk_to_x": room.demo_walk_to_x,
            "goal_text": room.goal_text,
            **({"combine_rules": [{"first_id": rule.first_id, "second_id": rule.second_id,
                                    "result_id": rule.result_id, "response": rule.response}
                                   for rule in room.combine_rules]} if room.combine_rules else {}),
            **({"palette_cycles": [{"name": cycle.name, "first": cycle.first,
                                     "last": cycle.last, "period_ticks": cycle.period_ticks,
                                     "reverse": cycle.reverse}
                                    for cycle in room.palette_cycles]} if room.palette_cycles else {}),
            **({"palette_sets": [{"name": variant.name, "changes": [
                {"index": index, "rgb": list(color)} for index, color in variant.changes]}
                for variant in room.palette_sets]} if room.palette_sets else {}),
            **({"room_trns_index": room.room_trns_index} if room.room_trns_index is not None else {}),
            **({"story_subtitles": asdict(room.story_subtitles)} if room.story_subtitles is not None else {}),
            **({"music_id": room.music_id} if room.music_id is not None else {}),
            **({"music_start_on_entry": False} if not room.music_start_on_entry else {}),
            **({"talk_rules": [{"speaker_id": rule.speaker_id,
                                 "opening_lines": list(rule.opening_lines),
                                 **({"legacy_opening_keys": True} if rule.legacy_opening_keys else {}),
                                 **({"direct_selection": True} if rule.direct_selection else {}),
                                 **({"actor_lines": [{"line_id": key, "actor_id": actor}
                                                     for key, actor in rule.actor_lines]}
                                    if rule.actor_lines else {}),
                                 **({"actor_directions": [{"line_id": key, "direction": direction}
                                                           for key, direction in rule.actor_directions]}
                                    if rule.actor_directions else {}),
                                 "choices": [{"object_id": c.object_id,
                                              "caption": c.caption,
                                              "reply_lines": list(c.reply_lines),
                                              **({"next_stage_id": c.next_stage_id}
                                                 if c.next_stage_id is not None else {}),
                                               **({"requires_inventory": list(c.requires_inventory)}
                                                  if c.requires_inventory else {})}
                                             for c in rule.choices]}
                                | ({"stages": [{"id": stage.id,
                                                "opening_lines": list(stage.opening_lines),
                                                "choices": [{"object_id": choice.object_id,
                                                             "caption": choice.caption,
                                                             "reply_lines": list(choice.reply_lines),
                                                             **({"next_stage_id": choice.next_stage_id}
                                                                if choice.next_stage_id is not None else {}),
                                                              **({"requires_inventory": list(choice.requires_inventory)}
                                                                 if choice.requires_inventory else {})}
                                                            for choice in stage.choices]}
                                               for stage in rule.stages]} if rule.stages else {})
                                for rule in room.talk_rules]} if room.talk_rules else {}),
        } for room in document.rooms],
    }


def _supported_object_state(room, hotspot_id, state):
    # Preserve the historical 0–2 contract; further states need a real image.
    return (type(state) is int and (0 <= state <= 2 or
            (state >= 3 and any(h.id == hotspot_id and h.image_state(state) is not None
                                for h in room.hotspots))))


def resolve_sequence_use_rule(rules, sequence: InteractionSequence):
    """Resolve the persisted operand, or an unambiguous legacy target."""
    matches = [r for r in rules if r.target_id == sequence.hotspot_id
               and (sequence.use_item_id is None or r.item_id == sequence.use_item_id)]
    if len(matches) != 1:
        raise ValueError("Use sequence requires an unambiguous existing inventory source")
    return matches[0]


def starting_inventory_choices(document: GameDocument):
    return tuple((f"{spot.label or spot.id} ({room.name})", f"{room.name}::{spot.id}")
                 for room in document.rooms for spot in room.hotspots if spot.pickup)


def starting_inventory_for(document: GameDocument, actor: str = ""):
    owners = dict(document.starting_inventory_owners)
    return tuple(item for item in document.starting_inventory if owners.get(item, "") == actor)


def assign_starting_inventory(document: GameDocument, actor: str, items):
    """Replace one figure's allotment, leaving all other recipients alone."""
    if not isinstance(actor, str) or actor and actor not in {entry.id for entry in document.actors}:
        raise ValueError("Für das Startinventar eine vorhandene Figur wählen.")
    owned = starting_inventory_for(document, actor)
    selected = tuple(items or ())
    if any(not isinstance(item, str) for item in selected):
        raise ValueError("Für das Startinventar vorhandene Gegenstände wählen.")
    if owned == selected:
        return document
    others = tuple(item for item in document.starting_inventory if item not in owned)
    if any(item in others for item in selected):
        raise ValueError("Dieser Startgegenstand gehört schon einer anderen Figur.")
    owners = {item: owner for item, owner in document.starting_inventory_owners if item not in owned}
    if actor:
        owners.update((item, actor) for item in selected)
    updated = replace(document, starting_inventory=others + selected,
                      starting_inventory_owners=tuple(sorted(owners.items())))
    _validate_document(updated)
    return updated


def dialogue_voice_line_sources(document):
    """Voice binding source text and owning room, with stable native identities."""
    dialogue_lines = {}
    from .scumm_assets import native_feedback_lines
    for room in document.rooms:
        dialogue_lines.update((key, (room.name, text)) for key, text in native_feedback_lines(room))
        for hotspot in room.hotspots:
            for index, line in enumerate(hotspot.talk_lines):
                dialogue_lines[f"room.{room.name.lower()}.object.{hotspot.id.lower()}.talk.{index}"] = (
                    room.name, line)
        prefix = f"room.{room.name.lower()}.dialogue"
        for rule_index, rule in enumerate(room.talk_rules):
            for stage_index, stage in enumerate((rule, *rule.stages)):
                stage_prefix = (f"{prefix}.{rule_index}" if stage_index == 0 else
                                f"{prefix}.{rule_index}.stage.{stage_index - 1}")
                for line_index, line in enumerate(stage.opening_lines):
                    key = talk_opening_line_id(room.name, rule.speaker_id, stage_prefix, line_index,
                                               stage_index == 0 and rule.legacy_opening_keys)
                    dialogue_lines[key] = (room.name, line)
                for choice_index, choice in enumerate(stage.choices):
                    dialogue_lines[f"{stage_prefix}.choice.{choice_index}.caption"] = (room.name, choice.caption)
                    for line_index, line in enumerate(choice.reply_lines):
                        dialogue_lines[f"{stage_prefix}.choice.{choice_index}.reply.{line_index}"] = (room.name, line)
    return dialogue_lines


def reconcile_changed_voice_cues(document):
    """Detach recordings whose exact text was changed by an authoring edit.

    The sound assets are retained; only the now-stale associations are removed.
    Strict validation still rejects stale externally supplied native projects.
    """
    sources = dialogue_voice_line_sources(document)
    return replace(document, dialogue_voice_cues=tuple(
        cue for cue in document.dialogue_voice_cues
        if cue.line_id in sources and cue.source_text == sources[cue.line_id][1]))


def _validate_document(document: GameDocument) -> None:
    notice_name_bindings = None

    def check_notice_names(room, step):
        nonlocal notice_name_bindings
        if not step.live_name_references():
            return
        if notice_name_bindings is None:
            from .scumm_notice_name_bindings import NoticeNameBindings
            notice_name_bindings = NoticeNameBindings(document)
        notice_name_bindings.validate(room.name, step)

    inventory_layout(document.inventory_layout)
    checkpoint_slots = set()
    for slot, mode in document.checkpoint_music_modes:
        ScriptedCheckpointStep("save", slot)
        if slot in checkpoint_slots or mode not in ("restore", "keep"):
            raise ValueError("Jeder Zwischenstand benötigt eine eindeutige Musikeinstellung.")
        checkpoint_slots.add(slot)
    if not isinstance(document.object_classes, tuple) or any(
            not isinstance(item, NamedObjectClass) for item in document.object_classes):
        raise ValueError("Benannte Objekteigenschaften benötigen gültige Einträge.")
    if not isinstance(document.music_groups, tuple) or any(
            not isinstance(item, MusicGroup) for item in document.music_groups):
        raise ValueError("Benannte Musikgruppen benötigen gültige Einträge.")
    music_group_slots = {group.slot for group in document.music_groups}
    if (len(music_group_slots) != len(document.music_groups)
            or len({group.label.casefold() for group in document.music_groups}) != len(music_group_slots)):
        raise ValueError("Jede Musikgruppe braucht einen eindeutigen Namen und Platz.")
    slots = {item.slot for item in document.object_classes}
    if (len(slots) != len(document.object_classes)
            or len({item.label.casefold() for item in document.object_classes}) != len(slots)):
        raise ValueError("Jede benannte Objekteigenschaft braucht einen eindeutigen Namen und Klassenplatz.")
    for room in document.rooms:
        for hotspot in room.hotspots:
            initial = hotspot.initial_object_classes
            if (not isinstance(initial, tuple) or any(type(slot) is not int or slot not in slots for slot in initial)
                    or len(set(initial)) != len(initial)):
                raise ValueError("Für das Raumobjekt vorhandene Starteigenschaften einmalig auswählen.")
    items = document.starting_inventory
    if not isinstance(items, tuple):
        raise ValueError("Für das Startinventar eine Liste vorhandener Gegenstände wählen.")
    if items:
        choices = {ref for _, ref in starting_inventory_choices(document)}
        if (any(not isinstance(item, str) or item not in choices for item in items)
                or len(set(items)) != len(items)):
            raise ValueError("Für das Startinventar jeden vorhandenen Inventargegenstand höchstens einmal wählen.")
    actors = {actor.id for actor in document.actors}
    assigned = set()
    for item, owner in document.starting_inventory_owners:
        if (item not in items or item in assigned or not isinstance(owner, str) or owner not in actors):
            raise ValueError("Für das Startinventar einen ausgewählten Gegenstand einer vorhandenen Figur zuordnen.")
        assigned.add(item)
    if document.cursor_appearance is not None and not isinstance(document.cursor_appearance, CursorAppearance):
        raise ValueError("Ungültige Zeigergrafik.")
    from .scumm_verb_presentation import validate_classic_action_labels
    validate_classic_action_labels(document.classic_action_labels)
    if document.classic_presentation is not None and not isinstance(document.classic_presentation, ClassicPresentation):
        raise ValueError("Ungültige Spielpräsentation.")
    validate_custom_verbs(document.custom_verbs)
    validate_cursor_action_order(document.cursor_action_order, tuple(verb.id for verb in document.custom_verbs))

    if not isinstance(document.verb_icons, tuple) or any(
            not isinstance(binding, VerbIconBinding) for binding in document.verb_icons):
        raise ValueError("Spielverbsymbole benötigen gültige Zuordnungen.")
    if len({binding.verb for binding in document.verb_icons}) != len(document.verb_icons):
        raise ValueError("Für jedes Spielverb ist genau eine Darstellung auswählbar.")
    inventory_ids = {spot.id for room in document.rooms for spot in room.hotspots if spot.pickup}
    if any(binding.item_id not in inventory_ids for binding in document.verb_icons):
        raise ValueError("Das ausgewählte Spielverbsymbol ist nicht mehr im Projekt vorhanden.")
    if (not isinstance(document.state_lists, tuple)
            or any(not isinstance(item, StateList) for item in document.state_lists)):
        raise ValueError("Wertelisten müssen aus typisierten Einträgen bestehen.")
    state_lists = {item.id: item for item in document.state_lists}
    if (len(state_lists) != len(document.state_lists)
            or len({item.label.strip().casefold() for item in document.state_lists}) != len(state_lists)):
        raise ValueError("Wertelisten brauchen eindeutige Namen und IDs.")

    if not isinstance(document.named_calculations, tuple) or any(
            not isinstance(item, NamedCalculation) for item in document.named_calculations):
        raise ValueError("Berechnungen müssen aus typisierten Einträgen bestehen.")
    if (len({item.id for item in document.named_calculations}) != len(document.named_calculations)
            or len({item.label.casefold() for item in document.named_calculations}) != len(document.named_calculations)):
        raise ValueError("Berechnungen brauchen eindeutige Namen und IDs.")

    named_calculations = {item.id: item for item in document.named_calculations}

    if not isinstance(document.state_grids, tuple) or any(
            not isinstance(item, StateGrid) for item in document.state_grids):
        raise ValueError("Wertetabellen müssen aus typisierten Einträgen bestehen.")
    state_grids = {item.id: item for item in document.state_grids}
    if (len(state_grids) != len(document.state_grids)
            or len({item.label.strip().casefold() for item in state_grids.values()}) != len(state_grids)):
        raise ValueError("Wertetabellen brauchen eindeutige Namen und IDs.")

    def check_value_reference(name, *, allow_dynamic_grid=False):
        grid = state_grid_cell(name)
        if grid is not None:
            key, row, column = grid
            current = state_grids.get(key)
            if current is None or row >= len(current.values) or column >= len(current.values[0]):
                raise ValueError("Wähle eine vorhandene Tabellenzelle.")
            return
        if live := dynamic_grid_cell(name):
            key, *axes = live
            table = state_grids.get(key)
            if table is None or any(type(index) is int and index > length for index, length in
                                    zip(axes, (len(table.values), len(table.values[0])), strict=True)):
                raise ValueError("Wähle vorhandene Zeilen und Spalten einer Wertetabelle.")
            if not allow_dynamic_grid:
                raise ValueError("Variable Tabellenachsen hier zuerst in einen Spielwert übernehmen.")
            return
        dynamic = dynamic_state_list_cell(name)
        if dynamic is not None:
            if dynamic[0] not in state_lists:
                raise ValueError("Wähle eine vorhandene Werteliste für den variablen Listenplatz.")
            return
        cell = state_list_cell(name)
        if cell is None:
            game_variable_symbol(name)
        elif cell[0] not in state_lists or cell[1] >= len(state_lists[cell[0]].values):
            raise ValueError("Wähle einen vorhandenen Listenplatz in einer Werteliste.")

    declared_captions = frozenset(caption_value_names(document))

    def check_member_references(items, *, allow_dynamic_grid=False):
        for value in membership_values(items):
            if isinstance(value, str):
                check_value_reference(value[4:], allow_dynamic_grid=allow_dynamic_grid)

    def check_flag_condition(name, operator, value):
        puzzle_flag_symbol(name)
        if operator != "==" or type(value) is not int or value not in (0, 1):
            raise ValueError("Eine Spielmarke nur auf gesetzt oder nicht gesetzt prüfen.")

    def check_value_step(step, *, cue_frame=False):
        if type(step.capture_at_cue_start) is not bool:
            raise ValueError("Die Auswahl für den Ablaufstart muss eindeutig sein.")
        if is_puzzle_flag(step.name):
            puzzle_flag_symbol(step.name)
            if (step.relative is not False or step.random_upper is not None or step.capture_at_cue_start
                    or type(step.value) is not int or step.value not in (0, 1)):
                raise ValueError("Eine Spielmarke nur setzen oder zurücksetzen.")
            return
        if step.capture_at_cue_start:
            if not cue_frame:
                raise ValueError("Ein Wert vom Ablaufstart ist nur im Hintergrundablauf verfügbar.")
            if not isinstance(step.value, str) or step.relative or step.random_upper is not None:
                raise ValueError("Wähle einen Spielwert, der beim Ablaufstart übernommen wird.")
            game_variable_symbol(step.value)
        check_value_reference(step.name, allow_dynamic_grid=True)
        if type(step.relative) is not bool:
            raise ValueError("Game variable change must be a boolean")
        if isinstance(step.value, str):
            check_value_reference(step.value, allow_dynamic_grid=True)
            if step.relative:
                raise ValueError("Beim Übernehmen eines Spielwerts keine Differenz angeben.")
        elif type(step.value) is not int or not -32768 <= step.value <= 32767:
            raise ValueError("Game variable requires a signed 16-bit integer")

    costume_frames = {costume.name: {frame.id for frame in costume.frames}
                      for costume in document.costumes}
    seen_template_names = set()
    for template in document.speaking_sequence_templates:
        if (not isinstance(template, SpeakingSequenceTemplate)
                or not isinstance(template.name, str)
                or not 1 <= len(template.name.strip()) <= 80
                or template.name != template.name.strip()
                or template.name.casefold() in seen_template_names
                or not isinstance(template.costume, str)
                or template.costume not in costume_frames
                or not isinstance(template.frames, tuple) or not template.frames
                or any(not isinstance(frame, str)
                       or frame not in costume_frames[template.costume]
                       for frame in template.frames)):
            raise ValueError("Invalid or duplicate speaking sequence template")
        seen_template_names.add(template.name.casefold())
    if (not isinstance(document.default_voice_language, str)
            or not re.fullmatch(r"[a-z]{2}", document.default_voice_language)):
        raise ValueError("Default voice language requires a two-letter code")
    if not isinstance(document.id, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", document.id):
        raise ValueError("Invalid game project identifier")
    validate_project_room_count(len(document.rooms))
    room_names = [r.name for r in document.rooms]
    music_ids = set()
    for asset in document.music_assets:
        if (not isinstance(asset, MusicAsset) or not isinstance(asset.id, str)
                or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", asset.id)
                or asset.id in music_ids or asset.id in room_names
                or not isinstance(asset.midi, bytes) or not 14 <= len(asset.midi) <= 1_000_000
                or not asset.midi.startswith(b"MThd\x00\x00\x00\x06")):
            raise ValueError("Invalid or duplicate MIDI music asset")
        music_ids.add(asset.id)
    music_by_id = {asset.id: asset.midi for asset in document.music_assets}
    sound_ids = set()
    for asset in document.sound_assets:
        if (not isinstance(asset, SoundAsset) or not isinstance(asset.id, str)
                or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", asset.id)
                or asset.id in sound_ids or asset.id in room_names or asset.id in music_ids
                or not isinstance(asset.room, str) or asset.room not in room_names
                or not isinstance(asset.voc, bytes) or not 27 <= len(asset.voc) <= 1_000_000
                or not asset.voc.startswith(b"Creative Voice File\x1a")
                or int.from_bytes(asset.voc[22:24], "little") != 266):
            raise ValueError("Invalid or duplicate VOC sound asset")
        sound_ids.add(asset.id)
    validate_device_sound_targets(document.device_sound_assets, rooms=set(room_names),
                                  reserved_ids=music_ids | sound_ids)
    dialogue_lines = dialogue_voice_line_sources(document)
    seen_cues = set()
    for cue in document.dialogue_voice_cues:
        if (not isinstance(cue, DialogueVoiceCue) or not isinstance(cue.line_id, str)
                or not isinstance(cue.source_text, str) or not isinstance(cue.sound_id, str)
                or not isinstance(cue.variants, tuple)):
            raise ValueError("Invalid dialogue voice cue")
        target = dialogue_lines.get(cue.line_id)
        if (cue.line_id in seen_cues
                or target is None or cue.source_text != target[1]):
            raise ValueError(f"Missing, stale or duplicate dialogue voice line: {cue.line_id}")
        seen_cues.add(cue.line_id)
        room_sounds = {asset.id for asset in document.sound_assets if asset.room == target[0]}
        if any(not isinstance(item, tuple) or len(item) != 2
               or not isinstance(item[0], str) or not isinstance(item[1], str)
               for item in cue.variants):
            raise ValueError(f"Invalid dialogue voice variant: {cue.line_id}")
        languages = [item[0] for item in cue.variants]
        if (cue.sound_id not in room_sounds or len(languages) != len(set(languages))
                or any(not re.fullmatch(r"[a-z]{2}", item[0])
                       or item[0] == document.default_voice_language or item[1] not in room_sounds
                       for item in cue.variants)):
            raise ValueError(f"Invalid room VOC or language in dialogue voice: {cue.line_id}")
    if len(set(room_names)) != len(room_names):
        raise ValueError("Duplicate room name")
    costume_names = set()
    costumes_by_name = {}
    for costume in document.costumes:
        validate_costume(costume)
        if costume.name in costume_names or costume.name in room_names:
            raise ValueError("Duplicate or conflicting costume name")
        costume_names.add(costume.name)
        costumes_by_name[costume.name] = costume
    if document.ego_costume is not None:
        if not isinstance(document.ego_costume, str) or document.ego_costume not in costume_names:
            raise ValueError("Unknown player costume")
        costume = costumes_by_name[document.ego_costume]
        # Implicit ScummC init/walk/stand use slots 1..3. Explicit authoring
        # indices are animation numbers; the player bootstrap binds its frame
        # roles to these numbers instead of changing shared COST resources.
        for name, index in (("init", 4), ("walk", 8), ("stand", 12),
                            ("talk_start", 16), ("talk_stop", 20)):
            animation = next((item for item in costume.animations if item.name == name), None)
            if (animation is None or
                    (animation.index != index and not (index <= 12 and animation.index is None))
                    or {item.direction for item in animation.directions} != {"N", "E", "S", "W"}
                    or any(not any(command in {frame.id for frame in costume.frames}
                                   for command in direction.commands)
                           for direction in animation.directions)):
                raise ValueError(f"Player costume requires {name} at native index {index} in all four directions")
    actor_ids = set()
    talk_targets = set()
    for actor in document.actors:
        if (not isinstance(actor.id, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", actor.id)
                or actor.id in actor_ids or actor.id in room_names or actor.id in costume_names):
            raise ValueError(f"Duplicate or invalid actor ID: {actor.id}")
        actor_ids.add(actor.id)
        costume_sound_table(actor.costume_sounds)
        if any(binding.sound_id not in sound_ids and all(binding.sound_id != a.id for a in document.device_sound_assets)
               for binding in actor.costume_sounds):
            raise ValueError(f"{actor.id}: Für jede Tonmarke einen vorhandenen Spielton auswählen.")
        if actor.costume not in costume_names:
            raise ValueError(f"Actor {actor.id} references unknown costume: {actor.costume}")
        if actor.initial_animation is not None:
            animations = [animation for animation in costumes_by_name[actor.costume].animations
                          if animation.name == actor.initial_animation]
            if not animations:
                raise ValueError(f"Actor {actor.id} references unknown animation: {actor.initial_animation}")
            if animations[0].index is None:
                raise ValueError(f"Actor {actor.id} initial animation requires an explicit native index")
            if actor.direction not in {direction.direction for direction in animations[0].directions}:
                raise ValueError(f"Actor {actor.id} initial animation lacks direction {actor.direction}")
        if actor.room not in room_names:
            raise ValueError(f"Actor {actor.id} references unknown room: {actor.room}")
        room = next(room for room in document.rooms if room.name == actor.room)
        if actor.talk_hotspot is not None:
            target = next((h for h in room.hotspots if h.id == actor.talk_hotspot), None)
            if (not isinstance(actor.talk_hotspot, str) or target is None
                    or target.pickup or target.exit_destination is not None
                    or not (target.talk_lines or any(rule.speaker_id == target.id for rule in room.talk_rules))
                    or any(rule.target_id == target.id and
                           (rule.hide_target or rule.open_target or rule.destination_room is not None
                            or rule.unlock_walkbox is not None)
                           for rule in room.use_rules)):
                raise ValueError(f"Actor {actor.id} requires a dialogue-only Talk target in its room (non-mutating Use permitted)")
            identity = (actor.room, target.id)
            if identity in talk_targets:
                raise ValueError(f"Duplicate native Actor Talk target: {actor.room}/{target.id}")
            talk_targets.add(identity)
        if type(actor.initial_zclip) is not int or not 0 <= actor.initial_zclip <= min(4, len(room.zplanes)):
            raise ValueError(f"Actor {actor.id} initial Z-clip requires 0 or an existing native room Z-plane (1–4)")
        if not isinstance(actor.room_zclips, tuple):
            raise ValueError("Actor room Z-clips must be immutable pairs")
        configured = set()
        for target_name, plane in actor.room_zclips:
            target_room = next((r for r in document.rooms if r.name == target_name), None)
            if (target_room is None or target_name == actor.room or target_name in configured
                    or type(plane) is not int or not 0 <= plane <= min(4, len(target_room.zplanes))):
                raise ValueError("Actor room Z-clip requires a distinct existing destination and valid plane")
            configured.add(target_name)
        if type(actor.restore_profile_on_entry) is not bool:
            raise ValueError("Actor profile entry restoration must be boolean")
        if type(actor.reset_zclip_on_room_entry) is not bool:
            raise ValueError(f"Actor {actor.id} room-entry Z-clip reset must be boolean")
        if (type(actor.x) is not int or type(actor.y) is not int
                or not 0 <= actor.x < room.geometry.room_width
                or not 0 <= actor.y < room.geometry.room_height):
            raise ValueError(f"Actor {actor.id} initial position outside room")
        if actor.direction not in ("N", "E", "S", "W"):
            raise ValueError(f"Actor {actor.id} has invalid initial direction")
        if (actor.display_name is not None and (not isinstance(actor.display_name, str)
                or not 1 <= len(actor.display_name) <= 80
                or any(ord(c) < 32 or ord(c) > 126 or c in '\\"' for c in actor.display_name))):
            raise ValueError(f"Actor {actor.id} has invalid display name")
    rooms_by_name = {room.name: room for room in document.rooms}
    routes = document.shared_room_routes
    if not isinstance(routes, tuple) or any(not isinstance(route, SharedRoomRoute) for route in routes):
        raise ValueError("Gemeinsame Raumziele brauchen gültige Einträge.")
    route_ids = {route.id for route in routes}
    if (len(route_ids) != len(routes)
            or len({route.label.casefold() for route in routes}) != len(routes)):
        raise ValueError("Gemeinsame Raumziele brauchen eindeutige Namen und Kennungen.")
    room_route_aliases(routes)
    if any(route.initial_room not in rooms_by_name for route in routes):
        raise ValueError("Bitte einen vorhandenen Start-Zielraum wählen.")
    for room in document.rooms:
        _validate(room)
        validate_inventory_references(room, rooms_by_name)
        if any(asset.id in {hotspot.id for hotspot in room.hotspots}
               for asset in (*document.sound_assets, *document.device_sound_assets) if asset.room == room.name):
            raise ValueError(f"Sound symbol conflicts with hotspot in {room.name}")
        if room.music_id is not None and room.music_id in {
                hotspot.id for hotspot in room.hotspots}:
            raise ValueError(f"Room music symbol conflicts with hotspot: {room.music_id}")
        if room.music_id is not None and room.music_id in actor_ids | costume_names:
            raise ValueError(f"Room music symbol conflicts with Actor/Costume: {room.music_id}")
        for destination in (r.destination_room for r in room.use_rules):
            if destination is not None and destination not in room_names:
                raise ValueError(f"Unknown destination room: {destination}")
        for hotspot in room.hotspots:
            validate_exit_destination(hotspot, rooms_by_name)
            route = hotspot.shared_room_route
            if route is not None and (not isinstance(route, str) or route not in route_ids
                                      or hotspot.exit_destination is None):
                raise ValueError("Bitte einer Tür ein vorhandenes gemeinsames Raumziel zuweisen.")
    validate_combination_references(document.rooms)
    traversed_passages = tracked_passages(document.rooms)
    explicit_ending = any(isinstance(step, EndGameStep)
                          for sequence in document.interaction_sequences
                          for step in sequence.steps)
    goal_count = sum(r.goal_text is not None for r in document.rooms)
    if goal_count > 1 or (not explicit_ending and goal_count != 1):
        raise ValueError("Project needs exactly one goal room unless an explicit ending is authored")
    actors_by_id = {actor.id: actor for actor in document.actors}
    for room in document.rooms:
        for hotspot in room.hotspots:
            for actor_id in hotspot.talk_actor_lines:
                actor = actors_by_id.get(actor_id)
                if actor is None or actor.room != room.name:
                    raise ValueError("Linear dialogue speaker requires a native Actor in its room")
        for dialogue in room.talk_rules:
            for line_id, actor_id in dialogue.actor_lines:
                actor = actors_by_id.get(actor_id)
                legacy = dialogue.legacy_opening_keys and line_id in {
                    talk_opening_line_id(room.name, dialogue.speaker_id, "", index, True)
                    for index in range(len(dialogue.opening_lines))}
                if (actor is None or actor.room != room.name or not (legacy or line_id.startswith(
                        f"room.{room.name.lower()}.dialogue."))):
                    raise ValueError("Dialogue speech line requires a native Actor in its room")
    line_actors = {}
    line_directions = {}
    for room in document.rooms:
        for rule in room.talk_rules:
            line_actors.update(rule.actor_lines)
            line_directions.update(rule.actor_directions)
        for hotspot in room.hotspots:
            for index, actor_id in enumerate(hotspot.talk_actor_lines):
                key = f"room.{room.name.lower()}.object.{hotspot.id.lower()}.talk.{index}"
                line_actors[key] = actor_id
                if hotspot.talk_face_directions and hotspot.talk_face_directions[index] is not None:
                    line_directions[key] = hotspot.talk_face_directions[index]
    seen_animations = set()
    for cue in document.dialogue_animation_cues:
        if (not isinstance(cue, DialogueAnimationCue) or not isinstance(cue.line_id, str)
                or not isinstance(cue.source_text, str) or not isinstance(cue.animation, str)
                or type(cue.reset_to_stand) is not bool
                or type(cue.start_delay_ticks) is not int or cue.start_delay_ticks < 0
                or type(cue.minimum_animation_ticks) is not int
                or cue.minimum_animation_ticks < 0
                or (cue.ending_animation is not None and
                    (not isinstance(cue.ending_animation, str) or not cue.ending_animation))
                or type(cue.ending_animation_ticks) is not int
                or ((cue.ending_animation is None and cue.ending_animation_ticks != 0)
                    or (cue.ending_animation is not None and cue.ending_animation_ticks <= 0))
                or cue.line_id in seen_animations):
            raise ValueError("Invalid or duplicate dialogue animation cue")
        seen_animations.add(cue.line_id)
        target = dialogue_lines.get(cue.line_id)
        actor = actors_by_id.get(line_actors.get(cue.line_id))
        if target is None or target[1] != cue.source_text or actor is None:
            raise ValueError(f"Stale dialogue animation or missing native speaker: {cue.line_id}")
        animation = next((item for item in costumes_by_name[actor.costume].animations
                          if item.name == cue.animation), None)
        direction = line_directions.get(cue.line_id, actor.direction)
        if (animation is None or animation.index is None or animation.index < 24
                or direction not in {item.direction for item in animation.directions}):
            raise ValueError(f"Dialogue animation requires an indexed COST direction: {cue.line_id}")
        if cue.ending_animation is not None:
            ending = next((item for item in costumes_by_name[actor.costume].animations
                           if item.name == cue.ending_animation), None)
            if (ending is None or ending.index is None or ending.index < 24
                    or direction not in {item.direction for item in ending.directions}):
                raise ValueError(f"Dialogue ending requires an indexed COST direction: {cue.line_id}")
        if cue.reset_to_stand:
            costume_animations = costumes_by_name[actor.costume].animations
            stand = next((item for item in costume_animations
                          if item.name == "stand"), None)
            if (stand is None or stand.index != 12
                    or direction not in {item.direction for item in stand.directions}):
                raise ValueError(f"Dialogue animation reset requires an indexed stand pose: {cue.line_id}")
            start = next((item for item in costume_animations
                          if item.name == "talk_start" and item.index == 16), None)
            stop = next((item for item in costume_animations
                         if item.name == "talk_stop" and item.index == 20), None)
            def commands_for(item):
                return next((entry.commands for entry in item.directions
                             if entry.direction == direction), None) if item else None
            # Extra indexed gestures (>= 28) are played explicitly before
            # actorSay and must not change the stock talk_start slot (16).
            # The original gesture slot (24) still mirrors talk_start.
            if (start is None or commands_for(stop) != commands_for(stand)
                    or (animation.index == 24
                        and commands_for(start) != commands_for(animation))):
                raise ValueError(f"Dialogue animation reset requires matching native talk frames: {cue.line_id}")
    for rule in document.animation_rules:
        if not isinstance(rule, AnimationRule) or not isinstance(rule.condition, ActorCountCondition) or not isinstance(rule.effect, ObjectStateEffect):
            raise ValueError("Invalid typed animation rule")
        if any(not isinstance(value, str) for value in
               (rule.condition.actor_id, rule.effect.room, rule.effect.hotspot_id)):
            raise ValueError("COUNT rules require string identifiers")
        actor = actors_by_id.get(rule.condition.actor_id)
        if actor is None or actor.initial_animation is None:
            raise ValueError(f"COUNT condition requires an Actor with an initial animation: {rule.condition.actor_id}")
        if type(rule.condition.minimum_count) is not int or rule.condition.minimum_count < 1:
            raise ValueError("COUNT condition requires a positive event threshold")
        costume = costumes_by_name[actor.costume]
        animation = next(animation for animation in costume.animations
                         if animation.name == actor.initial_animation)
        direction = next(direction for direction in animation.directions
                         if direction.direction == actor.direction)
        events_per_cycle = direction.commands.count("COUNT")
        if events_per_cycle == 0 or (not direction.loop and rule.condition.minimum_count > events_per_cycle):
            raise ValueError(f"COUNT threshold is unreachable in Actor {actor.id}'s initial animation")
        room = rooms_by_name.get(rule.effect.room)
        if room is None or actor.room != rule.effect.room:
            raise ValueError(f"COUNT rule requires the Actor in its effect room: {rule.effect.room}")
        if rule.effect.hotspot_id not in {hotspot.id for hotspot in room.hotspots}:
            raise ValueError(f"COUNT effect references unknown room hotspot: {rule.effect.hotspot_id}")
        if not _supported_object_state(room, rule.effect.hotspot_id, rule.effect.state):
            raise ValueError("COUNT effect requires a supported SCUMM object state")
    seen_inputs = set()
    for rule in document.animation_input_rules:
        if not isinstance(rule, AnimationInputRule):
            raise ValueError("Invalid typed animation input rule")
        actor = actors_by_id.get(rule.actor_id) if isinstance(rule.actor_id, str) else None
        if actor is None or actor.initial_animation is None:
            raise ValueError("Animation input requires an Actor with an initial animation")
        room = rooms_by_name.get(rule.room) if isinstance(rule.room, str) else None
        if room is None or room.name != actor.room:
            raise ValueError("Animation input Actor and hotspot must share a room")
        if not isinstance(rule.hotspot_id, str) or rule.hotspot_id not in {h.id for h in room.hotspots}:
            raise ValueError("Animation input references unknown hotspot")
        if rule.verb not in ("Push", "Pull", "Open", "Close"):
            raise ValueError("Unsupported animation input verb")
        identity = (rule.room, rule.hotspot_id, rule.verb)
        if identity in seen_inputs:
            raise ValueError("Duplicate animation input verb binding")
        seen_inputs.add(identity)
        costume = costumes_by_name[actor.costume]
        animation = next(a for a in costume.animations if a.name == actor.initial_animation)
        direction = next(d for d in animation.directions if d.direction == actor.direction)
        count = direction.commands.count("COUNT")
        if (type(rule.before_count) is not int or rule.before_count < 1
                or (not direction.loop and rule.before_count > count) or count == 0):
            raise ValueError("Animation input COUNT boundary is unreachable")
        for effect in (rule.on_time, rule.too_late):
            if not isinstance(effect, ObjectStateEffect) or effect.room != room.name:
                raise ValueError("Animation input effect must target its room")
            if not isinstance(effect.hotspot_id, str) or effect.hotspot_id not in {h.id for h in room.hotspots}:
                raise ValueError("Animation input effect references unknown hotspot")
            if not _supported_object_state(room, effect.hotspot_id, effect.state):
                raise ValueError("Animation input effect requires a supported object state")
    for trigger in document.animation_triggers:
        if not isinstance(trigger, AnimationTrigger):
            raise ValueError("Invalid typed animation trigger")
        actor = actors_by_id.get(trigger.actor_id) if isinstance(trigger.actor_id, str) else None
        room = rooms_by_name.get(trigger.room) if isinstance(trigger.room, str) else None
        if actor is None or room is None or actor.room != room.name:
            raise ValueError("Animation trigger requires an Actor in its room")
        if (not isinstance(trigger.hotspot_id, str)
                or trigger.hotspot_id not in {hotspot.id for hotspot in room.hotspots}):
            raise ValueError("Animation trigger references unknown hotspot")
        if trigger.verb not in ("Push", "Pull", "Open", "Close"):
            raise ValueError("Unsupported animation trigger verb")
        identity = (trigger.room, trigger.hotspot_id, trigger.verb)
        if identity in seen_inputs:
            raise ValueError("Duplicate animation verb binding")
        seen_inputs.add(identity)
        costume = costumes_by_name[actor.costume]
        animation = next((item for item in costume.animations if item.name == trigger.animation), None)
        if animation is None or animation.index is None:
            raise ValueError("Animation trigger requires a named, explicitly indexed animation")
        if actor.direction not in {direction.direction for direction in animation.directions}:
            raise ValueError("Animation trigger lacks the Actor's direction")
    sequence_groups = {}
    story_passage_endings = set()
    transfer_destinations = {(step.actor_id, step.room)
                             for interaction in document.interaction_sequences
                             for step in interaction.steps
                             if isinstance(step, TransferActorZClipStep)}
    def valid_condition_object(room, reference, state):
        if not isinstance(reference, str):
            return False
        if "::" in reference:
            name, reference = reference.split("::", 1)
            # Local objects have one canonical spelling, preserving variant identity.
            if name == room.name or name not in rooms_by_name:
                return False
            room = rooms_by_name[name]
        return (any(h.id == reference for h in room.hotspots)
                and _supported_object_state(room, reference, state))

    def validate_decision_source(room, operand):
        if game_state_expression(operand) is None:
            return False
        if sound := sound_state_subject(operand):
            if not any(asset.id == sound and asset.room == room.name for asset in document.sound_assets):
                raise ValueError("Bitte einen vorhandenen Ton dieses Raums als Zustandsquelle wählen.")
            return True
        subject = object_state_subject(operand)
        if subject is not None:
            if not valid_condition_object(room, subject, 0):
                raise ValueError("Bitte ein vorhandenes Raumobjekt als Zustandsquelle wählen.")
        elif operand.split(":", 1)[1] not in actors_by_id:
            raise ValueError("Bitte eine vorhandene Figur als Quelle wählen.")
        return True

    def valid_pickup(room, reference):
        if not isinstance(reference, str):
            return False
        if "::" in reference:
            name, reference = reference.split("::", 1)
            if name == room.name or name not in rooms_by_name:
                return False
            room = rooms_by_name[name]
        return any(h.id == reference and h.pickup for h in room.hotspots)

    from .scumm_cue_repeat import checked_repetitions
    custom_verb_ids = {verb.id for verb in document.custom_verbs}
    feedback_verbs = FALLBACK_GAME_VERBS.keys() | custom_verb_ids
    room_cue_keys = set()
    for cue in document.room_cues:
        room = rooms_by_name.get(cue.room) if isinstance(cue, RoomCue) and isinstance(cue.room, str) else None
        if room is None or not isinstance(cue.id, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", cue.id):
            raise ValueError("Ein Hintergrundablauf braucht einen vorhandenen Raum und eine gültige ID.")
        key = (cue.room, cue.id)
        if key in room_cue_keys or not isinstance(cue.label, str) or not cue.label.strip():
            raise ValueError("Ein Hintergrundablauf braucht einen Namen und eine eindeutige ID im Raum.")
        room_cue_keys.add(key)
        if cue.scope not in ("room", "game"):
            raise ValueError("Ein Hintergrundablauf ist raumlokal oder spielweit.")
        if cue.save_load_trigger not in (None, "before", "after"):
            raise ValueError("Für Speichern oder Laden bitte vorher oder danach wählen.")
        if cue.scene_boundary_trigger not in (None, "start", "end"):
            raise ValueError("Für die Zwischenszene bitte Beginn oder Ende wählen.")
        triggers = (cue.start_on_entry, cue.start_on_game, cue.start_on_exit,
                    cue.start_on_inventory_update, cue.save_load_trigger is not None,
                    cue.start_on_unhandled_action, cue.scene_boundary_trigger is not None,
                    cue.zone_trigger is not None)
        if any(type(trigger) is not bool for trigger in triggers):
            raise ValueError("Der Hintergrundablauf braucht eine gültige Startauslösung.")
        if type(cue.continue_during_scene) is not bool:
            raise ValueError("Für die Szenenpause muss Ein oder Aus gewählt werden.")
        repeat = checked_repetitions(cue.repetitions)
        if type(cue.repeat_until_stopped) is not bool:
            raise ValueError("Bitte wählen, ob der Ablauf bis zum Stopp wiederholt wird.")
        if type(cue.allow_parallel_starts) is not bool:
            raise ValueError("Für parallele Auslösungen muss Ein oder Aus gewählt werden.")
        if sum(triggers) > 1:
            raise ValueError("Wähle nur eine automatische Startauslösung.")
        if cue.zone_trigger is not None:
            trigger = cue.zone_trigger
            if (not isinstance(trigger, WalkZoneTrigger) or cue.scope != "room"
                    or trigger.box > len(room.walkboxes)):
                raise ValueError("Eine Zonenauslösung benötigt einen vorhandenen Laufbereich im lokalen Raum.")
            if trigger.actor is not None and trigger.actor not in actor_ids:
                raise ValueError("Für die Zonenauslösung eine vorhandene Figur wählen.")
        if cue.scope != "game" and cue.start_on_game:
            raise ValueError("Ein Ablauf beim Spielstart muss spielweit sein.")
        if cue.scope != "game" and cue.start_on_inventory_update:
            raise ValueError("Ein Ablauf bei Inventaraktionen muss spielweit sein.")
        if cue.inventory_update_item is not None and (
                not cue.start_on_inventory_update or not valid_pickup(room, cue.inventory_update_item)):
            raise ValueError("Für den Inventarauslöser einen vorhandenen aufnehmbaren Gegenstand wählen.")
        if cue.scope != "game" and cue.save_load_trigger is not None:
            raise ValueError("Ein Ablauf beim Speichern oder Laden muss spielweit sein.")
        if cue.scope != "game" and cue.start_on_unhandled_action:
            raise ValueError("Ein Ablauf bei einer unbelegten Spielaktion muss spielweit sein.")
        if cue.unhandled_action_verb is not None and (
                not cue.start_on_unhandled_action or not isinstance(cue.unhandled_action_verb, str)
                or cue.unhandled_action_verb not in feedback_verbs):
            raise ValueError("Für die Rückmeldung ein vorhandenes Spielverb mit Ersatzreaktion wählen.")
        if cue.scope != "game" and cue.scene_boundary_trigger is not None:
            raise ValueError("Ein Ablauf zum Szenenbeginn oder -ende muss spielweit sein.")
        local_departure = cue.scope == "room" and cue.start_on_exit
        if local_departure and (repeat != 1 or cue.repeat_until_stopped):
            raise ValueError("Ein raumlokaler Ablauf muss beim Verlassen sofort enden. "
                             "Für Wiederholungen einen spielweiten Ablauf wählen.")
        if not isinstance(cue.steps, tuple) or not isinstance(cue.on_cancel, tuple):
            raise ValueError("Ein Hintergrundablauf braucht geordnete Aktionen.")
        if cue.repeat_until_stopped and cue.handoff_to is not None and not any(
                isinstance(step, CueRepeatAction) and step.operation == "finish"
                for step in walk_cue_actions(cue.steps)):
            raise ValueError("Für die Übergabe aus einer offenen Wiederholung zuerst „Wiederholung beenden“ einsetzen.")
        sound_ids = {asset.id for asset in (*document.sound_assets, *document.device_sound_assets)
                     if asset.room == room.name}
        local_names = set(room_cue_temporaries(cue))
        if cue.result_value is not None:
            value = cue.result_value
            if type(value) is int:
                if not -32768 <= value <= 32767:
                    raise ValueError("Die feste Ergebniszahl liegt außerhalb des nativen Skriptworts.")
            elif isinstance(value, str):
                local = local_cue_value(value)
                if (local is not None and local not in local_names
                        or local is None and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}", value) is None):
                    raise ValueError("Für das Ergebnis einen Spielwert oder temporären Wert dieses Ablaufs wählen.")
            else:
                raise ValueError("Für das Ergebnis eine Zahl oder einen vorhandenen Wert wählen.")
            if cue.handoff_to is not None:
                raise ValueError("Eine Übergabe beendet den Ablauf vor der Ergebnisrückgabe.")
        cue_actions = (*((step, False) for step in walk_cue_actions(cue.steps)),
                       *((step, True) for step in walk_cue_actions(cue.on_cancel)))
        for step, cancelling in cue_actions:
            if local_departure and not cancelling and isinstance(step, (
                    DelayStep, WaitScriptUpdates, WaitForActiveMessage, WaitActorStep, RoomNoticeStep,
                    AuthoredPlayerCommand, QueuedGameActionStep)):
                raise ValueError("Ein raumlokaler Ablauf muss beim Verlassen sofort enden. "
                                 "Warten und geplante Aktionen brauchen einen anderen Start.")
            if isinstance(step, RoomCueStep):
                if cancelling or step.operation not in ("start", "wait", "stop"):
                    raise ValueError("Andere Abläufe lassen sich nur im laufenden Hintergrundablauf steuern.")
                if local_departure and (step.operation == "wait" or step.await_result):
                    raise ValueError("Beim Verlassen eines Raums kann der lokale Ablauf nicht warten.")
                continue
            if isinstance(step, CueTemporaryValue):
                if cancelling:
                    raise ValueError("Temporäre Werte gehören zur laufenden Instanz, nicht zur Aktion beim Stoppen.")
                if step.operation == "publish" and step.name not in local_names:
                    raise ValueError("Bitte einen temporären Wert dieses Ablaufs wählen.")
                if step.operation in ("start-value", "publish"):
                    game_variable_symbol(step.value)
                continue
            if isinstance(step, CueRepeatAction):
                if cancelling or (repeat < 2 and not cue.repeat_until_stopped):
                    raise ValueError("Die Aktion gehört in eine Wiederholung, nicht zu „Beim Stoppen“.")
                continue
            if isinstance(step, (CueComparison, CueCases)):
                if cancelling:
                    raise ValueError("Eine Ablaufbedingung gehört in den laufenden Ablauf, nicht zur Aktion beim Stoppen.")
                operands = (step.name, step.value) if isinstance(step, CueComparison) else (step.name,)
                if any(name is not None and name not in local_names
                       for name in map(local_cue_value, operands)):
                    raise ValueError("Bitte einen temporären Wert dieses Ablaufs wählen.")
                for operand in operands:
                    validate_decision_source(room, operand)
                continue
            if isinstance(step, AuthoredPlayerCommand):
                if cancelling or cue.scope != "room":
                    raise ValueError("Eine Spieleraktion braucht einen laufenden Hintergrundablauf in ihrem Raum.")
                if not any(h.id == step.target for h in room.hotspots):
                    raise ValueError(f"{room.name}/{cue.label}: Wähle ein vorhandenes Objekt in diesem Raum.")
                continue
            if isinstance(step, WaitForActiveMessage):
                if cancelling:
                    raise ValueError("Auf Dialog wartet nur ein Schritt im laufenden Hintergrundablauf.")
                continue
            if isinstance(step, StopActiveMessage):
                continue
            if isinstance(step, QueuedGameActionStep):
                if cancelling:
                    raise ValueError("Geplante Spielaktionen können nur im eigenständigen Ablauf gesteuert werden.")
                continue
            if cue.scope == "game" and not isinstance(step, (DelayStep, WaitScriptUpdates, RemapSharedRoomRouteStep, SetGameVariableStep, CalculateGameValueStep, GameplayControlStep)):
                raise ValueError("Spielweite Abläufe brauchen Aktionen ohne Raumziel.")
            if isinstance(step, (WalkActorStep, WaitActorStep, StopActorStep)):
                if not isinstance(step.actor_id, str) or step.actor_id not in actors_by_id:
                    raise ValueError("Für die Aktion eine vorhandene Figur wählen.")
                if isinstance(step, WaitActorStep) and cancelling:
                    raise ValueError("Ein Wartepunkt gehört in den laufenden Hintergrundablauf.")
                if isinstance(step, WalkActorStep) and (
                        type(step.x) is not int or type(step.y) is not int
                        or not 0 <= step.x < room.geometry.room_width
                        or not 0 <= step.y < room.geometry.room_height):
                    raise ValueError("Wähle einen Zielpunkt innerhalb des Raums.")
            elif isinstance(step, SoundEffectStep):
                if (not isinstance(step.sound_id, str) or step.sound_id not in sound_ids
                        or step.operation not in (("stop", "unlock", "nuke") if cancelling else SOUND_EFFECT_OPERATIONS)):
                    raise ValueError(f"{room.name}/{cue.label}: Wähle einen Ton aus diesem Raum. Beim Abbruch sind nur Stopp oder Speicherfreigabe möglich.")
            elif isinstance(step, ObjectStateStep):
                if (not isinstance(step.hotspot_id, str) or not valid_condition_object(room, step.hotspot_id, step.state)
                        or "::" in step.hotspot_id or (room.name, step.hotspot_id) in talk_targets):
                    raise ValueError(f"{room.name}/{cue.label}: Wähle einen gültigen Zustand für ein Objekt dieses Raums.")
            elif isinstance(step, RemapSharedRoomRouteStep):
                if (not isinstance(step.route_id, str) or step.route_id not in route_ids
                        or not isinstance(step.room, str) or step.room not in rooms_by_name):
                    raise ValueError("Bitte ein gemeinsames Raumziel und einen vorhandenen Zielraum wählen.")
            elif isinstance(step, SetGameVariableStep):
                if cancelling and step.capture_at_cue_start:
                    raise ValueError("Ein Wert vom Ablaufstart ist beim Stoppen nicht verfügbar.")
                check_value_step(step, cue_frame=not cancelling)
            elif isinstance(step, CalculateGameValueStep):
                if cancelling and step.local_names():
                    raise ValueError("Temporäre Werte gehören zur laufenden Instanz, nicht zur Aktion beim Stoppen.")
                if not set(step.local_names()).issubset(local_names):
                    raise ValueError("Bitte einen temporären Wert dieses Ablaufs wählen.")
                for name in step.references():
                    if local_cue_value(name) is None:
                        check_value_reference(name)
            elif isinstance(step, RoomNoticeStep):
                if cancelling or step.presentation != "notice":
                    raise ValueError("Eine Raummeldung gehört in den laufenden Ablauf, nicht zur Aktion beim Stoppen.")
                check_notice_names(room, step)
                if any(name not in declared_captions for name in step.caption_references()):
                    raise ValueError("Wähle einen im Projekt vorhandenen Textwert.")
            elif isinstance(step, (DelayStep, WaitScriptUpdates)) and not cancelling:
                pass  # DelayStep validates the native timer range.
            elif not isinstance(step, (RoomColor, RoomLight, RoomPaletteTransfer, GameplayControlStep)):
                raise ValueError(f"{room.name}/{cue.label}: Diese Aktion ist im Hintergrundablauf hier noch nicht verfügbar.")
        # limit: resource: the pinned ScummC v6 target caps readable local addresses at 0x400F.
        count = len(room_cue_inputs(cue))
        if repeat > 1 and not cue.repeat_until_stopped and cue.steps and count == SCUMMC_V6_CUE_INPUTS:
            raise ValueError(f"{room.name}/{cue.label}: Der native Wiederholungszähler benötigt einen "
                             "freien lokalen Platz. Verwende weniger beim Start gemerkte Spielwerte.")
        if count > SCUMMC_V6_CUE_INPUTS:
            raise ValueError(f"Das mitgelieferte ScummC v6 kann beim Ablaufstart höchstens "
                             f"{SCUMMC_V6_CUE_INPUTS} verschiedene Spielwerte übergeben.")
        room_cue_layout(cue)

    global_ids = {cue.id for cue in document.room_cues if cue.scope == "game"}
    if any(sum(cue.id == identifier for cue in document.room_cues) != 1 for identifier in global_ids):
        raise ValueError("Die ID eines spielweiten Hintergrundablaufs muss im Projekt eindeutig sein.")
    from .scumm_cue_handoff import validate_cue_handoffs
    validate_cue_handoffs(document.room_cues)
    for actor in document.actors:
        for cue in (actor.talk_cue, actor.walk_cue):
            if cue is not None and (not isinstance(cue, str) or cue not in global_ids):
                raise ValueError(f"{actor.id}: „{cue}“ ist kein vorhandener spielweiter Hintergrundablauf.")

    timed_targets = set()
    allowed_verbs = set(INTERACTION_SEQUENCE_VERBS) | custom_verb_ids
    snapshot_verbs = SCREEN_VERBS.keys() | custom_verb_ids
    for sequence in document.interaction_sequences:
        if not isinstance(sequence, InteractionSequence):
            raise ValueError("Invalid typed interaction sequence")
        room = rooms_by_name.get(sequence.room) if isinstance(sequence.room, str) else None
        if room is None or not isinstance(sequence.hotspot_id, str) or sequence.hotspot_id not in {
                hotspot.id for hotspot in room.hotspots}:
            raise ValueError("Interaction sequence requires an existing room hotspot")
        if not isinstance(sequence.verb, str) or sequence.verb not in allowed_verbs:
            raise ValueError("Die Interaktion braucht eine vorhandene Spielaktion.")
        if sequence.verb == "TalkTo":
            target = next(h for h in room.hotspots if h.id == sequence.hotspot_id)
            if not sequence.has_condition or not (target.talk_lines or any(
                    rule.speaker_id == target.id for rule in room.talk_rules)):
                raise ValueError("TalkTo alternative requires an existing dialogue and explicit condition")
        if sequence.use_item_id is not None and (sequence.verb != "Use"
                or not isinstance(sequence.use_item_id, str) or sequence.story_generated):
            raise ValueError("Explicit Use source is only valid on an authored Use sequence")
        if sequence.verb == "Use":
            rule = resolve_sequence_use_rule(room.use_rules, sequence)
            target = next(h for h in room.hotspots if h.id == sequence.hotspot_id)
            if rule.destination_room is not None or target.pickup:
                raise ValueError("Use sequence requires an unambiguous non-transition Use rule on a room object")
        if sequence.verb == "WalkTo":
            target = next(h for h in room.hotspots if h.id == sequence.hotspot_id)
            if (target.exit_destination is None or not sequence.story_generated and (
                    target.open_sprite_pixels is not None
                    or not sequence.has_condition)):
                raise ValueError("WalkTo sequence requires a free exit and explicit condition")
        required = sequence.requires_inventory
        if (not isinstance(required, tuple) or any(not valid_pickup(room, ref) for ref in required)
                or len(required) != len(set(required)) or required and sequence.verb != "WalkTo"):
            raise ValueError("Inventory requirements need distinct pickable objects on a WalkTo sequence")
        identity = (sequence.room, sequence.hotspot_id, sequence.verb)
        if sequence.story_generated and sequence.verb == "WalkTo":
            # The generated ending observes successful native traversal; it
            # is not an authored verb branch and may coexist with its guard.
            if identity in story_passage_endings:
                raise ValueError("Duplicate Story passage ending")
            story_passage_endings.add(identity)
        else:
            if identity in seen_inputs and identity not in sequence_groups:
                raise ValueError("Duplicate animation verb binding")
            seen_inputs.add(identity)
            sequence_groups.setdefault(identity, []).append(sequence)
        if not isinstance(sequence.steps, tuple) or not sequence.steps:
            raise ValueError("Interaction sequence requires ordered steps")
        if (type(sequence.fallback_when_unmatched) is not bool or
                sequence.fallback_when_unmatched and
                (sequence.story_generated or not allows_unmatched_interaction_fallback(sequence.verb))):
            raise ValueError("Für dieses Verb ist keine zusätzliche Ersatzreaktion verfügbar.")
        if (type(sequence.skippable) is not bool or type(sequence.story_generated) is not bool
                or type(sequence.story_finale) is not bool):
            raise ValueError("Interaction skip and Story ownership settings must be boolean")
        if sequence.story_finale:
            target = next(h for h in room.hotspots if h.id == sequence.hotspot_id)
            if (sequence.story_generated or sequence.verb not in ("Use","Open")
                    or sequence.has_condition or sequence.condition_second_target is not None
                    or sequence.requires_inventory or sequence.use_item_id is not None
                    or sequence.fallback_when_unmatched or target.pickup
                    or target.exit_destination is not None
                    or not isinstance(sequence.steps[-1], EndGameStep)):
                raise ValueError("Die Story-Schlussregie muss die lokale Rätselquelle und das Spielende behalten.")
        if any(type(value) is not bool for value in (sequence.block_input, sequence.hide_cursor, sequence.pause_background)):
            raise ValueError("Interaction scene settings must be boolean")
        if sequence.playfield_bounds is not None:
            bounds = sequence.playfield_bounds
            if (not isinstance(bounds, tuple) or len(bounds) != 2 or any(type(value) is not int for value in bounds)
                    or not 0 <= bounds[0] < bounds[1] <= 200):
                raise ValueError("Spielbereich braucht zwei aufsteigende Pixelgrenzen zwischen 0 und 200.")
            if bounds[1] - bounds[0] > room.geometry.room_height:
                raise ValueError(f"{room.name}: Der Spielbereich darf nicht höher als der Raum sein.")
        if sequence.story_generated:
            target = next(h for h in room.hotspots if h.id == sequence.hotspot_id)
            passage = sequence.verb == "WalkTo"
            if (sequence.verb not in ("Use", "Open", "WalkTo")
                    or (passage and (target.return_of is not None
                        or f"{room.name}::{target.id}" not in traversed_passages))
                    or (not passage and target.exit_destination is not None)
                    or target.pickup or sequence.skippable or sequence.block_input or sequence.hide_cursor
                    or sequence.pause_background or sequence.playfield_bounds is not None
                    or sequence.has_condition or sequence.condition_second_target is not None
                    or sequence.requires_inventory or not isinstance(sequence.steps[-1], EndGameStep)
                    or (sequence.verb in ("Use", "WalkTo") and sequence.steps != (EndGameStep(),))
                    or (sequence.verb == "Open" and (len(sequence.steps) != 2
                        or not isinstance(sequence.steps[0], VoiceLineStep)
                        or sequence.steps[0].sound_id is not None or sequence.steps[0].actor_id is not None
                        or sequence.steps[0].variants))):
                raise ValueError("Story-generated ending must remain derived from the final puzzle")
        if sequence.condition_operator not in VALUE_COMPARISON_OPERATORS or (
                sequence.condition_variable is None and sequence.condition_operator != "=="):
            raise ValueError("Only variable conditions support numeric comparisons")
        if sequence.condition_native is not None:
            if any(value is not None for value in (sequence.condition_hotspot_id,
                                                  sequence.condition_variable, sequence.condition_state)):
                raise ValueError("A native condition cannot have a second primary operand")
            native_predicate_source(sequence.condition_native,
                                    (asset.id for asset in (*document.sound_assets, *document.device_sound_assets)
                                     if asset.room == room.name), actor_ids=actors_by_id,
                                    walkbox_count=len(room.walkboxes),
                                    inventory_rooms=document.rooms, room_name=room.name,
                                    costume_ids=costumes_by_name,
                                    cue_symbols={cue.id: cue.id for cue in available_room_cues(document.room_cues, room.name)})
        if sequence.condition_variable is not None:
            value = sequence.condition_state
            if sequence.condition_hotspot_id is not None:
                raise ValueError("Variable condition cannot also compare an object state")
            if is_puzzle_flag(sequence.condition_variable):
                check_flag_condition(sequence.condition_variable, sequence.condition_operator, value)
            else:
                check_value_reference(sequence.condition_variable, allow_dynamic_grid=True)
                if sequence.condition_operator == "one_of":
                    check_member_references(value, allow_dynamic_grid=True)
                elif isinstance(value, str) and value.startswith("var:"):
                    check_value_reference(value[4:], allow_dynamic_grid=True)
                elif type(value) is not int or not -32768 <= value <= 32767:
                    raise ValueError("Variable condition requires a game value or a signed 16-bit number")
        elif (sequence.condition_hotspot_id is None) != (sequence.condition_state is None):
            raise ValueError("Interaction condition requires both an object and a state")
        if sequence.condition_hotspot_id is not None and not valid_condition_object(
                room, sequence.condition_hotspot_id, sequence.condition_state):
            raise ValueError("Interaction condition requires a valid room object and native state")
        second = sequence.condition_second_target
        if second is None:
            if (sequence.condition_second_value is not None or sequence.condition_second_operator != "=="
                    or sequence.condition_join != "and"):
                raise ValueError("Second condition requires a target")
        if sequence.condition_groups != condition_group_spans(
                sequence.condition_groups, int(sequence.has_condition) + len(sequence.condition_tail)):
            raise ValueError("Bedingungsgruppen sind nicht in Leseordnung.")
        clauses = sequence.additional_conditions
        if not isinstance(clauses, tuple) or (clauses and second is None):
            raise ValueError("Additional conditions require an existing second comparison")
        for clause in sequence.condition_tail:
            if not isinstance(clause, tuple) or len(clause) != 4:
                raise ValueError("An additional condition requires a join, target, operator and value")
            join, target, operator, value = clause
            if (not isinstance(target, str) or not sequence.has_condition
                    or join not in ("and", "or") or operator not in VALUE_COMPARISON_OPERATORS):
                raise ValueError("Combined condition requires valid comparisons")
            if target.startswith("var:") and is_puzzle_flag(target[4:]):
                check_flag_condition(target[4:], operator, value)
            elif target.startswith("var:"):
                check_value_reference(target[4:], allow_dynamic_grid=True)
                if operator == "one_of":
                    check_member_references(value, allow_dynamic_grid=True)
                elif isinstance(value, str) and value.startswith("var:"):
                    check_value_reference(value[4:], allow_dynamic_grid=True)
                elif type(value) is not int or not -32768 <= value <= 32767:
                    raise ValueError("Additional variable value outside signed 16-bit range")
            elif type(value) is not int or operator != "==" or not valid_condition_object(room, target, value):
                raise ValueError("Additional object condition requires a room object and native state")
        for step_index, step in enumerate(sequence.steps):
            if sequence.verb == "WalkTo" and (isinstance(step, (ChangeRoomStep, SwitchPlayerStep, RestartGameStep, ScriptedCheckpointStep))
                    or isinstance(step, EndGameStep) and not sequence.story_generated):
                raise ValueError("WalkTo sequence cannot replace its native room transition")
            if sequence.verb == "Use" and (
                    isinstance(step, (EndGameStep, RestartGameStep)) and (room.name, sequence.hotspot_id) in talk_targets
                    or isinstance(step, (ObjectStateStep, MoveObjectStep, ObjectClassStep))
                    and isinstance(step.hotspot_id, str)
                    and (room.name, step.hotspot_id) in talk_targets):
                raise ValueError("Use sequence cannot end through or mutate a bound Talk proxy")
            if isinstance(step, AnimateActorStep):
                actor = actors_by_id.get(step.actor_id) if isinstance(step.actor_id, str) else None
                if actor is None or (actor.room != room.name and
                                     (actor.id, room.name) not in transfer_destinations):
                    raise ValueError("Interaction animation Actor must be in the sequence room")
                costume = costumes_by_name[actor.costume]
                animation = next((item for item in costume.animations if item.name == step.animation), None)
                if animation is None or animation.index is None:
                    raise ValueError("Interaction animation requires named, indexed Costume animation")
                if actor.direction not in {direction.direction for direction in animation.directions}:
                    raise ValueError("Interaction animation lacks Actor direction")
            elif isinstance(step, (BranchCue, CueCases)):
                for action in walk_cue_actions((step,)):
                    if isinstance(action, (BranchCue, CueCases)):
                        operands = (action.name, action.value) if isinstance(action, BranchCue) else (action.name,)
                        for operand in operands:
                            if isinstance(operand, str) and not validate_decision_source(room, operand):
                                check_value_reference(operand)
                    elif isinstance(action, ObjectStateStep):
                        if (not isinstance(action.hotspot_id, str)
                                or action.hotspot_id not in {obj.id for obj in room.hotspots}
                                or not _supported_object_state(room, action.hotspot_id, action.state)
                                or (sequence.verb == "Use" and (room.name, action.hotspot_id) in talk_targets)):
                            raise ValueError("Für den Zweig ein Objekt dieses Raums mit gültigem Zustand wählen.")
                    elif isinstance(action, SetGameVariableStep):
                        check_value_step(action)
                    elif isinstance(action, (CalculateGameValueStep, CalculateWithNamedFormula)):
                        if isinstance(action, CalculateWithNamedFormula):
                            action.validate_definition(named_calculations)
                        for name in action.references():
                            check_value_reference(name)
                    elif not isinstance(action, (DelayStep, WaitScriptUpdates)):
                        raise ValueError("Dieser Wenn-/Sonst-Schritt unterstützt Wertänderungen, Objektzustände und Wartepunkte.")
            elif isinstance(step, SetGameVariableStep):
                check_value_step(step)
            elif isinstance(step, (CalculateGameValueStep, CalculateWithNamedFormula)):
                if isinstance(step, CalculateWithNamedFormula):
                    step.validate_definition(named_calculations)
                for name in step.references():
                    check_value_reference(name)
            elif isinstance(step, SampleActorAtPoint):
                check_value_reference(step.name)
                step.scummc(room.geometry.room_width, room.geometry.room_height)
                if step.actor != ANY_ACTOR and step.actor not in actors_by_id:
                    raise ValueError("Bitte eine vorhandene Figur als Vergleich wählen.")
            elif isinstance(step, SamplePlayfieldPixelStep):
                check_value_reference(step.name)
                step.expression(sequence.playfield_bounds)
            elif isinstance(step, SampleActionPositionStep):
                check_value_reference(step.name)
                if step.verb not in snapshot_verbs:
                    raise ValueError("Für die Position eine vorhandene Spielaktion wählen.")
            elif isinstance(step, (SampleCalendarValueStep, SampleScreenActionStep, SamplePaletteColorStep, HeldKeySample)):
                check_value_reference(step.name)
            elif isinstance(step, SampleRoomBoxStep):
                check_value_reference(step.name)
                step.query.scummc(len(room.walkboxes))
            elif isinstance(step, SampleGameStateStep):
                check_value_reference(step.name)
                if step.source not in {value for _, value in game_state_source_choices(document, room.name)}:
                    raise ValueError("Bitte eine vorhandene Figur oder ein Objekt aus dem Projekt wählen.")
            elif isinstance(step, SampleRoomPositionStep):
                check_value_reference(step.name)
                if step.subject_kind == "actor":
                    if step.subject not in actors_by_id:
                        raise ValueError("Die Position benötigt eine vorhandene Figur.")
                elif not any(h.id == step.subject for h in room.hotspots):
                    raise ValueError("Die Position benötigt ein Objekt aus diesem Raum.")
            elif isinstance(step, MeasureGameValueGapStep):
                for name in (step.name, step.left, step.right):
                    check_value_reference(name)
                if step.point is not None and (step.point[0] >= room.geometry.room_width
                                               or step.point[1] >= room.geometry.room_height):
                    raise ValueError("Der feste Abstandspunkt liegt außerhalb des Raums.")
            elif isinstance(step, SelectGameValueStep):
                check_value_reference(step.name)
                check_value_reference(step.index)
                check_member_references(step.values)
                if isinstance(step.fallback, str):
                    check_value_reference(step.fallback[4:])
            elif isinstance(step, ShuffleStateListStep):
                if step.list_id not in state_lists:
                    raise ValueError("Wähle eine vorhandene Werteliste zum Mischen.")
                if step.last > len(state_lists[step.list_id].values):
                    raise ValueError("Der letzte Listenplatz fehlt in der gewählten Werteliste.")
            elif isinstance(step, ObjectClassStep):
                if (not isinstance(step.hotspot_id, str)
                        or step.hotspot_id not in {hotspot.id for hotspot in room.hotspots}
                        or type(step.class_id) is not int or not 1 <= step.class_id <= 32
                        or type(step.enabled) is not bool):
                    raise ValueError("Object class requires a room object, class 1 to 32 and a boolean operation")
            elif isinstance(step, MoveObjectStep):
                from .scumm_assets import movable_room_object
                hotspot = movable_room_object(document, room.name, step.hotspot_id)
                if hotspot is None:
                    raise ValueError("Wähle ein Objekt mit Bild; aus einem anderen Raum kann nur eine freistehende Requisite ohne raumgebundene Aktion geladen werden.")
                if (type(step.x) is not int or type(step.y) is not int
                        or step.x < 0 or step.y < 0 or step.x % 8 or step.y % 8
                        or step.x + hotspot.width > room.geometry.room_width
                        or step.y + hotspot.height > room.geometry.room_height):
                    raise ValueError("Object movement requires an in-room destination on the native 8-pixel grid")
            elif isinstance(step, StampRoomObjectStep):
                from .scumm_assets import movable_room_object
                hotspot = movable_room_object(document, room.name, step.hotspot_id)
                if hotspot is None or not _supported_object_state(room, step.hotspot_id, step.rendered_state):
                    raise ValueError("Für dieses Raumobjekt ist das gewählte Bild nicht verfügbar.")
                if step.position is not None and (
                        step.position[0] + hotspot.width > room.geometry.room_width
                        or step.position[1] + hotspot.height > room.geometry.room_height):
                    raise ValueError("Das Objekt muss vollständig in den Raum passen.")
            elif isinstance(step, RemovePlacedPropStep):
                from .scumm_assets import movable_room_object
                if (not isinstance(step.target, str) or "::" not in step.target
                        or movable_room_object(document, room.name, step.target) is None):
                    raise ValueError("Bitte eine freistehende Requisite aus einem anderen Raum wählen.")
            elif isinstance(step, RenameActorStep):
                if not isinstance(step.actor_id, str) or step.actor_id not in actors_by_id:
                    raise ValueError("Für den neuen Namen eine vorhandene Figur wählen.")
            elif isinstance(step, RenameObjectStep):
                if (not isinstance(step.hotspot_id, str)
                        or step.hotspot_id not in {hotspot.id for hotspot in room.hotspots}):
                    raise ValueError("Für den neuen Namen ein vorhandenes Zielobjekt im Raum wählen.")
                if not isinstance(step.name, str) or not step.name.strip():
                    raise ValueError("Der neue Objektname darf nicht leer sein.")
                # Reuse the game's regular single-byte label text contract.
                from .scumm_assets import _scumm_string
                _scumm_string(step.name)
            elif isinstance(step, ObjectStateStep):
                if not valid_condition_object(room, step.hotspot_id, step.state):
                    raise ValueError("Für den Objektzustand ein vorhandenes Objekt und einen gültigen Bildzustand wählen.")
                if (sequence.verb == "Use" and step.is_remote
                        and tuple(step.hotspot_id.split("::", 1)) in talk_targets):
                    raise ValueError("Use sequence cannot end through or mutate a bound Talk proxy")
            elif isinstance(step, PickupObjectStep):
                if not valid_pickup(room, step.hotspot_id):
                    raise ValueError("Interaction pickup requires a pickable room object")
            elif isinstance(step, InventoryHandoffStep):
                if (not valid_pickup(room, step.hotspot_id)
                        or not isinstance(step.actor_id, str)
                        or step.actor_id not in actors_by_id or type(step.to_actor) is not bool):
                    raise ValueError("Inventory handoff requires a pickable object, a project actor and a direction")
            elif isinstance(step, CombineInventoryStep):
                if not isinstance(step.result_id, str) or step.result_id not in {
                        rule.result_id for rule in room.combine_rules}:
                    raise ValueError("Interaction combination requires an existing room recipe")
            elif isinstance(step, RemapSharedRoomRouteStep):
                if (not isinstance(step.route_id, str) or step.route_id not in route_ids
                        or not isinstance(step.room, str) or step.room not in rooms_by_name):
                    raise ValueError("Bitte ein gemeinsames Raumziel und einen vorhandenen Zielraum wählen.")
            elif isinstance(step, SwitchPlayerStep):
                if step.actor_id != ORIGINAL_PLAYER and step.actor_id not in actors_by_id:
                    raise ValueError("Bitte eine Spielfigur des Projekts wählen.")
                if step_index != len(sequence.steps) - 1:
                    raise ValueError("Der Figurenwechsel kann den Raum wechseln und muss letzter Schritt sein.")
            elif isinstance(step, ChangeRoomStep):
                if not isinstance(step.room, str) or step.room not in rooms_by_name:
                    raise ValueError("Interaction room transition requires an existing destination room")
                if step_index != len(sequence.steps) - 1:
                    raise ValueError("Interaction room transition must be the final step")
            elif isinstance(step, RoomPreloadStep):
                if not isinstance(step.room, str) or step.room not in rooms_by_name:
                    raise ValueError("Zum Vorladen einen vorhandenen Raum wählen.")
            elif isinstance(step, RoomProtectionStep):
                if not isinstance(step.room, str) or step.room not in rooms_by_name:
                    raise ValueError("Für Speicherschutz einen vorhandenen Raum wählen.")
                if step.operation not in ("lock", "unlock"):
                    raise ValueError("Ungültige Aktion für Raum-Speicherschutz.")
            elif isinstance(step, RoomEvictionHintStep):
                if not isinstance(step.room, str) or step.room not in rooms_by_name:
                    raise ValueError("Zum Vormerken einen vorhandenen Raum wählen.")
            elif isinstance(step, ScriptedCheckpointStep):
                if step_index != len(sequence.steps) - 1:
                    raise ValueError("Ein Zwischenstand muss der letzte Schritt sein: ScummVM sichert oder lädt nach dem Ablauf.")
            elif isinstance(step, RestartGameStep):
                if step_index != len(sequence.steps) - 1:
                    raise ValueError("Ein Neustart muss der letzte Schritt sein.")
            elif isinstance(step, EndGameStep):
                if step_index != len(sequence.steps) - 1:
                    raise ValueError("Interaction game completion must be the final step")
            elif isinstance(step, ScreenFadeStep):
                allowed = FADE_IN_EFFECTS if step.direction == "in" else FADE_OUT_EFFECTS
                if (step.direction not in ("in", "out") or type(step.effect) is not int
                        or step.effect not in allowed):
                    raise ValueError("Invalid SCUMM-v6 fade direction or effect")
            elif isinstance(step, ScreenTransitionStep):
                room_transition_argument(step.incoming, step.outgoing)
            elif isinstance(step, ScreenShakeStep):
                if step.operation not in ("start", "stop"):
                    raise ValueError("Invalid interaction shake operation")
            elif isinstance(step, (RoomPaletteSwitch, RoomPaletteTransition)):
                room_palette_set_index(step.name, room.palette_sets)
            elif isinstance(step, RoomCycleSpeed):
                cycle_speed_scummc(step, room.palette_cycles)
            elif isinstance(step, RoomShadowStep):
                if step.last_color >= len(room.palette):
                    raise ValueError("Der Schatten-Vergleichsbereich muss in der Raumpalette liegen.")
            elif isinstance(step, (RoomColor, RoomLight, RoomPaletteTransfer)):
                pass  # The immutable actions validate their native operands on creation.
            elif isinstance(step, MusicCueStep):
                if step.operation not in ("start", "stop"):
                    raise ValueError("Invalid interaction music operation")
                if step.music_id is None and step.operation == "start" and room.music_id is None:
                    raise ValueError("Interaction music start requires music in the sequence room")
                if step.music_id is not None and (not isinstance(step.music_id, str) or step.music_id not in music_by_id):
                    raise ValueError("Bitte ein vorhandenes Musikstück wählen.")
            elif isinstance(step, MusicPlaybackStep):
                if step.music_id not in music_by_id:
                    raise ValueError("Bitte ein vorhandenes MIDI-Musikstück auswählen.")
                if step.operation == "branch_hook":
                    if not music_jump_hook_ids(music_by_id[step.music_id]):
                        raise ValueError("Dieses MIDI-Musikstück braucht eine eingebettete Verzweigungsmarke.")
                    if sequence.skippable:
                        raise ValueError("Eine Musik-Verzweigungsmarke braucht einen nicht überspringbaren Ablauf.")
            elif isinstance(step, MusicPartStep):
                asset = music_by_id.get(step.music_id)
                if asset is None or step.channel not in midi_playing_channels(asset):
                    raise ValueError("Bitte einen MIDI-Kanal im gewählten Musikstück wählen.")
            elif isinstance(step, MUSIC_GROUP_STEP_TYPES):
                if type(step.group) is not int or step.group not in music_group_slots:
                    raise ValueError("Eine vorhandene Musikgruppe auswählen.")
                if isinstance(step, AssignMusicGroupStep) and (not isinstance(step.music_id, str)
                                                               or step.music_id not in music_by_id):
                    raise ValueError("Bitte ein vorhandenes MIDI-Musikstück wählen.")
            elif isinstance(step, (ClearMusicQueueStep, StopAllMusicStep)):
                pass  # The native operation has no operands.
            elif isinstance(step, QueueMusicStartStep):
                pass  # The shared marker plan validates all tracks and their combined ID usage.
            elif isinstance(step, SampleMusicQueueStep):
                check_value_reference(step.name)
            elif isinstance(step, ReadMasterMusicLevelStep):
                check_value_reference(step.name)
            elif isinstance(step, SetMasterMusicLevelStep):
                if isinstance(step.value, str):
                    check_value_reference(step.value)
            elif isinstance(step, SampleMusicStatusStep):
                check_value_reference(step.name)
                if not isinstance(step.music_id, str) or step.music_id not in music_by_id:
                    raise ValueError("Bitte ein vorhandenes Musikstück wählen.")
            elif isinstance(step, MusicLevelStep):
                if step.music_id is not None and (not isinstance(step.music_id, str) or step.music_id not in music_by_id):
                    raise ValueError("Bitte ein vorhandenes Musikstück wählen.")
                if step.music_id is None and room.music_id is None:
                    raise ValueError("Musiklautstärke benötigt eine MIDI-Musik im Raum.")
            elif isinstance(step, (MusicLoopStep, ClearMusicLoopStep)):
                if room.music_id not in music_by_id:
                    raise ValueError("Musikphrase benötigt eine MIDI-Musik im Raum.")
                if isinstance(step, MusicLoopStep):
                    music_loop_arguments(step, music_by_id[room.music_id])
            elif isinstance(step, MusicPositionStep):
                target = room.music_id if step.music_id is None else step.music_id
                if not isinstance(target, str) or target not in music_by_id:
                    if step.music_id is not None:
                        raise ValueError("Bitte ein vorhandenes Musikstück wählen.")
                    raise ValueError("Die Musikposition benötigt eine MIDI-Musik im Raum.")
                music_beat_coordinates(music_by_id[target], step.beat)
            elif isinstance(step, SoundEffectStep):
                if (step.operation not in SOUND_EFFECT_OPERATIONS or not isinstance(step.sound_id, str)
                        or step.sound_id not in {asset.id for asset in (*document.sound_assets, *document.device_sound_assets)
                                                 if asset.room == room.name}):
                    raise ValueError("Interaction sound effect requires a room sound and a supported operation")
            elif isinstance(step, StopRoomObjectStep):
                validate_room_object_stop(step, room.name, sequence.hotspot_id, room.hotspots,
                                          document.interaction_sequences)
                if sequence.skippable:
                    raise ValueError("Eine andere Objektaktion lässt sich nicht beim Überspringen mit Escape abbrechen.")
            elif isinstance(step, StartRoomObjectStep):
                validate_room_object_start(step, room.name, sequence.hotspot_id, room.hotspots,
                                           document.interaction_sequences)
                if sequence.skippable:
                    raise ValueError("Eine andere Objektaktion lässt sich nicht beim Überspringen mit Escape nachholen.")
            elif isinstance(step, RoomCueStep):
                if step.operation in SCRIPT_CACHE_OPCODES:
                    if not isinstance(step.cue_id, str) or step.cue_id not in global_ids:
                        raise ValueError("Für die Speicheraktion einen spielweiten Hintergrundablauf wählen.")
                elif (not isinstance(step.cue_id, str)
                      or ((room.name, step.cue_id) not in room_cue_keys and step.cue_id not in global_ids)):
                    raise ValueError(f"{room.name}: Wähle einen vorhandenen Hintergrundablauf dieses Raums oder des Spiels.")
                if step.result_target is not None:
                    from .scumm_cue_result import validate_awaited_result, validate_immediate_result
                    if local_cue_value(step.result_target) is not None:
                        raise ValueError("Ein Ablaufergebnis braucht hier einen Spielwert.")
                    if sequence.skippable and not step.await_result:
                        raise ValueError("Beim Überspringen mit Escape muss das Ablaufergebnis Teil der Interaktion bleiben.")
                    target = next(cue for cue in available_room_cues(document.room_cues, room.name)
                                  if cue.id == step.cue_id)
                    (validate_awaited_result if step.await_result else validate_immediate_result)(target)
                if step.operation == "start" and step.argument_bindings != ():
                    target_cue = next(cue for cue in available_room_cues(document.room_cues, room.name)
                                      if cue.id == step.cue_id)
                    try:
                        cue_call_values(room_cue_inputs(target_cue), step.argument_bindings)
                    except ValueError as error:
                        raise ValueError(f"{room.name}/{target_cue.label}: {error}") from error
                if (sequence.skippable and step.operation in ("start", "stop") and not step.await_result
                        and not any(cue.id == step.cue_id and cue.controls_gameplay
                                    for cue in available_room_cues(document.room_cues, room.name))):
                    raise ValueError("Hintergrundabläufe können noch nicht aus einem mit Escape überspringbaren Ablauf gesteuert werden.")
            elif isinstance(step, VoiceLineStep):
                if type(step.thought) is not bool:
                    raise ValueError("Gedanken benötigen eine eindeutige Textart.")
                if step.placement is not None and not isinstance(step.placement, SpeechPlacement):
                    raise ValueError("Sprechtextposition braucht gültige Koordinaten und Ausrichtung.")
                actor = actors_by_id.get(step.actor_id) if isinstance(step.actor_id, str) else None
                if step.actor_id is not None and (actor is None or
                        (actor.room != room.name and (actor.id, room.name) not in transfer_destinations)):
                    raise ValueError("Wähle die Spielfigur oder eine vorhandene Figur dieses Raums.")
                if step.thought:
                    if step.sound_id is not None or step.native_mouth_ticks is not None or step.variants:
                        raise ValueError("Gedanken verwenden keine VOC-Aufnahmen oder Mundmarken.")
                    RoomNoticeStep(step.text)
                    continue
                if ((step.sound_id is not None and
                     (not isinstance(step.sound_id, str)
                      or step.sound_id not in {asset.id for asset in document.sound_assets
                                               if asset.room == room.name}))
                        or not isinstance(step.text, str) or not 1 <= len(step.text) <= 160
                        or any(ord(char) < 32 or 0x7F <= ord(char) <= 0x9F or char in '\\"'
                               for char in step.text)):
                    raise ValueError("Voice line requires a safe subtitle and optional room VOC")
                if step.native_mouth_ticks is not None:
                    if step.sound_id is None:
                        raise ValueError("Native Sprachzeilen benötigen eine VOC-Ressource.")
                    check_voice_marks(step.native_mouth_ticks)
                languages = set()
                for variant in step.variants:
                    if (not isinstance(variant, VoiceVariant)
                            or not isinstance(variant.language, str)
                            or not re.fullmatch(r"[a-z]{2}", variant.language)
                            or variant.language == document.default_voice_language
                            or variant.language in languages
                            or not isinstance(variant.sound_id, str)
                            or variant.sound_id not in {asset.id for asset in document.sound_assets
                                                        if asset.room == room.name}
                            or not isinstance(variant.text, str)
                            or not 1 <= len(variant.text) <= 160
                            or any(ord(char) < 32 or 0x7F <= ord(char) <= 0x9F
                                   or char in '\\"' for char in variant.text)):
                        raise ValueError("Voice variant requires unique language, room VOC and safe subtitle")
                    if variant.native_mouth_ticks is not None:
                        check_voice_marks(variant.native_mouth_ticks)
                    languages.add(variant.language)
            elif isinstance(step, TimedObjectStateStep):
                if type(step.seconds) is not int or not 1 <= step.seconds <= MAX_OBJECT_WINDOW_SECONDS:
                    raise ValueError(f"Objekt-Zeitfenster benötigt 1–{MAX_OBJECT_WINDOW_SECONDS} ganze Sekunden")
                target = next((h for h in room.hotspots if h.id == step.hotspot_id), None)
                key = (room.name, step.hotspot_id)
                if (target is None or target.pickup or target.exit_destination is not None
                        or key in talk_targets or target.sprite_pixels is None
                        or target.talk_lines or target.talk_rewards
                        or any(rule.speaker_id == target.id or
                               any(choice.object_id == target.id
                                   for stage in (rule, *rule.stages) for choice in stage.choices)
                               for rule in room.talk_rules)
                        or any(r.target_id == target.id for r in room.use_rules)
                        or type(step.active_state) is not int or type(step.expired_state) is not int
                        or step.active_state == 1 or step.expired_state == step.active_state
                        or any(state != 0 and target.image_state(state) is None
                               for state in (step.active_state, step.expired_state))
                        or sequence.verb not in ("Push", "Pull", "Open", "Close")
                        or sequence.skippable or len(sequence.steps) != 1
                        or key in timed_targets):
                    raise ValueError("Timed state requires a unique room decoration, existing distinct image states and a single non-skippable verb step")
                timed_targets.add(key)
            elif isinstance(step, TransferActorZClipStep):
                actor = actors_by_id.get(step.actor_id) if isinstance(step.actor_id, str) else None
                target = rooms_by_name.get(step.room) if isinstance(step.room, str) else None
                if (actor is None or target is None or target.name == room.name
                        or type(step.x) is not int or type(step.y) is not int
                        or not 0 <= step.x < target.geometry.room_width
                        or not 0 <= step.y < target.geometry.room_height
                        or type(step.plane) is not int
                        or not -1 <= step.plane <= min(4, len(target.zplanes))):
                    raise ValueError("Actor transfer requires an existing Actor, another room, valid position and destination Z-plane")
                if step.plane == -1 and target.name != actor.room and target.name not in dict(actor.room_zclips):
                    raise ValueError("Actor transfer requires a configured destination Z-clip")
                if (actor.restore_profile_on_entry and target.name in dict(actor.room_zclips)
                        and step.plane not in (-1, dict(actor.room_zclips)[target.name])):
                    raise ValueError("Actor transfer conflicts with destination entry profile")
                if actor.reset_zclip_on_room_entry and actor.room == target.name and step.plane != -1:
                    raise ValueError("Actor transfer to its home room conflicts with enabled entry Z-clip reset")
                if any(not isinstance(later, (TransferActorZClipStep, ChangeRoomStep))
                       for later in sequence.steps[step_index + 1:]):
                    raise ValueError("Actor transfers must finish the sequence before an optional room change")
            elif isinstance(step, (WalkActorTargetStep, FaceActorTargetStep)):
                local_actors = {actor.id for actor in document.actors if
                                actor.room == room.name or (actor.id, room.name) in transfer_destinations}
                validate_actor_target(step, local_actors, {object.id for object in room.hotspots})
            elif isinstance(step, SavedActorPositionStep):
                if not isinstance(step.actor_id, str) or step.actor_id not in actors_by_id:
                    raise ValueError("Für die gespeicherte Position eine vorhandene Figur wählen.")
                check_value_reference(step.x_value)
                check_value_reference(step.y_value)
            elif isinstance(step, PlaceActorAtObjectStep):
                if (not isinstance(step.actor_id, str) or step.actor_id not in actors_by_id
                        or not isinstance(step.target_id, str)
                        or step.target_id not in {item.id for item in room.hotspots}):
                    raise ValueError("Bitte eine Figur und ein Objekt im Raum zum Platzieren wählen.")
            elif isinstance(step, (MoveActorStep, WalkActorStep)):
                actor = actors_by_id.get(step.actor_id) if isinstance(step.actor_id, str) else None
                if (actor is None or (actor.room != room.name and
                        (actor.id, room.name) not in transfer_destinations)
                        or type(step.x) is not int
                        or type(step.y) is not int
                        or not 0 <= step.x < room.geometry.room_width
                        or not 0 <= step.y < room.geometry.room_height):
                    raise ValueError("Interaction movement requires an Actor and position in the sequence room")
            elif isinstance(step, FollowActorCameraStep):
                if step.actor_id is None:  # The engine resolves the active character at runtime.
                    continue
                actor = actors_by_id.get(step.actor_id) if isinstance(step.actor_id, str) else None
                if actor is None or (actor.room != room.name and
                                     (actor.id, room.name) not in transfer_destinations):
                    raise ValueError("Native camera follow requires an Actor in the sequence room")
            elif isinstance(step, (PanCameraStep, SetCameraStep)) and isinstance(step.x, str):
                check_value_reference(step.x)
            elif isinstance(step, (PanCameraStep, SetCameraStep)):
                if type(step.x) is not int or not 0 <= step.x < room.geometry.room_width:
                    raise ValueError("Native interaction camera requires a world X in this room")
            elif isinstance(step, CameraScrollRangeStep):
                if step.right is not None and step.right > room.geometry.room_width:
                    raise ValueError("Die rechte Grenze des Kamerabereichs liegt außerhalb des Raums.")
            elif isinstance(step, WaitCameraStep):
                pass
            elif isinstance(step, WaitRoomObjectStep):
                if (not isinstance(step.object_id, str)
                        or step.object_id == sequence.hotspot_id
                        or not any(h.id == step.object_id for h in room.hotspots)):
                    raise ValueError("Die Warteaktion benötigt ein anderes Objekt im selben Raum.")
            elif isinstance(step, ActorLeaveStep):
                if not isinstance(step.actor_id, str) or step.actor_id not in actors_by_id:
                    raise ValueError("Für den Szenenabgang eine vorhandene Figur wählen.")
            elif isinstance(step, ActorResetStep):
                if step.actor_id not in actors_by_id:
                    raise ValueError("Für das Zurücksetzen eine vorhandene Figur wählen.")
            elif isinstance(step, ActorPathPolicyStep):
                if step.actor_id not in actors_by_id:
                    raise ValueError("Für die Wegführung eine vorhandene Figur wählen.")
            elif isinstance(step, (QueuedActorTurnStep, ActorTurnPolicyStep)):
                if step.actor_id not in actors_by_id:
                    raise ValueError("Für die Wendung eine vorhandene Figur wählen.")
            elif isinstance(step, (StopActorStep, WaitActorStep, WaitActorDrawIdleStep, WaitAnimationMarkerStep)):
                if isinstance(step, WaitActorDrawIdleStep) and (sequence.skippable or sequence.pause_background):
                    raise ValueError("Ein begrenzter Zeichen-Wartepunkt braucht eine nicht überspringbare Interaktion ohne Hintergrundpause.")
                actor = actors_by_id.get(step.actor_id) if isinstance(step.actor_id, str) else None
                if actor is None or (actor.room != room.name and
                                     (actor.id, room.name) not in transfer_destinations):
                    if isinstance(step, StopActorStep):
                        raise ValueError("Zum Anhalten eine Figur im gewählten Raum auswählen.")
                    raise ValueError("Der Wartepunkt benötigt eine Figur im gewählten Raum."
                                     if isinstance(step, (WaitActorDrawIdleStep, WaitAnimationMarkerStep))
                                     else "Interaction wait requires an Actor in the sequence room")
            elif isinstance(step, ActorZClipStep):
                actor = actors_by_id.get(step.actor_id) if isinstance(step.actor_id, str) else None
                if (actor is None or (actor.room != room.name and
                        (actor.id, room.name) not in transfer_destinations)
                        or type(step.plane) is not int
                        or not -1 <= step.plane <= min(4, len(room.zplanes))):
                    raise ValueError("Actor Z-clip requires a room Actor and -1, 0 or an existing native room Z-plane (1–4)")
                if step.plane == -1 and actor.room != room.name and room.name not in dict(actor.room_zclips):
                    raise ValueError("Actor Z-clip profile restoration requires an authored destination profile")
            elif isinstance(step, ActorMovementAnimationStep):
                actor = actors_by_id.get(step.actor_id)
                if actor is None or (actor.room != room.name and
                                     (actor.id, room.name) not in transfer_destinations):
                    raise ValueError("Die Bewegungsanimation braucht eine Figur in diesem Raum.")
                movement_animation_index(step, costumes_by_name[actor.costume])
            elif isinstance(step, (ActorWalkPaceStep, ActorAnimationCadenceStep)):
                actor = actors_by_id.get(step.actor_id)
                if actor is None or (actor.room != room.name and
                        (actor.id, room.name) not in transfer_destinations):
                    raise ValueError("Actor-Tempo erfordert eine Figur im gewählten Raum.")
            elif isinstance(step, (SetActorApproachWidthStep, SampleActorApproachWidthStep)):
                if step.actor_id not in actors_by_id:
                    raise ValueError("Für die Annäherungsbreite eine vorhandene Figur wählen.")
                if isinstance(step, SampleActorApproachWidthStep):
                    check_value_reference(step.name)
            elif isinstance(step, (ActorLocalReadStep, ActorLocalWriteStep)):
                if step.ref.actor not in actors_by_id:
                    raise ValueError("Ein Figurenwert benötigt eine vorhandene Figur.")
                if isinstance(step, ActorLocalReadStep):
                    check_value_reference(step.name)
            elif isinstance(step, (ActorDrawLayerStep, ActorShadowStep, ActorElevationStep)):
                actor = actors_by_id.get(step.actor_id) if isinstance(step.actor_id, str) else None
                if actor is None or (actor.room != room.name and
                        (actor.id, room.name) not in transfer_destinations):
                    raise ValueError("Die Aktion benötigt eine Figur im gewählten Raum.")
            elif isinstance(step, ActorScaleStep):
                actor = actors_by_id.get(step.actor_id)
                if actor is None or (actor.room != room.name and
                        (actor.id, room.name) not in transfer_destinations):
                    raise ValueError("Figurengröße erfordert einen Actor im gewählten Raum.")
            elif isinstance(step, ActorCostumeStep):
                if (not isinstance(step.actor_id, str) or step.actor_id not in actors_by_id
                        or not isinstance(step.costume, str) or step.costume not in costumes_by_name):
                    raise ValueError("Kostümwechsel benötigt eine Figur und ein Kostüm des Projekts.")
            elif isinstance(step, CostumePreloadStep):
                if not isinstance(step.costume, str) or step.costume not in costumes_by_name:
                    raise ValueError("Zum Vorladen ein vorhandenes Kostüm wählen.")
            elif isinstance(step, CostumeProtectionStep):
                if (not isinstance(step.costume, str) or step.costume not in costumes_by_name
                        or step.operation not in ("lock", "unlock")):
                    raise ValueError("Für Speicherschutz ein vorhandenes Kostüm und eine gültige Aktion wählen.")
            elif isinstance(step, CostumeEvictionHintStep):
                if not isinstance(step.costume, str) or step.costume not in costumes_by_name:
                    raise ValueError("Zum Vormerken ein vorhandenes Kostüm wählen.")
            elif isinstance(step, ActorPaletteStep):
                actor = actors_by_id.get(step.actor_id)
                if actor is None or (actor.room != room.name and
                        (actor.id, room.name) not in transfer_destinations):
                    raise ValueError("Kostümfarbe erfordert einen Actor im gewählten Raum.")
                costume = costumes_by_name[actor.costume]
                if not any(step.slot in frame.pixels for frame in costume.frames):
                    raise ValueError("Der gewählte Kostümfarbplatz ist ungenutzt.")
                if (step.color is not None and step.color != CLASSIC_ACTOR_SHADOW_COLOR
                        and step.color >= len(room.palette)):
                    raise ValueError("Der gewählte Raumfarbplatz ist nicht vorhanden.")
            elif isinstance(step, (ActorTalkColorStep, ActorTalkPositionStep)):
                actor = actors_by_id.get(step.actor_id) if isinstance(step.actor_id, str) else None
                if actor is None or (actor.room != room.name and
                        (actor.id, room.name) not in transfer_destinations):
                    raise ValueError("Actor talk presentation requires an Actor in the sequence room")
                if isinstance(step, ActorTalkColorStep):
                    if type(step.color) is not int or not 0 <= step.color <= 255:
                        raise ValueError("Actor talk color requires a palette index (0 to 255)")
                elif any(type(value) is not int or not -32768 <= value <= 32767
                         for value in (step.x, step.y)):
                    raise ValueError("Actor talk position requires signed 16-bit X/Y offsets")
            elif isinstance(step, FaceActorStep):
                actor = actors_by_id.get(step.actor_id) if isinstance(step.actor_id, str) else None
                if (actor is None or (actor.room != room.name and
                        (actor.id, room.name) not in transfer_destinations)
                        or step.direction not in ("N", "E", "S", "W")):
                    raise ValueError("Interaction facing requires an Actor in the room and a cardinal direction")
            elif isinstance(step, VerbSnapshotStep):
                if not snapshot_verbs.issuperset(step.verbs):
                    raise ValueError("Der Menüsatz verweist auf eine nicht vorhandene sichtbare Spielaktion.")
            elif isinstance(step, RoomActionImageStep):
                verb = next((item for item in document.custom_verbs if item.id == step.verb), None)
                if verb is None:
                    raise ValueError("Bitte eine eigene Spielaktion in diesem Projekt wählen.")
                if step.object_id is not None:
                    obj = next((item for item in room.hotspots if item.id == step.object_id), None)
                    if obj is None or obj.sprite_pixels is None:
                        raise ValueError("Bitte ein vorhandenes erstes Objektbild aus diesem Raum wählen.")
                    bottom = sequence.playfield_bounds[1] if sequence.playfield_bounds is not None else 144
                    verb_bitmap_position(verb.x, verb.y, obj.width, obj.height, bottom)
            elif isinstance(step, ActionBarPositionStep):
                if sequence.skippable:
                    raise ValueError("Spielaktionen nur außerhalb überspringbarer Abläufe versetzen.")
                if step.verb not in custom_verb_ids:
                    raise ValueError("Für die Position eine vorhandene eigene Spielaktion wählen.")
            elif isinstance(step, ActionBarSlotStep):
                if step.verb not in custom_verb_ids:
                    raise ValueError("Die Aktion verweist auf keine eigene Spielaktion in diesem Projekt.")
            elif isinstance(step, CAPTION_STEP_TYPES):
                if isinstance(step, CopyGlyphCodeStep):
                    step.source.values(document)
                if isinstance(step, ApplyCaptionValueStep) and step.verb not in snapshot_verbs:
                    raise ValueError("Für den Textwert eine vorhandene Spielaktion wählen.")
            elif isinstance(step, VerbPresentationStep):
                if step.verb not in snapshot_verbs:
                    raise ValueError("Die Aktion verweist auf ein nicht vorhandenes Spielverb.")
            elif isinstance(step, ObjectImageCursorStep):
                step.image(document.rooms, room.name, sequence.playfield_bounds)
            elif isinstance(step, (PlayfieldCursorStep, DrawScreenRectangleStep)):
                step.scummc(sequence.playfield_bounds)
            elif isinstance(step, RestoreProjectCursorStep):
                if sequence.playfield_bounds is not None:
                    top, bottom = sequence.playfield_bounds
                    _, height, _ = (document.cursor_appearance or standard_project_cursor()).padded()
                    if top != 0 or height > bottom - top:
                        raise ValueError("Projektzeiger nach dem begrenzten Spielbild wiederherstellen: "
                                         "Dafür muss die native Zeigergrafik oben ins aktive Spielfeld passen.")
            elif isinstance(step, RoomNoticeStep):
                check_notice_names(room, step)
                if any(name not in declared_captions for name in step.caption_references()):
                    raise ValueError("Wähle einen im Projekt vorhandenen Textwert.")
            elif isinstance(step, TextCharsetStep):
                if step.operation == "preload" and sequence.skippable:
                    raise ValueError("Die Schrift nur in einem nicht überspringbaren Ablauf vorladen.")
                if step.operation == "release":
                    if sequence.skippable:
                        raise ValueError("Die Schrift nur in einem nicht überspringbaren Ablauf freigeben.")
                    earlier = sequence.steps[max(0, step_index - 2):step_index]
                    # Merely selecting a default does not repoint the native
                    # renderer. A completed literal notice actually draws it
                    # before releasing the previously used alternate resource.
                    if (len(earlier) != 2 or earlier[0] != TextCharsetStep("standard")
                            or not isinstance(earlier[1], RoomNoticeStep)
                            or earlier[1].presentation != "notice" or not earlier[1].text.strip()
                            or earlier[1].parts or earlier[1].value_name is not None
                            or earlier[1].caption_name is not None or earlier[1].response_name is not None):
                        raise ValueError("Vor der Freigabe zuerst die Standardschrift wählen und direkt danach eine feste Raummeldung anzeigen.")
            elif not isinstance(step, (DelayStep, WaitScriptUpdates, PauseGameStep, GameplayControlStep, StopOtherScriptsStep, ScreenOverlayStep, TextCharsetColorsStep)):
                raise ValueError("Unsupported interaction sequence step")
    def comparison_ranges(operator, value, low=-32768, high=32767):
        if operator == "one_of":
            return membership_ranges(value)
        return {"==": ((value, value),), "!=": ((low, value-1), (value+1, high)),
                "<": ((low, value-1),), "<=": ((low, value),),
                ">": ((value+1, high),), ">=": ((value, high),)}[operator]

    def condition_regions(item):
        def index_regions(*names):
            limits = {}
            for name in names:
                if grid := dynamic_grid_cell(name):
                    key, *axes = grid
                    table = state_grids[key]
                    bounds = zip(axes, (len(table.values), len(table.values[0])), strict=True)
                elif dynamic := dynamic_state_list_cell(name):
                    key, axis = dynamic
                    bounds = ((axis, len(state_lists[key].values)),)
                else:
                    continue
                for index, length in bounds:
                    if isinstance(index, str):
                        column = ("variable", index)
                        prior = limits.get(column, ((1, length),))[0][1]
                        limits[column] = ((1, min(prior, length)),)
            return limits

        def regions(target, operator, value):
            if operator == "one_of":
                references = tuple(entry[4:] for entry in value if isinstance(entry, str))
                if references:
                    literals = tuple(entry for entry in value if type(entry) is int)
                    # Compare runtime pairs conservatively. Keep shared domains
                    # (including dynamic-slot bounds) without a Cartesian
                    # multiplication of unrelated live members across clauses.
                    if len(references) == 1 and not literals:
                        return regions(target, "==", "var:" + references[0])
                    return [index_regions(target[1])]
            extra = {}
            low, high = -32768, 32767
            if target[0] == "variable":
                lhs = target[1]
                rhs = value[4:] if isinstance(value, str) else None
                extra = index_regions(lhs, rhs)
                if rhs is not None:
                    a, b = sorted((lhs, rhs))
                    if a != lhs:
                        operator = {"<": ">", "<=": ">=", ">": "<", ">=": "<="}.get(operator, operator)
                    # Compare regions for the same pair; no assumption about
                    # correlations among distinct pairs or individual values.
                    target, value = ("value-pair", a, b), 0
                    low, high = (0, 0) if a == b else (-65535, 65535)
            intervals = tuple((lo, hi) for lo, hi in comparison_ranges(operator, value, low, high)
                              if lo <= hi)
            combined = intersect_domains(extra, {target: intervals})
            return [] if combined is None else [combined]

        if item.condition_native is not None:
            predicate = item.condition_native
            first = (predicate.kind, predicate.subject)
            if isinstance(predicate, InventoryCountPredicate):
                left = [{(predicate.kind, predicate.owner): ((lo, hi),)}
                        for lo, hi in comparison_ranges(predicate.operator, predicate.value, 0, 65535)
                        if lo <= hi]
            elif isinstance(predicate, InventoryPositionPredicate):
                item_order = tuple(item.id for room in document.rooms for item in room.hotspots if item.pickup)
                rank = 0 if predicate.subject == EMPTY_INVENTORY_POSITION else item_order.index(predicate.subject) + 1
                left = regions((predicate.kind, predicate.owner, predicate.value), predicate.operator, rank)
            elif predicate.kind == INVENTORY_POSSESSED:
                # An item can have one owner. Use distinct symbolic ranks only
                # to compare authored guards, not as actual native actor IDs.
                rank = 1 if predicate.owner is None else tuple(actors_by_id).index(predicate.owner) + 2
                left = regions(first, "==" if predicate.want else "!=", rank)
            elif predicate.kind == ACTIVE_PLAYER:
                # One native controlled actor, with symbolic ranks independent of ScummC's actor IDs.
                rank = 0 if predicate.subject == ORIGINAL_PLAYER else tuple(actors_by_id).index(predicate.subject) + 1
                left = regions((ACTIVE_PLAYER,), "==" if predicate.want else "!=", rank)
            elif predicate.kind == ACTOR_IN_ROOM and predicate.target_room is not None:
                # The linker's room numbers are not stable author IDs. Model the
                # same finite location domain symbolically to detect overlaps.
                rank = tuple(rooms_by_name).index(predicate.target_room) + 1
                left = regions(("actor-named-room", predicate.subject), "==" if predicate.want else "!=", rank)
            elif isinstance(predicate, ActorCostumePredicate):
                # Ordered positions only establish disjoint authored symbols;
                # the linker, not the document, assigns actual resource IDs.
                symbol_rank = tuple(costumes_by_name).index(predicate.costume) + 1
                left = regions(first, "==" if predicate.want else "!=", symbol_rank)
            elif isinstance(predicate, ActorCurrentAnimationPredicate):
                present = ("actor-in-current-room", predicate.subject)
                costume_key = (ACTOR_COSTUME, predicate.subject)
                costume_rank = tuple(costumes_by_name).index(predicate.costume) + 1
                index = actor_animation_index(costumes_by_name[predicate.costume], predicate.animation)
                same_costume = {present: ((1, 1),), costume_key: ((costume_rank, costume_rank),)}
                if predicate.want:
                    left = [{**same_costume, first: ((index, index),)}]
                else:
                    # Not present, or a different costume, or a different slot of the same costume.
                    left = [{present: ((0, 0),)}]
                    left += [{**region, present: ((1, 1),)}
                             for region in regions(costume_key, "!=", costume_rank)]
                    left += [{**region, **same_costume} for region in regions(first, "!=", index)]
            elif isinstance(predicate, ActorFacingPredicate):
                present = ("actor-in-current-room", predicate.subject)
                left = [{**value, present: ((1, 1),)}
                        for value in regions(first, "==", actor_facing_angle(predicate.direction))]
            elif isinstance(predicate, ObjectClassPredicate):
                left = regions((*first, predicate.class_id), "==", int(predicate.want))
            elif isinstance(predicate, RoomPositionPredicate):
                resource, axis, _ = ROOM_POSITION[predicate.kind]
                coordinate = (f"{resource}-room-coordinate", predicate.subject, axis)
                left = regions(coordinate, predicate.operator, predicate.value)
                if resource == "actor":
                    present = ("actor-in-current-room", predicate.subject)
                    left = [{**value, present: ((1, 1),)} for value in left]
            elif isinstance(predicate, DistancePredicate):
                endpoints = (predicate.left, predicate.right)
                pair = tuple(sorted((end.kind, end.resource, end.point) for end in endpoints))
                available = {("actor-in-current-room", end.resource): ((1, 1),)
                             for end in endpoints if end.kind == "actor"}
                left = [{**available, (predicate.kind, pair): ((lo, hi),)}
                        for lo, hi in comparison_ranges(predicate.operator, predicate.value, 0, (1 << 31) - 1)
                        if lo <= hi]
            elif isinstance(predicate, ActorCurrentScalePredicate):
                present = ("actor-in-current-room", predicate.subject)
                left = [{first: ((lo, hi),), present: ((1, 1),)}
                        for lo, hi in comparison_ranges(predicate.operator, predicate.value, 0, 255)
                        if lo <= hi]
            elif isinstance(predicate, ActorLayerPredicate):
                left = [{first: ((lo, hi),)} for lo, hi in comparison_ranges(
                    predicate.operator, predicate.value, -(1 << 31), (1 << 31) - 1) if lo <= hi]
            elif isinstance(predicate, ActorAnimationCountPredicate):
                present = ("actor-in-current-room", predicate.subject)
                left = [{first: ((lo, hi),), present: ((1, 1),)}
                        for lo, hi in comparison_ranges(predicate.operator, predicate.value, 0, 65535)
                        if lo <= hi]
            elif predicate.kind == ACTOR_MOVING:
                present = ("actor-in-current-room", predicate.subject)
                left = [{**value, present: ((1, 1),)}
                        for value in regions(first, "==", int(predicate.want))]
            elif predicate.kind == ASSIGNED_WALKBOX:
                # Assigned boxes share one numeric domain and imply current-room presence.
                present = ("actor-in-current-room", predicate.subject)
                operator = "==" if predicate.want else "!="
                left = [{**value, present: ((1, 1),)}
                        for value in regions(first, operator, predicate.box_index)]
                if not predicate.want:
                    left += [{present: ((0, 0),)}]
            elif predicate.kind == GEOMETRIC_WALKBOX:
                # Different polygons can simultaneously contain the same point.
                first = (*first, predicate.box_index)
                present = ("actor-in-current-room", predicate.subject)
                left = [{**value, present: ((1, 1),)}
                        for value in regions(first, "==", int(predicate.want))]
                if not predicate.want:
                    left += [{present: ((0, 0),)}]
                else:
                    # Stock v6 rejects points outside the corner extents before testing edges.
                    # Let provably separated regions coexist; touching ranges are still ambiguous.
                    box = rooms_by_name[item.room].walkboxes[predicate.box_index-1]
                    for dimension, coords in zip(("x", "y"), zip(*box.corners)):
                        for area in left:
                            area[("actor-room-coordinate", predicate.subject, dimension)] = ((min(coords), max(coords)),)
            else:
                left = regions(first, "==", int(predicate.want))
        else:
            first = (("variable", item.condition_variable) if item.condition_variable is not None
                     else ("object", item.condition_hotspot_id))
            left = regions(first, item.condition_operator, item.condition_state)
        def combine(join, a, b):
            if join == "or":
                return a + b
            return [common for first in a for second in b
                    if (common := intersect_domains(first, second)) is not None]

        rows = [(join, regions(("variable", operand[4:]) if operand.startswith("var:")
                               else ("object", operand), operator, value))
                for join, operand, operator, value in item.condition_tail]
        return fold_condition_rows(left, rows, item.condition_groups, combine)

    def validate_guard_alternatives(variants):
        guarded = [item for item in variants if item.has_condition]
        keys = {(item.condition_hotspot_id, item.condition_state, item.condition_variable,
                 item.condition_operator, item.condition_native, item.condition_tail, item.condition_groups) for item in guarded}
        if len(keys) != len(guarded):
            raise ValueError("Interaction alternatives have duplicate conditions")
        if len(variants) - len(guarded) > 1:
            raise ValueError("Interaction alternatives allow at most one unconditional fallback")
        predicates = [condition_regions(item) for item in guarded]
        if any(intersect_domains(a, b) is not None
               for i, first in enumerate(predicates) for second in predicates[i+1:]
               for a in first for b in second):
            raise ValueError("Interaction alternatives have overlapping conditions")

    plan_queued_music(document.interaction_sequences, document.music_assets)
    snapshots = {}
    for sequence in document.interaction_sequences:
        if sequence.skippable and not any(requires_ordered_value_commit(step) for step in sequence.steps):
            names = snapshots.setdefault((sequence.room, sequence.hotspot_id), set())
            names.update(relative_value_snapshot_names(sequence.steps))
    if any(len(names) > 8 for names in snapshots.values()):
        raise ValueError("At most eight variable snapshots per native object verb block")
    if sum(item.story_finale for item in document.interaction_sequences)>1:
        raise ValueError("Nur das tatsächliche Story-Spielziel besitzt eine Schlussregie.")
    for group in sequence_groups.values():
        if any(item.story_generated for item in group) and len(group) != 1:
            raise ValueError("Story-generated ending cannot be replaced by an authored variant")
        if any(item.story_finale for item in group) and len(group)!=1:
            raise ValueError("Die Story-Schlussregie besitzt keine unabhängige Zustandsvariante.")
        if group[0].verb == "Use":
            room = rooms_by_name[group[0].room]
            by_source = {}
            for item in group:
                rule = resolve_sequence_use_rule(room.use_rules, item)
                by_source.setdefault(rule.item_id, []).append(item)
            for variants in by_source.values():
                if len(variants) > 1:
                    validate_guard_alternatives(variants)
            continue
        if group[0].verb in ("TalkTo", "WalkTo"):
            if len(group) > 1:
                validate_guard_alternatives(group)
            continue
        if len(group) < 2:
            continue
        guards = [item for item in group if item.has_condition]
        if any(item.condition_native is not None or item.condition_second_target is not None
               or isinstance(item.condition_state, (str, tuple))
               or dynamic_state_list_cell(item.condition_variable) is not None
               or dynamic_grid_cell(item.condition_variable) is not None for item in guards):
            # As for Use and traversal, distinguish genuinely ambiguous
            # guards from multiple provably disjoint compound states.
            validate_guard_alternatives(group)
            continue
        if (len(guards) < len(group) - 1
                or len({(item.condition_hotspot_id, item.condition_variable) for item in guards}) != 1
                or any(max(a, c) <= min(b, d)
                       for i, first in enumerate(guards) for second in guards[i+1:]
                       for a, b in comparison_ranges(first.condition_operator, first.condition_state)
                       for c, d in comparison_ranges(second.condition_operator, second.condition_state)
                       if a <= b and c <= d)):
            raise ValueError("Interaction alternatives need distinct states of one object or variable and at most one fallback")
    variable_names = game_variable_names(document)
    reserved = ({game_variable_symbol(name) for name in variable_names}
                | {puzzle_flag_symbol(name) for name in puzzle_flag_names(document)}
                | {state_list_symbol(name) for name in state_lists}
                | {state_grid_symbol(name) for name in state_grids}
                | {calculation_symbol(name) for name in named_calculations})
    symbols = ({room.name for room in document.rooms}
               | {hotspot.id for room in document.rooms for hotspot in room.hotspots}
               | {actor.id for actor in document.actors})
    # The linker allocates actual 14-bit global slots, including its own
    # reserved and generated symbols. Do not impose a separate demo quota.
    if reserved & symbols:
        raise ValueError("Native game-variable symbol conflicts with an existing resource")


def _parse_steps(raw_steps) -> tuple:
    if not isinstance(raw_steps, list):
        raise ValueError("Interaction steps must be a list")
    steps = []
    for raw_step in raw_steps:
        if not isinstance(raw_step, dict):
            raise ValueError("Invalid interaction sequence step")
        kind = raw_step.get("type")
        if kind == "animate_actor":
            step = _only(raw_step, {"type", "actor_id", "animation"},
                         {"type", "actor_id", "animation"})
            steps.append(AnimateActorStep(step["actor_id"], step["animation"]))
        elif kind == "set_game_variable":
            step = _only(raw_step, {"type", "name", "value", "relative", "random_upper",
                                    "capture_at_cue_start"}, {"type", "name", "value"})
            steps.append(SetGameVariableStep(step["name"], step["value"], step.get("relative", False),
                                              step.get("random_upper"), step.get("capture_at_cue_start", False)))
        elif kind == "cue_temporary_value":
            fields = {"type", "name", "operation", "value"}
            step = _only(raw_step, fields, fields)
            steps.append(CueTemporaryValue(step["name"], step["operation"], step["value"]))
        elif kind == "set_caption_value":
            fields = {"type", "name", "text"}
            step = _only(raw_step, fields, fields)
            steps.append(SetCaptionValueStep(step["name"], step["text"]))
        elif kind == "copy_glyph_code":
            fields = {"type", "name", "source"}
            step = _only(raw_step, fields, fields)
            steps.append(CopyGlyphCodeStep(GlyphCodeSource.from_selection(step["source"]), step["name"]))
        elif kind == "clear_caption_value":
            fields = {"type", "name"}
            step = _only(raw_step, fields, fields)
            steps.append(ClearCaptionValueStep(step["name"]))
        elif kind == "apply_caption_value":
            fields = {"type", "name", "verb"}
            step = _only(raw_step, fields, fields)
            steps.append(ApplyCaptionValueStep(step["verb"], step["name"]))
        elif kind == "stop_all_music":
            _only(raw_step, {"type"}, {"type"})
            steps.append(StopAllMusicStep())
        elif kind == "stop_other_scripts":
            _only(raw_step, {"type"}, {"type"})
            steps.append(StopOtherScriptsStep())
        elif kind == "clear_music_queue":
            _only(raw_step, {"type"}, {"type"})
            steps.append(ClearMusicQueueStep())
        elif kind == "queue_music_start":
            fields = {"type", "source", "music_id", "beat"}
            step = _only(raw_step, fields, fields)
            steps.append(QueueMusicStartStep(step["source"], step["music_id"], step["beat"]))
        elif kind == "sample_music_queue":
            fields = {"type", "name", "query"}
            step = _only(raw_step, fields, fields)
            steps.append(SampleMusicQueueStep(step["name"], step["query"]))
        elif kind == "branch_cue":
            fields = {"type", "name", "operator", "value", "when_true", "when_false"}
            step = _only(raw_step, fields, fields)
            steps.append(BranchCue(step["name"], step["operator"], step["value"],
                                   _parse_steps(step["when_true"]), _parse_steps(step["when_false"])))
        elif kind == "cue_cases":
            fields = {"type", "name", "cases", "otherwise"}
            step = _only(raw_step, fields, fields)
            if not isinstance(step["cases"], list):
                raise ValueError("Für die Fallauswahl eine geordnete Fallliste wählen.")
            fields = {"value", "steps"}
            cases = []
            for raw_case in step["cases"]:
                case = _only(raw_case, fields, fields)
                cases.append(CueCase(case["value"], _parse_steps(case["steps"])))
            steps.append(CueCases(step["name"], tuple(cases), _parse_steps(step["otherwise"])))
        elif kind == "cue_repeat_action":
            fields = {"type", "operation"}
            step = _only(raw_step, fields, fields)
            steps.append(CueRepeatAction(step["operation"]))
        elif kind == "continue_cue_if":
            fields = {"type", "name", "operator", "value"}
            step = _only(raw_step, fields, fields)
            steps.append(ContinueCueIf(step["name"], step["operator"], step["value"]))
        elif kind == "set_master_music_level":
            fields = {"type", "value"}
            step = _only(raw_step, fields, fields)
            steps.append(SetMasterMusicLevelStep(step["value"]))
        elif kind == "read_master_music_level":
            fields = {"type", "name"}
            step = _only(raw_step, fields, fields)
            steps.append(ReadMasterMusicLevelStep(step["name"]))
        elif kind == "music_playback":
            fields = {"type", "music_id", "operation", "value"}
            step = _only(raw_step, fields, fields)
            steps.append(MusicPlaybackStep(step["music_id"], step["operation"], step["value"]))
        elif kind == "music_part":
            fields = {"type", "music_id", "channel", "operation", "percent"}
            step = _only(raw_step, fields, fields - {"percent"})
            steps.append(MusicPartStep(step["music_id"], step["channel"], step["operation"], step.get("percent")))
        elif kind == "assign_music_group":
            fields = {"type", "group", "music_id"}
            step = _only(raw_step, fields, fields)
            steps.append(AssignMusicGroupStep(step["group"], step["music_id"]))
        elif kind == "set_music_group_level":
            fields = {"type", "group", "percent"}
            step = _only(raw_step, fields, fields)
            steps.append(SetMusicGroupLevelStep(step["group"], step["percent"]))
        elif kind == "set_music_group_capacity":
            fields = {"type", "group", "capacity"}
            step = _only(raw_step, fields, fields - {"capacity"})
            steps.append(SetMusicGroupCapacityStep(step["group"], step.get("capacity")))
        elif kind == "sample_music_status":
            fields = {"type", "name", "music_id"}
            step = _only(raw_step, fields, fields)
            steps.append(SampleMusicStatusStep(step["name"], step["music_id"]))
        elif kind == "sample_held_key":
            fields = {"type", "name", "code"}
            step = _only(raw_step, fields, fields)
            steps.append(HeldKeySample(step["name"], step["code"]))
        elif kind == "sample_room_box":
            fields = {"type", "name", "query"}
            step = _only(raw_step, fields, fields)
            steps.append(SampleRoomBoxStep(step["name"], RoomBoxQuery.from_fields(step["query"])))
        elif kind == "sample_actor_at_point":
            fields = {"type", "name", "x", "y", "actor"}
            step = _only(raw_step, fields, fields)
            steps.append(SampleActorAtPoint(step["name"], step["x"], step["y"], step["actor"]))
        elif kind == "sample_playfield_pixel":
            fields = {"type", "name", "x", "y"}
            step = _only(raw_step, fields, fields)
            steps.append(SamplePlayfieldPixelStep(step["name"], step["x"], step["y"]))
        elif kind == "sample_palette_color":
            fields = {"type", "name", "rgb"}
            step = _only(raw_step, fields, fields)
            if not isinstance(step["rgb"], list):
                raise ValueError("Für die Suche eine RGB-Farbe wählen.")
            steps.append(SamplePaletteColorStep(step["name"], tuple(step["rgb"])))
        elif kind == "sample_action_position":
            fields = {"type", "name", "verb", "axis"}
            step = _only(raw_step, fields, fields)
            steps.append(SampleActionPositionStep(step["name"], step["verb"], step["axis"]))
        elif kind == "sample_screen_action":
            fields = {"type", "name"}
            step = _only(raw_step, fields, fields)
            steps.append(SampleScreenActionStep(step["name"]))
        elif kind == "sample_calendar_value":
            fields = {"type", "name", "part"}
            step = _only(raw_step, fields, fields)
            steps.append(SampleCalendarValueStep(step["name"], step["part"]))
        elif kind == "sample_game_state":
            fields = {"type", "name", "source"}
            step = _only(raw_step, fields, fields)
            steps.append(SampleGameStateStep(step["name"], step["source"]))
        elif kind == "sample_room_position":
            fields = {"type", "name", "subject_kind", "axis", "subject"}
            step = _only(raw_step, fields, fields)
            steps.append(SampleRoomPositionStep(step["name"], step["subject_kind"], step["axis"], step["subject"]))
        elif kind in ("measure_game_value_gap", "measure_room_point_distance"):
            fields = {"type", "name", "left", "right"}
            if kind == "measure_room_point_distance":
                fields.add("point")
            step = _only(raw_step, fields, fields)
            point = step.get("point")
            if kind == "measure_room_point_distance" and not isinstance(point, list):
                raise ValueError("Der feste Abstandspunkt benötigt eine Liste aus X und Y.")
            steps.append(MeasureGameValueGapStep(step["name"], step["left"], step["right"],
                                                 tuple(point) if point is not None else None))
        elif kind == "calculate_named_formula":
            fields = {"type", "calculation_id", "target", "arguments"}
            step = _only(raw_step, fields, fields)
            if not isinstance(step["arguments"], list):
                raise ValueError("Berechnungseingaben müssen als Liste gespeichert sein.")
            steps.append(CalculateWithNamedFormula(step["calculation_id"], step["target"], tuple(step["arguments"])))
        elif kind == "calculate_game_value":
            fields = {"type", "name", "left", "operator", "right"}
            step = _only(raw_step, fields, fields)
            steps.append(CalculateGameValueStep(step["name"], step["left"], step["operator"], step["right"]))
        elif kind == "select_game_value":
            fields = {"type", "name", "index", "values"}
            step = _only(raw_step, fields | {"fallback"}, fields)
            if not isinstance(step["values"], list):
                raise ValueError("Werte für die Auswahl müssen als Liste vorliegen.")
            steps.append(SelectGameValueStep(step["name"], step["index"], tuple(step["values"]), step.get("fallback")))
        elif kind == "shuffle_state_list":
            fields = {"type", "list_id", "first", "last"}
            step = _only(raw_step, fields, fields)
            steps.append(ShuffleStateListStep(step["list_id"], step["first"], step["last"]))
        elif kind == "object_class":
            step = _only(raw_step, {"type", "hotspot_id", "class_id", "enabled"},
                         {"type", "hotspot_id", "class_id", "enabled"})
            steps.append(ObjectClassStep(step["hotspot_id"], step["class_id"], step["enabled"]))
        elif kind == "move_object":
            step = _only(raw_step, {"type", "hotspot_id", "x", "y"}, {"type", "hotspot_id", "x", "y"})
            steps.append(MoveObjectStep(step["hotspot_id"], step["x"], step["y"]))
        elif kind == "stamp_room_object":
            step = _only(raw_step, {"type", "hotspot_id", "state", "position"}, {"type", "hotspot_id", "state"})
            position = step.get("position")
            if position is not None and not isinstance(position, list):
                raise ValueError("Die native Zeichenposition braucht zwei Koordinaten.")
            steps.append(StampRoomObjectStep(step["hotspot_id"], step["state"],
                                             tuple(position) if position is not None else None))
        elif kind == "remove_placed_prop":
            step = _only(raw_step, {"type", "target"}, {"type", "target"})
            steps.append(RemovePlacedPropStep(step["target"]))
        elif kind == "rename_actor":
            step = _only(raw_step, {"type", "actor_id", "name"}, {"type", "actor_id", "name"})
            steps.append(RenameActorStep(step["actor_id"], step["name"]))
        elif kind == "rename_object":
            step = _only(raw_step, {"type", "hotspot_id", "name"}, {"type", "hotspot_id", "name"})
            steps.append(RenameObjectStep(step["hotspot_id"], step["name"]))
        elif kind == "set_object_state":
            step = _only(raw_step, {"type", "hotspot_id", "state"},
                         {"type", "hotspot_id", "state"})
            steps.append(ObjectStateStep(step["hotspot_id"], step["state"]))
        elif kind == "delay_seconds":
            step = _only(raw_step, {"type", "seconds"}, {"type", "seconds"})
            steps.append(DelayStep(step["seconds"]))
        elif kind == "wait_script_updates":
            fields = {"type", "frames"}
            step = _only(raw_step, fields, fields)
            steps.append(WaitScriptUpdates(step["frames"]))
        elif kind == "timed_object_state":
            fields = {"type", "hotspot_id", "seconds", "active_state", "expired_state"}
            step = _only(raw_step, fields, fields)
            steps.append(TimedObjectStateStep(step["hotspot_id"], step["seconds"],
                                              step["active_state"], step["expired_state"]))
        elif kind == "move_actor":
            step = _only(raw_step, {"type", "actor_id", "x", "y"},
                         {"type", "actor_id", "x", "y"})
            steps.append(MoveActorStep(step["actor_id"], step["x"], step["y"]))
        elif kind in ("place_actor_at_saved_position", "walk_actor_to_saved_position"):
            fields = {"type", "actor_id", "x_value", "y_value"}
            step = _only(raw_step, fields, fields)
            steps.append(SavedActorPositionStep(step["actor_id"], step["x_value"], step["y_value"],
                                                walk=kind == "walk_actor_to_saved_position"))
        elif kind == "transfer_actor_zclip":
            fields = {"type", "actor_id", "room", "x", "y", "plane"}
            step = _only(raw_step, fields, fields)
            steps.append(TransferActorZClipStep(step["actor_id"], step["room"],
                                               step["x"], step["y"], step["plane"]))
        elif kind == "walk_actor":
            step = _only(raw_step, {"type", "actor_id", "x", "y"},
                         {"type", "actor_id", "x", "y"})
            steps.append(WalkActorStep(step["actor_id"], step["x"], step["y"]))
        elif kind == "walk_actor_to_target":
            fields = {"type", "actor_id", "target_kind", "target_id"}
            step = _only(raw_step, fields | {"distance"}, fields)
            steps.append(WalkActorTargetStep(step["actor_id"], step["target_kind"], step["target_id"],
                                             step.get("distance", 0)))
        elif kind == "face_actor_target":
            fields = {"type", "actor_id", "target_kind", "target_id"}
            step = _only(raw_step, fields, fields)
            steps.append(FaceActorTargetStep(step["actor_id"], step["target_kind"], step["target_id"]))
        elif kind == "place_actor_at_object":
            fields = {"type", "actor_id", "target_id"}
            step = _only(raw_step, fields, fields)
            steps.append(PlaceActorAtObjectStep(step["actor_id"], step["target_id"]))
        elif kind == "switch_player":
            step = _only(raw_step, {"type", "actor_id"}, {"type", "actor_id"})
            steps.append(SwitchPlayerStep(step["actor_id"]))
        elif kind == "follow_actor_camera":
            step = _only(raw_step, {"type", "actor_id"}, {"type", "actor_id"})
            steps.append(FollowActorCameraStep(step["actor_id"]))
        elif kind in ("pan_camera", "pan_camera_from_value", "set_camera", "set_camera_from_value"):
            step = _only(raw_step, {"type", "x"}, {"type", "x"})
            if type(step["x"]) is not (str if kind.endswith("_from_value") else int):
                raise ValueError("Kamera benötigt eine Raumkoordinate oder einen Spielwert.")
            steps.append((PanCameraStep if kind.startswith("pan_") else SetCameraStep)(step["x"]))
        elif kind == "camera_scroll_range":
            fields = {"type", "left", "right"}
            step = _only(raw_step, fields, fields)
            steps.append(CameraScrollRangeStep(step["left"], step["right"]))
        elif kind == "wait_camera":
            _only(raw_step, {"type"}, {"type"})
            steps.append(WaitCameraStep())
        elif kind == "stop_actor":
            fields = {"type", "actor_id"}
            step = _only(raw_step, fields, fields)
            steps.append(StopActorStep(step["actor_id"]))
        elif kind == "actor_leave":
            step = _only(raw_step, {"type", "actor_id"}, {"type", "actor_id"})
            steps.append(ActorLeaveStep(step["actor_id"]))
        elif kind == "actor_reset":
            step = _only(raw_step, {"type", "actor_id", "mode"}, {"type", "actor_id"})
            steps.append(ActorResetStep(step["actor_id"], step.get("mode", "keep_heading")))
        elif kind == "queued_actor_turn":
            fields = {"type", "actor_id", "direction"}
            step = _only(raw_step, fields, fields)
            steps.append(QueuedActorTurnStep(step["actor_id"], step["direction"]))
        elif kind == "actor_turn_policy":
            fields = {"type", "actor_id", "enabled"}
            step = _only(raw_step, fields, fields)
            steps.append(ActorTurnPolicyStep(step["actor_id"], step["enabled"]))
        elif kind == "actor_path_policy":
            fields = {"type", "actor_id", "follow"}
            step = _only(raw_step, fields, fields)
            steps.append(ActorPathPolicyStep(step["actor_id"], step["follow"]))
        elif kind == "wait_actor":
            step = _only(raw_step, {"type", "actor_id", "event"}, {"type", "actor_id"})
            steps.append(WaitActorStep(step["actor_id"], step.get("event", "movement")))
        elif kind == "wait_actor_draw_idle":
            fields = {"type", "actor_id", "updates", "name"}
            step = _only(raw_step, fields, fields)
            steps.append(WaitActorDrawIdleStep(step["actor_id"], step["updates"], step["name"]))
        elif kind == "wait_animation_marker":
            fields = {"type", "actor_id", "marker", "timeout_seconds"}
            step = _only(raw_step, fields, fields)
            steps.append(WaitAnimationMarkerStep(step["actor_id"], step["marker"], step["timeout_seconds"]))
        elif kind == "wait_room_object":
            fields = {"type", "object_id", "timeout_seconds"}
            step = _only(raw_step, fields, fields)
            steps.append(WaitRoomObjectStep(step["object_id"], step["timeout_seconds"]))
        elif kind == "actor_zclip":
            step = _only(raw_step, {"type", "actor_id", "plane"}, {"type", "actor_id", "plane"})
            steps.append(ActorZClipStep(step["actor_id"], step["plane"]))
        elif kind == "stop_room_object":
            fields = {"type", "object_id"}
            step = _only(raw_step, fields, fields)
            steps.append(StopRoomObjectStep(step["object_id"]))
        elif kind == "start_room_object":
            fields = {"type", "object_id", "verb"}
            step = _only(raw_step, fields, fields)
            steps.append(StartRoomObjectStep(step["object_id"], step["verb"]))
        elif kind == "actor_draw_layer":
            fields = {"type", "actor_id", "layer"}
            step = _only(raw_step, fields, fields)
            steps.append(ActorDrawLayerStep(step["actor_id"], step["layer"]))
        elif kind in ("actor_approach_width_set", "actor_approach_width_read"):
            field = "width" if kind == "actor_approach_width_set" else "name"
            fields = {"type", "actor_id", field}
            step = _only(raw_step, fields, fields)
            cls = SetActorApproachWidthStep if field == "width" else SampleActorApproachWidthStep
            steps.append(cls(step["actor_id"], step[field]))
        elif kind in ("actor_local_read", "actor_local_write"):
            field = "name" if kind == "actor_local_read" else "value"
            keys = {"type", "actor", "slot", field}
            step = _only(raw_step, keys, keys)
            ref = ActorLocalValue(step["actor"], step["slot"])
            steps.append(ActorLocalReadStep(ref, step[field]) if kind == "actor_local_read"
                         else ActorLocalWriteStep(ref, step[field]))
        elif kind == "actor_shadow":
            keys = {"type", "actor_id", "enabled"}
            step = _only(raw_step, keys, keys)
            steps.append(ActorShadowStep(step["actor_id"], step["enabled"]))
        elif kind == "actor_elevation":
            fields = {"type", "actor_id", "height"}
            step = _only(raw_step, fields, fields)
            steps.append(ActorElevationStep(step["actor_id"], step["height"]))
        elif kind == "actor_movement_animation":
            fields = {"type", "actor_id", "animation", "role"}
            step = _only(raw_step, fields, fields)
            steps.append(ActorMovementAnimationStep(step["actor_id"], step["animation"], step["role"]))
        elif kind == "actor_walk_pace":
            fields = {"type", "actor_id", "x", "y"}
            step = _only(raw_step, fields, fields)
            steps.append(ActorWalkPaceStep(step["actor_id"], step["x"], step["y"]))
        elif kind == "actor_animation_cadence":
            fields = {"type", "actor_id", "ticks"}
            step = _only(raw_step, fields, fields)
            steps.append(ActorAnimationCadenceStep(step["actor_id"], step["ticks"]))
        elif kind == "actor_scale":
            fields = {"type", "actor_id", "scale"}
            step = _only(raw_step, fields, fields)
            steps.append(ActorScaleStep(step["actor_id"], step["scale"]))
        elif kind == "actor_palette":
            fields = {"type", "actor_id", "slot", "color"}
            step = _only(raw_step, fields, fields)
            steps.append(ActorPaletteStep(step["actor_id"], step["slot"], step["color"]))
        elif kind == "actor_talk_color":
            step = _only(raw_step, {"type", "actor_id", "color"}, {"type", "actor_id", "color"})
            steps.append(ActorTalkColorStep(step["actor_id"], step["color"]))
        elif kind == "actor_talk_position":
            step = _only(raw_step, {"type", "actor_id", "x", "y"}, {"type", "actor_id", "x", "y"})
            steps.append(ActorTalkPositionStep(step["actor_id"], step["x"], step["y"]))
        elif kind == "face_actor":
            step = _only(raw_step, {"type", "actor_id", "direction"},
                         {"type", "actor_id", "direction"})
            steps.append(FaceActorStep(step["actor_id"], step["direction"]))
        elif kind == "actor_costume_change":
            step = _only(raw_step, {"type", "actor_id", "costume"}, {"type", "actor_id", "costume"})
            steps.append(ActorCostumeStep(step["actor_id"], step["costume"]))
        elif kind == "preload_costume":
            step = _only(raw_step, {"type", "costume"}, {"type", "costume"})
            steps.append(CostumePreloadStep(step["costume"]))
        elif kind == "costume_protection":
            fields = {"type", "costume", "operation"}
            step = _only(raw_step, fields, fields)
            steps.append(CostumeProtectionStep(step["costume"], step["operation"]))
        elif kind == "costume_eviction_hint":
            step = _only(raw_step, {"type", "costume"}, {"type", "costume"})
            steps.append(CostumeEvictionHintStep(step["costume"]))
        elif kind == "pickup_object":
            step = _only(raw_step, {"type", "hotspot_id"}, {"type", "hotspot_id"})
            steps.append(PickupObjectStep(step["hotspot_id"]))
        elif kind == "inventory_handoff":
            fields = {"type", "hotspot_id", "actor_id", "to_actor"}
            step = _only(raw_step, fields, fields)
            steps.append(InventoryHandoffStep(step["hotspot_id"], step["actor_id"], step["to_actor"]))
        elif kind == "combine_inventory":
            step = _only(raw_step, {"type", "result_id"}, {"type", "result_id"})
            steps.append(CombineInventoryStep(step["result_id"]))
        elif kind == "change_room":
            step = _only(raw_step, {"type", "room"}, {"type", "room"})
            steps.append(ChangeRoomStep(step["room"]))
        elif kind == "remap_shared_room_route":
            fields = {"type", "route_id", "room"}
            step = _only(raw_step, fields, fields)
            steps.append(RemapSharedRoomRouteStep(step["route_id"], step["room"]))
        elif kind == "preload_room":
            step = _only(raw_step, {"type", "room"}, {"type", "room"})
            steps.append(RoomPreloadStep(step["room"]))
        elif kind == "room_protection":
            step = _only(raw_step, {"type", "room", "operation"}, {"type", "room", "operation"})
            steps.append(RoomProtectionStep(step["room"], step["operation"]))
        elif kind == "room_eviction_hint":
            step = _only(raw_step, {"type", "room"}, {"type", "room"})
            steps.append(RoomEvictionHintStep(step["room"]))
        elif kind == "end_game":
            _only(raw_step, {"type"}, {"type"})
            steps.append(EndGameStep())
        elif kind in ("pause_game", "restart_game"):
            _only(raw_step, {"type"}, {"type"})
            steps.append(PauseGameStep() if kind == "pause_game" else RestartGameStep())
        elif kind == "authored_player_command":
            keys = {"type", "verb", "target"}
            step = _only(raw_step, keys, keys)
            steps.append(AuthoredPlayerCommand(step["verb"], step["target"]))
        elif kind in ("wait_for_active_message", "stop_active_message"):
            _only(raw_step, {"type"}, {"type"})
            steps.append(WaitForActiveMessage() if kind == "wait_for_active_message" else StopActiveMessage())
        elif kind == "queued_game_action":
            step = _only(raw_step, {"type", "operation"}, {"type", "operation"})
            steps.append(QueuedGameActionStep(step["operation"]))
        elif kind == "gameplay_control":
            keys = {"type", "operation"}
            step = _only(raw_step, keys, keys)
            steps.append(GameplayControlStep(step["operation"]))
        elif kind == "scripted_checkpoint":
            keys = {"type", "operation", "slot"}
            step = _only(raw_step, keys, keys)
            steps.append(ScriptedCheckpointStep(step["operation"], step["slot"]))
        elif kind == "text_charset_colors":
            keys = {"type", "palette_indices"}
            step = _only(raw_step, keys, keys)
            if not isinstance(step["palette_indices"], list):
                raise ValueError("Die Schriftfarbzuordnung muss 16 Raumfarbnummern enthalten.")
            steps.append(TextCharsetColorsStep(tuple(step["palette_indices"])))
        elif kind == "text_charset":
            step = _only(raw_step, {"type", "choice", "operation"}, {"type", "choice"})
            steps.append(TextCharsetStep(step["choice"], step.get("operation", "select")))
        elif kind == "draw_screen_rectangle":
            keys = {"type", "first", "second", "palette_index"}
            step = _only(raw_step, keys, keys)
            first, second = step["first"], step["second"]
            if not isinstance(first, list) or not isinstance(second, list):
                raise ValueError("Für beide Bildecken je eine X-/Y-Koordinate eingeben.")
            steps.append(DrawScreenRectangleStep(tuple(first), tuple(second), step["palette_index"]))
        elif kind == "playfield_cursor":
            keys = {"type", "first", "second", "hotspot", "transparent"}
            step = _only(raw_step, keys, keys)
            points = step["first"], step["second"], step["hotspot"]
            if any(not isinstance(point, list) for point in points):
                raise ValueError("Für Bildausschnitt und Klickpunkt je zwei Koordinaten eingeben.")
            steps.append(PlayfieldCursorStep(*(tuple(point) for point in points), step["transparent"]))
        elif kind == "object_image_cursor":
            keys = {"type", "object_id", "x", "y", "transparent"}
            step = _only(raw_step, keys, keys)
            steps.append(ObjectImageCursorStep(step["object_id"], step["x"], step["y"], step["transparent"]))
        elif kind == "restore_project_cursor":
            _only(raw_step, {"type"}, {"type"})
            steps.append(RestoreProjectCursorStep())
        elif kind == "screen_overlay":
            keys = {"type", "label", "x", "y", "seconds", "width", "height", "rgba"}
            step = _only(raw_step, keys, keys)
            fields = {key: value for key, value in step.items() if key != "type"}
            fields["rgba"] = _decode_pixels(fields["rgba"])
            steps.append(ScreenOverlayStep(**fields))
        elif kind == "screen_fade":
            step = _only(raw_step, {"type", "direction", "effect"},
                         {"type", "direction", "effect"})
            steps.append(ScreenFadeStep(step["direction"], step["effect"]))
        elif kind == "screen_transition":
            step = _only(raw_step, {"type", "incoming", "outgoing"}, {"type", "incoming", "outgoing"})
            steps.append(ScreenTransitionStep(step["incoming"], step["outgoing"]))
        elif kind == "screen_shake":
            step = _only(raw_step, {"type", "operation"}, {"type", "operation"})
            steps.append(ScreenShakeStep(step["operation"]))
        elif kind == "room_color":
            keys = {"type", "index", "red", "green", "blue"}
            step = _only(raw_step, keys, keys)
            steps.append(RoomColor(step["index"], step["red"], step["green"], step["blue"]))
        elif kind == "room_light":
            keys = {"type", "first", "last", "red", "green", "blue"}
            step = _only(raw_step, keys, keys)
            steps.append(RoomLight(step["first"], step["last"], step["red"], step["green"], step["blue"]))
        elif kind == "room_shadow":
            keys = {"type", "first_color", "last_color", "red", "green", "blue", "source_window"}
            step = _only(raw_step, keys, keys - {"source_window"})
            window = step.get("source_window")
            if window is not None and not isinstance(window, list):
                raise ValueError("Der Schatten-Quellbereich braucht zwei Palettenplätze.")
            steps.append(RoomShadowStep(step["red"], step["green"], step["blue"],
                                        step["first_color"], step["last_color"],
                                        tuple(window) if window is not None else None))
        elif kind == "room_palette_transfer":
            keys = {"type", "operation", "source", "target"}
            step = _only(raw_step, keys, keys)
            steps.append(RoomPaletteTransfer(step["operation"], step["source"], step["target"]))
        elif kind == "room_cycle_speed":
            keys = {"type", "name", "speed"}
            step = _only(raw_step, keys, keys)
            steps.append(RoomCycleSpeed(step["name"], step["speed"]))
        elif kind == "room_palette_switch":
            step = _only(raw_step, {"type", "name"}, {"type", "name"})
            steps.append(RoomPaletteSwitch(step["name"]))
        elif kind == "room_palette_transition":
            keys = {"type", "name", "first", "last", "frames"}
            step = _only(raw_step, keys, keys)
            steps.append(RoomPaletteTransition(step["name"], step["first"], step["last"], step["frames"]))
        elif kind == "music_cue":
            step = _only(raw_step, {"type", "operation", "music_id"}, {"type", "operation"})
            steps.append(MusicCueStep(step["operation"], step.get("music_id")))
        elif kind == "music_level":
            step = _only(raw_step, {"type", "percent", "centiseconds", "music_id"}, {"type", "percent", "centiseconds"})
            steps.append(MusicLevelStep(step["percent"], step["centiseconds"], step.get("music_id")))
        elif kind == "music_loop":
            step = _only(raw_step, {"type", "repetitions", "first_beat", "after_beat"},
                         {"type", "repetitions", "first_beat", "after_beat"})
            steps.append(MusicLoopStep(step["repetitions"], step["first_beat"], step["after_beat"]))
        elif kind == "clear_music_loop":
            _only(raw_step, {"type"}, {"type"})
            steps.append(ClearMusicLoopStep())
        elif kind == "music_position":
            step = _only(raw_step, {"type", "operation", "beat", "music_id"}, {"type", "operation", "beat"})
            steps.append(MusicPositionStep(step["operation"], step["beat"], step.get("music_id")))
        elif kind == "sound_effect":
            step = _only(raw_step, {"type", "sound_id", "operation"},
                         {"type", "sound_id", "operation"})
            steps.append(SoundEffectStep(step["sound_id"], step["operation"]))
        elif kind == "room_cue":
            fields = {"type", "cue_id", "operation"}
            step = _only(raw_step, fields | {"timeout_seconds", "argument_bindings", "result_target", "await_result"}, fields)
            bindings = step.get("argument_bindings", [])
            if not isinstance(bindings, list) or any(not isinstance(row, list) for row in bindings):
                raise ValueError("Startwerte müssen als Liste von Eingaben gespeichert sein.")
            steps.append(RoomCueStep(step["cue_id"], step["operation"], step.get("timeout_seconds"),
                                     tuple(tuple(row) for row in bindings), step.get("result_target"),
                                     step.get("await_result", False)))
        elif kind == "verb_snapshot":
            keys = {"type", "operation", "verbs", "bank"}
            step = _only(raw_step, keys, keys)
            if not isinstance(step["verbs"], list):
                raise ValueError("Menüsatz-Spielaktionen müssen als Liste vorliegen.")
            steps.append(VerbSnapshotStep(step["operation"], tuple(step["verbs"]), step["bank"]))
        elif kind == "room_action_image":
            keys = {"type", "verb", "object_id"}
            step = _only(raw_step, keys, keys)
            steps.append(RoomActionImageStep(step["verb"], step["object_id"]))
        elif kind == "action_bar_position":
            step = _only(raw_step, {"type", "operation", "verb", "x", "y"}, {"type", "operation", "verb"})
            steps.append(ActionBarPositionStep(step["operation"], step["verb"], step.get("x"), step.get("y")))
        elif kind == "action_bar_slot":
            keys = {"type", "operation", "verb"}
            step = _only(raw_step, keys, keys)
            steps.append(ActionBarSlotStep(step["operation"], step["verb"]))
        elif kind == "verb_presentation":
            step = _only(raw_step, {"type", "verb", "label", "key", "availability", "background_index"},
                         {"type", "verb"})
            steps.append(VerbPresentationStep(step["verb"], step.get("label"), step.get("key"),
                                              step.get("availability"), step.get("background_index")))
        elif kind == "room_notice":
            step = _only(raw_step, {"type", "text", "x", "y", "presentation", "alignment", "clip_right", "value_name", "suffix", "imprint", "color_index", "response_name", "caption_name", "parts"},
                         {"type", "text"})
            raw_parts = step.get("parts", [])
            if not isinstance(raw_parts, list):
                raise ValueError("Die Raummeldung braucht eine Liste von Meldungsbausteinen.")
            parts = tuple(NoticePart(**_only(item, {"kind", "value"}, {"kind", "value"})) for item in raw_parts)
            steps.append(RoomNoticeStep(step["text"], step.get("x"), step.get("y"),
                                        step.get("presentation", "notice"), step.get("alignment"),
                                        step.get("clip_right"), step.get("value_name"), step.get("suffix", ""),
                                        step.get("imprint", True), step.get("color_index"), step.get("response_name"),
                                        step.get("caption_name"), parts))
        elif kind == "voice_line":
            step = _only(raw_step, {"type", "sound_id", "text", "actor_id", "variants", "native_mouth_ticks", "thought", "placement"},
                         {"type", "sound_id", "text"})
            raw_variants = step.get("variants", [])
            if not isinstance(raw_variants, list):
                raise ValueError("Voice variants must be a list")
            variants = []
            for raw_variant in raw_variants:
                variant_item = _only(raw_variant, {"language", "sound_id", "text", "native_mouth_ticks"},
                                     {"language", "sound_id", "text"})
                variants.append(VoiceVariant(variant_item["language"], variant_item["sound_id"],
                                             variant_item["text"],
                                             _parse_voice_ticks(variant_item.get("native_mouth_ticks"))))
            placement = None
            if "placement" in step:
                fields = {"x", "y", "alignment"}
                placement = SpeechPlacement(**_only(step["placement"], fields | {"clip_right"}, fields))
            steps.append(VoiceLineStep(step["sound_id"], step["text"], step.get("actor_id"), tuple(variants),
                                       _parse_voice_ticks(step.get("native_mouth_ticks")), step.get("thought", False), placement))
        else:
            raise ValueError("Unsupported interaction sequence step type")
    return tuple(steps)


def parse_document(source: str) -> GameDocument:
    """Reject unknown fields and invalid references before exporting anything."""
    try:
        root = json.loads(source)
    except json.JSONDecodeError as error:
        raise ValueError("Invalid project JSON") from error
    data = _only(root, {"format_version", "id", "rooms", "costumes", "actors", "animation_rules", "animation_input_rules", "animation_triggers", "interaction_sequences", "music_assets", "sound_assets", "default_voice_language", "dialogue_voice_cues", "dialogue_animation_cues", "speaking_sequence_templates", "ego_costume", "custom_charset", "alternate_charset", "device_sound_assets", "room_cues", "inventory_layout", "state_lists", "state_grids", "cursor_appearance", "verb_icons", "custom_verbs", "shared_room_routes", "cursor_action_order", "starting_inventory", "starting_inventory_owners", "object_classes", "named_calculations", "checkpoint_music_modes", "music_groups", "classic_action_labels", "classic_presentation"},
                 {"format_version", "id", "rooms"})
    if type(data["format_version"]) is not int or data["format_version"] != 1:
        raise ValueError("Unsupported project format version")
    if not isinstance(data["rooms"], list):
        raise ValueError("Rooms must be a list")
    validate_project_room_count(len(data["rooms"]))
    raw_costumes = data.get("costumes", [])
    if not isinstance(raw_costumes, list):
        raise ValueError("Costumes must be a list")
    costumes = []
    for raw_costume in raw_costumes:
        costume = _only(raw_costume, {"name", "palette", "palette_first", "palette_last",
                                     "frames", "animations", "layer_order", "mirror_west", "source_sheets"},
                        {"name", "palette", "frames", "animations"})
        if not isinstance(costume["frames"], list) or not isinstance(costume["animations"], list):
            raise ValueError("Costume frames and animations must be lists")
        frames = []
        for raw_frame in costume["frames"]:
            frame = _only(raw_frame, {"id", "width", "height", "pixels", "offset_x", "offset_y",
                                     "advance_x", "advance_y"},
                          {"id", "width", "height", "pixels"})
            frames.append(CostumeFrame(frame["id"], frame["width"], frame["height"],
                                      _decode_pixels(frame["pixels"]),
                                      frame.get("offset_x", 0), frame.get("offset_y", 0),
                                      frame.get("advance_x", 0), frame.get("advance_y", 0)))
        animations = []
        for raw_animation in costume["animations"]:
            animation = _only(raw_animation, {"name", "index", "directions"},
                              {"name", "directions"})
            if not isinstance(animation["directions"], list):
                raise ValueError("Costume directions must be a list")
            directions = []
            for raw_direction in animation["directions"]:
                direction = _only(raw_direction, {"direction", "commands", "loop", "layers"},
                                  {"direction", "commands"})
                layers = direction.get("layers", [])
                if not isinstance(direction["commands"], list) or not isinstance(layers, list):
                    raise ValueError("Costume commands and layers must be lists")
                tracks = []
                for item in layers:
                    track = _only(item, {"layer", "commands", "loop"}, {"layer", "commands"})
                    if not isinstance(track["commands"], list):
                        raise ValueError("Costume layer commands must be a list")
                    tracks.append(CostumeLayerTrack(track["layer"], tuple(track["commands"]), track.get("loop", True)))
                directions.append(CostumeDirection(direction["direction"], tuple(direction["commands"]),
                                                   direction.get("loop", True), tuple(tracks)))
            animations.append(CostumeAnimation(animation["name"], tuple(directions),
                                               animation.get("index")))
        layer_order = costume.get("layer_order", ["body"])
        if not isinstance(layer_order, list):
            raise ValueError("Costume layer order must be a list")
        source_sheets=costume.get("source_sheets",[])
        if not isinstance(source_sheets,list) or any(not isinstance(entry,list) for entry in source_sheets):
            raise ValueError("Ungültige Herkunft der Figurenbildbögen.")
        costumes.append(CostumeAsset(costume["name"], tuple(tuple(rgb) for rgb in costume["palette"]),
                                     tuple(frames), tuple(animations),
                                     costume.get("palette_first", 16), costume.get("palette_last", 47),
                                     tuple(layer_order), mirror_west=costume.get("mirror_west", False),
                                     source_sheets=tuple(tuple(entry) for entry in source_sheets)))
    raw_actors = data.get("actors", [])
    if not isinstance(raw_actors, list):
        raise ValueError("Actors must be a list")
    actors = []
    for raw_actor in raw_actors:
        actor = _only(raw_actor, {"id", "costume", "room", "x", "y", "direction", "display_name", "initial_animation", "initial_zclip", "reset_zclip_on_room_entry", "room_zclips", "restore_profile_on_entry", "talk_hotspot", "talk_cue", "walk_cue", "costume_sounds"},
                      {"id", "costume", "room", "x", "y"})
        room_zclips = actor.get("room_zclips", {})
        if not isinstance(room_zclips, dict):
            raise ValueError("Actor room Z-clips must be a room-to-plane mapping")
        raw_bindings = actor.get("costume_sounds", [])
        if not isinstance(raw_bindings, list):
            raise ValueError("Figurentöne müssen eine Liste von Tonplätzen sein.")
        bindings = tuple(CostumeSoundBinding(**_only(item, {"slot", "sound_id"}, {"slot", "sound_id"}))
                         for item in raw_bindings)
        actors.append(ActorAsset(actor["id"], actor["costume"], actor["room"],
                                 actor["x"], actor["y"], actor.get("direction", "S"),
                                 actor.get("display_name"), actor.get("initial_animation"),
                                 actor.get("initial_zclip", 0), actor.get("reset_zclip_on_room_entry", False),
                                 tuple(sorted(room_zclips.items())), actor.get("restore_profile_on_entry", False),
                                 actor.get("talk_hotspot"), actor.get("talk_cue"), actor.get("walk_cue"), bindings))
    raw_animation_rules = data.get("animation_rules", [])
    if not isinstance(raw_animation_rules, list):
        raise ValueError("Animation rules must be a list")
    animation_rules = []
    for raw_rule in raw_animation_rules:
        item = _only(raw_rule, {"condition", "effect"}, {"condition", "effect"})
        condition = _only(item["condition"], {"actor_id", "minimum_count"},
                          {"actor_id", "minimum_count"})
        effect = _only(item["effect"], {"room", "hotspot_id", "state"},
                       {"room", "hotspot_id", "state"})
        animation_rules.append(AnimationRule(ActorCountCondition(**condition),
                                             ObjectStateEffect(**effect)))
    raw_inputs = data.get("animation_input_rules", [])
    if not isinstance(raw_inputs, list):
        raise ValueError("Animation input rules must be a list")
    animation_inputs = []
    for raw_rule in raw_inputs:
        item = _only(raw_rule, {"actor_id", "room", "hotspot_id", "verb", "before_count", "on_time", "too_late"},
                     {"actor_id", "room", "hotspot_id", "verb", "before_count", "on_time", "too_late"})
        effects = []
        for key in ("on_time", "too_late"):
            effect = _only(item[key], {"room", "hotspot_id", "state"}, {"room", "hotspot_id", "state"})
            effects.append(ObjectStateEffect(**effect))
        animation_inputs.append(AnimationInputRule(item["actor_id"], item["room"],
                                                   item["hotspot_id"], item["verb"],
                                                   item["before_count"], *effects))
    raw_triggers = data.get("animation_triggers", [])
    if not isinstance(raw_triggers, list):
        raise ValueError("Animation triggers must be a list")
    animation_triggers = []
    for raw_trigger in raw_triggers:
        item = _only(raw_trigger, {"actor_id", "room", "hotspot_id", "verb", "animation"},
                     {"actor_id", "room", "hotspot_id", "verb", "animation"})
        animation_triggers.append(AnimationTrigger(**item))
    raw_sequences = data.get("interaction_sequences", [])
    if not isinstance(raw_sequences, list):
        raise ValueError("Interaction sequences must be a list")
    interaction_sequences = []
    for raw_sequence in raw_sequences:
        item = _only(raw_sequence, {"room", "hotspot_id", "verb", "steps",
                                    "condition_hotspot_id", "condition_state", "skippable", "condition_variable", "condition_operator", "condition_second_target",
                                    "condition_second_value", "condition_second_operator", "condition_join", "requires_inventory", "story_generated", "story_finale", "use_item_id", "condition_native", "additional_conditions", "condition_groups",
                                    "block_input", "hide_cursor", "pause_background", "playfield_bounds", "fallback_when_unmatched"},
                     {"room", "hotspot_id", "verb", "steps"})
        steps = _parse_steps(item["steps"])
        bounds = item.get("playfield_bounds")
        if bounds is not None and not isinstance(bounds, list):
            raise ValueError("Spielbereich muss als Paar von Pixelgrenzen vorliegen.")
        required = item.get("requires_inventory", [])
        if not isinstance(required, list) or any(not isinstance(ref, str) for ref in required):
            raise ValueError("Interaction inventory requirements must be a list of IDs")
        condition_native = None
        if "condition_native" in item:
            native = item["condition_native"]
            if isinstance(native, dict) and native.get("kind") == INVENTORY_COUNT:
                fields = {"kind", "operator", "value"}
                comparison = _only(native, fields | {"owner"}, fields)
                condition_native = InventoryCountPredicate(comparison["operator"], comparison["value"],
                                                           comparison.get("owner"))
            elif isinstance(native, dict) and native.get("kind") == INVENTORY_POSITION:
                fields = {"kind", "subject", "operator", "value"}
                condition = _only(native, fields | {"owner"}, fields)
                condition_native = InventoryPositionPredicate(condition["subject"], condition["operator"],
                                                              condition["value"], condition.get("owner"))
            elif (isinstance(native, dict) and isinstance(native.get("kind"), str)
                  and native["kind"] in ROOM_POSITION):
                fields = {"kind", "subject", "operator", "value"}
                condition_native = RoomPositionPredicate(**_only(native, fields, fields))
            elif isinstance(native, dict) and native.get("kind") in (ACTOR_LAYER, ACTOR_ELEVATION, ACTOR_SCALE_X):
                fields = {"kind", "subject", "operator", "value"}
                comparison = _only(native, fields, fields)
                predicate = {ACTOR_LAYER: ActorLayerPredicate, ACTOR_ELEVATION: ActorElevationPredicate,
                             ACTOR_SCALE_X: ActorCurrentScalePredicate}[comparison["kind"]]
                condition_native = predicate(comparison["subject"], comparison["operator"], comparison["value"])
            elif isinstance(native, dict) and native.get("kind") == DISTANCE_KIND:
                endpoint = "target_point" if native.get("target_kind") == "point" else "target_id"
                fields = {"kind", "subject", "target_kind", endpoint, "operator", "value"}
                selection = _only(native, fields | {"subject_kind"}, fields)
                value = selection[endpoint]
                if endpoint == "target_point" and not isinstance(value, list):
                    raise ValueError("Ein Raumpunkt benötigt zwei Koordinaten.")
                right = (DistanceEndpoint("point", point=tuple(value)) if endpoint == "target_point"
                         else DistanceEndpoint(selection["target_kind"], value))
                left = DistanceEndpoint(selection.get("subject_kind", "actor"), selection["subject"])
                condition_native = DistancePredicate(left, right, selection["operator"], selection["value"])
            elif isinstance(native, dict) and native.get("kind") == ACTOR_ANIMATION_COUNT:
                fields = {"kind", "subject", "operator", "value"}
                comparison = _only(native, fields, fields)
                condition_native = ActorAnimationCountPredicate(
                    comparison["subject"], comparison["operator"], comparison["value"])
            elif isinstance(native, dict) and native.get("kind") == OBJECT_CLASS:
                fields = {"kind", "subject", "class_id", "want"}
                selected = _only(native, fields, fields)
                condition_native = ObjectClassPredicate(selected["subject"], selected["class_id"], selected["want"])
            elif isinstance(native, dict) and native.get("kind") == ACTOR_FACING:
                fields = {"kind", "subject", "direction"}
                facing = _only(native, fields, fields)
                condition_native = ActorFacingPredicate(facing["subject"], facing["direction"])
            elif isinstance(native, dict) and native.get("kind") == ACTOR_CURRENT_ANIMATION:
                fields = {"kind", "subject", "costume", "animation", "want"}
                selection = _only(native, fields, fields)
                condition_native = ActorCurrentAnimationPredicate(
                    selection["subject"], selection["costume"], selection["animation"], selection["want"])
            elif isinstance(native, dict) and native.get("kind") == ACTOR_COSTUME:
                selected = _only(native, {"kind", "subject", "costume", "want"},
                                 {"kind", "subject", "costume", "want"})
                condition_native = ActorCostumePredicate(
                    selected["subject"], selected["costume"], selected["want"])
            else:
                fields = {"kind", "subject", "want"}
                condition_native = NativePredicate(**_only(native, fields | {"box_index", "owner", "target_room"}, fields))
        clauses = item.get("additional_conditions", [])
        if not isinstance(clauses, list) or any(not isinstance(row, list) or len(row) != 4 for row in clauses):
            raise ValueError("Additional conditions require a list of comparisons")
        groups = condition_group_spans(item.get("condition_groups", []),
            int(any(item.get(key) is not None for key in ("condition_hotspot_id", "condition_variable", "condition_native")))
            + int(item.get("condition_second_target") is not None) + len(clauses))
        def comparison_operand(operator, value):
            return membership_values(value) if operator == "one_of" else value

        interaction_sequences.append(InteractionSequence(item["room"], item["hotspot_id"],
                                                         item["verb"], tuple(steps),
                                                         item.get("condition_hotspot_id"),
                                                         comparison_operand(item.get("condition_operator"), item.get("condition_state")),
                                                         item.get("skippable", False),
                                                         item.get("condition_variable"),
                                                         item.get("condition_operator", "=="),
                                                         item.get("condition_second_target"),
                                                         comparison_operand(item.get("condition_second_operator"), item.get("condition_second_value")),
                                                         item.get("condition_second_operator", "=="),
                                                         item.get("condition_join", "and"), tuple(required),
                                                         item.get("story_generated", False),
                                                         item.get("use_item_id"), condition_native,
                                                         tuple((join, target, operator, comparison_operand(operator, value))
                                                               for join, target, operator, value in clauses),
                                                         block_input=item.get("block_input", False),
                                                         hide_cursor=item.get("hide_cursor", False),
                                                         pause_background=item.get("pause_background", False),
                                                         playfield_bounds=tuple(bounds) if bounds is not None else None,
                                                         condition_groups=groups,
                                                         fallback_when_unmatched=item.get("fallback_when_unmatched", False),
                                                         story_finale=item.get("story_finale", False)))
    rooms = []
    for raw in data["rooms"]:
        room = _only(raw, {"name", "geometry", "pixels", "palette", "hotspots", "use_rules", "combine_rules", "palette_cycles", "palette_sets", "music_id", "talk_rules", "zplanes", "walkboxes", "box_routes", "box_matrix_bytes", "native_boxedit", "scale_slots", "scale_curves", "camera_cues",
                           "demo_walk_to_x", "demo_walk_to_y", "ego_start_x", "ego_start_y", "goal_text", "authored_background", "room_trns_index", "story_subtitles", "music_start_on_entry"},
                     {"name", "geometry", "pixels", "palette", "hotspots", "use_rules",
                      "demo_walk_to_x", "goal_text"})
        g = _only(room["geometry"], {"width", "height", "viewport_width", "viewport_height"},
                  {"width", "height", "viewport_width", "viewport_height"})
        if any(type(value) is not int for value in g.values()):
            raise ValueError("Room geometry must use integers")
        if not isinstance(room["hotspots"], list) or not isinstance(room["use_rules"], list):
            raise ValueError("Hotspots and rules must be lists")
        raw_planes = room.get("zplanes", [])
        if not isinstance(raw_planes, list) or len(raw_planes) > 9:
            raise ValueError("Invalid room Z-plane list")
        planes = []
        for raw_plane in raw_planes:
            plane = _only(raw_plane, {"index", "pixels"}, {"index", "pixels"})
            if type(plane["index"]) is not int:
                raise ValueError("Z-plane index must be an integer")
            planes.append(ZPlane(plane["index"], _decode_pixels(plane["pixels"])))
        raw_boxes = room.get("walkboxes", [])
        if not isinstance(raw_boxes, list) or len(raw_boxes) > 254:
            raise ValueError("Invalid room walkbox list")
        boxes = []
        for raw_box in raw_boxes:
            box = _only(raw_box, {"corners", "mask", "flags", "scale", "scale_slot", "name_bytes"},
                        {"corners", "mask", "flags", "scale"})
            if not isinstance(box["corners"], list) or any(
                not isinstance(point, list) or len(point) != 2 for point in box["corners"]
            ):
                raise ValueError("Walkbox corners must be coordinate lists")
            boxes.append(Walkbox(tuple(tuple(point) for point in box["corners"]),
                                 box["mask"], box["flags"], box["scale"], box.get("scale_slot"),
                                 _decode_pixels(box["name_bytes"]) if "name_bytes" in box else b""))
        raw_routes = room.get("box_routes", [])
        if not isinstance(raw_routes, list) or any(not isinstance(row, list) for row in raw_routes):
            raise ValueError("Invalid walkbox route matrix")
        routes = tuple(tuple(row) for row in raw_routes)
        scale = room.get("scale_slots")
        if scale is not None:
            scale = _decode_pixels(scale)
        raw_curves = room.get("scale_curves", [])
        if not isinstance(raw_curves, list) or len(raw_curves) > 4:
            raise ValueError("Invalid SCAL curve list")
        curves = []
        for item in raw_curves:
            curve = _only(item, {"slot", "scale1", "y1", "scale2", "y2"},
                          {"slot", "scale1", "y1", "scale2", "y2"})
            curves.append(ScaleCurve(**curve))
        raw_camera = room.get("camera_cues", [])
        if not isinstance(raw_camera, list):
            raise ValueError("Camera cues must be a list")
        camera_cues = []
        for item in raw_camera:
            cue = _only(item, {"operation", "x", "ticks"}, {"operation"})
            camera_cues.append(CameraCue(cue["operation"], cue.get("x"), cue.get("ticks")))
        raw_combinations = room.get("combine_rules", [])
        if not isinstance(raw_combinations, list):
            raise ValueError("Invalid combine rules")
        combinations = []
        raw_talk_rules = room.get("talk_rules", [])
        if not isinstance(raw_talk_rules, list):
            raise ValueError("Invalid dialogue rules")
        talk_rules = []
        for raw_talk in raw_talk_rules:
            talk = _only(raw_talk, {"speaker_id", "opening_lines", "choices", "stages", "actor_lines", "actor_directions", "legacy_opening_keys", "direct_selection"},
                         {"speaker_id", "opening_lines", "choices"})
            if (not isinstance(talk["speaker_id"], str)
                    or not isinstance(talk["opening_lines"], list)
                    or not all(isinstance(x, str) for x in talk["opening_lines"])
                    or not isinstance(talk["choices"], list)):
                raise ValueError("Invalid dialogue rule content")
            choices = []
            for raw_choice in talk["choices"]:
                choice = _only(raw_choice, {"object_id", "caption", "reply_lines", "next_stage_id", "requires_inventory"},
                               {"object_id", "caption", "reply_lines"})
                if (not isinstance(choice["object_id"], str) or not isinstance(choice["caption"], str)
                        or not isinstance(choice["reply_lines"], list)
                        or not all(isinstance(x, str) for x in choice["reply_lines"])):
                    raise ValueError("Invalid dialogue choice content")
                required = choice.get("requires_inventory", [])
                if not isinstance(required, list):
                    raise ValueError("Invalid dialogue inventory requirements")
                choices.append(TalkChoice(choice["object_id"], choice["caption"],
                                          tuple(choice["reply_lines"]), choice.get("next_stage_id"), tuple(required)))
            raw_stages = talk.get("stages", [])
            if not isinstance(raw_stages, list):
                raise ValueError("Invalid dialogue stages")
            stages = []
            from .scumm_assets import TalkStage
            for raw_stage in raw_stages:
                stage = _only(raw_stage, {"id", "opening_lines", "choices"},
                              {"id", "opening_lines", "choices"})
                if not isinstance(stage["opening_lines"], list) or not isinstance(stage["choices"], list):
                    raise ValueError("Invalid dialogue stage lines or choices")
                stage_choices = []
                for raw_choice in stage["choices"]:
                    choice = _only(raw_choice, {"object_id", "caption", "reply_lines", "next_stage_id", "requires_inventory"},
                                   {"object_id", "caption", "reply_lines"})
                    if not isinstance(choice["reply_lines"], list):
                        raise ValueError("Invalid dialogue stage reply lines")
                    required = choice.get("requires_inventory", [])
                    if not isinstance(required, list):
                        raise ValueError("Invalid dialogue inventory requirements")
                    stage_choices.append(TalkChoice(choice["object_id"], choice["caption"],
                                                    tuple(choice["reply_lines"]),
                                                    choice.get("next_stage_id"), tuple(required)))
                stages.append(TalkStage(stage["id"], tuple(stage["opening_lines"]),
                                        tuple(stage_choices)))
            raw_actor_lines = talk.get("actor_lines", [])
            if not isinstance(raw_actor_lines, list):
                raise ValueError("Invalid dialogue Actor line bindings")
            actor_lines = []
            for raw_binding in raw_actor_lines:
                binding = _only(raw_binding, {"line_id", "actor_id"}, {"line_id", "actor_id"})
                if not isinstance(binding["line_id"], str) or not isinstance(binding["actor_id"], str):
                    raise ValueError("Invalid dialogue Actor line binding")
                actor_lines.append((binding["line_id"], binding["actor_id"]))
            raw_directions = talk.get("actor_directions", [])
            if not isinstance(raw_directions, list):
                raise ValueError("Invalid dialogue Actor direction bindings")
            directions = []
            for item in raw_directions:
                binding = _only(item, {"line_id", "direction"}, {"line_id", "direction"})
                if not isinstance(binding["line_id"], str) or not isinstance(binding["direction"], str):
                    raise ValueError("Invalid dialogue Actor direction binding")
                directions.append((binding["line_id"], binding["direction"]))
            talk_rules.append(TalkRule(talk["speaker_id"], tuple(talk["opening_lines"]),
                                       tuple(choices), tuple(stages), tuple(actor_lines),
                                       tuple(directions), talk.get("legacy_opening_keys", False),
                                       talk.get("direct_selection", False)))
        raw_cycles = room.get("palette_cycles", [])
        if not isinstance(raw_cycles, list) or len(raw_cycles) > 16:
            raise ValueError("Invalid palette cycles")
        cycles = []
        for raw_cycle in raw_cycles:
            cycle = _only(raw_cycle, {"name", "first", "last", "period_ticks", "reverse"},
                          {"name", "first", "last", "period_ticks", "reverse"})
            if not isinstance(cycle["name"], str) or type(cycle["reverse"]) is not bool:
                raise ValueError("Invalid palette cycle fields")
            cycles.append(PaletteCycle(**cycle))
        raw_sets = room.get("palette_sets", [])
        if not isinstance(raw_sets, list):
            raise ValueError("Ungültige Raum-Palettensätze.")
        palette_sets = []
        for raw_set in raw_sets:
            entry = _only(raw_set, {"name", "changes"}, {"name", "changes"})
            if not isinstance(entry["changes"], list):
                raise ValueError("Palettenänderungen brauchen eine Liste.")
            changes = []
            for item in entry["changes"]:
                change = _only(item, {"index", "rgb"}, {"index", "rgb"})
                if not isinstance(change["rgb"], list):
                    raise ValueError("Die Palettenfarbe braucht eine RGB-Liste.")
                changes.append((change["index"], tuple(change["rgb"])))
            palette_sets.append(RoomPaletteSet(entry["name"], tuple(changes)))
        for raw_rule in raw_combinations:
            rule = _only(raw_rule, {"first_id", "second_id", "result_id", "response"},
                         {"first_id", "second_id", "result_id", "response"})
            if any(not isinstance(v, str) for v in rule.values()):
                raise ValueError("Combination fields must be strings")
            combinations.append(CombineRule(**rule))
        hotspots = []
        for item in room["hotspots"]:
            h = _only(item, {"id", "label", "description", "x", "y", "width", "height", "pickup",
                             "sprite_pixels", "open_sprite_pixels", "exit_destination", "talk_lines",
                             "talk_actor_lines", "talk_face_directions", "talk_rewards", "object_zplane_pixels",
                             "open_object_zplane_pixels", "object_zplane2_pixels",
                             "open_object_zplane2_pixels", "object_zplane3_pixels",
                             "open_object_zplane3_pixels", "object_zplane4_pixels",
                             "open_object_zplane4_pixels", "third_sprite_pixels",
                             "third_object_zplane_pixels", "third_object_zplane2_pixels",
                             "third_object_zplane3_pixels", "third_object_zplane4_pixels", "authored_exit_position", "arrival_position", "authored_exit_connection", "authored_sprite", "return_of",
                             "authored_hotspot_position", "authored_image_bounds", "object_background_key", "indexed_sprite_states",
                             "parent_id", "parent_state", "arrival_object", "approach_direction", "shared_room_route",
                             "initial_object_classes", "extra_image_states", "initial_image_state", "image_walk_points", "pickup_text", "use_miss_text"},
                      {"id", "label", "description", "x", "y", "width", "height", "pickup",
                       "sprite_pixels", "open_sprite_pixels", "exit_destination"})
            if "arrival_position" in h and not isinstance(h["arrival_position"], list):
                raise ValueError("Arrival position must be a coordinate pair")
            if type(h["pickup"]) is not bool:
                raise ValueError("Pickup must be a Boolean")
            walk_points = h.get("image_walk_points", [])
            if not isinstance(walk_points, list) or any(not isinstance(point, list) for point in walk_points):
                raise ValueError("Ungültige Anlaufpunkte für Objektbilder.")
            raw_images = h.get("extra_image_states", [])
            if not isinstance(raw_images, list):
                raise ValueError("Additional object images must be a list")
            extra_images = []
            for image in raw_images:
                image = _only(image, {"pixels", "masks"}, {"pixels"})
                masks = image.get("masks", [])
                if not isinstance(masks, list):
                    raise ValueError("Object image masks must be a list")
                extra_images.append(ObjectImageState(_decode_pixels(image["pixels"]),
                                                     tuple(_decode_pixels(mask) for mask in masks)))
            initial_classes = h.get("initial_object_classes", [])
            if not isinstance(initial_classes, list):
                raise ValueError("Objekt-Starteigenschaften als Liste auswählen.")
            indexed_sprite_states = h.get("indexed_sprite_states", [])
            if not isinstance(indexed_sprite_states, list):
                raise ValueError("Exact indexed object states must be a list")
            talk_rewards = h.get("talk_rewards", [])
            if not isinstance(talk_rewards, list) or not all(isinstance(x, str) for x in talk_rewards):
                raise ValueError("Invalid talk reward item IDs")
            talk_lines = h.get("talk_lines", [])
            if not isinstance(talk_lines, list) or not all(isinstance(x, str) for x in talk_lines):
                raise ValueError("Invalid dialogue lines")
            talk_actor_lines = h.get("talk_actor_lines", [])
            if (not isinstance(talk_actor_lines, list)
                    or not all(isinstance(x, str) for x in talk_actor_lines)):
                raise ValueError("Invalid linear dialogue Actor bindings")
            talk_face_directions = h.get("talk_face_directions", [])
            if (not isinstance(talk_face_directions, list)
                    or any(direction is not None and not isinstance(direction, str)
                           for direction in talk_face_directions)):
                raise ValueError("Invalid linear dialogue facing cues")
            hotspots.append(RoomHotspot(
                h["id"], h["label"], h["description"], h["x"], h["y"], h["width"], h["height"],
                h["pickup"], _decode_pixels(h["sprite_pixels"]) if h["sprite_pixels"] is not None else None,
                _decode_pixels(h["open_sprite_pixels"]) if h["open_sprite_pixels"] is not None else None,
                h["exit_destination"], tuple(talk_lines), tuple(talk_actor_lines),
                tuple(talk_face_directions),
                _decode_pixels(h["object_zplane_pixels"]) if h.get("object_zplane_pixels") is not None else None,
                _decode_pixels(h["open_object_zplane_pixels"]) if h.get("open_object_zplane_pixels") is not None else None,
                _decode_pixels(h["object_zplane2_pixels"]) if h.get("object_zplane2_pixels") is not None else None,
                _decode_pixels(h["open_object_zplane2_pixels"]) if h.get("open_object_zplane2_pixels") is not None else None,
                 _decode_pixels(h["object_zplane3_pixels"]) if h.get("object_zplane3_pixels") is not None else None,
                _decode_pixels(h["open_object_zplane3_pixels"]) if h.get("open_object_zplane3_pixels") is not None else None,
                _decode_pixels(h["object_zplane4_pixels"]) if h.get("object_zplane4_pixels") is not None else None,
                _decode_pixels(h["open_object_zplane4_pixels"]) if h.get("open_object_zplane4_pixels") is not None else None,
                _decode_pixels(h["third_sprite_pixels"]) if h.get("third_sprite_pixels") is not None else None,
                _decode_pixels(h["third_object_zplane_pixels"]) if h.get("third_object_zplane_pixels") is not None else None,
                _decode_pixels(h["third_object_zplane2_pixels"]) if h.get("third_object_zplane2_pixels") is not None else None,
                _decode_pixels(h["third_object_zplane3_pixels"]) if h.get("third_object_zplane3_pixels") is not None else None,
                _decode_pixels(h["third_object_zplane4_pixels"]) if h.get("third_object_zplane4_pixels") is not None else None,
                h.get("authored_exit_position", False),
                tuple(h["arrival_position"]) if "arrival_position" in h else None,
                h.get("authored_exit_connection", False),
                tuple(talk_rewards),
                h.get("authored_sprite", False),
                h.get("return_of"),
                h.get("authored_hotspot_position", False),
                h.get("object_background_key"),
                tuple(indexed_sprite_states),
                h.get("parent_id"),
                h.get("parent_state"),
                h.get("arrival_object"),
                h.get("approach_direction"),
                h.get("shared_room_route"),
                tuple(initial_classes), tuple(extra_images), h.get("initial_image_state"),
                tuple(tuple(point) for point in walk_points), h.get("pickup_text"), h.get("use_miss_text"),
                h.get("authored_image_bounds", False),
            ))
        rules = []
        for item in room["use_rules"]:
            r = _only(item, {"item_id", "target_id", "response", "hide_target", "destination_room",
                             "open_target", "requires_inventory", "unlock_walkbox", "reversible_walkbox", "consume_item", "authored", "reward_items"},
                      {"item_id", "target_id", "response", "hide_target", "destination_room",
                       "open_target", "requires_inventory"})
            if type(r["hide_target"]) is not bool or type(r["open_target"]) is not bool:
                raise ValueError("Rule state actions must be Booleans")
            if not isinstance(r["requires_inventory"], list):
                raise ValueError("Invalid inventory requirements")
            if any(not isinstance(item_id, str) for item_id in r["requires_inventory"]):
                raise ValueError("Inventory requirement IDs must be strings")
            if "reversible_walkbox" in r and type(r["reversible_walkbox"]) is not bool:
                raise ValueError("Reversible walkbox flag must be boolean")
            if "consume_item" in r and type(r["consume_item"]) is not bool:
                raise ValueError("Use item consumption flag must be boolean")
            if "unlock_walkbox" in r and (type(r["unlock_walkbox"]) is not int or r["unlock_walkbox"] < 1):
                raise ValueError("Walkbox unlock must be a positive native box index")
            rewards = r.get("reward_items", [])
            if not isinstance(rewards, list) or not all(isinstance(item_id, str) for item_id in rewards):
                raise ValueError("Use reward IDs must be a list of strings")
            rules.append(UseRule(**{**r, "requires_inventory": tuple(r["requires_inventory"]),
                                    "reward_items": tuple(rewards)}))
        if not isinstance(room["palette"], list):
            raise ValueError("Palette must be a list")
        native_boxedit = None
        if "native_boxedit" in room:
            layout = _only(room["native_boxedit"], {"reserved_zero", "trailing_order"},
                           {"reserved_zero", "trailing_order"})
            order = layout["trailing_order"]
            if order not in (["BOXM", "SCAL"], ["SCAL", "BOXM"]):
                raise ValueError("Ungültige Reihenfolge der nativen Walkbox-Ressourcen")
            native_boxedit = NativeBoxeditLayout(_decode_pixels(layout["reserved_zero"]),
                                                 tuple(tag.encode("ascii") for tag in order))
        rooms.append(RoomAsset(
            room["name"], RoomGeometry(g["width"], g["height"], g["viewport_width"], g["viewport_height"]),
            _decode_pixels(room["pixels"]), tuple(tuple(rgb) for rgb in room["palette"]),
            tuple(hotspots), room["demo_walk_to_x"], tuple(rules), room["goal_text"], tuple(combinations),
            tuple(cycles),
            room.get("music_id"),
            tuple(talk_rules),
            tuple(planes), tuple(boxes), routes, scale, tuple(curves), room.get("demo_walk_to_y"), tuple(camera_cues),
            room.get("ego_start_x", 60), room.get("ego_start_y", 100),
            room.get("authored_background", False),
            _decode_pixels(room["box_matrix_bytes"]) if "box_matrix_bytes" in room else None,
            native_boxedit,
            tuple(palette_sets), room.get("room_trns_index"),
            SpeechPlacement(**_only(room["story_subtitles"], {"x", "y", "alignment", "clip_right"},
                                    {"x", "y", "alignment"})) if "story_subtitles" in room else None,
            room.get("music_start_on_entry", True),
        ))
        if "box_matrix_bytes" in room and _room_matrix_bytes(rooms[-1]) is None:
            raise ValueError("Compressed BOXM bytes disagree with the saved room routes")
    raw_music = data.get("music_assets", [])
    if not isinstance(raw_music, list):
        raise ValueError("Music assets must be a list")
    music_assets = []
    for raw_asset in raw_music:
        asset = _only(raw_asset, {"id", "midi"}, {"id", "midi"})
        music_assets.append(MusicAsset(asset["id"], _decode_pixels(asset["midi"])))
    raw_sounds = data.get("sound_assets", [])
    if not isinstance(raw_sounds, list):
        raise ValueError("Sound assets must be a list")
    sound_assets = []
    for raw_asset in raw_sounds:
        asset = _only(raw_asset, {"id", "room", "voc"}, {"id", "room", "voc"})
        sound_assets.append(SoundAsset(asset["id"], asset["room"], _decode_pixels(asset["voc"])))
    raw_cues = data.get("dialogue_voice_cues", [])
    if not isinstance(raw_cues, list):
        raise ValueError("Invalid dialogue voice collection")
    voice_cues = []
    for raw_cue in raw_cues:
        item = _only(raw_cue, {"line_id", "source_text", "sound_id", "variants"},
                     {"line_id", "source_text", "sound_id"})
        variants = item.get("variants", [])
        if not isinstance(variants, list):
            raise ValueError("Invalid dialogue voice variants")
        parsed_variants = []
        for raw_variant in variants:
            variant = _only(raw_variant, {"language", "sound_id"}, {"language", "sound_id"})
            parsed_variants.append((variant["language"], variant["sound_id"]))
        voice_cues.append(DialogueVoiceCue(item["line_id"], item["source_text"],
                                          item["sound_id"], tuple(parsed_variants)))
    raw_animations = data.get("dialogue_animation_cues", [])
    if not isinstance(raw_animations, list):
        raise ValueError("Invalid dialogue animation collection")
    animation_cues = []
    for raw_cue in raw_animations:
        item = _only(raw_cue, {"line_id", "source_text", "animation", "reset_to_stand",
                               "start_delay_ticks", "minimum_animation_ticks",
                               "ending_animation", "ending_animation_ticks"},
                     {"line_id", "source_text", "animation"})
        animation_cues.append(DialogueAnimationCue(**item))
    raw_templates = data.get("speaking_sequence_templates", [])
    if not isinstance(raw_templates, list):
        raise ValueError("Invalid speaking sequence template collection")
    templates = []
    for raw_template in raw_templates:
        item = _only(raw_template, {"name", "costume", "frames"},
                     {"name", "costume", "frames"})
        if not isinstance(item["frames"], list):
            raise ValueError("Invalid speaking sequence template frames")
        templates.append(SpeakingSequenceTemplate(
            item["name"], item["costume"], tuple(item["frames"])))
    raw_device_sounds = data.get("device_sound_assets", [])
    if not isinstance(raw_device_sounds, list):
        raise ValueError("Device sound assets must be a list")
    device_sounds = tuple(decode_device_sound(asset) for asset in raw_device_sounds)
    raw_cues = data.get("room_cues", [])
    if not isinstance(raw_cues, list):
        raise ValueError("Raumabläufe müssen als Liste gespeichert sein.")
    room_cues = []
    for raw_cue in raw_cues:
        item = _only(raw_cue, {"id", "room", "label", "steps", "on_cancel", "start_on_entry", "scope", "start_on_game", "start_on_exit",
                               "continue_during_scene", "allow_parallel_starts", "handoff_to", "repetitions", "repeat_until_stopped",
                               "start_on_inventory_update", "save_load_trigger", "start_on_unhandled_action",
                               "scene_boundary_trigger", "unhandled_action_verb", "inventory_update_item", "zone_trigger", "result_value"},
                     {"id", "room", "label", "steps"})
        raw_zone = item.get("zone_trigger")
        zone = None if raw_zone is None else WalkZoneTrigger(**_only(raw_zone, {"edge", "box", "actor"}, {"edge", "box"}))
        room_cues.append(RoomCue(item["room"], item["id"], item["label"],
                                 _parse_steps(item["steps"]), _parse_steps(item.get("on_cancel", [])),
                                 item.get("start_on_entry", False), item.get("scope", "room"),
                                 item.get("start_on_game", False), item.get("start_on_exit", False),
                                 item.get("continue_during_scene", False), item.get("allow_parallel_starts", False),
                                 item.get("handoff_to"), item.get("repetitions", 1), item.get("repeat_until_stopped", False),
                                 item.get("start_on_inventory_update", False), item.get("save_load_trigger"),
                                 item.get("start_on_unhandled_action", False), item.get("scene_boundary_trigger"),
                                 item.get("unhandled_action_verb"), item.get("inventory_update_item"), zone, item.get("result_value")))
    raw_state_lists = data.get("state_lists", [])
    if not isinstance(raw_state_lists, list):
        raise ValueError("Wertelisten müssen als Liste gespeichert sein.")
    state_lists = []
    for raw_list in raw_state_lists:
        item = _only(raw_list, {"id", "label", "values", "byte_storage"}, {"id", "label", "values"})
        if not isinstance(item["values"], list):
            raise ValueError("Werte einer Werteliste müssen als Liste gespeichert sein.")
        state_lists.append(StateList(item["id"], item["label"], tuple(item["values"]), item.get("byte_storage", False)))
    def expression_from_json(value):
        if isinstance(value, list):
            return tuple(expression_from_json(item) for item in value)
        return value

    raw_checkpoint_modes = data.get("checkpoint_music_modes", [])
    if not isinstance(raw_checkpoint_modes, list):
        raise ValueError("Musikeinstellungen für Zwischenstände benötigen eine Liste.")
    checkpoint_modes = tuple((item["slot"], item["mode"])
                             for item in (_only(row, {"slot", "mode"}, {"slot", "mode"})
                                          for row in raw_checkpoint_modes))
    raw_calculations = data.get("named_calculations", [])
    if not isinstance(raw_calculations, list):
        raise ValueError("Berechnungen müssen als Liste gespeichert sein.")
    named_calculations = []
    for row in raw_calculations:
        keys = {"id", "label", "inputs", "expression"}
        item = _only(row, keys | {"zero_divisor_result"}, keys)
        if not isinstance(item["inputs"], list):
            raise ValueError("Eingaben einer Berechnung brauchen eine Liste.")
        named_calculations.append(NamedCalculation(item["id"], item["label"], tuple(item["inputs"]),
                                                  expression_from_json(item["expression"]),
                                                  item.get("zero_divisor_result")))
    raw_grids = data.get("state_grids", [])
    if not isinstance(raw_grids, list):
        raise ValueError("Wertetabellen müssen als Liste gespeichert sein.")
    state_grids = []
    for raw_grid in raw_grids:
        keys = {"id", "label", "values"}
        item = _only(raw_grid, keys | {"byte_storage"}, keys)
        if not isinstance(item["values"], list) or any(not isinstance(row, list) for row in item["values"]):
            raise ValueError("Eine Wertetabelle braucht Zeilen und Spalten.")
        state_grids.append(StateGrid(item["id"], item["label"], tuple(map(tuple, item["values"])), item.get("byte_storage", False)))
    cursor = None
    if "cursor_appearance" in data:
        fields = {"width", "height", "pixels", "x", "y", "transparent"}
        cursor_data = _only(data["cursor_appearance"], fields, fields)
        cursor = CursorAppearance(**{**cursor_data, "pixels": _decode_pixels(cursor_data["pixels"])})
    raw_icons = data.get("verb_icons", [])
    if not isinstance(raw_icons, list):
        raise ValueError("Spielverbsymbole müssen als Liste vorliegen.")
    icon_fields = {"verb", "item_id"}
    verb_icons = tuple(VerbIconBinding(**_only(icon, icon_fields, icon_fields)) for icon in raw_icons)
    raw_custom_verbs = data.get("custom_verbs", [])
    if not isinstance(raw_custom_verbs, list):
        raise ValueError("Eigene Spielaktionen müssen als Liste vorliegen.")
    verb_fields = {"id", "label", "x", "y"}
    custom_verbs = tuple(CustomVerb(**_only(verb, verb_fields | {"key", "centered", "catalog_key"}, verb_fields))
                         for verb in raw_custom_verbs)
    cursor_action_order = data.get("cursor_action_order", [])
    if not isinstance(cursor_action_order, list):
        raise ValueError("Zeiger-Spielaktionen brauchen eine geordnete Liste.")
    raw_routes = data.get("shared_room_routes", [])
    if not isinstance(raw_routes, list):
        raise ValueError("Gemeinsame Raumziele brauchen eine Liste.")
    route_keys = {"id", "label", "initial_room"}
    shared_room_routes = tuple(SharedRoomRoute(**_only(item, route_keys, route_keys)) for item in raw_routes)
    starting_inventory = data.get("starting_inventory", [])
    if not isinstance(starting_inventory, list):
        raise ValueError("Für das Startinventar eine Liste vorhandener Gegenstände wählen.")
    owners = data.get("starting_inventory_owners", {})
    if not isinstance(owners, dict):
        raise ValueError("Für das Startinventar Gegenstände ihren Figuren zuordnen.")
    raw_object_classes = data.get("object_classes", [])
    if not isinstance(raw_object_classes, list):
        raise ValueError("Benannte Objekteigenschaften müssen eine Liste sein.")
    class_fields = {"slot", "label"}
    object_classes = tuple(NamedObjectClass(**_only(item, class_fields, class_fields))
                           for item in raw_object_classes)
    raw_music_groups = data.get("music_groups", [])
    if not isinstance(raw_music_groups, list):
        raise ValueError("Benannte Musikgruppen müssen eine Liste sein.")
    music_groups = tuple(MusicGroup(**_only(item, class_fields, class_fields))
                         for item in raw_music_groups)
    raw_classic_labels = data.get("classic_action_labels", [])
    if not isinstance(raw_classic_labels, list) or any(not isinstance(item, list) for item in raw_classic_labels):
        raise ValueError("Ungültige klassische Spielaktionsbeschriftungen.")
    document = GameDocument(data["id"], tuple(rooms), tuple(costumes), tuple(actors),
                            tuple(animation_rules), tuple(animation_inputs), tuple(animation_triggers),
                            tuple(interaction_sequences), tuple(music_assets), tuple(sound_assets),
                            data.get("default_voice_language", "en"), tuple(voice_cues),
                            tuple(animation_cues), tuple(templates), data.get("ego_costume"),
                            decode_charset_assignment(data["custom_charset"]) if "custom_charset" in data else None,
                            device_sounds, tuple(room_cues),
                            inventory_layout(data.get("inventory_layout", DEFAULT_INVENTORY_LAYOUT)), tuple(state_lists), cursor,
                            verb_icons, custom_verbs, shared_room_routes, tuple(state_grids),
                            tuple(cursor_action_order), tuple(starting_inventory), tuple(sorted(owners.items())),
                            object_classes, tuple(named_calculations), checkpoint_modes,
                            decode_charset_assignment(data["alternate_charset"]) if "alternate_charset" in data else None,
                            music_groups, tuple(tuple(item) for item in raw_classic_labels),
                            decode_classic_presentation(data.get("classic_presentation")))
    _validate_document(document)
    return document


def canonical_json(document: GameDocument) -> str:
    return json.dumps(document_dict(document), sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n"


def export_document(document: GameDocument, directory: Path) -> None:
    """Generate identical files for identical inputs; never interpret code."""
    _validate_document(document)
    rooms, costumes = _align_costume_room_palettes(document)
    endings = tuple({"room_id": sequence.room, "hotspot_id": sequence.hotspot_id,
                     "verb": sequence.verb,
                     **({"use_item_id": sequence.use_item_id} if sequence.use_item_id is not None else {}),
                     **({"condition_hotspot_id": sequence.condition_hotspot_id}
                        if sequence.condition_hotspot_id is not None else {}),
                     **({"condition_variable": sequence.condition_variable}
                        if sequence.condition_variable is not None else {}),
                     **({"condition_native": native_predicate_dict(sequence.condition_native)}
                        if sequence.condition_native is not None else {}),
                     **({"condition_state": sequence.condition_state,
                         "condition_operator": sequence.condition_operator}
                        if sequence.condition_state is not None else {}),
                     **({"condition_second_target": sequence.condition_second_target,
                         "condition_second_value": sequence.condition_second_value,
                         "condition_second_operator": sequence.condition_second_operator,
                         "condition_join": sequence.condition_join}
                        if sequence.condition_second_target is not None else {}),
                     **({"additional_conditions": [list(row) for row in sequence.additional_conditions]}
                        if sequence.additional_conditions else {}),
                     **({"condition_groups": [list(group) for group in sequence.condition_groups]}
                        if sequence.condition_groups else {})}
                    for sequence in document.interaction_sequences
                    if isinstance(sequence.steps[-1], EndGameStep))
    write_game_sources(rooms, directory, endings=endings, shared_route_aliases=room_route_aliases(document.shared_room_routes),
                       verb_icon_ids=frozenset(binding.item_id for binding in document.verb_icons),
                       classic_presentation=document.classic_presentation)
    _, cue_assets = plan_queued_music(document.interaction_sequences, document.music_assets)
    for asset in document.music_assets:
        (directory / f"{asset.id}.mid").write_bytes(cue_assets.get(asset.id, asset.midi))
    for asset in document.sound_assets:
        (directory / f"{asset.id}.voc").write_bytes(asset.voc)
    for filename, payload in native_device_sound_files(document.device_sound_assets).items():
        (directory / filename).write_bytes(payload)
    for costume in costumes:
        write_costume_sources(costume, directory)



def actor_palette_export_sequences(document: GameDocument) -> tuple[InteractionSequence, ...]:
    """Resolve saved local COST indices using the same palette packing as export_document."""
    sequences = document.interaction_sequences
    if not any(isinstance(step, ActorPaletteStep) for sequence in sequences for step in sequence.steps):
        return sequences
    rooms, costumes = _align_costume_room_palettes(document)
    original_rooms = {room.name: room.palette for room in document.rooms}
    packed_rooms = {room.name: room.palette for room in rooms}
    original_costumes = {costume.name: costume for costume in document.costumes}
    packed_costumes = {costume.name: costume for costume in costumes}
    actors = {actor.id: actor.costume for actor in document.actors}

    def resolve(step, room):
        if not isinstance(step, ActorPaletteStep):
            return step
        name = actors[step.actor_id]
        native_slot, room_color = resolve_actor_palette_operands(
            step, original_costumes[name], packed_costumes[name], original_rooms[room], packed_rooms[room])
        return replace(step, slot=native_slot, color=None if room_color == 255 else room_color)

    return tuple(replace(sequence, steps=tuple(resolve(step, sequence.room) for step in sequence.steps))
                 for sequence in sequences)

def _align_costume_room_palettes(document: GameDocument) -> tuple[tuple[RoomAsset, ...], tuple[CostumeAsset, ...]]:
    """Give linked COSTs a shared 16..47 color map in the exported room resources.

    The room and Costume authoring data remain unchanged. ScummC COST palette
    entries are absolute *room* palette indices, not RGB entries of their own.
    """
    used_costumes = {actor.costume for actor in document.actors}
    # A wardrobe change may introduce an outfit no actor wears initially.
    # Its frame indices must still resolve to the authored RGB in the room.
    used_costumes.update(step.costume for sequence in document.interaction_sequences
                         for step in sequence.steps if isinstance(step, ActorCostumeStep))
    if document.ego_costume is not None:
        used_costumes.add(document.ego_costume)
    if not used_costumes:
        return document.rooms, document.costumes
    linked = [costume for costume in document.costumes if costume.name in used_costumes]
    if any(costume.palette_first != 16 or costume.palette_last != 47 for costume in linked):
        raise ValueError("Native Actor palette composition requires 16..47 COST slots")
    reserved = {step.color for sequence in document.interaction_sequences for step in sequence.steps
                if isinstance(step, ActorPaletteStep) and step.color is not None and 16 <= step.color <= 47}
    for room in document.rooms:
        reserved.update(value for value in room.pixels if 16 <= value <= 47)
        reserved.update(index for variant in room.palette_sets for index, _ in variant.changes
                        if 16 <= index <= 47)
        for hotspot in room.hotspots:
            for _, image in hotspot.image_states():
                reserved.update(value for value in image.pixels if 16 <= value <= 47)
    free = (slot for slot in range(17, 48) if slot not in reserved)
    global_colors: dict[tuple[int, int, int], int] = {}
    revised = []
    for costume in document.costumes:
        if costume.name not in used_costumes:
            revised.append(costume)
            continue
        mapping = {0: 0}
        for frame in costume.frames:
            for index in sorted(set(frame.pixels) - {0}):
                if index in mapping:
                    continue
                rgb = costume.palette[costume.palette_first + index]
                if rgb not in global_colors:
                    slot = next(free, None)
                    if slot is None:
                        from .scumm_costume_room_palette import pack_local_costumes
                        return pack_local_costumes(document)
                    global_colors[rgb] = slot
                mapping[index] = global_colors[rgb] - 16
        palette = list(costume.palette)
        for color, slot in global_colors.items():
            palette[slot] = color
        revised.append(replace(costume, palette=tuple(palette),
                               frames=tuple(replace(frame, pixels=bytes(mapping[p] for p in frame.pixels))
                                            for frame in costume.frames)))
    rooms = []
    for room in document.rooms:
        palette = list(room.palette)
        palette.extend([(0, 0, 0)] * max(0, 48 - len(palette)))
        for rgb, slot in global_colors.items():
            palette[slot] = rgb
        rooms.append(replace(room, palette=tuple(palette)))
    return tuple(rooms), tuple(revised)


def main() -> int:
    if len(sys.argv) != 3:
        print("Usage: python -m adventure_studio.scumm_project PROJECT.json OUTPUT_DIRECTORY")
        return 2
    source = Path(sys.argv[1]).read_text(encoding="utf-8")
    document = parse_document(source)
    export_document(document, Path(sys.argv[2]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
