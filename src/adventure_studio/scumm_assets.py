"""Deterministic 8-bit SCUMM source-asset preparation (not a linked game)."""

from __future__ import annotations

import hashlib
import json
import re
import struct
import sys
from dataclasses import dataclass, replace
from pathlib import Path

from .scumm_room_palette_sets import RoomPaletteSet, validate_room_palette_sets
from .palette_animation import PaletteCycle, validate_cycles
from .scumm_boxedit_compiler import NativeBoxeditLayout, native_boxedit_compiler_files
from .scumm_boxedit_io import BoxEditEntry, BoxEditResource, decode_box_routes, write_boxedit
from .scumm_direction import actor_facing_angle
from .scumm_speech_placement import SpeechPlacement, start_positioned_speech
from .scumm_room_routes import room_route_symbol
from .targets import RoomGeometry, validate_geometry, validate_project_room_count

# The pinned Road bootstrap uses 1 (Pickable) and 2 (Openable).
# The classic target reserves the remaining engine class IDs listed here.
AUTHORED_OBJECT_CLASS_SLOTS = frozenset(range(1, 33)) - {1, 2, 20, 21, 22, 29, 30, 31, 32}


def initial_object_class_symbols(rooms):
    occupied = {room.name for room in rooms} | {h.id for room in rooms for h in room.hotspots}
    slots = sorted({slot for room in rooms for h in room.hotspots for slot in h.initial_object_classes})
    result = {}
    for slot in slots:
        name = f"ASInitialClass{slot}"
        while name in occupied:
            name += "_"
        result[slot] = name
    return result

_IDENTIFIER = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")


# ScummC's pinned writer uses the byte ('0' + state) in the IM0x tag.
# From ten onward that is punctuation, not a classic ScummVM image tag.
MAX_OBJECT_IMAGE_STATE = 9


@dataclass(frozen=True)
class ObjectImageState:
    pixels: bytes
    masks: tuple[bytes, ...] = ()


OBJECT_APPROACH_DIRECTIONS = {"W": 0, "E": 1, "S": 2, "N": 3}


@dataclass(frozen=True)
class RoomHotspot:
    id: str
    label: str
    description: str
    x: int
    y: int
    width: int
    height: int
    pickup: bool = False
    sprite_pixels: bytes | None = None
    open_sprite_pixels: bytes | None = None
    exit_destination: str | None = None
    talk_lines: tuple[str, ...] = ()
    talk_actor_lines: tuple[str, ...] = ()
    talk_face_directions: tuple[str | None, ...] = ()
    object_zplane_pixels: bytes | None = None
    open_object_zplane_pixels: bytes | None = None
    object_zplane2_pixels: bytes | None = None  # IM01 ZP02; optional, ZP01 required
    open_object_zplane2_pixels: bytes | None = None  # IM02 ZP02; ZP01 required
    object_zplane3_pixels: bytes | None = None  # IM01 ZP03; ZP01+ZP02 required
    open_object_zplane3_pixels: bytes | None = None  # IM02 ZP03; ZP01+ZP02 required
    object_zplane4_pixels: bytes | None = None  # IM01 ZP04; ZP01+ZP02+ZP03 required
    open_object_zplane4_pixels: bytes | None = None  # IM02 ZP04; ZP01+ZP02+ZP03 required
    third_sprite_pixels: bytes | None = None  # IM03; IM01 and IM02 required
    third_object_zplane_pixels: bytes | None = None  # IM03 ZP01
    third_object_zplane2_pixels: bytes | None = None  # IM03 ZP02 requires ZP01
    third_object_zplane3_pixels: bytes | None = None  # IM03 ZP03 requires ZP01 and ZP02
    third_object_zplane4_pixels: bytes | None = None  # IM03 ZP04 requires ZP01 through ZP03

    authored_exit_position: bool = False
    arrival_position: tuple[int, int] | None = None
    authored_exit_connection: bool = False
    talk_rewards: tuple[str, ...] = ()  # hidden pickups granted once after dialogue or the selected reply
    authored_sprite: bool = False  # explicit IM01 override of Story-generated artwork
    return_of: str | None = None  # reciprocal Room::Object passage, traversed before return
    authored_hotspot_position: bool = False  # explicit native placement of a generated hotspot
    object_background_key: int | None = None  # ScummC replaces this index with the static room bitmap
    indexed_sprite_states: tuple[int, ...] = ()  # explicitly authored exact palette slots
    parent_id: str | None = None
    parent_state: int | None = None
    arrival_object: str | None = None  # hotspot ID in the existing destination room
    approach_direction: str | None = None
    shared_room_route: str | None = None
    initial_object_classes: tuple[int, ...] = ()
    extra_image_states: tuple[ObjectImageState, ...] = ()  # IM04 onward
    initial_image_state: int | None = None  # None preserves automatic starts
    image_walk_points: tuple[tuple[int, int, int], ...] = ()  # image, relative x, relative y

    pickup_text: str | None = None
    use_miss_text: str | None = None
    authored_image_bounds: bool = False  # explicitly authored complete visual footprint and native click area

    def image_walk_offset(self, number: int) -> tuple[int, int]:
        return next(((x, y) for state, x, y in self.image_walk_points if state == number), (0, 0))

    def image_state(self, number: int) -> ObjectImageState | None:
        if number in (1, 2, 3):
            prefix = ("", "open_", "third_")[number - 1]
            pixels = getattr(self, prefix + "sprite_pixels")
            if pixels is None:
                return None
            masks = tuple(mask for layer in ("", "2", "3", "4")
                          if (mask := getattr(self, f"{prefix}object_zplane{layer}_pixels")) is not None)
            return ObjectImageState(pixels, masks)
        return self.extra_image_states[number - 4] if 4 <= number < 4 + len(self.extra_image_states) else None

    def image_states(self):
        for number in range(1, 4 + len(self.extra_image_states)):
            image = self.image_state(number)
            if image is not None:
                yield number, image

    def with_image_state(self, number: int, image: ObjectImageState):
        if type(number) is not int or not 1 <= number <= MAX_OBJECT_IMAGE_STATE:
            raise ValueError(f"Bildzustand muss zwischen 1 und {MAX_OBJECT_IMAGE_STATE} liegen.")
        if number > 1 and self.image_state(number - 1) is None:
            raise ValueError(f"Zuerst Bildzustand {number - 1} hinzufügen.")
        if number <= 3:
            prefix = ("", "open_", "third_")[number - 1]
            fields = {prefix + "sprite_pixels": image.pixels}
            fields.update({f"{prefix}object_zplane{suffix}_pixels":
                           image.masks[i] if i < len(image.masks) else None
                           for i, suffix in enumerate(("", "2", "3", "4"))})
            return replace(self, **fields)
        images = list(self.extra_image_states)
        images[number - 4:number - 3] = [image]
        return replace(self, extra_image_states=tuple(images))


def object_image_stem(object_id: str, state: int) -> str:
    suffix = {1: "", 2: "Open", 3: "Third"}.get(state, f".state{state:02}")
    return object_id + suffix


@dataclass(frozen=True)
class UseRule:
    """Use an inventory item on a room hotspot; no arbitrary script payload."""
    item_id: str
    target_id: str
    response: str
    hide_target: bool = False
    destination_room: str | None = None
    open_target: bool = False
    requires_inventory: tuple[str, ...] = ()
    unlock_walkbox: int | None = None  # native index 1..N, changed by successful Use
    reversible_walkbox: bool = False  # repeated Use toggles door and its native box
    consume_item: bool = False  # successful Use removes its source from Ego's inventory
    authored: bool = False  # explicit Studio rule, not regenerated by the Story
    reward_items: tuple[str, ...] = ()  # hidden local pickups granted once by successful Use


@dataclass(frozen=True)
class CombineRule:
    """Consume two owned pickups to create one initially hidden inventory item.

    The rule is stored in the result resource room. Ingredients may reference
    their original rooms with Room::Object, exactly like Use requirements.
    """
    first_id: str
    second_id: str
    result_id: str
    response: str


@dataclass(frozen=True)
class TalkChoice:
    """A clickable in-room answer marker, controlled by a dialogue rule."""
    object_id: str
    caption: str
    reply_lines: tuple[str, ...]
    next_stage_id: str | None = None
    requires_inventory: tuple[str, ...] = ()


@dataclass(frozen=True)
class TalkStage:
    id: str
    opening_lines: tuple[str, ...]
    choices: tuple[TalkChoice, ...]


@dataclass(frozen=True)
class TalkRule:
    speaker_id: str
    opening_lines: tuple[str, ...]
    choices: tuple[TalkChoice, ...]
    stages: tuple[TalkStage, ...] = ()
    actor_lines: tuple[tuple[str, str], ...] = ()
    actor_directions: tuple[tuple[str, str], ...] = ()
    legacy_opening_keys: bool = False
    direct_selection: bool = False


def talk_opening_line_id(room, speaker, base, index, legacy=False):
    if legacy:
        return f"room.{room.lower()}.object.{speaker.lower()}.talk.{index}"
    return f"{base}.opening.{index}"


@dataclass(frozen=True)
class ZPlane:
    """One full-room binary occlusion mask (0=clear, 1=occluding)."""
    index: int
    pixels: bytes


@dataclass(frozen=True)
class Walkbox:
    """Four native SCUMM walkbox corners in UL, UR, LR, LL order."""
    corners: tuple[tuple[int, int], tuple[int, int], tuple[int, int], tuple[int, int]]
    mask: int = 0
    flags: int = 0
    scale: int = 255
    scale_slot: int | None = None
    name_bytes: bytes = b""


@dataclass(frozen=True)
class ScaleCurve:
    """Native SCUMM-v6 vertical perspective curve in one SCAL slot (1..4)."""
    slot: int
    scale1: int
    y1: int
    scale2: int
    y2: int


def expected_vertical_scale(y: int, *, y1: int = 70, scale1: int = 80,
                            y2: int = 155, scale2: int = 255) -> int:
    """ScummVM boxes.cpp getScaleFromSlot integer interpolation for x1 == x2."""
    if type(y) is not int or not y1 < y2:
        raise ValueError("Invalid perspective sample")
    return max(1, min(255, int((scale2 - scale1) * (y - y1) / (y2 - y1)) + scale1))


# Stock v6 delay casts its stack value to an unsigned 16-bit delay.
CAMERA_HOLD_MAX_TICKS = 0xFFFF


@dataclass(frozen=True)
class CameraCue:
    """One native v6 camera operation, ordered within room entry."""
    operation: str  # set, pan, wait, follow_ego, hold
    x: int | None = None
    ticks: int | None = None


@dataclass(frozen=True)
class RoomAsset:
    name: str
    geometry: RoomGeometry
    pixels: bytes
    palette: tuple[tuple[int, int, int], ...]
    hotspots: tuple[RoomHotspot, ...] = ()
    demo_walk_to_x: int | None = None
    use_rules: tuple[UseRule, ...] = ()
    goal_text: str | None = None
    combine_rules: tuple[CombineRule, ...] = ()
    palette_cycles: tuple[PaletteCycle, ...] = ()
    music_id: str | None = None
    talk_rules: tuple[TalkRule, ...] = ()
    zplanes: tuple[ZPlane, ...] = ()
    walkboxes: tuple[Walkbox, ...] = ()
    box_routes: tuple[tuple[int | None, ...], ...] = ()
    scale_slots: bytes | None = None
    scale_curves: tuple[ScaleCurve, ...] = ()
    demo_walk_to_y: int | None = None
    camera_cues: tuple[CameraCue, ...] = ()
    ego_start_x: int = 60
    ego_start_y: int = 100
    authored_background: bool = False
    box_matrix_bytes: bytes | None = None
    native_boxedit: NativeBoxeditLayout | None = None
    palette_sets: tuple[RoomPaletteSet, ...] = ()
    room_trns_index: int | None = None
    story_subtitles: SpeechPlacement | None = None
    music_start_on_entry: bool = True


def _scumm_string(value: str) -> str:
    """Return a deliberately restricted ScummC string literal."""
    if not value or len(value) > 160 or any(ord(c) < 32 or ord(c) > 126 or c in '\\"' for c in value):
        raise ValueError("Unsupported SCUMM text character")
    # In a ScummC string '%' introduces a compiler substitution. A plain
    # author-facing label or subtitle never opts into that syntax.
    return '"' + value.replace("%", "%%") + '"'


def _valid_inventory_reference(reference: str, pickups: set[str]) -> bool:
    return (isinstance(reference, str) and
            (reference in pickups or ("::" in reference
             and len(reference.split("::")) == 2
             and all(_IDENTIFIER.fullmatch(part) for part in reference.split("::")))))


def _validate_object_parents(room: RoomAsset) -> None:
    indices = {obj.id: i for i, obj in enumerate(room.hotspots, 1)}
    parents = {}
    for obj in room.hotspots:
        parent, state = obj.parent_id, obj.parent_state
        if parent is None and state is None:
            continue
        if parent is None or state is None:
            raise ValueError(f"{obj.id}: Objekt und Sichtbarkeitszustand gemeinsam wählen.")
        if not isinstance(parent, str) or parent not in indices:
            raise ValueError(f"{obj.id}: Die Sichtbarkeit benötigt ein Objekt im selben Raum.")
        # ScummC scc_roobj_make_obj_parent / CDHD: one-based room index written as a byte.
        if indices[parent] > 255:
            raise ValueError(f"{parent}: Die lokale Objektnummer passt nicht in das SCUMM-Elternfeld.")
        # Stock ScummVM object.cpp (v6) decodes the low four state bits.
        if type(state) is not int or not 0 <= state <= 15:
            raise ValueError(f"{obj.id}: Der native Sichtbarkeitszustand muss von 0 bis 15 reichen.")
        parents[obj.id] = parent
    checked = set()
    for child in parents:
        path = set()
        while child in parents and child not in checked:
            if child in path:
                raise ValueError(f"{child}: Sichtbarkeitsabhängigkeiten dürfen keinen Kreis bilden.")
            path.add(child)
            child = parents[child]
        checked.update(path)


def initially_hidden_objects(room: RoomAsset) -> set[str]:
    """Collect generated objects whose visibility is managed by game rules."""
    return ({rule.result_id for rule in room.combine_rules}
            | {item for hotspot in room.hotspots for item in hotspot.talk_rewards}
            | {item for rule in room.use_rules for item in rule.reward_items}
            | {choice.object_id for rule in room.talk_rules
               for stage in (rule, *rule.stages) for choice in stage.choices})


