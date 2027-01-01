"""Versioned authoring document for Story and its native Actor/action layer.

Story remains the source of room content. Native assets and actions are stored
once, without duplicating unchanged generated room bitmaps.
"""

from __future__ import annotations

import json

from .localization import canonical_catalog_json, parse_catalog
from .scumm_project import GameDocument, canonical_json, parse_document
from .story_document import canonical_story_json, parse_story_document
from .studio_sequences import compose_story_project, validate_background_width
from .studio_language_expansion import LanguageExpansion, decode_language_expansion, encode_language_expansion


NATIVE_FIELDS = frozenset(("costumes", "actors", "animation_rules",
                           "animation_input_rules", "animation_triggers",
                           "interaction_sequences", "music_assets", "music_groups", "sound_assets",
                           "default_voice_language", "dialogue_voice_cues",
                           "dialogue_animation_cues", "speaking_sequence_templates",
                           "ego_costume", "custom_charset", "alternate_charset", "device_sound_assets", "room_cues", "inventory_layout", "state_lists", "state_grids", "cursor_appearance", "verb_icons", "custom_verbs", "shared_room_routes", "cursor_action_order", "starting_inventory", "starting_inventory_owners", "object_classes", "named_calculations", "checkpoint_music_modes", "classic_action_labels"))
ROOM_OVERRIDE_FIELDS = frozenset(("geometry", "pixels", "palette", "authored_background", "palette_cycles", "palette_sets",
                                  "hotspots", "use_rules", "zplanes", "walkboxes", "box_routes",
                                  "box_matrix_bytes", "native_boxedit", "scale_slots", "scale_curves", "camera_cues", "demo_walk_to_x",
                                  "demo_walk_to_y", "ego_start_x", "ego_start_y", "music_id", "room_trns_index", "story_subtitles", "music_start_on_entry"))


def _require_embedded_music(document: GameDocument) -> None:
    """Combined Studio saves must be self-contained, unlike native fixtures."""
    music_ids = {asset.id for asset in document.music_assets}
    for room in document.rooms:
        if room.music_id is not None and room.music_id not in music_ids:
            raise ValueError(f"Missing Studio music asset: {room.name}/{room.music_id}")


def canonical_studio_project(story_raw: str, native_raw: str | None = None,
                             language_catalog_raw: str | None = None, *,
                             language_expansion: LanguageExpansion | None = None) -> str:
    """Store the current validated Story plus native authoring data in one file."""
    story = canonical_story_json(parse_story_document(story_raw))
    native = compose_story_project(story, native_raw)
    _require_embedded_music(parse_document(native))
    project = json.loads(native)
    layer = {name: project[name] for name in sorted(NATIVE_FIELDS) if name in project}
    authored_sequences = [item for item in layer.get("interaction_sequences", [])
                          if not item.get("story_generated", False)]
    if authored_sequences:
        layer["interaction_sequences"] = authored_sequences
    else:
        layer.pop("interaction_sequences", None)
    generated = {r["name"]: r for r in json.loads(compose_story_project(story))["rooms"]}
    overrides = {}
    for room in project["rooms"]:
        original = generated[room["name"]]
        fields = {key: room.get(key) for key in sorted(ROOM_OVERRIDE_FIELDS)
                  if room.get(key) != original.get(key)}
        if fields:
            overrides[room["name"]] = fields
    if overrides:
        layer["room_overrides"] = overrides
    data = {"format_version": 1, "story": json.loads(story), "native": layer}
    if language_catalog_raw is not None:
        catalog = parse_catalog(language_catalog_raw)
        data["format_version"] = 2
        data["language_catalog"] = json.loads(canonical_catalog_json(catalog))
        if language_expansion is not None:
            data["format_version"] = 3
            data["language_expansion"] = encode_language_expansion(catalog, language_expansion)
    elif language_expansion is not None:
        raise ValueError("Ein Sprachentwurf braucht einen vorhandenen Katalog.")
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n"


def parse_studio_project(raw: str) -> tuple[str, str]:
    """Return the editable Story and native GameDocument."""
    story, native, _ = parse_studio_project_with_catalog(raw)
    return story, native


def parse_studio_project_with_catalog(raw: str) -> tuple[str, str, str | None]:
    """Legacy loads must not turn a pending language into a playable project."""
    story, native, catalog, expansion = parse_studio_project_with_language_expansion(raw)
    if expansion is not None:
        raise ValueError("Dieses Projekt enthält eine noch nicht aktivierte Zielsprache. Bitte im normalen Studio öffnen.")
    return story, native, catalog


def parse_studio_project_with_language_expansion(raw: str) -> tuple[str, str, str | None, LanguageExpansion | None]:
    """Restore all Studio authoring data, keeping work in progress outside the catalog."""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as error:
        raise ValueError("Invalid Studio project JSON") from error
    fields = {"format_version", "story", "native"}
    version = data.get("format_version") if isinstance(data, dict) else None
    if type(version) is not int or version not in (1, 2, 3):
        raise ValueError("Unsupported Studio project document")
    if version >= 2:
        fields.add("language_catalog")
    if version == 3:
        fields.add("language_expansion")
    if set(data) != fields:
        raise ValueError("Unsupported Studio project document")
    catalog = (parse_catalog(json.dumps(data["language_catalog"], ensure_ascii=False, separators=(",", ":")))
               if version >= 2 else None)
    expansion = decode_language_expansion(catalog, data["language_expansion"]) if version == 3 else None
    layer = data["native"]
    if not isinstance(layer, dict) or set(layer) - (NATIVE_FIELDS | {"room_overrides"}):
        raise ValueError("Unknown native Studio authoring field")
    story = canonical_story_json(parse_story_document(json.dumps(data["story"])))
    generated = json.loads(compose_story_project(story))
    overrides = layer.get("room_overrides", {})
    if not isinstance(overrides, dict) or set(overrides) - {r["name"] for r in generated["rooms"]}:
        raise ValueError("Unknown native Studio room override")
    for room in generated["rooms"]:
        fields = overrides.get(room["name"], {})
        if not isinstance(fields, dict) or set(fields) - ROOM_OVERRIDE_FIELDS:
            raise ValueError("Unknown native Studio room authoring field")
        if (set(fields) & {"geometry", "pixels", "palette"}) and fields.get("authored_background") is not True:
            raise ValueError("Room background override needs authored background flag")
        if "geometry" in fields:
            geometry = fields["geometry"]
            if not isinstance(geometry, dict) or {**geometry, "width": room["geometry"]["width"]} != room["geometry"] or "width" not in geometry:
                raise ValueError("Only horizontal room extension is supported")
            validate_background_width(room["geometry"]["width"], geometry["width"])
        for key, value in fields.items():
            if value is None and key != "demo_walk_to_x":
                room.pop(key, None)
            else:
                room[key] = value
    authored_sequences = layer.get("interaction_sequences", [])
    if (not isinstance(authored_sequences, list) or any(not isinstance(item, dict)
            or item.get("story_generated", False) for item in authored_sequences)):
        raise ValueError("Studio interaction layer may contain only authored sequences")
    sequences = [*generated.get("interaction_sequences", []), *authored_sequences]
    generated.update({key: value for key, value in layer.items()
                      if key in NATIVE_FIELDS and key != "interaction_sequences"})
    if sequences:
        generated["interaction_sequences"] = sequences
    document = parse_document(json.dumps(generated))
    _require_embedded_music(document)
    return story, canonical_json(document), canonical_catalog_json(catalog) if catalog else None, expansion