def _validate(room: RoomAsset) -> None:
    from .scumm_room_trns import validate_room_transparent_index

    validate_geometry(room.geometry)
    validate_room_transparent_index(room.room_trns_index)
    if room.story_subtitles is not None:
        p = room.story_subtitles
        if not (isinstance(p, SpeechPlacement) and 0 <= p.x < room.geometry.viewport_width
                and 0 <= p.y < room.geometry.viewport_height
                and (p.clip_right is None or p.x < p.clip_right < room.geometry.viewport_width)):
            raise ValueError("Story-Untertitel müssen innerhalb des sichtbaren Bildes liegen.")
    if type(room.authored_background) is not bool:
        raise ValueError("Authored background flag must be boolean")
    if not _IDENTIFIER.fullmatch(room.name):
        raise ValueError("Invalid SCUMM room identifier")
    width = room.geometry.room_width
    height = room.geometry.room_height
    if width % 8:
        raise ValueError("Experimental strip exporter requires width divisible by eight")
    if len(room.pixels) != width * height:
        raise ValueError("Pixel buffer length mismatch")
    if not (1 <= len(room.palette) <= 256):
        raise ValueError("Indexed palette must have between 1 and 256 colors")
    if any(len(rgb) != 3 or any(type(c) is not int or not 0 <= c <= 255 for c in rgb)
           for rgb in room.palette):
        raise ValueError("Palette contains invalid RGB values")
    if room.pixels and max(room.pixels) >= len(room.palette):
        raise ValueError("Pixels reference missing palette entries")
    # ScummC scc.h: SCC_MAX_IM_PLANES == 10; index zero is reserved.
    if len(room.zplanes) > 9 or tuple(p.index for p in room.zplanes) != tuple(range(1, len(room.zplanes) + 1)):
        raise ValueError("Z-plane indices must be unique and consecutive from 1 (maximum 9)")
    for plane in room.zplanes:
        if len(plane.pixels) != width * height or any(value not in (0, 1) for value in plane.pixels):
            raise ValueError("Z-plane must contain one binary pixel per room pixel")
    if len(room.walkboxes) > 254:
        raise ValueError("SCUMM supports at most 254 authored walkboxes plus reserved box zero")
    if room.native_boxedit is not None and (not isinstance(room.native_boxedit, NativeBoxeditLayout)
                                             or not room.walkboxes):
        raise ValueError("Original-BOXD-Metadaten benötigen gespeicherte Walkboxen")
    for box in room.walkboxes:
        # limit: native: ScummC named boxd stores the byte count in a single unsigned byte.
        if not isinstance(box.name_bytes, bytes) or len(box.name_bytes) > 255:
            raise ValueError("Invalid native walkbox name bytes")
        if len(box.corners) != 4 or any(len(point) != 2 or any(type(v) is not int for v in point) for point in box.corners):
            raise ValueError("Walkbox requires four integer coordinate pairs")
        if room.native_boxedit is None:
            if any(not 0 <= x < width or not 0 <= y < height for x, y in box.corners):
                raise ValueError("Walkbox corners outside room bounds")
        elif box.name_bytes or any(not -32768 <= n <= 32767 for point in box.corners for n in point):
            raise ValueError("Original-BOXD-Walkbox erwartet vorzeichenbehaftete Koordinaten ohne Namen")
        if any(type(value) is not int or not 0 <= value <= limit
               for value, limit in ((box.mask, 255), (box.flags, 255), (box.scale, 65535))):
            raise ValueError("Invalid native walkbox mask, flags or scale")
        if box.scale_slot is not None and (
            type(box.scale_slot) is not int or not 1 <= box.scale_slot <= 4
            or box.scale != 255
        ):
            raise ValueError("Walkbox scale slot requires slot 1..4 and default constant scale 255")
    if len(room.scale_curves) > 4 or len({curve.slot for curve in room.scale_curves}) != len(room.scale_curves):
        raise ValueError("SCAL supports at most four distinct scale curves")
    for curve in room.scale_curves:
        if (type(curve.slot) is not int or not 1 <= curve.slot <= 4
            or any(type(v) is not int for v in (curve.scale1, curve.y1, curve.scale2, curve.y2))
            or not 1 <= curve.scale1 <= 255 or not 1 <= curve.scale2 <= 255
            or not 0 <= curve.y1 < curve.y2 < height):
            raise ValueError("Invalid SCAL curve endpoint or slot")
    if room.scale_slots is not None and room.scale_curves:
        raise ValueError("Raw SCAL bytes and typed curves cannot be combined")
    curve_slots = {curve.slot for curve in room.scale_curves}
    if any(box.scale_slot is not None and box.scale_slot not in curve_slots
           for box in room.walkboxes):
        raise ValueError("Walkbox references an undefined SCAL curve")
    count = len(room.walkboxes) + 1
    if room.box_routes:
        if not room.walkboxes or len(room.box_routes) != count or any(len(row) != count for row in room.box_routes):
            raise ValueError("BOXM route matrix must include the reserved box zero")
        for row in room.box_routes:
            if any(value is not None and (type(value) is not int or not 0 <= value < count) for value in row):
                raise ValueError("Invalid BOXM route target")
    if room.scale_slots is not None and (not room.walkboxes or len(room.scale_slots) != 32):
        raise ValueError("SCAL requires exactly 32 bytes and walkboxes")
    if room.demo_walk_to_x is not None and (
        type(room.demo_walk_to_x) is not int
        or not 0 <= room.demo_walk_to_x < width
    ):
        raise ValueError("Demo walk target outside room bounds")
    if room.demo_walk_to_y is not None and (
        room.demo_walk_to_x is None or type(room.demo_walk_to_y) is not int
        or not 0 <= room.demo_walk_to_y < height
    ):
        raise ValueError("Demo walk Y target requires a valid X target and room Y coordinate")
    if (type(room.ego_start_x) is not int or type(room.ego_start_y) is not int
            or not 0 <= room.ego_start_x < width or not 0 <= room.ego_start_y < height):
        raise ValueError("Ego start position outside room bounds")
    for cue in room.camera_cues:
        if cue.operation not in ("set", "pan", "wait", "follow_ego", "hold"):
            raise ValueError("Unsupported native v6 camera operation")
        if cue.operation in ("set", "pan"):
            if type(cue.x) is not int or not 0 <= cue.x < width:
                raise ValueError("Camera target X must be inside the room")
            if cue.ticks is not None:
                raise ValueError("Camera set/pan must not have hold ticks")
        elif cue.operation == "hold":
            if cue.x is not None or type(cue.ticks) is not int or not 1 <= cue.ticks <= CAMERA_HOLD_MAX_TICKS:
                raise ValueError(f"Camera hold needs 1..{CAMERA_HOLD_MAX_TICKS} native delay ticks without an X target")
        elif cue.x is not None or cue.ticks is not None:
            raise ValueError("Camera wait/follow must not have X or tick parameters")
    if room.goal_text is not None:
        _scumm_string(room.goal_text)
    _validate_object_parents(room)
    ids: set[str] = set()
    pickups: set[str] = set()
    for hotspot in room.hotspots:
        if not _IDENTIFIER.fullmatch(hotspot.id) or hotspot.id in ids:
            raise ValueError("Invalid or duplicated hotspot identifier")
        ids.add(hotspot.id)
        if hotspot.approach_direction is not None and (
                not isinstance(hotspot.approach_direction, str)
                or hotspot.approach_direction not in OBJECT_APPROACH_DIRECTIONS):
            raise ValueError("Für die Objektausrichtung eine Himmelsrichtung wählen.")
        classes = hotspot.initial_object_classes
        if (not isinstance(classes, tuple)
                or any(type(slot) is not int or slot not in AUTHORED_OBJECT_CLASS_SLOTS for slot in classes)
                or len(set(classes)) != len(classes)):
            raise ValueError("Für das Raumobjekt gültige Starteigenschaften einmalig auswählen.")
        if hotspot.pickup:
            pickups.add(hotspot.id)
        _scumm_string(hotspot.label)
        _scumm_string(hotspot.description)
        if hotspot.pickup_text is not None:
            if not hotspot.pickup:
                raise ValueError("Nur aufnehmbare Gegenstände haben eine Aufheben-Meldung.")
            _scumm_string(hotspot.pickup_text)
        if hotspot.use_miss_text is not None:
            _scumm_string(hotspot.use_miss_text)
        if hotspot.talk_actor_lines and (len(hotspot.talk_actor_lines) != len(hotspot.talk_lines)
                or any(not isinstance(actor, str) or not _IDENTIFIER.fullmatch(actor)
                       for actor in hotspot.talk_actor_lines)):
            raise ValueError("Linear dialogue Actor bindings must match every spoken line")
        if hotspot.talk_face_directions and (
                len(hotspot.talk_face_directions) != len(hotspot.talk_lines)
                or len(hotspot.talk_actor_lines) != len(hotspot.talk_lines)
                or any(direction not in (None, "N", "E", "S", "W")
                       for direction in hotspot.talk_face_directions)):
            raise ValueError("Linear dialogue facing cues require native Actors and aligned lines")
        for line in hotspot.talk_lines:
            _scumm_string(line)
        if any(type(v) is not int for v in (hotspot.x, hotspot.y, hotspot.width, hotspot.height)):
            raise ValueError("Hotspot coordinates must be integers")
        if (hotspot.x < 0 or hotspot.y < 0 or hotspot.width <= 0 or hotspot.height <= 0
                or hotspot.x + hotspot.width > width or hotspot.y + hotspot.height > height):
            raise ValueError("Hotspot outside room bounds")
        if type(hotspot.authored_hotspot_position) is not bool:
            raise ValueError("Authored hotspot position must be a Boolean")
        if (type(hotspot.authored_image_bounds) is not bool
                or hotspot.authored_image_bounds and not hotspot.authored_sprite):
            raise ValueError("Authored image bounds require an authored base image")
        if (type(hotspot.authored_sprite) is not bool
                or hotspot.authored_sprite and hotspot.sprite_pixels is None):
            raise ValueError("Authored IM01 requires an existing sprite")
        start = hotspot.initial_image_state
        if start is not None:
            if (type(start) is not int or not 0 <= start <= MAX_OBJECT_IMAGE_STATE
                    or hotspot.sprite_pixels is None
                    or (start != 0 and hotspot.image_state(start) is None)):
                raise ValueError(f"{room.name}/{hotspot.id}: Das Startbild muss ein vorhandenes Objektbild sein.")
            if start != 0 and hotspot.id in initially_hidden_objects(room):
                raise ValueError(f"{room.name}/{hotspot.id}: Dieses Objekt bleibt bis zum Rätsel oder Dialog verborgen.")
        previous_state = 0
        if not isinstance(hotspot.image_walk_points, tuple):
            raise ValueError("Anlaufpunkte benötigen vorhandene, eindeutig ausgewählte Objektbilder.")
        for point in hotspot.image_walk_points:
            if (not isinstance(point, tuple) or len(point) != 3
                    or any(type(value) is not int for value in point)):
                raise ValueError("Anlaufpunkte benötigen ein Objektbild und ganzzahlige Koordinaten.")
            number, x, y = point
            if (not previous_state < number <= MAX_OBJECT_IMAGE_STATE
                    or hotspot.image_state(number) is None):
                raise ValueError("Anlaufpunkte benötigen vorhandene, eindeutig ausgewählte Objektbilder.")
            if not all(-32768 <= value <= 32767 for value in (x, y)):
                raise ValueError("Der Anlaufpunkt liegt außerhalb des nativen Koordinatenbereichs.")
            previous_state = number
        indexed = hotspot.indexed_sprite_states
        if (type(indexed) is not tuple or any(type(i) is not int or not 1 <= i <= MAX_OBJECT_IMAGE_STATE for i in indexed)
                or tuple(sorted(set(indexed))) != indexed):
            raise ValueError(f"{room.name}/{hotspot.id}: Invalid exact indexed object states")
        if hotspot.object_background_key is not None:
            from .scumm_object_background_key import validate_object_background_key

            validate_object_background_key(hotspot.object_background_key)
            if hotspot.sprite_pixels is None:
                raise ValueError("ScummC object trans requires a room object image")
        if hotspot.sprite_pixels is not None:
            if hotspot.width % 8 or hotspot.height % 8:
                raise ValueError("SCUMM sprite dimensions must be multiples of eight")
            if hotspot.pickup and (hotspot.width > 40 or hotspot.height > 16):
                raise ValueError("Inventory icon sprite exceeds fixed 40x16 GUI slot")
            if len(hotspot.sprite_pixels) != hotspot.width * hotspot.height:
                raise ValueError("Hotspot sprite pixel buffer length mismatch")
            if hotspot.sprite_pixels and max(hotspot.sprite_pixels) >= len(room.palette):
                raise ValueError("Hotspot sprite references missing palette entries")
        if hotspot.object_zplane_pixels is not None:
            if hotspot.sprite_pixels is None or len(hotspot.object_zplane_pixels) != hotspot.width * hotspot.height:
                raise ValueError("Object Z-mask requires a sprite and exact sprite dimensions")
            if any(pixel not in (0, 1) for pixel in hotspot.object_zplane_pixels):
                raise ValueError("Object Z-mask pixels must be binary")
        if hotspot.object_zplane2_pixels is not None:
            if (hotspot.object_zplane_pixels is None or hotspot.sprite_pixels is None
                    or len(hotspot.object_zplane2_pixels) != hotspot.width * hotspot.height):
                raise ValueError("IM01 ZP02 requires existing ZP01 and exact sprite dimensions")
            if any(pixel not in (0, 1) for pixel in hotspot.object_zplane2_pixels):
                raise ValueError("IM01 ZP02 mask pixels must be binary")
        if hotspot.object_zplane3_pixels is not None:
            if (hotspot.object_zplane_pixels is None or hotspot.object_zplane2_pixels is None
                    or hotspot.sprite_pixels is None
                    or len(hotspot.object_zplane3_pixels) != hotspot.width * hotspot.height):
                raise ValueError("IM01 ZP03 requires ZP01 and ZP02 and exact sprite dimensions")
            if any(pixel not in (0, 1) for pixel in hotspot.object_zplane3_pixels):
                raise ValueError("IM01 ZP03 mask pixels must be binary")
        if hotspot.object_zplane4_pixels is not None:
            if (hotspot.object_zplane_pixels is None or hotspot.object_zplane2_pixels is None
                    or hotspot.object_zplane3_pixels is None or hotspot.sprite_pixels is None
                    or len(hotspot.object_zplane4_pixels) != hotspot.width * hotspot.height):
                raise ValueError("IM01 ZP04 requires ZP01, ZP02 and ZP03 and exact sprite dimensions")
            if any(pixel not in (0, 1) for pixel in hotspot.object_zplane4_pixels):
                raise ValueError("IM01 ZP04 mask pixels must be binary")
        if hotspot.open_object_zplane_pixels is not None:
            if hotspot.open_sprite_pixels is None or len(hotspot.open_object_zplane_pixels) != hotspot.width * hotspot.height:
                raise ValueError("Open-state object Z-mask requires an open sprite with exact dimensions")
            if any(pixel not in (0, 1) for pixel in hotspot.open_object_zplane_pixels):
                raise ValueError("Open-state object Z-mask pixels must be binary")
        if hotspot.open_object_zplane2_pixels is not None:
            if (hotspot.open_object_zplane_pixels is None or hotspot.open_sprite_pixels is None
                    or len(hotspot.open_object_zplane2_pixels) != hotspot.width * hotspot.height):
                raise ValueError("IM02 ZP02 requires existing IM02 ZP01 and exact open sprite dimensions")
            if any(pixel not in (0, 1) for pixel in hotspot.open_object_zplane2_pixels):
                raise ValueError("IM02 ZP02 mask pixels must be binary")
        if hotspot.open_object_zplane3_pixels is not None:
            if (hotspot.open_object_zplane_pixels is None or hotspot.open_object_zplane2_pixels is None
                    or hotspot.open_sprite_pixels is None
                    or len(hotspot.open_object_zplane3_pixels) != hotspot.width * hotspot.height):
                raise ValueError("IM02 ZP03 requires IM02 ZP01 and ZP02 and exact open sprite dimensions")
            if any(pixel not in (0, 1) for pixel in hotspot.open_object_zplane3_pixels):
                raise ValueError("IM02 ZP03 mask pixels must be binary")
        if hotspot.open_object_zplane4_pixels is not None:
            if (hotspot.open_object_zplane_pixels is None or hotspot.open_object_zplane2_pixels is None
                    or hotspot.open_object_zplane3_pixels is None or hotspot.open_sprite_pixels is None
                    or len(hotspot.open_object_zplane4_pixels) != hotspot.width * hotspot.height):
                raise ValueError("IM02 ZP04 requires IM02 ZP01, ZP02 and ZP03 and exact open sprite dimensions")
            if any(pixel not in (0, 1) for pixel in hotspot.open_object_zplane4_pixels):
                raise ValueError("IM02 ZP04 mask pixels must be binary")
        if hotspot.open_sprite_pixels is not None:
            if hotspot.sprite_pixels is None or len(hotspot.open_sprite_pixels) != hotspot.width * hotspot.height:
                raise ValueError("Open sprite dimensions do not match closed sprite")
            if max(hotspot.open_sprite_pixels) >= len(room.palette):
                raise ValueError("Open sprite references missing palette entries")
        extras = hotspot.extra_image_states
        if not isinstance(extras, tuple) or len(extras) > MAX_OBJECT_IMAGE_STATE - 3:
            raise ValueError(f"{room.name}/{hotspot.id}: ScummC supports visible image states 1–{MAX_OBJECT_IMAGE_STATE}")
        if extras and hotspot.third_sprite_pixels is None:
            raise ValueError("Additional object images must follow the first three images without gaps")
        image_size = hotspot.width * hotspot.height
        for image in extras:
            if (not isinstance(image, ObjectImageState) or not isinstance(image.pixels, bytes)
                    or len(image.pixels) != image_size
                    or any(index >= len(room.palette) for index in image.pixels)):
                raise ValueError("Additional object image must match sprite dimensions and room palette")
            # limit: native: SCUMM v6 ZP01–ZP04 (docs/SCUMM_V6_CAPABILITIES.md, R07).
            if (not isinstance(image.masks, tuple) or len(image.masks) > 4
                    or any(not isinstance(mask, bytes) or len(mask) != image_size
                           or any(pixel not in (0, 1) for pixel in mask) for mask in image.masks)):
                raise ValueError("Object image masks must match sprite dimensions, be binary and use at most four layers")
        if any(hotspot.image_state(i) is None for i in indexed) or (1 in indexed and not hotspot.authored_sprite):
            raise ValueError(f"{room.name}/{hotspot.id}: Exact indexing requires an authored image for each state")
        if hotspot.third_sprite_pixels is not None:
            if (hotspot.sprite_pixels is None or hotspot.open_sprite_pixels is None
                    or len(hotspot.third_sprite_pixels) != hotspot.width * hotspot.height):
                raise ValueError("IM03 requires matching IM01 and IM02 sprite dimensions")
            if max(hotspot.third_sprite_pixels) >= len(room.palette):
                raise ValueError("IM03 references missing palette entries")
        if hotspot.third_object_zplane_pixels is not None:
            if (hotspot.third_sprite_pixels is None or
                    len(hotspot.third_object_zplane_pixels) != hotspot.width * hotspot.height):
                raise ValueError("IM03 ZP01 requires an existing third image and exact dimensions")
            if any(pixel not in (0, 1) for pixel in hotspot.third_object_zplane_pixels):
                raise ValueError("IM03 ZP01 mask pixels must be binary")
        if hotspot.third_object_zplane2_pixels is not None:
            if (hotspot.third_sprite_pixels is None or hotspot.third_object_zplane_pixels is None
                    or len(hotspot.third_object_zplane2_pixels) != hotspot.width * hotspot.height):
                raise ValueError("IM03 ZP02 requires existing IM03 ZP01 and exact dimensions")
            if any(pixel not in (0, 1) for pixel in hotspot.third_object_zplane2_pixels):
                raise ValueError("IM03 ZP02 mask pixels must be binary")
        if hotspot.third_object_zplane3_pixels is not None:
            if (hotspot.third_sprite_pixels is None or hotspot.third_object_zplane_pixels is None
                    or hotspot.third_object_zplane2_pixels is None
                    or len(hotspot.third_object_zplane3_pixels) != hotspot.width * hotspot.height):
                raise ValueError("IM03 ZP03 requires existing IM03 ZP01 and ZP02 and exact dimensions")
            if any(pixel not in (0, 1) for pixel in hotspot.third_object_zplane3_pixels):
                raise ValueError("IM03 ZP03 mask pixels must be binary")
        if hotspot.third_object_zplane4_pixels is not None:
            if (hotspot.third_sprite_pixels is None or hotspot.third_object_zplane_pixels is None
                    or hotspot.third_object_zplane2_pixels is None or hotspot.third_object_zplane3_pixels is None
                    or len(hotspot.third_object_zplane4_pixels) != hotspot.width * hotspot.height):
                raise ValueError("IM03 ZP04 requires existing IM03 ZP01 through ZP03 and exact dimensions")
            if any(pixel not in (0, 1) for pixel in hotspot.third_object_zplane4_pixels):
                raise ValueError("IM03 ZP04 mask pixels must be binary")
        if (type(hotspot.authored_exit_position) is not bool
                or hotspot.authored_exit_position and hotspot.exit_destination is None):
            raise ValueError("Authored exit position requires a room exit")
        if hotspot.arrival_position is not None and (
                hotspot.exit_destination is None or type(hotspot.arrival_position) is not tuple
                or len(hotspot.arrival_position) != 2
                or any(type(v) is not int or v < 0 for v in hotspot.arrival_position)):
            raise ValueError("Arrival position requires a room exit and two nonnegative integer coordinates")
        if hotspot.arrival_object is not None and (
                hotspot.exit_destination is None or hotspot.arrival_position is not None
                or not isinstance(hotspot.arrival_object, str) or not hotspot.arrival_object):
            raise ValueError("Eintrittsobjekt erfordert einen Raumausgang ohne separate Ankunftskoordinaten.")
        if (type(hotspot.authored_exit_connection) is not bool
                or hotspot.authored_exit_connection and (
                    hotspot.exit_destination is None or hotspot.pickup
                    or hotspot.sprite_pixels is None or hotspot.open_sprite_pixels is not None
                    or hotspot.talk_lines or any(rule.target_id == hotspot.id for rule in room.use_rules))):
            raise ValueError("Free exit connection requires an ordinary visible object without puzzle or dialogue actions")
        if hotspot.return_of is not None and (
                not isinstance(hotspot.return_of, str)
                or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*::[A-Za-z][A-Za-z0-9_]*", hotspot.return_of)
                or hotspot.exit_destination is None or hotspot.pickup
                or hotspot.open_sprite_pixels is not None or hotspot.authored_exit_connection):
            raise ValueError("Guarded return requires a free reciprocal exit and qualified passage ID")
        if hotspot.exit_destination is not None:
            if not _IDENTIFIER.fullmatch(hotspot.exit_destination) or hotspot.exit_destination == room.name:
                raise ValueError("Invalid exit destination room")
    used_choices: set[str] = set()
    used_speakers: set[str] = set()
    for dialogue in room.talk_rules:
        if dialogue.speaker_id not in ids or dialogue.speaker_id in used_speakers:
            raise ValueError("Invalid or duplicate dialogue speaker hotspot")
        used_speakers.add(dialogue.speaker_id)
        if (len(dict(dialogue.actor_lines)) != len(dialogue.actor_lines)
                or any(not isinstance(key, str) or not isinstance(actor, str)
                       for key, actor in dialogue.actor_lines)):
            raise ValueError("Duplicate or invalid dialogue actor line binding")
        if (len(dict(dialogue.actor_directions)) != len(dialogue.actor_directions)
                or any(key not in dict(dialogue.actor_lines)
                       or direction not in ("N", "E", "S", "W")
                       for key, direction in dialogue.actor_directions)):
            raise ValueError("Dialogue facing cues require Actor bindings and cardinal directions")
        if type(dialogue.legacy_opening_keys) is not bool or type(dialogue.direct_selection) is not bool:
            raise ValueError("Invalid dialogue opening-key mode")
        if not dialogue.choices:
            raise ValueError("Branching dialogue requires a choice")
        stages = {stage.id: stage for stage in dialogue.stages}
        if (len(stages) != len(dialogue.stages)
                or any(not isinstance(stage.id, str) or not _IDENTIFIER.fullmatch(stage.id)
                       or not stage.choices
                       for stage in dialogue.stages)):
            raise ValueError("Invalid or duplicate dialogue stage")
        for stage in (dialogue, *dialogue.stages):
            for line in stage.opening_lines:
                _scumm_string(line)
            for choice in stage.choices:
                if (choice.object_id not in ids or choice.object_id in used_choices
                        or choice.object_id == dialogue.speaker_id):
                    raise ValueError("Invalid or reused answer hotspot")
                used_choices.add(choice.object_id)
                if (not isinstance(choice.requires_inventory, tuple)
                        or any(not _valid_inventory_reference(item, pickups)
                               for item in choice.requires_inventory)
                        or len(set(choice.requires_inventory)) != len(choice.requires_inventory)):
                    raise ValueError("Invalid dialogue inventory requirements")
                _scumm_string(choice.caption)
                if choice.next_stage_id is not None and choice.next_stage_id != "Entry" and choice.next_stage_id not in stages:
                    raise ValueError("Unknown next dialogue stage")
                for line in choice.reply_lines:
                    _scumm_string(line)
                answer = next(h for h in room.hotspots if h.id == choice.object_id)
                if answer.pickup or answer.exit_destination is not None:
                    raise ValueError("Answer hotspot cannot be a pickup or an exit")
        reachable = {None}
        queue = [None]
        while queue:
            current = queue.pop()
            choices = dialogue.choices if current in (None, "Entry") else stages[current].choices
            for choice in choices:
                target = choice.next_stage_id
                if target == "Entry":
                    continue
                if target is not None and target not in reachable:
                    reachable.add(target)
                    queue.append(target)
        if len(reachable) != len(stages) + 1:
            raise ValueError("Unreachable dialogue stage")
    if any(h.authored_exit_connection and h.id in used_speakers | used_choices for h in room.hotspots):
        raise ValueError("Free exit connection cannot use a dialogue object")
    if any(h.id in used_speakers and h.talk_lines for h in room.hotspots):
        raise ValueError("A character cannot have both linear and branching dialogue")
    rewards: set[str] = set()
    for hotspot in room.hotspots:
        if not isinstance(hotspot.talk_rewards, tuple):
            raise ValueError("Talk rewards require an ordered tuple of item IDs")
        if hotspot.talk_rewards and (hotspot.pickup or not (hotspot.talk_lines or hotspot.id in used_speakers or hotspot.id in used_choices)):
            raise ValueError("Talk rewards require a dialogue speaker or answer")
        for item in hotspot.talk_rewards:
            if (not isinstance(item, str) or item not in pickups or item in rewards
                    or item in {rule.result_id for rule in room.combine_rules}
                    or not any(h.id == item and h.sprite_pixels is not None for h in room.hotspots)):
                raise ValueError(f"Invalid or duplicate dialogue reward: {item}")
            rewards.add(item)
    # Check cycles after hotspot validation so malformed sprite indices receive
    # their canonical asset error instead of a misleading cycle error.
    protected = {0}
    for hotspot in room.hotspots:
        for _, image in hotspot.image_states():
            protected.update(image.pixels)
    validate_cycles(room.palette, room.palette_cycles, frozenset(protected))
    validate_room_palette_sets(room.palette_sets, len(room.palette))
    if any(c.period_ticks > 16384 or not _IDENTIFIER.fullmatch(c.name)
           for c in room.palette_cycles):
        raise ValueError("SCUMM v6 palette cycle delay or name is invalid")
    if room.music_id is not None and (not isinstance(room.music_id, str)
                                      or not _IDENTIFIER.fullmatch(room.music_id)):
        raise ValueError("Invalid SCUMM music resource ID")
    if type(room.music_start_on_entry) is not bool:
        raise ValueError("Bitte eine gültige MIDI-Startart wählen.")
    targets: set[str] = set()
    use_pairs = set()
    gated_walkboxes: set[int] = set()
    for rule in room.use_rules:
        if (not _valid_inventory_reference(rule.item_id, pickups)
                or rule.target_id not in ids or rule.item_id == rule.target_id):
            raise ValueError("Use rule must connect an inventory pickup to another room hotspot")
        pair = (rule.target_id, rule.item_id)
        if pair in use_pairs:
            raise ValueError("Ambiguous duplicate Use operand pair")
        use_pairs.add(pair)
        targets.add(rule.target_id)
        if type(rule.authored) is not bool:
            raise ValueError("Use authoring flag must be boolean")
        target = next(h for h in room.hotspots if h.id == rule.target_id)
        if rule.authored and (target.pickup or target.exit_destination is not None
                              or rule.target_id in used_choices or rule.hide_target
                              or rule.open_target or rule.destination_room is not None
                              or rule.unlock_walkbox is not None):
            raise ValueError("Authored Use requires an ordinary non-exit interaction target")
        _scumm_string(rule.response)
        if rule.destination_room is not None and (
            not _IDENTIFIER.fullmatch(rule.destination_room) or rule.destination_room == room.name
        ):
            raise ValueError("Invalid destination room in use rule")
        if rule.open_target and rule.hide_target:
            raise ValueError("Use rule cannot hide and open the same target")
        if type(rule.reversible_walkbox) is not bool:
            raise ValueError("Reversible walkbox flag must be boolean")
        if type(rule.consume_item) is not bool:
            raise ValueError("Use item consumption flag must be boolean")
        if rule.consume_item and rule.reversible_walkbox:
            raise ValueError("A reversible walkbox gate cannot consume its Use item")
        if rule.reversible_walkbox and rule.unlock_walkbox is None:
            raise ValueError("Reversible door requires an authored walkbox gate")
        if rule.unlock_walkbox is not None:
            if (type(rule.unlock_walkbox) is not int or not 1 <= rule.unlock_walkbox <= len(room.walkboxes)):
                raise ValueError("Walkbox unlock must reference an authored native walkbox")
            if rule.unlock_walkbox in gated_walkboxes:
                raise ValueError("Each native walkbox gate must have a distinct target box")
            if any(other.target_id == rule.target_id and other.open_target
                   and other != rule for other in room.use_rules):
                raise ValueError("Alternative open-state Use rules need a shared walkbox gate contract")
            gated_walkboxes.add(rule.unlock_walkbox)
            if not rule.open_target or rule.destination_room is not None or rule.hide_target:
                raise ValueError("Walkbox unlock needs a local open-state door Use action")
            if room.walkboxes[rule.unlock_walkbox - 1].flags & 0xC0:
                raise ValueError("Walkbox unlock requires an initially passable authored box")
        if rule.open_target and next(h for h in room.hotspots if h.id == rule.target_id).open_sprite_pixels is None:
            raise ValueError("Use rule open target needs an open-state sprite")
        if (not isinstance(rule.requires_inventory, tuple)
                or any(not _valid_inventory_reference(item, pickups) for item in rule.requires_inventory)):
            raise ValueError("Invalid Use inventory requirements")
        if len(set(rule.requires_inventory)) != len(rule.requires_inventory):
            raise ValueError("Duplicate inventory requirements")
        if rule.item_id in rule.requires_inventory:
            raise ValueError("Use rule inventory requirements must reference distinct pickup items")
        if not isinstance(rule.reward_items, tuple):
            raise ValueError("Use rewards require an ordered tuple of local item IDs")
        for item in rule.reward_items:
            if (not isinstance(item, str) or item not in pickups or item in rewards
                    or item in {r.result_id for r in room.combine_rules}
                    or item in (rule.item_id, rule.target_id, *rule.requires_inventory)
                    or not any(h.id == item and h.sprite_pixels is not None for h in room.hotspots)):
                raise ValueError(f"Invalid or duplicate Use reward: {item}")
            rewards.add(item)
    pairs = set()
    for rule in room.combine_rules:
        if (len({rule.first_id, rule.second_id, rule.result_id}) != 3
                or rule.result_id not in pickups
                or any(not _valid_inventory_reference(item, pickups)
                       for item in (rule.first_id, rule.second_id))):
            raise ValueError("Combination requires distinct inventory ingredients and a local result resource")
        pair = frozenset((rule.first_id, rule.second_id))
        if pair in pairs or any(item in targets for item in pair):
            raise ValueError("Ambiguous combination ingredient pair or Use target")
        pairs.add(pair)
        _scumm_string(rule.response)


def _indexed_bmp(width: int, height: int, pixels: bytes, palette: tuple[tuple[int, int, int], ...]) -> bytes:
    """Encode validated 8-bit indexed pixels in a bottom-up Windows BMP."""
    stride = (width + 3) & ~3
    pixel_data = b"".join(pixels[y * width:(y + 1) * width] + b"\x00" * (stride - width)
                          for y in range(height - 1, -1, -1))
    palette_data = b"".join(bytes((b, g, r, 0)) for r, g, b in palette)
    offset = 14 + 40 + len(palette_data)
    file_size = offset + len(pixel_data)
    header = struct.pack("<2sIHHI", b"BM", file_size, 0, 0, offset)
    info = struct.pack("<IiiHHIIiiII", 40, width, height, 1, 8, 0, len(pixel_data),
                       2835, 2835, len(palette), 0)
    return header + info + palette_data + pixel_data


def _binary_mask_bmp(width: int, height: int, pixels: bytes) -> bytes:
    """Encode binary Z-masks as packed 1-bit indexed Windows BMPs.

    ScummC's BMP reader supports 1 bpp and unpacks each byte MSB-first.
    A two-entry palette in an 8-bpp BMP is misdecoded by newer Pillow
    versions as packed monochrome; use an actual monochrome BMP instead.
    """
    if width <= 0 or height <= 0 or len(pixels) != width * height or any(
            pixel not in (0, 1) for pixel in pixels):
        raise ValueError("Invalid binary mask dimensions or pixels")
    stride = ((width + 31) // 32) * 4
    pixel_data = bytearray(stride * height)
    for y in range(height):
        row = pixels[y * width:(y + 1) * width]
        start = (height - 1 - y) * stride
        for x, pixel in enumerate(row):
            if pixel:
                pixel_data[start + x // 8] |= 1 << (7 - x % 8)
    palette_data = bytes((0, 0, 0, 0, 255, 255, 255, 0))
    offset = 14 + 40 + len(palette_data)
    header = struct.pack("<2sIHHI", b"BM", offset + len(pixel_data), 0, 0, offset)
    info = struct.pack("<IiiHHIIiiII", 40, width, height, 1, 1, 0, len(pixel_data),
                       2835, 2835, 2, 0)
    return header + info + palette_data + bytes(pixel_data)


def _validate_stock_v6_zplanes(room: RoomAsset) -> None:
    """Refuse room masks that stock ScummVM's SCUMM-v6 Gdi cannot decode.

    The authoring model retains up to nine ordered Z-planes for lossless
    editing. The stock-v6 export is narrower: Gdi::getZPlanes() uses fixed
    ZP00..ZP04 tags, so a fifth room plane silently fails to occlude actors.
    Do not mistake ScummC acceptance of ZP05 for runtime compatibility.
    """
    if len(room.zplanes) > 4:
        raise ValueError(
            f"Stock ScummVM SCUMM v6 export: room {room.name} has "
            f"{len(room.zplanes)} Z-planes; only ZP01-ZP04 are supported "
            "(ZP05 and higher do not render actor occlusion). "
            "The Studio project remains editable; reduce room Z-planes "
            "before exporting.")
    for index, box in enumerate(room.walkboxes, start=1):
        if box.mask > 4:
            raise ValueError(
                f"Stock ScummVM SCUMM v6 export: room {room.name}, "
                f"walkbox {index} selects unsupported ZP{box.mask:02}; "
                "only mask indices 0-ZP04 are supported.")


def indexed_bmp(room: RoomAsset) -> bytes:
    """Emit an uncompressed bottom-up Windows BMP with 8-bit indexed pixels."""
    _validate(room)
    return _indexed_bmp(room.geometry.room_width, room.geometry.room_height, room.pixels, room.palette)


def validate_exit_destination(hotspot: RoomHotspot, rooms_by_name: dict[str, RoomAsset]) -> None:
    if hotspot.exit_destination is None:
        return
    if hotspot.exit_destination not in rooms_by_name:
        raise ValueError(f"Unknown exit destination room: {hotspot.exit_destination}")
    if hotspot.arrival_object is not None and not any(
            obj.id == hotspot.arrival_object for obj in rooms_by_name[hotspot.exit_destination].hotspots):
        raise ValueError(f"Eintrittsobjekt {hotspot.arrival_object} fehlt im Zielraum {hotspot.exit_destination}.")
    if hotspot.arrival_position is not None:
        geometry = rooms_by_name[hotspot.exit_destination].geometry
        x, y = hotspot.arrival_position
        if x >= geometry.room_width or y >= geometry.room_height:
            raise ValueError(f"Arrival position outside destination room: {hotspot.id}")


def object_arrival_rooms(rooms: tuple[RoomAsset, ...]) -> set[str]:
    return {h.exit_destination for room in rooms for h in room.hotspots
            if h.exit_destination is not None and h.arrival_object is not None}


def passage_symbol(reference: str) -> str:
    """Stable native global, independent of room or passage declaration order."""
    return "ASPassage_" + hashlib.sha256(reference.encode("ascii")).hexdigest()[:24]


def tracked_passages(rooms: tuple[RoomAsset, ...]) -> frozenset[str]:
    """Validate reciprocal references once before allocating native traversal state."""
    by_ref = {f"{room.name}::{h.id}": (room.name, h)
              for room in rooms for h in room.hotspots}
    refs = set()
    for room in rooms:
        for back in room.hotspots:
            if back.return_of is None:
                continue
            original = by_ref.get(back.return_of)
            if (original is None or original[0] != back.exit_destination
                    or original[1].exit_destination != room.name
                    or original[1].return_of is not None):
                raise ValueError(f"Invalid reciprocal passage: {room.name}/{back.id}")
            refs.add(back.return_of)
    if len({passage_symbol(ref) for ref in refs}) != len(refs):
        raise ValueError("Native passage symbol collision")
    return frozenset(refs)


def return_guard_source(hotspot: RoomHotspot) -> str:
    return f"            if(!{passage_symbol(hotspot.return_of)}) return;\n" if hotspot.return_of else ""


def use_rule_guard(rule: UseRule) -> str:
    """The native successful-Use predicate shared by source and sequence injection."""
    return f"objB == {rule.item_id}" + "".join(
        f" && getObjectOwner({item}) == VAR_EGO"
        for item in (rule.item_id, *rule.requires_inventory))


def _inventory_references(room: RoomAsset) -> set[str]:
    return ({item for rule in room.use_rules for item in (rule.item_id, *rule.requires_inventory)}
            | {item for rule in room.talk_rules for stage in (rule, *rule.stages)
               for choice in stage.choices for item in choice.requires_inventory}
            | {item for rule in room.combine_rules for item in (rule.first_id, rule.second_id)})


def _inventory_origin(room_name: str, reference: str) -> tuple[str, str]:
    if "::" in reference:
        owner, item = reference.split("::")
        return owner, item
    return room_name, reference


# Classic HUD cell size is 40×20; its reserved inventory footprint is 160×40.
DEFAULT_INVENTORY_LAYOUT = (4, 2)


def inventory_layout(value) -> tuple[int, int]:
    if (not isinstance(value, (tuple, list)) or len(value) != 2
            or any(type(n) is not int or not 1 <= n <= edge
                   for n, edge in zip(value, DEFAULT_INVENTORY_LAYOUT))):
        raise ValueError("Das klassische Inventarraster bietet Platz für 1–4 Spalten und 1–2 Zeilen.")
    return tuple(value)


def validate_inventory_references(room: RoomAsset, rooms_by_name: dict[str, RoomAsset]) -> None:
    for reference in _inventory_references(room):
        if "::" not in reference:
            continue  # Local references validated by _validate.
        owner, item = _inventory_origin(room.name, reference)
        if owner == room.name or owner not in rooms_by_name or not any(
                h.id == item and h.pickup for h in rooms_by_name[owner].hotspots):
            raise ValueError(f"Invalid foreign inventory reference: {reference}")


def validate_combination_references(rooms: tuple[RoomAsset, ...]) -> None:
    """Check globally unique unordered operand pairs, not exclusive ingredients."""
    pairs = set()
    use_targets = {(room.name, rule.target_id) for room in rooms for rule in room.use_rules}
    for room in rooms:
        for rule in room.combine_rules:
            first, second = (_inventory_origin(room.name, item)
                             for item in (rule.first_id, rule.second_id))
            result = (room.name, rule.result_id)
            pair = frozenset((first, second))
            if (len({first, second, result}) != 3 or pair in pairs
                    or any(item in use_targets for item in pair)):
                raise ValueError("Ambiguous combination ingredient pair or Use target across rooms")
            pairs.add(pair)
    # A dependency cycle is not by itself a softlock. Each successful binary
    # recipe consumes two owned objects and creates one unowned result.
    # Story reachability is checked by verify_story; native authored scripts
    # may provide additional inventory sources beyond the recipe graph.


def room_combination_bindings(room_name: str, rooms: tuple[RoomAsset, ...]):
    """Rebase canonical rules to the resource rooms of both inventory operands.

    Either object may receive Use, even when the current room is neither
    resource room. Keep one authored rule and one result resource; dispatch
    code in both operand rooms refers to the same global native objects.
    """
    def ref(origin, item):
        return item if origin == room_name else f"{origin}::{item}"

    bindings = []
    for owner in rooms:
        for index, rule in enumerate(owner.combine_rules):
            first, second = (_inventory_origin(owner.name, item)
                             for item in (rule.first_id, rule.second_id))
            if room_name not in (first[0], second[0]):
                continue
            bindings.append((owner.name, index, CombineRule(
                ref(*first), ref(*second), ref(owner.name, rule.result_id), rule.response)))
    return tuple(bindings)


def inventory_use_sources(rooms: tuple[RoomAsset, ...]) -> set[tuple[str, str]]:
    """The native Preposition belongs to the original inventory object.

    A required carried clue is also a selectable two-object Use operand when
    the target has explicitly authored rejection feedback. It must not be a
    silent one-noun action, while only the primary item can satisfy the rule.
    """
    return ({_inventory_origin(room.name, rule.item_id)
             for room in rooms for rule in room.use_rules}
            | {_inventory_origin(room.name, item)
               for room in rooms for rule in room.combine_rules
               for item in (rule.first_id, rule.second_id)}
            | {_inventory_origin(room.name, item)
               for room in rooms for rule in room.use_rules
               if any(h.id == rule.target_id and h.use_miss_text is not None
                      for h in room.hotspots)
               for item in rule.requires_inventory})


def _native_gate_neighbors(first: Walkbox, second: Walkbox) -> bool:
    """Stock v6 matrix rebuild: visible boxes with touching axis-aligned edges.

    ScummVM v2.9.0 engines/scumm/boxes.cpp (areBoxesNeighbors) also
    permits a zero-length side touching an axis-aligned side.
    This is deliberately distinct from the Studio's static BOXM editor,
    which supports shared diagonal edges and requires positive length.
    """
    if (first.flags | second.flags) & 0x80:
        return False

    def segments(box, axis):
        other = 1 - axis
        return [(a[axis], min(a[other], b[other]), max(a[other], b[other]))
                for a, b in zip(box.corners, box.corners[1:] + box.corners[:1])
                if a[axis] == b[axis]]

    for axis in (0, 1):
        for coordinate, start, end in segments(first, axis):
            for other_coordinate, other_start, other_end in segments(second, axis):
                if coordinate != other_coordinate:
                    continue
                overlap = min(end, other_end) - max(start, other_start)
                if overlap > 0 or (overlap == 0 and
                                   (start == end or other_start == other_end)):
                    return True
    return False


def _validate_native_gate_routes(room: RoomAsset) -> None:
    """Reject direct edge changes that native createBoxMatrix would introduce.

    Allow editing/saving a temporarily disconnected network. Fail only when
    exporting a room that actually rebuilds its matrix at runtime.
    """
    if not any(rule.unlock_walkbox is not None for rule in room.use_rules):
        return
    # Stock v6 uses a fixed 64 x 64 itinerary/adjacency matrix.
    # ScummC prepends reserved box zero, even for named boxd input.
    count = len(room.walkboxes) + 1
    if count > 64:
        raise ValueError(f"Native createBoxMatrix in room {room.name} supports at most "
                         "63 authored walkboxes plus reserved box zero.")
    graph = {index: set() for index in range(count)}
    for first, a in enumerate(room.walkboxes, 1):
        for second in range(first + 1, len(room.walkboxes) + 1):
            native = _native_gate_neighbors(a, room.walkboxes[second - 1])
            matrix = room.box_routes
            forward = bool(matrix) and matrix[first][second] == second
            backward = bool(matrix) and matrix[second][first] == first
            if native != forward or native != backward:
                reason = "would add a missing edge" if native else "would lose an authored edge"
                raise ValueError(f"Native createBoxMatrix in room {room.name} {reason}: "
                                 f"BOXM {first}-{second}. Align the walkbox geometry and "
                                 "direct connections or remove the walkbox gate.")
            if native:
                graph[first].add(second)
                graph[second].add(first)

    # Native compression uses one separator per row, a final separator,
    # and at most one three-byte run per reachable destination. Opening
    # every gate maximizes connectivity; closing gates can only split
    # components. ScummC's reserved box zero is isolated at (-32000,-32000).
    # Thus the sum of squared component sizes bounds reachable pairs for
    # every gate state, without enumerating exponentially many combinations.
    remaining = set(graph)
    reachable_pairs = 0
    while remaining:
        component = {remaining.pop()}
        pending = list(component)
        while pending:
            neighbors = graph[pending.pop()] & remaining
            remaining.difference_update(neighbors)
            component.update(neighbors)
            pending.extend(neighbors)
        reachable_pairs += len(component) ** 2
    upper_bound = count + 1 + 3 * reachable_pairs
    # Upstream checks the write pointer strictly below the buffer end
    # after each byte, including the final separator.
    if upper_bound >= 2000:
        raise ValueError(f"Native createBoxMatrix in room {room.name}: "
                         f"compressed BOXM bound {upper_bound} bytes cannot guarantee "
                         "the 2000-byte runtime buffer. Use smaller connected components "
                         "or remove the walkbox gate.")


def movable_room_object(document, room_name, target):
    """The object image can be moved in its own room or loaded as a freestanding prop."""
    if not isinstance(target, str):
        return None
    source_name, separator, identifier = target.partition("::")
    if not separator:
        source_name, identifier = room_name, source_name
    source = next((room for room in document.rooms if room.name == source_name), None)
    if source is None or (separator and source_name == room_name):
        return None
    item = next((obj for obj in source.hotspots if obj.id == identifier), None)
    if item is None or item.pickup or item.sprite_pixels is None:
        return None
    if separator and (item.exit_destination or item.parent_id or item.talk_lines or item.talk_rewards
                      or item.object_background_key is not None
                      or any(obj.parent_id == identifier for obj in source.hotspots)
                      or any(rule.target_id == identifier for rule in source.use_rules)
                      or any(actor.room == source_name and actor.talk_hotspot == identifier
                             for actor in document.actors)
                      or any(seq.room == source_name and seq.hotspot_id == identifier
                             for seq in document.interaction_sequences)):
        return None
    return item


def runtime_object_name_symbol(room: str, hotspot: str) -> str:
    """Save-backed state only for objects given an authored runtime name."""
    key = f"{room}::{hotspot}"
    return "ASObjectName_" + hashlib.sha256(key.encode("ascii")).hexdigest()[:24]


def refresh_object_children(room, object_id, indent):
    # ScummVM's v6 opcode dirties only the named object's old strips.
    # An ancestor can hide a sprite in entirely different strips.
    if room is None:
        return ""
    ancestors = {object_id}
    lines = []
    remaining = [obj for obj in room.hotspots if obj.parent_id is not None]
    while remaining:
        descendants = [obj for obj in remaining if obj.parent_id in ancestors]
        if not descendants:
            break
        ancestors.update(obj.id for obj in descendants)
        remaining = [obj for obj in remaining if obj.id not in ancestors]
        lines.extend(f"{indent}setObjectState({obj.id},getObjectState({obj.id}));\n" for obj in descendants)
    return "".join(lines)


def object_state_code(room, object_id, state, indent, *, reference=None, guard=None):
    operation = f"setObjectState({reference or object_id},{state});\n"
    if not guard:
        return indent + operation + refresh_object_children(room, object_id, indent)
    refresh = refresh_object_children(room, object_id, indent + "    ")
    if not refresh:
        return f"{indent}if({guard}) " + operation
    return f"{indent}if({guard}) {{\n" + indent + "    " + operation + refresh + indent + "}\n"


def native_feedback_lines(room):
    """Stable actual player feedback in the ordinary native room model."""
    prefix = f"room.{room.name.lower()}"
    choices = {choice.object_id for rule in room.talk_rules
               for stage in (rule, *rule.stages) for choice in stage.choices}
    rewards = ({item for hotspot in room.hotspots for item in hotspot.talk_rewards}
               | {item for rule in room.use_rules for item in rule.reward_items})
    for hotspot in room.hotspots:
        base = f"{prefix}.object.{hotspot.id.lower()}"
        if hotspot.id not in choices and hotspot.description.strip():
            yield f"{base}.description", hotspot.description
        if hotspot.pickup and hotspot.id not in rewards and hotspot.pickup_text:
            yield f"{base}.pickup", hotspot.pickup_text
        if hotspot.use_miss_text:
            yield f"{base}.use_miss", hotspot.use_miss_text
        elif hotspot.exit_destination is not None and hotspot.open_sprite_pixels is not None:
            yield f"{base}.locked", "The door is locked."
    for index, rule in enumerate(room.use_rules):
        if rule.response.strip():
            yield f"{prefix}.use.{index}.response", rule.response


def direct_dialogue_scroll_code(room, object_id, indent, *, reference=None, visible_only=False):
    """Position a direct-answer row in the viewport, not at a fixed world X."""
    obj = next(h for h in room.hotspots if h.id == object_id)
    half = room.geometry.viewport_width // 2
    xstrip = f"((VAR_CAMERA_POS_X < {half} ? {half} : VAR_CAMERA_POS_X) / 8 - {half // 8} + {obj.x // 8})"
    ref = reference or object_id
    if visible_only:
        check = f"getObjectState({ref}) == 1 && getRoomObjectX({ref}) != ({xstrip}) * 8"
        return (f"{indent}if({check}) {{\n"
                + direct_dialogue_scroll_code(room, object_id, indent + "    ", reference=ref)
                + f"{indent}}}\n")
    return (f"{indent}setObjectState({ref},0);\n"
            f"{indent}drawObjectAt({ref},{xstrip},{obj.y // 8});\n")


def scummc_room_source(room: RoomAsset, catalog=None,
                       graphical_language_buttons: bool = False,
                       dialogue_voice_cues=(), dialogue_animation_cues=(),
                       authored_arrival: bool = False, use_source_ids=(),
                       combination_bindings=None, traversed_passages=frozenset(),
                       runtime_object_names=None, object_arrival: bool = False, shared_route_aliases=None,
                       initial_class_symbols=None, recipe_probe=None, bound_dialogue_actors=None,
                       classic_presentation=None) -> str:
    shared_route_aliases = shared_route_aliases or {}
    # Assets still belong to the physical resource, even while the actor
    # and room scripts use a logical room number.
    asset_room = "VAR_ROOM_RESOURCE" if shared_route_aliases else "VAR_ROOM"
    _validate(room)
    _validate_stock_v6_zplanes(room)
    _validate_native_gate_routes(room)
    bindings = (room_combination_bindings(room.name, (room,))
                if combination_bindings is None else combination_bindings)
    recipe_operands = {item for _, _, rule in bindings
                       for item in (rule.first_id, rule.second_id, rule.result_id)}
    # A door controls the native invisible bit, not the remaining BOXD
    # flags (e.g. authored facing constraints). Validation already excludes
    # initially inaccessible/locked boxes from use as gate targets.
    gate_flags = {rule.unlock_walkbox: room.walkboxes[rule.unlock_walkbox - 1].flags
                  for rule in room.use_rules if rule.unlock_walkbox is not None}
    if graphical_language_buttons and catalog is None:
        raise ValueError("Graphical language buttons require a language catalog")
    if graphical_language_buttons:
        from .scumm_language_buttons import button_room_source, button_state_source
        from .scumm_language_buttons import button_names
        occupied = {hotspot.id for hotspot in room.hotspots}
        if occupied.intersection(name for name, _lang, _code in button_names(catalog)):
            raise ValueError("Language button object ID collides with a room hotspot")
    if catalog is not None:
        from .localization import scumm_language_dispatch, validate_catalog
        validate_catalog(catalog)
        translations = {line.id: dict(line.translations) for line in catalog.lines}
    cues = {cue.line_id: cue for cue in dialogue_voice_cues}
    # Legacy source callers pass four fields; persisted cues additionally
    # provide the authored native pre-gesture and minimum gesture delays.
    animation_cues = {}
    for binding in dialogue_animation_cues:
        if len(binding) == 4:
            line_id, actor_id, index, stand_index = binding
            start_ticks, minimum_ticks = 1, 60
            ending_index, ending_ticks = None, 0
        elif len(binding) == 6:
            line_id, actor_id, index, stand_index, start_ticks, minimum_ticks = binding
            ending_index, ending_ticks = None, 0
        elif len(binding) == 8:
            (line_id, actor_id, index, stand_index, start_ticks, minimum_ticks,
             ending_index, ending_ticks) = binding
        else:
            raise ValueError("Invalid native dialogue animation binding")
        animation_cues[line_id] = (actor_id, index, stand_index, start_ticks, minimum_ticks,
                                   ending_index, ending_ticks)
    line_actors = {key: actor for rule in room.talk_rules for key, actor in rule.actor_lines}
    line_directions = {key: direction for rule in room.talk_rules
                       for key, direction in rule.actor_directions}
    for hotspot in room.hotspots:
        for index, actor in enumerate(hotspot.talk_actor_lines):
            key = f"room.{room.name.lower()}.object.{hotspot.id.lower()}.talk.{index}"
            line_actors[key] = actor
            if hotspot.talk_face_directions and hotspot.talk_face_directions[index] is not None:
                line_directions[key] = hotspot.talk_face_directions[index]

    # A visible Actor bound to a dialogue object is the default speaker of
    # its NPC lines. The Story's explicitly authored per-line speaker always
    # wins; the player's answer caption remains Ego's own speech.
    bound_dialogue_actors = bound_dialogue_actors or {}
    for hotspot in room.hotspots:
        actor = bound_dialogue_actors.get(hotspot.id)
        if actor is not None:
            for index, _ in enumerate(hotspot.talk_lines):
                key = f"room.{room.name.lower()}.object.{hotspot.id.lower()}.talk.{index}"
                line_actors.setdefault(key, actor)
    for index, rule in enumerate(room.talk_rules):
        actor = bound_dialogue_actors.get(rule.speaker_id)
        if actor is None:
            continue
        base = f"room.{room.name.lower()}.dialogue.{index}"
        for stage_index, stage in enumerate((rule, *rule.stages)):
            prefix = base if stage_index == 0 else f"{base}.stage.{stage_index - 1}"
            for line_index, _ in enumerate(stage.opening_lines):
                key = talk_opening_line_id(room.name, rule.speaker_id, prefix, line_index,
                                           stage_index == 0 and rule.legacy_opening_keys)
                line_actors.setdefault(key, actor)
            for choice_index, choice in enumerate(stage.choices):
                for line_index, _ in enumerate(choice.reply_lines):
                    line_actors.setdefault(f"{prefix}.choice.{choice_index}.reply.{line_index}", actor)

    def say(key: str, original: str, indent: int) -> str:
        actor = line_actors.get(key)
        pad = " " * indent

        def speak(literal, padding):
            if room.story_subtitles is not None:
                return start_positioned_speech(room.story_subtitles, actor, literal, padding)
            call = f"actorSay({actor},{literal})" if actor else f"egoSay({literal})"
            return padding + call + ";\n"

        if catalog is None:
            return speak(_scumm_string(original), pad)
        entry = translations.get(key)
        from .story_localization import source_matches_compiled
        if entry is None or not source_matches_compiled(entry.get(catalog.source_language, ""), original):
            raise ValueError(f"Missing or stale SCUMM translation: {key}")
        if room.story_subtitles is not None:
            from .localization import charset_plan, encode_scumm_literal
            plan = charset_plan(catalog)
            output = []
            for index, (language, value) in enumerate(entry.items()):
                code = int.from_bytes(language.encode("ascii"), "big")
                output.extend((pad + ("if" if index == 0 else "else if") + f"(GameLanguage == {code}) {{\n",
                               speak(encode_scumm_literal(value, plan), pad + "    "), pad + "}\n"))
            return "".join(output) + pad + "else {\n" + speak(
                encode_scumm_literal(entry[catalog.source_language], plan), pad + "    ") + pad + "}\n"
        dispatch = scumm_language_dispatch(catalog, key)
        if actor:
            dispatch = dispatch.replace("egoSay(", f"actorSay({actor},")
        return "".join(pad + line + "\n" for line in dispatch.splitlines())

    def story_text_done(indent):
        if room.story_subtitles is None:
            return ""
        pad = " " * indent
        return f"{pad}waitForMessage();\n{pad}egoPrintBegin();\n"

    def spoken(key: str, original: str, indent: int) -> str:
        animation = animation_cues.get(key)
        # The native talk-start (16) and talk-stop (20) COST slots are
        # selected by the engine during actorSay. Overriding the actor's
        # talk frames here prevents that automatic speaking pose.
        animate = ((" " * indent + f"delay({animation[3]});\n" if animation[3] else "")
                   + " " * indent + f"animateActor({animation[0]},{animation[1]});\n"
                   + (" " * indent + f"delay({animation[4]});\n" if animation[4] else "")
                   if animation is not None else "")
        standing = (" " * indent + f"setCurrentActor({animation[0]});\n"
                    + " " * indent + "setActorStanding();\n"
                    + " " * indent + "setActorTalkFrame(4,5);\n"
                    + " " * indent + "setCurrentActor(VAR_EGO);\n"
                    + " " * indent + f"animateActor({animation[0]},{animation[2]});\n"
                    if animation is not None and animation[2] is not None else "")
        closing = (" " * indent + f"animateActor({animation[0]},{animation[5]});\n"
                   + " " * indent + f"delay({animation[6]});\n"
                   if animation is not None and animation[5] is not None else "")
        direction = line_directions.get(key)
        face = ""
        if direction is not None:
            actor = line_actors[key]
            native = actor_facing_angle(direction)
            pad = " " * indent
            face = (f"{pad}setCurrentActor({actor});\n"
                    f"{pad}setActorDirection({native});\n"
                    f"{pad}setCurrentActor(VAR_EGO);\n")
        cue = cues.get(key)
        if cue is None:
            return (face + say(key, original, indent) + animate
                    + " " * indent + "waitForMessage();\n" + closing + standing)
        if cue.source_text != original:
            raise ValueError(f"Stale dialogue audio line: {key}")
        pad = " " * indent

        def sound(operation: str) -> str:
            if not cue.variants:
                return f"{pad}{operation}({cue.sound_id});\n"
            branches = []
            for index, (language, sound_id) in enumerate(cue.variants):
                code = int.from_bytes(language.encode("ascii"), "big")
                keyword = "if" if index == 0 else "else if"
                branches.append(f"{pad}{keyword}(GameLanguage == {code}) "
                                f"{operation}({sound_id});\n")
            branches.append(f"{pad}else {operation}({cue.sound_id});\n")
            return "".join(branches)

        stops = "".join(f"{pad}stopSound({sound_id});\n" for sound_id in sorted(
            {cue.sound_id, *(variant[1] for variant in cue.variants)}))
        return face + sound("startSound") + say(key, original, indent) + animate + \
            f"{pad}waitForMessage();\n" + stops + closing + standing
    def feedback(key: str, original: str, indent: int, *, reset=False) -> str:
        # Legacy unvoiced feedback retains its exact native timing. A recorded
        # line waits before returning, just like ordinary spoken dialogue.
        if key not in cues:
            return say(key, original, indent) + (story_text_done(indent) if reset else "")
        return (spoken(key, original, indent) +
                (" " * indent + "egoPrintBegin();\n" if room.story_subtitles is not None else ""))

    def localized_name(hotspot: RoomHotspot) -> str:
        if catalog is None:
            return ""
        from .localization import charset_plan, encode_scumm_literal
        key = f"room.{room.name.lower()}.object.{hotspot.id.lower()}.label"
        entry = translations.get(key)
        from .story_localization import source_matches_compiled
        if entry is None or not source_matches_compiled(entry.get(catalog.source_language, ""), hotspot.label):
            raise ValueError(f"Missing or stale SCUMM translation: {key}")
        plan = charset_plan(catalog)
        branches = []
        for index, language in enumerate(catalog.languages):
            code = int.from_bytes(language.encode("ascii"), "big")
            keyword = "if" if index == 0 else "else if"
            literal = encode_scumm_literal(entry[language], plan)
            branches.append(f"        {keyword} (GameLanguage == {code}) "
                            f"setObjectName({hotspot.id},{literal});\n")
        fallback = encode_scumm_literal(entry[catalog.source_language], plan)
        branches.append(f"        else setObjectName({hotspot.id},{fallback});\n")
        return "".join(branches)

    def effective_object_name(hotspot: RoomHotspot) -> str:
        localized = localized_name(hotspot)
        names = (runtime_object_names or {}).get(hotspot.id, ())
        if not names:
            return localized
        symbol = runtime_object_name_symbol(room.name, hotspot.id)
        branches = [
            f'        {"if" if index == 1 else "else if"} ({symbol} == {index}) '
            f"setObjectName({hotspot.id},{_scumm_string(name)});\n"
            for index, name in enumerate(names, 1)
        ]
        if localized:
            branches.extend(("        else {\n", localized, "        }\n"))
        return "".join(branches)

    # The external test bootstrap provides verbs, actor and UI. A generated
    # room always owns its own entry script, even when it has no hotspots.
    parts = ["#include <scummVars6.s>\n", '#include "common.sch"\n']
    symbols = (initial_object_class_symbols((room,)) if initial_class_symbols is None
               else initial_class_symbols)
    for slot in sorted({slot for h in room.hotspots for slot in h.initial_object_classes}):
        parts.append(f"class {symbols[slot]} @{slot};\n")
    destinations = ({r.destination_room for r in room.use_rules if r.destination_room}
                    | {h.exit_destination for h in room.hotspots if h.exit_destination})
    requirements = _inventory_references(room) | recipe_operands
    external = {item for item in requirements if "::" in item}
    external.update(f"{h.exit_destination}::{h.arrival_object}" for h in room.hotspots
                    if h.arrival_object is not None)
    destinations.update(item.split("::")[0] for item in external)
    for destination in sorted(destinations):
        parts.append(f"room {destination};\n")
    for item in sorted(external):
        parts.append(f"object {item};\n")

    def show_choice(choice):
        guard = " && ".join(f"getObjectOwner({item}) == VAR_EGO"
                            for item in choice.requires_inventory)
        from .studio_dialogue_list import direct_answer_ids
        if room.geometry.room_width > room.geometry.viewport_width and choice.object_id in direct_answer_ids(room):
            indent = "            "
            if guard:
                return (f"{indent}if({guard}) {{\n"
                        + direct_dialogue_scroll_code(room, choice.object_id, indent + "    ")
                        + f"{indent}}}\n")
            return direct_dialogue_scroll_code(room, choice.object_id, indent)
        return object_state_code(room, choice.object_id, 1, "            ", guard=guard)
    parts.append(f'\nroom {room.name} {{\n    image = "{room.name}.bmp";\n')
    from .scumm_room_trns import room_trns_source

    parts.append(room_trns_source(room.room_trns_index))
    if room.zplanes:
        planes = ", ".join(f'"{room.name}Z{plane.index:02}.bmp"' for plane in room.zplanes)
        parts.append(f"    zplane = {{ {planes} }};\n")
    if room.walkboxes:
        parts.append(f'    boxd = "{room.name}.box";\n')
        if room.native_boxedit is not None:
            parts.append(f'    boxm = "{room.name}.boxm";\n    scal = "{room.name}.scal";\n')
    if room.music_id is not None:
        parts.append(f'    sound {room.music_id} = "{room.music_id}.soun";\n')
    for sound_id in sorted({sid for cue in cues.values()
                            for sid in (cue.sound_id, *(variant[1] for variant in cue.variants))}):
        parts.append(f'    sound {sound_id} = "{sound_id}.soun";\n')
    for cycle in room.palette_cycles:
        # ScummC scc_parse.y: cycle name = {delay, flags, start, end};
        # flags bit 1 reverses the direction of palette cycling.
        parts.append(f"    cycle {cycle.name} = {{{cycle.period_ticks},"
                     f"{2 if cycle.reverse else 0},{cycle.first},{cycle.last}}};\n")
    hidden = initially_hidden_objects(room)
    rewards = ({item for hotspot in room.hotspots for item in hotspot.talk_rewards}
               | {item for rule in room.use_rules for item in rule.reward_items})
    # ScummC resolves object symbols as it parses each script body. Explicit
    # forward declarations keep the generated helper independent of object
    # layout order (the complete object definitions follow below).
    choices = {choice.object_id for rule in room.talk_rules
               for stage in (rule, *rule.stages) for choice in stage.choices}
    visibility_objects = {name for obj in room.hotspots if obj.parent_id is not None
                          for name in (obj.id, obj.parent_id)}
    for item_id in sorted({rule.result_id for rule in room.combine_rules} | rewards
                          | (requirements - external) | (visibility_objects - choices)):
        parts.append(f"    object {item_id};\n")
    for item_id in sorted(choices):
        parts.append(f"    object {item_id};\n")
    for index, (owner, canonical_index, rule) in enumerate(bindings):
        before = after = ""
        if recipe_probe is not None and index == recipe_probe[0]:
            _, watches, label = recipe_probe
            before = watches.phase_commands("before", label, room.palette, "        ")
            after = watches.phase_commands("after", label, room.palette, "        ")
        parts.extend([
            f"    script combine_{index}() {{\n",
            before,
            say(f"room.{owner.lower()}.combine.{canonical_index}.response", rule.response, 8),
            f"        setObjectOwner({rule.first_id}, 0);\n",
            f"        setObjectOwner({rule.second_id}, 0);\n",
            f"        pickupObject({rule.result_id}, {owner});\n",
            object_state_code(room, rule.result_id, " 0", "        "),
            after,
            "    }\n",
        ])
    def reward_source(items, indent="            ") -> str:
        # The initial DOBJ owner is the room (0xF). Pickup transfers it
        # to Ego, and consumption sets owner 0. Keep the image hidden in
        # all granted states, just like ordinary room pickups.
        return "".join(
            f"{indent}if(getObjectOwner({item}) == 0xF && getObjectState({item}) == 0) {{\n"
            f"{indent}    pickupObject({item},{asset_room});\n"
            + object_state_code(room, item, 0, indent + "    ")
            + f"{indent}}}\n"
            for item in items)

    for hotspot in room.hotspots:
        speaker_rule = next((r for r in room.talk_rules if r.speaker_id == hotspot.id), None)
        answer_pair = next(((r, stage, c) for r in room.talk_rules
                            for stage in (r, *r.stages) for c in stage.choices
                            if c.object_id == hotspot.id), None)
        parts.extend([
            f"    object {hotspot.id} {{\n",
            f"        x = {hotspot.x};\n        y = {hotspot.y};\n",
            f"        w = {hotspot.width};\n        h = {hotspot.height};\n",
            f"        name = {_scumm_string(hotspot.label)};\n",
        ])
        if hotspot.approach_direction is not None:
            parts.append(f"        dir = {OBJECT_APPROACH_DIRECTIONS[hotspot.approach_direction]};\n")
        if hotspot.parent_id is not None:
            parts.append(f"        parent = {hotspot.parent_id};\n        parent_state = {hotspot.parent_state};\n")
        if hotspot.object_background_key is not None:
            parts.append(f"        trans = {hotspot.object_background_key};\n")
        if hotspot.sprite_pixels is not None:
            entries = []
            for state, image in hotspot.image_states():
                stem = object_image_stem(hotspot.id, state)
                masks = ", ".join(f'"{stem}Z{layer:02}.bmp"' for layer in range(1, len(image.masks) + 1))
                mask_arg = f", {{ {masks} }}" if masks else ""
                walk_x, walk_y = hotspot.image_walk_offset(state)
                entries.append(f'{{ {walk_x}, {walk_y}, "{stem}.bmp"{mask_arg} }}')
            parts.append(f'        states = {{ {", ".join(entries)} }};\n')
            start = hotspot.initial_image_state
            if start is None:
                start = 0 if hotspot.id in hidden else 1
            parts.append(f"        state = {start};\n")
        classes = (["Pickable"] if hotspot.pickup else []) + [
            symbols[slot] for slot in sorted(hotspot.initial_object_classes)]
        if classes:
            parts.append(f"        class = {{ {', '.join(classes)} }};\n")
        parts.extend([
            "        verb(int vrb, int objA, int objB) {\n",
            "        case LookAt:\n" + feedback(f"room.{room.name.lower()}.object.{hotspot.id.lower()}.description", hotspot.description, 12, reset=True) + "            return;\n",
        ])
        if hotspot.talk_lines:
            parts.append("        case TalkTo:\n")
            for line_index, line in enumerate(hotspot.talk_lines):
                parts.append(spoken(f"room.{room.name.lower()}.object.{hotspot.id.lower()}.talk.{line_index}", line, 12))
            parts.append(reward_source(hotspot.talk_rewards))
            parts.append("            return;\n")
        if speaker_rule:
            parts.append("        case TalkTo:\n")
            for stage in (speaker_rule, *speaker_rule.stages):
                for choice in stage.choices:
                    parts.append(object_state_code(room, choice.object_id, 0, "            "))
            base = f"room.{room.name.lower()}.dialogue.{room.talk_rules.index(speaker_rule)}"
            for line_index, line in enumerate(speaker_rule.opening_lines):
                parts.append(spoken(talk_opening_line_id(room.name, speaker_rule.speaker_id, base,
                                                        line_index, speaker_rule.legacy_opening_keys), line, 12))
            parts.append(reward_source(hotspot.talk_rewards))
            for choice in speaker_rule.choices:
                parts.append(show_choice(choice))
            parts.append("            return;\n")
        if answer_pair:
            rule, stage, selected = answer_pair
            parts.append("        case TalkTo:\n")
            parts.append("            if(getObjectState(objA) != 1) return;\n")
            for item in selected.requires_inventory:
                parts.append(f"            if(getObjectOwner({item}) != VAR_EGO) return;\n")
            for group in (rule, *rule.stages):
                for choice in group.choices:
                    parts.append(object_state_code(room, choice.object_id, 0, "            "))
            base = f"room.{room.name.lower()}.dialogue.{room.talk_rules.index(rule)}"
            prefix = (base if stage is rule else
                      f"{base}.stage.{rule.stages.index(stage)}")
            selected_index = stage.choices.index(selected)
            parts.append(spoken(f"{prefix}.choice.{selected_index}.caption", selected.caption, 12))
            for line_index, line in enumerate(selected.reply_lines):
                parts.append(spoken(f"{prefix}.choice.{selected_index}.reply.{line_index}", line, 12))
            parts.append(reward_source(hotspot.talk_rewards))
            if selected.next_stage_id is not None:
                # Redraws during spoken replies can leave an old choice
                # sprite visible in the SCUMM object layer. Invalidate the
                # previous menu again at the exact stage transition.
                for group in (rule, *rule.stages):
                    for choice in group.choices:
                        parts.append(object_state_code(room, choice.object_id, 0, "            "))
                next_stage = (rule if selected.next_stage_id == "Entry" else
                              next(item for item in rule.stages if item.id == selected.next_stage_id))
                next_prefix = (base if next_stage is rule else
                               f"{base}.stage.{rule.stages.index(next_stage)}")
                # "Entry" is the original question node; pre-question lines
                # were already traversed by the selected answer if requested.
                # Preserve the last opening line's original voice/gesture ID.
                opening = tuple(enumerate(next_stage.opening_lines))
                if next_stage is rule:
                    opening = opening[-1:]
                for line_index, line in opening:
                    parts.append(spoken(talk_opening_line_id(
                        room.name, rule.speaker_id, next_prefix, line_index,
                        next_stage is rule and rule.legacy_opening_keys), line, 12))
                for choice in next_stage.choices:
                    parts.append(show_choice(choice))
            parts.append("            return;\n")
        if hotspot.exit_destination is not None:
            parts.append("        case WalkTo:\n")
            parts.append(return_guard_source(hotspot))
            indent = "                " if hotspot.open_sprite_pixels is not None else "            "
            transition = []
            reference = f"{room.name}::{hotspot.id}"
            if reference in traversed_passages:
                transition.append(f"{indent}{passage_symbol(reference)} = 1;\n")
            if hotspot.arrival_position is not None:
                x, y = hotspot.arrival_position
                # Zero means no pending arrival; x+1 also supports world X=0.
                transition.extend([f"{indent}ASArrivalX = {x + 1};\n",
                                   f"{indent}ASArrivalY = {y};\n"])
            route = hotspot.shared_room_route
            destination = hotspot.exit_destination if route is None else shared_route_aliases[route]
            if hotspot.arrival_object is not None:
                target = f"{hotspot.exit_destination}::{hotspot.arrival_object}"
                transition.append(f"{indent}startRoomWithEgo({target}, {destination}, -1, -1);\n")
            else:
                transition.append(f"{indent}startRoom({destination});\n")
            if route is not None and (hotspot.arrival_object is not None or hotspot.arrival_position is not None
                                      or reference in traversed_passages):
                # Named routes may point somewhere other than a door's physical fallback.
                # Apply its authored entry only when that fallback is the active resource.
                transition = [f"{indent}if ({room_route_symbol(route)} == {hotspot.exit_destination}) {{\n",
                              *("    " + line for line in transition),
                              f"{indent}}} else startRoom({destination});\n"]
            if hotspot.open_sprite_pixels is not None:
                parts.extend(["            if(getObjectState(objA) == 2) {\n",
                              *transition,
                              "            } else {\n",
                              (feedback(f"room.{room.name.lower()}.object.{hotspot.id.lower()}.use_miss",
                                        hotspot.use_miss_text, 16, reset=True) if hotspot.use_miss_text else
                               feedback(f"room.{room.name.lower()}.object.{hotspot.id.lower()}.locked",
                                        "The door is locked.", 16)),
                              "            }\n"])
            else:
                parts.extend(transition)
            parts.append("            return;\n")
        if hotspot.pickup:
            if (hotspot.id in use_source_ids
                    or any(rule.item_id == hotspot.id for rule in room.use_rules)
                    or any(hotspot.id in (rule.first_id, rule.second_id)
                           for _, _, rule in bindings)):
                parts.extend(["        case Preposition:\n",
                              '            sntcPrepo[0] = ' + (_scumm_string(classic_presentation.use_with)
                                  if classic_presentation is not None else '"with"') + ';\n',
                              "            return;\n"])
            if hotspot.id not in rewards:
                parts.extend(["        case PickUp:\n", f"            pickupObject(objA,{asset_room});\n",
                              object_state_code(room, hotspot.id, 0, "            ", reference="objA")])
                if hotspot.pickup_text is not None:
                    parts.append(feedback(f"room.{room.name.lower()}.object.{hotspot.id.lower()}.pickup",
                                          hotspot.pickup_text, 12, reset=True))
                parts.append("            return;\n")
            if hotspot.sprite_pixels is not None:
                parts.extend(["        case Icon:\n",
                              f"            startScript2(vrb,[ResRoom::{hotspot.id}Icon,objA,objB]);\n",
                              "            return;\n"])
        matching_use = [rule for rule in room.use_rules if rule.target_id == hotspot.id]
        miss = (feedback(f"room.{room.name.lower()}.object.{hotspot.id.lower()}.use_miss",
                         hotspot.use_miss_text, 12, reset=True)
                if hotspot.use_miss_text is not None else "")
        if matching_use:
            parts.append("        case Use:\n")
            for rule in matching_use:
                response_key = f"room.{room.name.lower()}.use.{room.use_rules.index(rule)}.response"
                parts.extend([
                    f"            if({use_rule_guard(rule)}) {{\n",
                    say(response_key, rule.response, 16) if response_key not in cues else "",
                ])
                if rule.consume_item:
                    parts.append(f"                setObjectOwner({rule.item_id}, 0);\n")
                if rule.hide_target:
                    parts.append(object_state_code(room, hotspot.id, 0, "                ", reference="objA"))
                if rule.reversible_walkbox:
                    parts.extend([
                        "                if(getObjectState(objA) == 2) {\n",
                        object_state_code(room, hotspot.id, 1, "                    ", reference="objA"),
                        f"                    setBoxFlags([{rule.unlock_walkbox}],{gate_flags[rule.unlock_walkbox] | 0x80});\n",
                        "                } else {\n",
                        object_state_code(room, hotspot.id, 2, "                    ", reference="objA"),
                        f"                    setBoxFlags([{rule.unlock_walkbox}],{gate_flags[rule.unlock_walkbox]});\n",
                        "                }\n",
                        "                createBoxMatrix();\n",
                    ])
                else:
                    if rule.open_target:
                        parts.append(object_state_code(room, hotspot.id, 2, "                ", reference="objA"))
                    if rule.unlock_walkbox is not None:
                        parts.append(f"                setBoxFlags([{rule.unlock_walkbox}],{gate_flags[rule.unlock_walkbox]});\n")
                        parts.append("                createBoxMatrix();\n")
                if rule.reward_items:
                    parts.append(reward_source(rule.reward_items, "                "))
                if response_key in cues:
                    parts.append(feedback(response_key, rule.response, 16))
                if rule.destination_room:
                    parts.append(f"                startRoom({rule.destination_room});\n")
                parts.extend(["                return;\n", "            }\n"])
            parts.extend([miss, "            return;\n"])
        combination_cases = [(index, rule) for index, (_, _, rule) in enumerate(bindings)
                             if hotspot.id in (rule.first_id, rule.second_id)]
        if combination_cases:
            parts.append("        case Use:\n")
            for index, rule in combination_cases:
                other_id = (rule.first_id if hotspot.id == rule.second_id
                            else rule.second_id)
                parts.extend([
                    f"            if(objB == {other_id} && getObjectOwner({rule.first_id}) == VAR_EGO",
                    f" && getObjectOwner({rule.second_id}) == VAR_EGO",
                    f" && getObjectOwner({rule.result_id}) != VAR_EGO) {{\n",
                    f"                combine_{index}();\n",
                    "                return;\n",
                    "            }\n",
                ])
            parts.extend([miss, "            return;\n"])
        # Explicitly authored feedback is meaningful even when this object
        # has no successful Use or combination rule. Keep unconfigured
        # objects on the existing native/global fallback path.
        if miss and not matching_use and not combination_cases:
            parts.extend(["        case Use:\n", miss, "            return;\n"])
        parts.append("        }\n    }\n")
    if graphical_language_buttons:
        parts.append(button_room_source(room.name, catalog))
    # ScummC resolves object symbols before script bodies: place the watcher
    # after all object declarations, not before them. It refreshes cached
    # labels when the language changes within a loaded room.
    if catalog is not None and (room.hotspots or graphical_language_buttons):
        parts.extend([
            "    local script watchLanguage() {\n",
            "        int observedLanguage;\n",
            "        observedLanguage = GameLanguage;\n",
            "        while(1) {\n",
            "            if(observedLanguage != GameLanguage) {\n",
            "                observedLanguage = GameLanguage;\n",
            *[effective_object_name(hotspot) for hotspot in room.hotspots],
            *([button_state_source(catalog, 16)] if graphical_language_buttons else []),
            "            }\n",
            "            breakScript();\n",
            "        }\n",
            "    }\n",
        ])
    ego_room = "VAR_ROOM" if shared_route_aliases else room.name
    entry_placement = [
        f"        putActorAt(VAR_EGO, {room.ego_start_x}, {room.ego_start_y}, {ego_room});\n",
    ]
    if authored_arrival:
        entry_placement = [
            "        if (ASArrivalX != 0) {\n",
            f"            putActorAt(VAR_EGO, ASArrivalX - 1, ASArrivalY, {ego_room});\n",
            "            ASArrivalX = 0;\n",
            "            ASArrivalY = 0;\n",
            "        } else {\n",
            "    " + entry_placement[0],
            "        }\n",
        ]
    if object_arrival:
        # Stock v6 already placed and faced Ego at the destination object.
        entry_placement = ["        if (VAR_WALKTO_OBJ == 0) {\n",
                           *("    " + line for line in entry_placement), "        }\n"]
    parts.extend([
        "    local script entry() {\n",
        *((f"        setRoomColor({c.red},{c.green},{c.blue},{c.index});\n"
          for c in classic_presentation.colors) if classic_presentation is not None else ()),
        "        setCurrentActor(VAR_EGO);\n",
        # putActorAt adjusts coordinates immediately using the current box mode.
        "        setActorFollowBoxes();\n" if room.walkboxes else "        setActorIgnoreBoxes();\n",
        *entry_placement,
        "        setActorStanding();\n",
        # V6 findObject ignores the object's draw state. A hidden portable
        # reward must never intercept clicks on its visible source, even
        # when both have overlapping footprints. The native pickup opcode
        # sets the same Untouchable class; inventory selection is unchanged.
        *[f"        setObjectClass({item},[160]);\n"
          for item in sorted({item for rule in room.use_rules for item in rule.reward_items})],
        *[f"        if(getObjectState({rule.target_id}) == 2) setBoxFlags([{rule.unlock_walkbox}],{gate_flags[rule.unlock_walkbox]});\n"
          f"        else setBoxFlags([{rule.unlock_walkbox}],{gate_flags[rule.unlock_walkbox] | 0x80});\n" for rule in room.use_rules
          if rule.unlock_walkbox is not None],
        *(["        createBoxMatrix();\n"] if any(rule.unlock_walkbox is not None
                                                  for rule in room.use_rules) else []),
        *(["        cameraFollowActor(VAR_EGO);\n"] if not room.camera_cues else []),
        # Start native Actor walking before the authored camera sequence.
        # Previously the blocking delay()/waitForCamera() cues finished first,
        # leaving the Actor off-screen during the later demo walk.
        *([f"        walkActorTo(VAR_EGO, {room.demo_walk_to_x}, {room.demo_walk_to_y if room.demo_walk_to_y is not None else 100});\n"]
          if room.demo_walk_to_x is not None and room.camera_cues else []),
        *[{
            "set": lambda cue: f"        setCameraAt({cue.x});\n",
            "pan": lambda cue: f"        panCameraTo({cue.x});\n",
            "wait": lambda cue: "        waitForCamera();\n",
            "hold": lambda cue: f"        delay({cue.ticks});\n",
            "follow_ego": lambda cue: "        cameraFollowActor(VAR_EGO);\n",
        }[cue.operation](cue) for cue in room.camera_cues],
        *[effective_object_name(hotspot) for hotspot in room.hotspots],
        *([button_state_source(catalog)] if graphical_language_buttons else []),
        *(["        watchLanguage();\n"] if catalog is not None and
          (room.hotspots or graphical_language_buttons) else []),
        "        ResRoom::showVerbs(1);\n",
        "        ResRoom::showCursor();\n",
    ])
    if room.music_id is not None and room.music_start_on_entry:
        parts.append(f"        startMusic({room.music_id});\n")
    if room.demo_walk_to_x is not None and not room.camera_cues:
        target_y = room.demo_walk_to_y if room.demo_walk_to_y is not None else 100
        parts.append(f"        walkActorTo(VAR_EGO, {room.demo_walk_to_x}, {target_y});\n")
    if room.goal_text is not None:
        parts.append(say(f"room.{room.name.lower()}.goal", room.goal_text, 8))
    parts.append("    }\n")
    parts.append("}\n")
    return "".join(parts)


def write_room_sources(room: RoomAsset, directory: Path, *, authored_arrival: bool = False,
                       use_source_ids=(), inventory_icon_pixels: dict[str, bytes] | None = None,
                       combination_bindings=None, traversed_passages=frozenset(),
                       verb_icon_ids=frozenset(), object_arrival: bool = False, shared_route_aliases=None,
                       initial_class_symbols=None, classic_presentation=None) -> tuple[Path, Path]:
    """Write independent ScummC room inputs, never claim a linked game."""
    binary = indexed_bmp(room)
    source = scummc_room_source(room, authored_arrival=authored_arrival, use_source_ids=use_source_ids,
                                combination_bindings=combination_bindings,
                                traversed_passages=traversed_passages, object_arrival=object_arrival,
                                shared_route_aliases=shared_route_aliases, initial_class_symbols=initial_class_symbols,
                                classic_presentation=classic_presentation)
    directory.mkdir(parents=True, exist_ok=True)
    bmp = directory / f"{room.name}.bmp"
    scc = directory / f"{room.name}.scc"
    bmp.write_bytes(binary)
    scc.write_text(source, encoding="utf-8")
    for plane in room.zplanes:
        (directory / f"{room.name}Z{plane.index:02}.bmp").write_bytes(
            _binary_mask_bmp(room.geometry.room_width, room.geometry.room_height,
                         plane.pixels)
        )
    if room.walkboxes:
        if room.native_boxedit is None:
            (directory / f"{room.name}.box").write_bytes(_native_box_file(room))
        else:
            files = native_boxedit_compiler_files(_native_extracted_resource(room))
            (directory / f"{room.name}.box").write_bytes(files.boxd)
            (directory / f"{room.name}.boxm").write_bytes(files.boxm)
            (directory / f"{room.name}.scal").write_bytes(files.scal)
    for hotspot in room.hotspots:
        if hotspot.sprite_pixels is not None:
            for state, image in hotspot.image_states():
                stem = object_image_stem(hotspot.id, state)
                (directory / f"{stem}.bmp").write_bytes(
                    _indexed_bmp(hotspot.width, hotspot.height, image.pixels, room.palette))
                for layer, mask in enumerate(image.masks, start=1):
                    (directory / f"{stem}Z{layer:02}.bmp").write_bytes(
                        _binary_mask_bmp(hotspot.width, hotspot.height, mask))
            if hotspot.pickup:
                # The inherited SCUMM verb UI allocates 40x16 pixels per item.
                # Use the same source sprite, centered on a GUI-blue backdrop.
                icon_width, icon_height = 40, 16
                x_offset = (icon_width - hotspot.width) // 2
                icon_pixels = bytearray(icon_width * icon_height)
                sprite = (inventory_icon_pixels or {}).get(hotspot.id, hotspot.sprite_pixels)
                for y in range(hotspot.height):
                    start = y * icon_width + x_offset
                    icon_pixels[start:start + hotspot.width] = sprite[y * hotspot.width:(y + 1) * hotspot.width]
                (directory / f"Inv_{hotspot.id}.bmp").write_bytes(
                    _indexed_bmp(icon_width, icon_height, bytes(icon_pixels), room.palette)
                )
                if hotspot.id in verb_icon_ids:
                    from .scumm_verb_presentation import (VERB_ICON_WIDTH, VERB_ICON_HEIGHT,
                                                          verb_icon_object, verb_icon_pixels)
                    for disabled in (False, True):
                        pixels = verb_icon_pixels(sprite, (hotspot.width, hotspot.height), disabled=disabled)
                        name = verb_icon_object(hotspot.id, disabled=disabled)
                        (directory / f"{name}.bmp").write_bytes(
                            _indexed_bmp(VERB_ICON_WIDTH, VERB_ICON_HEIGHT, pixels, room.palette))
    return bmp, scc


def _chunk(tag: bytes, payload: bytes) -> bytes:
    return tag + struct.pack(">I", len(payload) + 8) + payload


def _native_box_file(room: RoomAsset) -> bytes:
    """ScummC scc_roobj_set_boxd input: named `boxd` plus BOXM and SCAL.

    The lowercase `boxd` format contains name-prefixed entries; ScummC adds
    reserved box zero itself and then reads BOXM and SCAL from the same file.
    The uppercase `BOXD` input form does *not* load these trailing chunks.
    Each BOXM row is run-length encoded as
    (first destination, last destination, next-hop) triples, 0xff terminated.
    """
    _validate(room)
    _validate_stock_v6_zplanes(room)
    if room.native_boxedit is not None:
        return write_boxedit(_native_extracted_resource(room))
    boxes = bytearray()
    for box in room.walkboxes:
        coordinates = [number for point in box.corners for number in point]
        boxes.append(len(box.name_bytes))
        boxes.extend(box.name_bytes)
        native_scale = (0x8000 | (box.scale_slot - 1)) if box.scale_slot is not None else box.scale
        boxes.extend(struct.pack("<8hBBH", *coordinates, box.mask, box.flags, native_scale))
    boxd = _chunk(b"boxd", bytes(boxes))
    matrix = _room_matrix_bytes(room) or _encode_box_routes(_effective_box_routes(room))
    scal = _room_scale_bytes(room)
    return boxd + _chunk(b"BOXM", matrix) + _chunk(b"SCAL", scal)


def _effective_box_routes(room: RoomAsset) -> tuple[tuple[int | None, ...], ...]:
    if room.box_routes:
        return room.box_routes
    # Default is conservative: no inferred connection to any other geometry.
    count = len(room.walkboxes) + 1
    return tuple(tuple(i if i == j else None for j in range(count)) for i in range(count))


def _native_extracted_resource(room: RoomAsset) -> BoxEditResource:
    layout = room.native_boxedit
    if layout is None:
        raise ValueError("Keine Original-BOXD-Darstellung für diesen Raum gespeichert")
    boxes = tuple(BoxEditEntry(box.name_bytes, box.corners, box.mask, box.flags,
                              (0x8000 | (box.scale_slot - 1)) if box.scale_slot is not None else box.scale)
                  for box in room.walkboxes)
    routes = _effective_box_routes(room)
    matrix = _room_matrix_bytes(room) or _encode_box_routes(routes)
    return BoxEditResource("BOXD", boxes, layout.reserved_zero, routes, matrix,
                           _room_scale_bytes(room), False, layout.trailing_order)


def _encode_box_routes(routes: tuple[tuple[int | None, ...], ...]) -> bytes:
    matrix = bytearray()
    for row in routes:
        index = 0
        while index < len(row):
            destination = row[index]
            if destination is None:
                index += 1
                continue
            last = index
            while last + 1 < len(row) and row[last + 1] == destination:
                last += 1
            matrix.extend((index, last, destination))
            index = last + 1
        matrix.append(255)
    if matrix.startswith(b"\xff"):
        matrix.insert(0, 255)
    return bytes(matrix)


def _room_matrix_bytes(room: RoomAsset) -> bytes | None:
    """Reuse an imported compressed representation only for its active routes."""
    raw = room.box_matrix_bytes
    if raw is not None and room.box_routes:
        try:
            if decode_box_routes(raw, len(room.walkboxes) + 1) == room.box_routes:
                return raw
        except ValueError:
            pass
    return None


def _room_scale_bytes(room: RoomAsset) -> bytes:
    if room.scale_curves:
        fields = bytearray(32)
        for curve in room.scale_curves:
            struct.pack_into("<HHHH", fields, (curve.slot - 1) * 8,
                             curve.scale1, curve.y1, curve.scale2, curve.y2)
        scal = bytes(fields)
    else:
        scal = room.scale_slots if room.scale_slots is not None else bytes(32)
    return scal


def _align_inventory_icon_palettes(rooms: tuple[RoomAsset, ...]) -> tuple[tuple[RoomAsset, ...], dict[str, bytes]]:
    """Verb icons use the active room palette, not their original room's RGBs.

    Preserve existing indexed room art and cycles. Only remap icon pixels
    whose colors disagree across rooms, appending shared export-only slots.
    """
    start = max(len(room.palette) for room in rooms)
    next_slot = start
    additions: dict[tuple[int, int, int], int] = {}
    icons: dict[str, bytes] = {}
    cycled = {index for room in rooms for cycle in room.palette_cycles
              for index in range(cycle.first, cycle.last + 1)}
    recolored = cycled | {index for room in rooms for variant in room.palette_sets for index, _ in variant.changes}
    for room in rooms:
        for hotspot in room.hotspots:
            if not hotspot.pickup or hotspot.sprite_pixels is None:
                continue
            mapping = bytearray(range(256))
            for index in sorted(set(hotspot.sprite_pixels) - {0}):
                color = room.palette[index]
                if index not in recolored and all(index < len(other.palette)
                        and other.palette[index] == color for other in rooms):
                    continue
                if color not in additions:
                    if next_slot == 256:
                        raise ValueError("No shared inventory icon palette slot available in native export")
                    additions[color] = next_slot
                    next_slot += 1
                mapping[index] = additions[color]
            if any(mapping[index] != index for index in set(hotspot.sprite_pixels)):
                icons[hotspot.id] = hotspot.sprite_pixels.translate(bytes(mapping))
    if additions:
        rooms = tuple(replace(room, palette=room.palette
                              + ((0, 0, 0),) * (start - len(room.palette))
                              + tuple(additions))
                      for room in rooms)
    return rooms, icons


def write_game_sources(rooms: tuple[RoomAsset, ...], directory: Path,
                       *, endings: tuple[dict, ...] = (), verb_icon_ids=frozenset(), shared_route_aliases=None,
                       classic_presentation=None) -> tuple[tuple[Path, Path], ...]:
    """Validate all destinations before writing any linked-room source files."""
    validate_project_room_count(len(rooms))
    names = [room.name for room in rooms]
    if len(names) != len(set(names)):
        raise ValueError("Duplicate room name")
    rooms_by_name = {room.name: room for room in rooms}
    for room in rooms:
        _validate(room)
        _validate_stock_v6_zplanes(room)
        validate_inventory_references(room, rooms_by_name)
        for rule in room.use_rules:
            if rule.destination_room is not None and rule.destination_room not in names:
                raise ValueError(f"Unknown destination room: {rule.destination_room}")
        for hotspot in room.hotspots:
            validate_exit_destination(hotspot, rooms_by_name)
    validate_combination_references(rooms)
    traversed_passages = tracked_passages(rooms)
    goal_count = sum(room.goal_text is not None for room in rooms)
    if goal_count > 1 or (not endings and goal_count != 1):
        raise ValueError("A game needs exactly one goal room unless an explicit ending is authored")
    pickup_ids = [h.id for room in rooms for h in room.hotspots if h.pickup]
    if len(pickup_ids) != len(set(pickup_ids)):
        raise ValueError("Duplicate global inventory identifier")
    arrival_rooms = {h.exit_destination for room in rooms for h in room.hotspots
                     if h.arrival_position is not None}
    native_arrivals = object_arrival_rooms(rooms)
    sources = inventory_use_sources(rooms)
    rooms, icons = _align_inventory_icon_palettes(rooms)
    initial_class_symbols = initial_object_class_symbols(rooms)
    generated = tuple(write_room_sources(room, directory, authored_arrival=room.name in arrival_rooms,
                                        use_source_ids={item for owner, item in sources if owner == room.name},
                                        inventory_icon_pixels=icons, verb_icon_ids=verb_icon_ids,
                                        combination_bindings=room_combination_bindings(room.name, rooms),
                                        traversed_passages=traversed_passages,
                                        object_arrival=room.name in native_arrivals, shared_route_aliases=shared_route_aliases,
                                        initial_class_symbols=initial_class_symbols,
                                        classic_presentation=classic_presentation)
                      for room in rooms)
    inventory = {(room.name, hotspot.id): (room, hotspot)
                 for room in rooms for hotspot in room.hotspots if hotspot.pickup}
    goal_room = next((room for room in rooms if room.goal_text is not None), None)
    # Fixture-only runtime assertions: every additional inventory prerequisite
    # must be acquired before the use rule can open its target. The palette
    # colors identify sprites in screenshots without knowing story item names.
    gates = []
    fixture_combinations = []
    fixture_route = []
    fixture_rooms = {}
    for room in rooms:
        fixture_rooms[room.name] = {
            "width": room.geometry.room_width,
            "viewport_width": room.geometry.viewport_width,
        }
        pickups = {hotspot.id: hotspot for hotspot in room.hotspots if hotspot.pickup}
        for rule in room.combine_rules:
            def ingredient(reference):
                origin, hotspot = inventory[_inventory_origin(room.name, reference)]
                return {"item_id": hotspot.id,
                        **({"room_id": origin.name} if origin.name != room.name else {}),
                        "rgb": list(origin.palette[hotspot.sprite_pixels[0]]),
                        "world_x": hotspot.x, "world_y": hotspot.y}
            fixture_combinations.append({"room_id": room.name,
                "ingredients": [ingredient(item_id) for item_id in (rule.first_id, rule.second_id)],
                "result": {"item_id": rule.result_id,
                           "rgb": list(room.palette[pickups[rule.result_id].sprite_pixels[0]]),
                           "world_x": pickups[rule.result_id].x,
                           "world_y": pickups[rule.result_id].y}})
        for rule in room.use_rules:
            source_room, source = inventory[_inventory_origin(room.name, rule.item_id)]
            assert source.sprite_pixels is not None
            destination = next(h.exit_destination for h in room.hotspots if h.id == rule.target_id)
            # Local UseRules alter in-room objects, not room transitions.
            if destination is not None:
                fixture_route.append({"room_id": room.name, "item_id": source.id,
                                      "rgb": list(source_room.palette[source.sprite_pixels[0]]),
                                      "next_room_id": destination})
            for item_id in rule.requires_inventory:
                owner, hotspot = inventory[_inventory_origin(room.name, item_id)]
                assert hotspot.sprite_pixels is not None
                color_index = hotspot.sprite_pixels[0]
                gates.append({"item_id": hotspot.id, "rgb": list(owner.palette[color_index])})
    goal = ({"condition": "end_game", "endings": endings,
             **({key: endings[0][key] for key in ("room_id", "hotspot_id", "verb")}
                if len(endings) == 1 else {})} if endings else
            {"condition": "enter_room", "room_id": goal_room.name,
             "description": goal_room.goal_text,
             "fixture_probe_rgb": goal_room.palette[goal_room.pixels[0]]})
    (directory / "game-goal.json").write_text(
        json.dumps({**goal,
                    "fixture_room_geometry": fixture_rooms,
                    "fixture_inventory_gates": gates,
                    "fixture_combinations": fixture_combinations,
                    "fixture_route": fixture_route}, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    (directory / "inventory-ids.txt").write_text(",".join(sorted(pickup_ids)) + "\n", encoding="ascii")
    return generated


def scrolling_fixture() -> RoomAsset:
    """A synthetic two-screen-wide room with distinct left/right regions."""
    width, height = 640, 200
    pixels = bytes(1 if y >= 150 else (2 if x >= 320 else 0)
                   for y in range(height) for x in range(width))
    # An 8-bit golden key silhouette, with orange sky matching its room area.
    key = bytes(3 if (2 <= y <= 4 and 1 <= x <= 5) or (y == 3 and 5 <= x <= 14)
                or (x in (11, 14) and y in (4, 5)) else 2
                for y in range(16) for x in range(16))
    door = bytes(4 if x in (0, 15) or y in (0, 15) else 1
                 for y in range(16) for x in range(16))
    open_door = bytes(5 if x in (0, 15) or y in (0, 15) else 2
                      for y in range(16) for x in range(16))
    return RoomAsset("Harbor", RoomGeometry(width, height, 320, 200), pixels,
                     ((70, 130, 190), (95, 60, 35), (240, 175, 95), (255, 220, 75),
                      (60, 220, 90), (50, 220, 220)),
                     (RoomHotspot("Key", "the key", "A rusty key.", 355, 100, 16, 16, True, key),
                      RoomHotspot("Door", "the door", "A locked door.", 450, 100, 16, 16, False, door,
                                  open_sprite_pixels=open_door, exit_destination="Cellar")),
                     demo_walk_to_x=540,
                     use_rules=(UseRule("Key", "Door", "The door is unlocked.",
                                        open_target=True),))


def destination_fixture() -> RoomAsset:
    """The second room verifies a real engine transition after the puzzle."""
    width, height = 320, 200
    palette = ((70, 130, 190), (95, 60, 35), (240, 175, 95), (255, 220, 75),
               (60, 220, 90), (120, 70, 180))
    stairs = bytes(4 if x in (0, 15) or y in (0, 15) else 1
                   for y in range(16) for x in range(16))
    return RoomAsset("Cellar", RoomGeometry(width, height, 320, 200), bytes([5]) * (width * height), palette,
                     hotspots=(RoomHotspot("Stairs", "stairs to the harbor", "The way back.",
                                           125, 100, 16, 16, sprite_pixels=stairs,
                                           exit_destination="Harbor"),),
                     goal_text="You reached the cellar. Puzzle solved!")


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python -m adventure_studio.scumm_assets OUTPUT_DIRECTORY")
        return 2
    for generated in write_game_sources((scrolling_fixture(), destination_fixture()), Path(sys.argv[1])):
        for path in generated:
            print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

