"""Optional Gradio authoring UI over the validated story-service boundary.

Run: python -m adventure_studio.studio_gradio
Offline editing works without API credentials; AI is explicit opt-in.
"""

from __future__ import annotations

import tempfile
import subprocess
import os
import json
from dataclasses import replace
from hashlib import sha256
from math import isfinite
from pathlib import Path

from .scumm_actor_movement_animation import MOVEMENT_ANIMATION_KINDS
from .scumm_project import (
    PUZZLE_FLAG_ACTIONS, puzzle_flag_label, puzzle_flag_names, puzzle_flag_form_choices,
    puzzle_flag_form_target, puzzle_flag_form_value,
)
from .scumm_project import REMOVE_PLACED_PROP_KIND, STOP_OTHER_SCRIPTS_KIND
from .scumm_room_object_start import (START_ROOM_OBJECT_KIND, STOP_ROOM_OBJECT_KIND,
                                     room_object_start_choices, room_object_stop_choices)
from .scumm_walk_target import (FACE_ACTOR_KIND, FACE_OBJECT_KIND, NAMED_TARGET_KINDS, PLACE_OBJECT_KIND,
                                WALK_TO_ACTOR_KIND, WALK_TO_OBJECT_KIND)

from .studio_catalog import relationship_svg, story_catalog
from .studio_charset_preview_controls import build_charset_preview_controls
from .studio_walkbox_lifecycle import remove_room_walkbox
from .scumm_palette_transition import ROOM_PALETTE_TRANSITION_KIND
from .scumm_cursor import CAPTURE_PLAYFIELD_CURSOR, OBJECT_IMAGE_CURSOR, RESTORE_PROJECT_CURSOR
from .scumm_stamp_room_object import STAMP_ROOM_OBJECT
from .scumm_room_shadow import (
    ACTOR_SHADOW_ON_KIND, ACTOR_SHADOW_OFF_KIND, ROOM_SHADOW_KIND, shadow_source_from_fields,
)
from .scumm_actor_point_query import ACTOR_AT_POINT_KIND, ANY_ACTOR
from .scumm_playfield_pixel import PLAYFIELD_PIXEL_VALUE
from .scumm_palette_lookup import PALETTE_LOOKUP_KIND
from .scumm_player_switch import ORIGINAL_PLAYER, SWITCH_PLAYER_KIND
from .scumm_game_state_sample import GAME_STATE_VALUE_KIND, game_state_source_choices
from .scumm_room_box_queries import ROOM_BOX_ACTIONS, RoomBoxQueryKind
from .scumm_held_key import HELD_KEY_ACTION, HELD_KEY_NAMES
from .scumm_actor_local_value import ACTOR_VALUE_READ_KIND, ACTOR_VALUE_SET_KIND
from .scumm_actor_approach_width import ACTOR_APPROACH_WIDTH_READ, ACTOR_APPROACH_WIDTH_SET
from .scumm_actor_leave import ACTOR_LEAVE_KIND
from .scumm_actor_reset import ACTOR_RESET_KIND, ACTOR_RESET_MODES
from .scumm_actor_paths import ACTOR_PATH_KINDS
from .scumm_queued_actor_turn import HOLD_FIGURE_FACING_KIND, RELEASE_FIGURE_FACING_KIND, TURN_FIGURE_KIND
from .scumm_custom_verbs import ACTION_BAR_POSITION_LABELS, ACTION_BAR_SLOT_LABELS
from .scumm_action_room_image import ACTION_ROOM_IMAGE_KIND, RESTORE_ACTION_LABEL_KIND
from .scumm_frame_wait import FRAME_WAIT_KIND
from .scumm_condition_groups import condition_group_spans, fold_condition_rows
from .studio_sequences import (SCRIPT_CACHE_LABELS, ROOM_CACHE_KINDS, REMAP_SHARED_ROOM_ROUTE_KIND, ROOM_EVICTION_HINT_KIND, ROOM_PRELOAD_KIND, SOUND_EFFECT_KINDS, object_rename_target_choices,
                               sequence_additional_conditions, sequence_condition_form, sequence_condition_groups)
from .studio_walkbox_predicate_choices import (is_walkbox_condition_target, walkbox_condition_choices,
                                               walkbox_condition_target)
from .studio_walkbox_history_controls import WalkboxHistoryControls
from .studio_walkbox_naming_controls import build_walkbox_naming_controls
from .studio_walkbox_group_controls import build_walkbox_group_controls
from .studio_raw_pcm_sound_controls import build_raw_pcm_controls
from .studio_native_device_sound_controls import build_device_sound_controls
from .studio_walkbox_exchange_controls import build_walkbox_exchange_controls
from .studio_walkbox_flag_controls import build_walkbox_flag_controls
from .studio_walkbox_scaling_controls import build_walkbox_scaling_controls
from .studio_ai_review_controls import build_ai_review_controls
from .studio_service import (accept_proposal, add_named_inventory_recipe, add_room_item, change_item, change_item_giver,
                             change_dialogue_line, change_dialogue_facing, change_dialogue_answer_list, extend_dialogue_line, save_dialogue_topic,
                             add_dialogue_choice, change_dialogue_choice, extend_dialogue_choice,
                             change_position, change_puzzle, change_scene, change_inventory_recipe,
                             describe_story, item_position, prepare_proposal,
                             report_text, scene_preview, translation_draft, validate_translation_draft)
from .story_document import canonical_story_json, parse_story_document
from .studio_export import export_playable, export_native_project
from .scumm_assets import MAX_OBJECT_IMAGE_STATE
from .scumm_assets import DEFAULT_INVENTORY_LAYOUT, inventory_layout
from .scumm_project import INTERACTION_SEQUENCE_CHOICES, MAX_OBJECT_WINDOW_SECONDS, OBJECT_FALLBACK_LABEL, OBJECT_FALLBACK_VERB
from .scumm_room_cycle_speed import native_cycle_ticks
from .studio_sequences import (actor_animations, append_sequence_step, append_selected_sequence_step, bind_use_sequence,
                               modify_sequence_step,
                               replace_sequence_step, sequence_step_fields,
                               set_sequence_condition,
                                sequence_inventory_requirements, set_sequence_inventory_requirements,
                               duplicate_sequence_variant, sequence_skip_enabled,
                               set_sequence_skippable, interaction_fallback_context, set_interaction_fallback,
                               sequence_scene_input_context, set_sequence_scene_input, sequence_playfield_context, set_sequence_playfield,
                               project_choices, sequence_choices, sequence_steps, ROOM_CYCLE_SPEED_KIND, ROOM_PALETTE_SWITCH_KIND,
                               compose_story_project, author_exit_position, author_exit_connection, native_hotspot_geometry, native_hotspot_click_position, author_hotspot_position, render_native_hotspot_preview, exit_arrival_info, exit_arrival_objects, exit_arrival_click_position, render_exit_arrival_preview, actor_placement_click_position, render_actor_placement_preview, import_room_music,
                               import_room_sound, import_room_background, import_room_zplane, new_room_zplane_draft, refresh_room_zplane_selection, room_zplane_selection_key, paint_room_zplane_draft, render_room_zplane_draft, commit_room_zplane_draft, remove_room_zplane, new_object_zplane_draft, load_object_zplane_draft, paint_object_zplane_draft, render_object_zplane_draft, commit_object_zplane_draft, remove_object_zplane, import_object_zplane, import_object_base_image, import_object_open_image, import_object_state_image, author_room_walkbox, author_room_walkbox_zplane, author_room_box_connections, author_room_walkbox_gate, author_use_rule, author_use_consumption, author_room_scale_curve, author_room_camera_plan, room_camera_form_values, camera_cue_text, room_camera_cue_steps, edit_room_camera_cues, ego_start_click_position, render_ego_start_preview,
                               ACTOR_MOVEMENT_KINDS, ACTOR_TRANSFER_KIND, OBJECT_MOVEMENT_KIND, object_movement_choices, CAMERA_POSITION_KINDS, CAMERA_SAVED_KINDS, CAMERA_FOLLOW_EGO_KIND, CAMERA_BOUND_KIND, CAMERA_RELEASE_KIND, PLAY_MENU_KINDS, CHECKPOINT_LABELS, CHECKPOINT_MUSIC_CHOICES, set_checkpoint_music_mode, DRAW_SCREEN_RECTANGLE_KIND, RESTORE_SCREEN_RECTANGLE_KIND, MUSIC_LEVEL_KIND, MUSIC_LOOP_KIND, MUSIC_LOOP_CLEAR_KIND, MUSIC_POSITION_KINDS, MUSIC_WAIT_KIND, STOP_ACTOR_KIND, WAIT_ACTOR_REDRAW_KIND, WAIT_ACTOR_DRAW_IDLE_KIND, WAIT_ANIMATION_MARKER_KIND, WAIT_ROOM_OBJECT_KIND, camera_pan_click_x, camera_pan_viewport, render_camera_pan_preview, object_movement_click_position, render_object_movement_preview, action_movement_room, transfer_plane_choices, transfer_preview_plane, action_movement_click_position, render_action_movement_preview, validate_action_movement_draft, room_scale_form_values, scale_curve_click, render_room_scale_preview, scale_preview_mask_index, scale_object_state_choices, edit_scale_object_layers, edit_scale_actor_poses, room_walkbox_form_values, refresh_walkbox_mask_selection, refresh_walkbox_geometry_selection, room_box_connections_context, refresh_room_box_connections, walkbox_link_click_index, edit_room_box_links, render_room_box_links_preview, room_walkbox_gate_form_values, render_room_walkbox_preview, edit_room_walkbox_draft,
                               room_sound_ids, room_action_sound_ids, assign_room_device_sound, room_device_sound_scope,
                               edit_voice_variant, set_default_voice_language,
                               dialogue_voice_lines, edit_dialogue_voice,
                               dialogue_animation_lines, dialogue_animation_choices,
                               dialogue_speaking_frame_selection, dialogue_speaking_frame_preview,
                                dialogue_direction_animation_preview,
                               assign_dialogue_speaking_frame,
                               assign_dialogue_speaking_sequence,
                               save_dialogue_speaking_template,
                               dialogue_speaking_template_choices,
                               dialogue_speaking_template_preview,
                               dialogue_speaking_template_animation_preview,
                               dialogue_speaking_draft_animation_preview,
                               edit_dialogue_speaking_draft,
                               dialogue_speaking_draft_step_preview,
                               rename_dialogue_speaking_template,
                               update_dialogue_speaking_template,
                               load_dialogue_speaking_template_for_editing,
                               delete_dialogue_speaking_template,
                               apply_dialogue_speaking_template,
                               assign_dialogue_direction_speaking_sequence,
                               dialogue_speaking_sequence_selection,
                               discard_dialogue_speaking_draft,
                               discard_selected_dialogue_speaking_draft,
                               save_all_dialogue_speaking_drafts,
                               dialogue_speaking_timeline, edit_dialogue_speaking_timeline,
                               dialogue_speaking_timeline_preview,
                               dialogue_animation_phase_selection,
                               edit_dialogue_animation_phases, edit_dialogue_animation)
from .studio_actors import actor_pose_directions, actor_pose_animation_choices, actor_pose_frame_choices, render_scaled_actor_pose
from .studio_sequences import (dialogue_ending_animation_selection,
                               switch_dialogue_speaking_draft,
                               record_dialogue_speaking_draft,
                               unsaved_dialogue_speaking_draft_entries,
                               edit_dialogue_ending_animation,
                               dialogue_ending_timeline,
                               edit_dialogue_ending_timeline, dialogue_ending_timeline_preview,
                               import_dialogue_png_frame,
                               dialogue_png_batch_preview, import_dialogue_png_batch,
                               dialogue_png_batch_order, move_dialogue_png_batch_frame,
                               remove_dialogue_png_batch_frame,
                               dialogue_png_batch_excluded, restore_dialogue_png_batch_frame,
                               dialogue_png_batch_animation_preview,
                               dialogue_png_batch_preflight, dialogue_png_batch_image_diagnostics,
                               dialogue_png_batch_frame_preview, step_dialogue_png_batch_frame,
                               replace_dialogue_png_batch_frame,
                               dialogue_png_batch_selected_frame_id,
                               set_dialogue_png_batch_frame_id,
                               suggest_dialogue_png_batch_frame_id,
                               resolve_dialogue_png_batch_frame_ids,
                               stage_dialogue_png_sprite_sheet,
                               dialogue_png_sprite_sheet_preview,
                               dialogue_png_sprite_sheet_animation_preview,
                               dialogue_png_sprite_sheet_order,
                               dialogue_png_sprite_sheet_sequence,
                               dialogue_png_sprite_sheet_playback_frames,
                               edit_dialogue_png_sprite_sheet_sequence,
                               track_dialogue_png_sprite_sheet_undo,
                               undo_dialogue_png_sprite_sheet_edit,
                               redo_dialogue_png_sprite_sheet_edit,
                               dialogue_png_sprite_sheet_history_choices,
                               jump_dialogue_png_sprite_sheet_history,
                               change_dialogue_png_sprite_sheet_repetition,
                               move_dialogue_png_sprite_sheet_cell,
                               dialogue_costume_isolation_preview,
                               isolate_dialogue_speaker_costume)
from .scumm_project import canonical_json as canonical_project_json, parse_document
from .scumm_project import (assign_starting_inventory, game_variable_names, starting_inventory_choices,
                            starting_inventory_for, VALUE_COMPARISON_OPERATORS)
from .scumm_membership import choice_label, choices_text, membership_text
from .studio_room_workspace import room_workspace_preview
from .studio_project import canonical_studio_project, parse_studio_project_with_language_expansion
from .studio_language_expansion import language_expansion_origin, require_no_language_expansion
from .studio_linked_costume import add_linked_costume
from .studio_actors import (add_actor, add_recovered_costume, actor_summary, costume_names, costume_summary,
                            create_costume, add_costume_frame, add_costume_layer, costume_layer_names, set_costume_animation,
                            costume_frame_names, set_costume_speaking_pose,
                            set_costume_direction_speaking_pose, set_costume_direction_speaking_sequence,
                            costume_direction_speaking_frame,
                            move_actor, costume_animation_steps,
                            costume_timeline_images, edit_costume_timeline,
                            render_costume_preview, set_actor_initial_zclip, set_actor_room_zclip,
                            set_actor_costume, set_ego_costume, set_actor_talk_target,
                            set_actor_talk_cue, set_actor_walk_cue)


EXAMPLE = Path(__file__).with_name("starter_story.json")


def scene_fields(raw: str, scene_id: str) -> tuple[str, str]:
    story = parse_story_document(raw)
    scene = next((s for s in story.scenes if s.id == scene_id), None)
    return (scene.title, scene.description) if scene else ("", "")


def item_fields(raw: str, item_id: str) -> tuple[str, str]:
    story = parse_story_document(raw)
    item = next((i for i in story.items if i.id == item_id), None)
    return (item.name, item.description) if item else ("", "")


def item_giver_fields(raw: str, item_id: str) -> dict:
    story = parse_story_document(raw)
    item = next((i for i in story.items if i.id == item_id), None)
    if item is None or item.role != "pickup":
        return {"choices": [], "value": None, "interactive": False}
    speakers = {n.speaker_id for d in story.dialogues for n in story.dialogue_nodes
                if n.id == d.entry_node_id and d.scene_id == item.scene_id}
    choices = [("Im Raum aufnehmen", "")] + [(c.name, c.id) for c in story.characters if c.id in speakers]
    choices += [(f"Rätsel lösen: {p.title} · {p.id}", "puzzle:"+p.id)
                for p in story.puzzles if p.scene_id==item.scene_id and p.requires]
    value = "puzzle:"+item.given_by_puzzle if item.given_by_puzzle else item.given_by or ""
    return {"choices": choices, "value": value, "interactive": True}


def item_reward_choice_fields(raw: str, item_id: str, giver_id: str | None = None) -> dict:
    story = parse_story_document(raw)
    item = next((i for i in story.items if i.id == item_id), None)
    if item is None or item.role != "pickup":
        return {"choices": [], "value": None, "interactive": False}
    giver = item.given_by if giver_id is None else giver_id
    nodes = {node.id: node for node in story.dialogue_nodes}
    dialogs = {dialogue.id for dialogue in story.dialogues if dialogue.scene_id == item.scene_id
               and nodes[dialogue.entry_node_id].speaker_id == giver}
    choices = [("Beim Gesprächsbeginn (bisheriger Ablauf)", "")] + [
        (f"{choice.id}: {choice.text}", choice.id) for choice in story.dialogue_choices
        if nodes[choice.node_id].dialogue_id in dialogs]
    return {"choices": choices, "value": (item.given_on_choice or "") if giver == item.given_by else "",
            "interactive": bool(giver and len(choices) > 1)}


def puzzle_inventory_choices(story):
    scenes = {scene.id: scene.title for scene in story.scenes}
    base = [(f"{item.name} ({scenes[item.scene_id]})", item.id)
            for item in story.items if item.role in ("pickup", "crafted")]
    from collections import Counter
    duplicates = Counter(label for label, _ in base)
    return [(f"{label} · {key}" if duplicates[label] > 1 else label, key) for label, key in base]


def puzzle_fields(raw: str, puzzle_id: str):
    story = parse_story_document(raw)
    puzzle = next((p for p in story.puzzles if p.id == puzzle_id), None)
    choices = puzzle_inventory_choices(story)
    key, *carried = puzzle.requires if puzzle and puzzle.requires else (None,)
    return (puzzle.title if puzzle else "", dict(choices=choices, value=key),
            dict(choices=[pair for pair in choices if pair[1] != key], value=carried))


def inventory_handover_summary(raw: str | None) -> str:
    """Show every existing Use rule, including generated non-consuming rules."""
    if raw is None:
        return "Keine"
    return "\n".join(f"{room.name}: {rule.item_id} → {rule.target_id}"
                     + (" (verbrauchen)" if rule.consume_item else " (behalten)")
                     for room in parse_document(raw).rooms for rule in room.use_rules) or "Keine"


def recipe_item_choices(story, roles, excluded=None):
    rooms = {scene.id: scene.title for scene in story.scenes}
    choices, seen = [], set()
    for item in story.items:
        if item.role not in roles or item.id == excluded:
            continue
        label = f"{item.name} ({rooms[item.scene_id]})"
        unique, serial = label, 2
        while unique in seen:
            unique = f"{label} · {serial}"
            serial += 1
        seen.add(unique)
        choices.append((unique, item.id))
    return choices


def recipe_editor(raw, recipe_id):
    import gradio as gr

    story = parse_story_document(raw)
    recipe = next((r for r in story.recipes if r.id == recipe_id), None)
    result = next((item.name for item in story.items if recipe and item.id == recipe.result_item_id), "")
    choices = recipe_item_choices(story, {"pickup", "crafted"}, recipe.result_item_id if recipe else None)
    return (recipe.title if recipe else "",
            gr.update(choices=choices, value=recipe.ingredients[0] if recipe else None),
            gr.update(choices=choices, value=recipe.ingredients[1] if recipe else None), result)


def dialogue_line_fields(raw: str, node_id: str) -> str:
    node = next((n for n in parse_story_document(raw).dialogue_nodes if n.id == node_id), None)
    return node.text if node else ""


def dialogue_facing_fields(raw: str, node_id: str) -> str | None:
    node = next((n for n in parse_story_document(raw).dialogue_nodes if n.id == node_id), None)
    return node.face_direction if node else None


def dialogue_choice_fields(raw: str, choice_id: str):
    story = parse_story_document(raw)
    choice = next((c for c in story.dialogue_choices if c.id == choice_id), None)
    if choice is None:
        return "", {"choices": [("Gespräch beenden", None)], "value": None}
    parent = next(n for n in story.dialogue_nodes if n.id == choice.node_id)
    return choice.text, {"choices": [("Gespräch beenden", None)] + [
        (n.id, n.id) for n in story.dialogue_nodes if n.dialogue_id == parent.dialogue_id],
        "value": choice.next_node_id}


def dialogue_speaker_fields(raw: str, node_id: str):
    story = parse_story_document(raw)
    node = next((n for n in story.dialogue_nodes if n.id == node_id), None)
    if node is None:
        return {"choices": [], "value": None}
    dialogue = next(d for d in story.dialogues if d.id == node.dialogue_id)
    return {"choices": [(character.name, character.id) for character in story.characters
                        if character.scene_id == dialogue.scene_id],
            "value": node.speaker_id}


def room_items(raw: str, scene_id: str) -> tuple[tuple[str, str], ...]:
    story = parse_story_document(raw)
    return tuple((item.name, item.id) for item in story.items
                 if item.scene_id == scene_id and item.role != "crafted")


def speaking_refresh_needed(target, saved, displayed_saved, session):
    """An unrelated project refresh must not overwrite live textbox input."""
    return target != (session or {}).get("target") or saved != displayed_saved


def prepare_native_story_position(story_raw: str, native_raw: str, room: str,
                                  hotspot: str, x: int, y: int):
    """Keep normal linked item placement in Story; validate the composed native result."""
    if hotspot not in {id_ for _, id_ in room_items(story_raw, room)}:
        raise ValueError("Nur Story-Gegenstände dieser Szene können so positioniert werden")
    selected = next((h for r in parse_document(native_raw).rooms if r.name == room
                     for h in r.hotspots if h.id == hotspot), None)
    if selected is None or selected.exit_destination is not None:
        raise ValueError("Raumausgänge über den nativen Ausgangseditor positionieren")
    x, y = native_hotspot_click_position(native_raw, room, hotspot, (x, y))
    edit = change_position(story_raw, hotspot, x, y)
    composed = compose_story_project(edit.story_json, native_raw)
    if native_hotspot_geometry(composed, room, hotspot) != (x, y, selected.width, selected.height):
        raise ValueError("Story-Position passt nicht zur nativen Objektgeometrie")
    return prepare_proposal(story_raw, edit)


def authored_room_widths(native_raw=None, linked=True):
    return ({room.name: room.geometry.room_width for room in parse_document(native_raw).rooms
             if room.authored_background} if native_raw and linked else None)


def position_fields(raw: str, item_id: str, room_widths=None) -> tuple[int, int]:
    if not item_id:
        return 0, 0
    try:
        return item_position(raw, item_id, room_widths=room_widths)
    except ValueError:
        position = next((p for p in parse_story_document(raw).placements if p.item_id == item_id), None)
        return (position.x, position.y) if position else (0, 0)


def position_context_label(raw: str, item_id: str, room_widths=None) -> str:
    if not item_id:
        return ""
    x,y=position_fields(raw,item_id,room_widths)
    return f"{item_id}: {x},{y}"


def render_scene(raw: str, scene_id: str, room_widths=None):
    from PIL import Image, ImageDraw

    width, height, pixels, palette, hotspots = scene_preview(raw, scene_id, room_widths=room_widths)
    image = Image.frombytes("P", (width, height), pixels)
    image.putpalette([component for rgb in palette for component in rgb]
                     + [0] * (3 * (256 - len(palette))))
    image = image.convert("RGB")
    draw = ImageDraw.Draw(image)
    for label, x, y, w, h in hotspots:
        draw.rectangle((x, y, x + w - 1, y + h - 1), outline=(255, 255, 255), width=1)
        draw.text((x, max(0, y - 12)), label, fill=(255, 255, 255))
    return image


def safe_render_scene(raw: str, scene_id: str, room_widths=None):
    try:
        return render_scene(raw, scene_id, room_widths)
    except (ValueError, ImportError):
        return None  # Authoring data is valid, but SCUMM preview is unavailable.


def catalog_view(raw: str, room_widths=None):
    """Shared overview after load and after each confirmed edit."""
    catalog = story_catalog(raw)
    gallery = []
    for scene_id, title, _chapter, _description in catalog.scenes:
        try:
            gallery.append((render_scene(raw, scene_id, room_widths), f"{title} ({scene_id})"))
        except (ValueError, ImportError):
            # The story bible may contain scenes not yet supported by the
            # deliberately bounded SCUMM adapter. Core installs also omit PIL.
            pass
    summary = (f"**{len(catalog.chapters)} Kapitel · {len(catalog.scenes)} Szenen · "
               f"{len(catalog.characters)} Figuren · {len(catalog.items)} Objekte · "
               f"{len(catalog.puzzles)} Rätsel · {len(catalog.recipes)} Rezepte · "
               f"{len(catalog.dialogues)} Dialoge · {len(catalog.assets)} Asset-Referenzen**\n\n"
               "Story-Raumvorschauen sind technische Vorschauen; eigene Raumhintergründe im nativen Tab ansehen. Referenzierte "
               "Charakterbilder und Sprachdateien werden noch nicht gerendert.")
    return (summary, list(catalog.chapters), list(catalog.scenes),
            list(catalog.characters), list(catalog.items), list(catalog.puzzles),
            list(catalog.recipes), list(catalog.dialogues), list(catalog.dialogue_nodes),
            list(catalog.dialogue_choices), list(catalog.assets), gallery, relationship_svg(raw))


_SPEAKING_DRAFT_UNLOAD_GUARD = """<script>
window.adventureStudioHasUnsavedSpeakingDrafts = function () {
    const field = (id) => document.querySelector(
        '#' + id + ' input, #' + id + ' textarea')?.value ?? '';
    const frames = (value) => value.trim()
        ? value.split(',').map((part) => part.trim()).join(',') : '';
    const cached = field('native-dialogue-session-unsaved') === '1';
    const active = frames(field('native-dialogue-speaking-sequence')) !==
        frames(field('native-dialogue-saved-sequence'));
    return cached || active;
};
window.addEventListener('beforeunload', function (event) {
    if (!window.adventureStudioHasUnsavedSpeakingDrafts()) return;
    event.preventDefault();
    event.returnValue = '';
});
</script>"""


def make_app():
    try:
        import gradio as gr
    except ImportError as exc:
        raise RuntimeError("Gradio ist nicht installiert: pip install -e '.[studio]'") from exc

    initial = canonical_story_json(parse_story_document(EXAMPLE.read_text(encoding="utf-8")))
    def selectors(raw: str, native_raw=None, linked=True):
        room_widths = authored_room_widths(native_raw, linked)
        view = describe_story(raw)
        scene = view.scenes[0][0]
        item = view.items[0][0] if view.items else None
        puzzle = view.puzzles[0][0] if view.puzzles else None
        story = parse_story_document(raw)
        recipes = story.recipes
        selected_recipe = recipes[0].id if recipes else None
        recipe_item_labels = {item_id: label for label, item_id in recipe_item_choices(story, {"pickup", "crafted"})}
        recipe_labels = [(" + ".join(recipe_item_labels[i] for i in r.ingredients)
                          + " → " + recipe_item_labels[r.result_item_id], r.id) for r in recipes]
        dialogue_nodes = story.dialogue_nodes
        node_id = dialogue_nodes[0].id if dialogue_nodes else None
        objects = room_items(raw, scene)
        selected_object = objects[0][1] if objects else None
        chapters = "\n".join(f"- {title} (`{id_}`)" for id_, title in view.chapters)
        path = " → ".join(view.playable_path)
        return (gr.update(choices=[(title, id_) for id_, title in view.scenes], value=scene),
                gr.update(choices=[(f"{name} ({scene_id})", id_) for id_, name, scene_id in view.items], value=item),
                gr.update(choices=[(title, id_) for id_, title in view.puzzles], value=puzzle),
                gr.update(choices=objects, value=selected_object),
                f"**Kapitel**\n{chapters}\n\n**Spielbarer Pfad:** {path}",
                *scene_fields(raw, scene), *item_fields(raw, item or ""),
                gr.update(**item_giver_fields(raw, item or "")),
                gr.update(**item_reward_choice_fields(raw, item or "")),
                *puzzle_editor(raw, puzzle or ""), *position_fields(raw, selected_object or "", room_widths),
                position_context_label(raw,selected_object or "",room_widths), safe_render_scene(raw, scene,room_widths),
                gr.update(choices=[(f"{n.speaker_id}: {n.text[:48]}", n.id) for n in dialogue_nodes],
                          value=node_id),
                dialogue_line_fields(raw, node_id or ""),
                gr.update(**dialogue_speaker_fields(raw, node_id or "")), node_id or "", *catalog_view(raw,room_widths),
                gr.update(choices=recipe_labels, value=selected_recipe),
                *recipe_editor(raw, selected_recipe),
                gr.update(choices=[(title, id_) for id_, title in view.scenes], value=scene),
                *topic_fields(raw, node_id),
                gr.update(choices=recipe_item_choices(story, {"pickup", "crafted"}), value=None),
                gr.update(choices=recipe_item_choices(story, {"pickup", "crafted"}), value=None),
                gr.update(choices=recipe_item_choices(story, {"crafted"}), value=None),
                gr.update(visible=True))

    def load_file(file_path):
        if not file_path:
            raise gr.Error("Bitte eine Story-JSON-Datei wählen")
        try:
            raw = canonical_story_json(parse_story_document(Path(file_path).read_text(encoding="utf-8")))
            return (raw, *selectors(raw), "Story erfolgreich geladen und validiert")
        except (ValueError, OSError) as error:
            raise gr.Error(str(error)) from error

    def propose(action, raw, *args):
        try:
            edit = action(raw, *args)
            proposal = prepare_proposal(raw, edit)
            return proposal, "VORSCHAU – noch nicht übernommen:\n" + report_text(edit.report)
        except (ValueError, OSError) as error:
            raise gr.Error(str(error)) from error

    def puzzle_editor(raw, puzzle_id):
        title, key, carried = puzzle_fields(raw, puzzle_id)
        puzzle = next((p for p in parse_story_document(raw).puzzles if p.id == puzzle_id), None)
        available = puzzle is not None
        return (title, gr.update(**key), gr.update(**carried),
                gr.update(value=puzzle.target_label or "" if available else "",visible=available),
                gr.update(value=puzzle.target_description or "" if available else "",visible=available))

    def puzzle_carried_choices(raw, key, carried):
        return gr.update(
            choices=[pair for pair in puzzle_inventory_choices(parse_story_document(raw)) if pair[1] != key],
            value=[item for item in (carried or ()) if item != key],
        )

    def propose_puzzle(raw, puzzle_id, title, key, carried, target_name, target_description):
        if not key and carried:
            raise gr.Error("Wähle auch den Gegenstand, der am Rätsel benutzt wird.")
        return propose(change_puzzle, raw, puzzle_id, title, (key, *(carried or ())) if key else (), target_name, target_description)

    def propose_position(raw, item_id, x, y, native_raw=None, loaded=None, scene_id=None, linked=True):
        if item_id not in {identity for _, identity in room_items(raw, scene_id)}:
            raise gr.Error("Bitte ein Objekt der gewählten Szene laden.")
        expected = position_context_label(raw,item_id,authored_room_widths(native_raw,linked))
        if loaded not in (expected, "Entwurf geladen – " + expected):
            raise gr.Error("Bitte auf die geladenen Koordinaten des gewählten Objekts warten.")
        if x is None or y is None or int(x) != x or int(y) != y:
            raise gr.Error("Koordinaten müssen ganze Zahlen sein")
        if native_raw and any(h.id == item_id and h.authored_image_bounds for r in parse_document(native_raw).rooms for h in r.hotspots):
            raise gr.Error("Dieses Objekt hat eine eigene gestaltete Bildfläche. Bitte seine Position im nativen Raumeditor anpassen.")
        return propose(change_position, raw, item_id, int(x), int(y))


    def choose_pixel(raw, scene_id, item_id, native_raw, linked, evt: gr.SelectData):
        if not item_id or item_id not in {id_ for _, id_ in room_items(raw, scene_id)}:
            raise gr.Error("Bitte zuerst ein sichtbares Objekt aus dieser Szene auswählen")
        if not isinstance(evt.index, (tuple, list)) or len(evt.index) != 2:
            raise gr.Error("Keine Pixelkoordinate ermittelt")
        x, y = evt.index
        width, height, *_ = scene_preview(raw, scene_id,room_widths=authored_room_widths(native_raw,linked))
        return max(0, min(int(x), width - 16)), max(0, min(int(y), height - 16))

    def confirm(raw, proposal, native_raw=None, linked=True):
        if proposal is None:
            raise gr.Error("Bitte zuerst eine Änderung prüfen")
        try:
            updated = accept_proposal(raw, proposal)
            return (updated, None, *selectors(updated,native_raw,linked),
                    "ÜBERNOMMEN:\n" + report_text(proposal.edit.report))
        except ValueError as error:
            raise gr.Error(str(error)) from error

    def export_story(raw):
        canonical = canonical_story_json(parse_story_document(raw))
        path = Path(tempfile.mkdtemp(prefix="adventure-studio-export-")) / "story.json"
        path.write_text(canonical, encoding="utf-8")
        return str(path)

    def export_translations(raw, source_language):
        try:
            draft = translation_draft(raw, source_language)
        except ValueError as error:
            raise gr.Error(f"Übersetzungsentwurf nicht möglich: {error}") from error
        path = Path(tempfile.mkdtemp(prefix="adventure-studio-i18n-")) / "translations-draft.json"
        path.write_text(draft, encoding="utf-8")
        return str(path)

    def validate_translations(raw, file_path):
        if not file_path:
            raise gr.Error("Bitte einen ausgefüllten Übersetzungskatalog wählen")
        try:
            canonical = validate_translation_draft(raw, Path(file_path).read_text(encoding="utf-8"))
        except (ValueError, OSError) as error:
            raise gr.Error(f"Übersetzungskatalog ungültig: {error}") from error
        path = Path(tempfile.mkdtemp(prefix="adventure-studio-i18n-")) / "translations-validated.json"
        path.write_text(canonical, encoding="utf-8")
        return str(path)

    def check_language_export(language_expansion):
        try:
            require_no_language_expansion(language_expansion)
        except ValueError as error:
            raise gr.Error(str(error)) from error

    def export_scumm(raw, scummc_path, language_expansion=None):
        check_language_export(language_expansion)
        if not scummc_path.strip():
            raise gr.Error("Bitte den lokalen Pfad zur gebauten ScummC-Toolchain eingeben")
        folder = Path(tempfile.mkdtemp(prefix="adventure-studio-game-"))
        try:
            return str(export_playable(raw, Path(scummc_path.strip()), folder / "adventure.zip"))
        except (ValueError, OSError, RuntimeError, subprocess.CalledProcessError) as error:
            raise gr.Error(f"SCUMM-Export fehlgeschlagen: {error}") from error

    from .studio_screen_overlay import SCREEN_OVERLAY_KIND
    from .scumm_music_stop_all import STOP_ALL_MUSIC_KIND
    from .scumm_music_master_level import MASTER_MUSIC_LEVEL_READ, MASTER_MUSIC_LEVEL_SET
    from .scumm_music_playback import MUSIC_PLAYBACK_ACTIONS, music_jump_hook_ids
    from .scumm_music_parts import MUSIC_PART_ACTIONS, part_choices
    from .scumm_music_groups import (ASSIGN_MUSIC_GROUP, MUSIC_GROUP_ACTIONS, SET_MUSIC_GROUP_CAPACITY,
                                     SET_MUSIC_GROUP_LEVEL, group_target)
    from .studio_sequences import create_music_group
    from .scumm_music_queue import CLEAR_MUSIC_QUEUE_KIND, MUSIC_QUEUE_QUERIES, MUSIC_QUEUE_VALUE_KIND, QUEUE_MUSIC_KIND
    from .scumm_charset_switch import TEXT_CHARSET_COLORS_KIND, TEXT_CHARSET_LABELS, TEXT_CHARSET_PRELOAD_KIND, TEXT_CHARSET_RELEASE_KIND
    from .scumm_project import GAMEPLAY_CONTROL_LABELS, MUSIC_MIX_KINDS, CALENDAR_VALUE_KIND, CALENDAR_PARTS, SCREEN_ACTION_VALUE_KIND, MUSIC_STATUS_VALUE_KIND, OBJECT_IMAGE_MEASURES, ACTOR_COSTUME_CHANGE_KIND, COSTUME_PRELOAD_KIND, COSTUME_CACHE_KINDS, INVENTORY_HANDOFF_KINDS, ACTOR_DRAW_LAYER_KIND, ACTOR_ELEVATION_KIND, available_room_cues
    from .scumm_room_notice import (DEBUG_CHECKPOINT_KIND, MODAL_TEXT_KIND, POSITIONLESS_NOTICE_KINDS,
                                     ROOM_NOTICE_KIND, ROOM_NOTICE_KINDS, RASTER_TEXT_KIND,
                                     ROOM_TEXT_LAYOUT_KINDS, RASTER_TEXT_LAYOUT_KIND, TEXT_DEFAULT_KINDS)
    from .scumm_action_position import ACTION_POSITION_AXES, ACTION_POSITION_KIND
    from .scumm_glyph_code_copy import CAPTION_COPY_KIND, glyph_code_choices
    from .scumm_live_caption import CAPTION_ACTIONS, CAPTION_SET_KIND, CAPTION_CLEAR_KIND, CAPTION_APPLY_KIND, caption_value_names
    from .scumm_costume_sound import COSTUME_SOUND_SLOTS, costume_sound_marker, costume_sound_slot
    from .studio_actors import set_actor_costume_sound
    from .scumm_verb_presentation import SCREEN_VERBS, VERB_AVAILABILITY_LABELS, VERB_PRESENTATION_KIND, VERB_SNAPSHOT_LABELS
    from .studio_sequences import (CHOICE_GAME_VALUE_KIND, COPY_GAME_VALUE_KIND, GAME_VALUE_GAP_KIND, ROOM_POINT_DISTANCE_KIND,
                                   ROOM_POSITION_VALUE_KIND, OBJECT_DIRECTION_VALUE_KIND, SAVED_ACTOR_POSITION_KINDS, ROOM_CUE_KINDS, ROOM_CUE_START, ROOM_CUE_WAIT,
                                   THOUGHT_KIND, cue_start_form, set_cue_start_input,
                                   cue_result_form, set_cue_result_target)
    from .scumm_project import ACTOR_RENAME_KIND
    from .scumm_value_calculation import CALCULATE_GAME_VALUE_KIND, CALCULATION_OPERATORS
    speech_actions = ("Gesprochene Zeile", THOUGHT_KIND)
    # A None dropdown value means “no selection”; it cannot display this choice.
    current_speaker = "speech:current-player"
    from .studio_notice_composer import (build_notice_composer, complete_notice_parts, notice_name_choices,
                                         notice_part_reference)
    from .scumm_cue_local_layout import LOCAL_COUNT as FORMULA_INPUT_COUNT
    from .studio_named_calculation_controls import build_named_calculation_controls, formula_definition
    from .studio_sequences import NAMED_CALCULATION_KIND
    value_source_actions = (NAMED_CALCULATION_KIND, *CAPTION_ACTIONS, COPY_GAME_VALUE_KIND, CHOICE_GAME_VALUE_KIND, GAME_VALUE_GAP_KIND, CALCULATE_GAME_VALUE_KIND,
                            GAME_STATE_VALUE_KIND, ROOM_POSITION_VALUE_KIND, OBJECT_DIRECTION_VALUE_KIND, ROOM_POINT_DISTANCE_KIND, CALENDAR_VALUE_KIND, SCREEN_ACTION_VALUE_KIND, ACTION_POSITION_KIND, PLAYFIELD_PIXEL_VALUE, ACTOR_AT_POINT_KIND, PALETTE_LOOKUP_KIND, *ROOM_BOX_ACTIONS, HELD_KEY_ACTION, ACTOR_VALUE_READ_KIND, ACTOR_APPROACH_WIDTH_READ, MUSIC_STATUS_VALUE_KIND, MUSIC_QUEUE_VALUE_KIND, MASTER_MUSIC_LEVEL_READ)
    from .scumm_state_lists import SHUFFLE_STATE_LIST_KIND, state_value_choices
    from .scumm_state_grid import grid_value_choices
    from .scumm_project import authored_value_references
    from .studio_grid_address_controls import build_grid_address_controls, named_grid_addresses
    grid_write_kinds = ("Spielvariable setzen", "Spielvariable ändern", "Spielvariable zufällig setzen", COPY_GAME_VALUE_KIND)

    def live_grid_choices(document):
        return named_grid_addresses(document, authored_value_references(document))


    def live_value_choices(document):
        names = game_variable_names(document)
        return ([(f"Variable: {name}", f"var:{name}") for name in names]
                + state_value_choices(document.state_lists, names) + grid_value_choices(document.state_grids))

    from .studio_sequences import (OBJECT_CLASS_ACTIONS, named_object_class_action_target,
                                   named_object_class_condition_target)

    def class_action_named(kind, target):
        return kind in OBJECT_CLASS_ACTIONS and isinstance(target, str) and target.startswith("property:")

    def action_target_choices(raw, room, kind=None, source_id=None):
        rooms, objects, _ = project_choices(raw, room)
        if kind in ROOM_TEXT_LAYOUT_KINDS:
            return [("Standard", "text-default"), *((f"Palettenplatz {slot}", f"color:{slot}") for slot in range(256))]
        if kind == THOUGHT_KIND:
            return []
        if kind == "Gesprochene Zeile":
            return [("Nur Untertitel", None),
                    *[(f"Sound: {name}", name) for name in room_sound_ids(raw, room)]]
        document = parse_document(raw)
        if kind in PUZZLE_FLAG_ACTIONS:
            return [(puzzle_flag_label(name), puzzle_flag_label(name)) for name in puzzle_flag_names(document)]
        if kind == MODAL_TEXT_KIND:
            return [("Nicht speichern", None), *((name, f"var:{name}") for name in game_variable_names(document))]
        if kind == WAIT_ACTOR_DRAW_IDLE_KIND:
            return [(name, f"var:{name}") for name in game_variable_names(document)]
        if kind == ACTOR_RESET_KIND:
            return list(ACTOR_RESET_MODES)
        if kind == MASTER_MUSIC_LEVEL_SET:
            return [("Fester Pegel", "fixed"), *live_value_choices(document)]
        if kind == MUSIC_PLAYBACK_ACTIONS["branch_hook"]:
            return [(f"{asset.id} (Marken {', '.join(map(str, hooks))})", asset.id)
                    for asset in document.music_assets if (hooks := music_jump_hook_ids(asset.midi))]
        if kind in MUSIC_PLAYBACK_ACTIONS.values():
            return [(asset.id, asset.id) for asset in document.music_assets]
        if kind in MUSIC_PART_ACTIONS.values():
            return part_choices(document.music_assets)
        if kind in MUSIC_GROUP_ACTIONS:
            return [(group.label, group_target(group.slot)) for group in document.music_groups]
        if kind == QUEUE_MUSIC_KIND:
            return [(asset.id, asset.id) for asset in document.music_assets]
        if kind in (*MUSIC_MIX_KINDS, *MUSIC_POSITION_KINDS):
            default = "Alle Töne (bisheriger Stopp)" if kind == "Musik stoppen" else "Raummusik (Standard)"
            return [(default, None), *((f"Musikstück: {asset.id}", asset.id) for asset in document.music_assets)]
        if kind in ROOM_CUE_KINDS:
            return [(cue.label + (" (spielweit)" if cue.scope == "game" else ""), cue.id)
                    for cue in available_room_cues(document.room_cues, room)
                    if kind not in SCRIPT_CACHE_LABELS.values() or cue.scope == "game"]
        if kind == SHUFFLE_STATE_LIST_KIND:
            return [(item.label, item.id) for item in document.state_lists]
        if kind == "Spielvariable zufällig setzen":
            return [*((name, "var:" + name) for name in game_variable_names(document)),
                    *state_value_choices(document.state_lists, game_variable_names(document)),
                    *grid_value_choices(document.state_grids), *live_grid_choices(document)]
        if kind in (CAPTION_SET_KIND, CAPTION_COPY_KIND, CAPTION_CLEAR_KIND):
            return [(name, name) for name in caption_value_names(document)]
        if kind == CAPTION_APPLY_KIND:
            return [*((label, "verb:" + verb) for verb, label in SCREEN_VERBS.items()),
                    *((verb.label, "verb:" + verb.id) for verb in document.custom_verbs)]
        if kind in grid_write_kinds:
            return live_value_choices(document) + live_grid_choices(document)
        if kind in ("Spielvariable setzen", "Spielvariable ändern", *CAMERA_SAVED_KINDS, *SAVED_ACTOR_POSITION_KINDS, *value_source_actions):
            return live_value_choices(document)
        if kind in (*ACTION_BAR_POSITION_LABELS.values(), *ACTION_BAR_SLOT_LABELS.values(), ACTION_ROOM_IMAGE_KIND, RESTORE_ACTION_LABEL_KIND):
            return [(verb.label, "verb:" + verb.id) for verb in document.custom_verbs]
        if kind == VERB_PRESENTATION_KIND:
            return [*((name, "verb:" + verb) for verb, name in SCREEN_VERBS.items()),
                    *((verb.label, "verb:" + verb.id) for verb in document.custom_verbs)]
        if kind == REMAP_SHARED_ROOM_ROUTE_KIND:
            return [(name, name) for name in rooms]
        if kind in ROOM_CACHE_KINDS:
            return [(f"Raum: {name}", name) for name in rooms]
        if kind in SOUND_EFFECT_KINDS:
            return [(f"Sound: {name}", name) for name in room_action_sound_ids(raw, room)]
        if kind == "Objekt umbenennen":
            return list(object_rename_target_choices(document, room))
        if kind == OBJECT_IMAGE_CURSOR:
            return [(f"{label} ({area.name})", object_id if area.name == room else f"{area.name}::{object_id}")
                    for area in document.rooms
                    for label, object_id in object_rename_target_choices(document, area.name)
                    if any(obj.id == object_id and obj.sprite_pixels is not None for obj in area.hotspots)]
        if kind == "Objektzustand setzen":
            return [*((f"Objekt: {name}", name) for name in objects),
                    *((f"{label} ({area.name})", f"{area.name}::{object_id}")
                      for area in document.rooms if area.name != room
                      for label, object_id in object_rename_target_choices(document, area.name))]
        if kind == REMOVE_PLACED_PROP_KIND:
            return [(label, target) for label, target in object_movement_choices(document, room) if "::" in target]
        if kind == STAMP_ROOM_OBJECT:
            available = {key for _, key in object_movement_choices(document, room)}
            placed = next((asset for asset in document.rooms if asset.name == room), None)
            return [(f"{obj.label or obj.id} ({obj.id})", obj.id)
                    for obj in placed.hotspots if obj.id in available] if placed else []
        if kind == OBJECT_MOVEMENT_KIND:
            return object_movement_choices(document, room)
        active_room = next((item for item in document.rooms if item.name == room), document.rooms[0])
        if kind in OBJECT_CLASS_ACTIONS:
            return [(f"{obj.label or obj.id} ({obj.id}): {entry.label}",
                     named_object_class_action_target(obj.id, entry.slot))
                    for obj in active_room.hotspots for entry in document.object_classes] + [
                        (obj.id, obj.id) for obj in active_room.hotspots]
        if kind == STOP_ROOM_OBJECT_KIND:
            return room_object_stop_choices(room, active_room.hotspots, document.interaction_sequences, source_id)
        if kind == START_ROOM_OBJECT_KIND:
            return room_object_start_choices(room, active_room.hotspots, document.interaction_sequences)
        if kind in (WALK_TO_OBJECT_KIND, FACE_OBJECT_KIND, PLACE_OBJECT_KIND, WAIT_ROOM_OBJECT_KIND):
            return [(item.label or item.id, item.id) for item in active_room.hotspots]
        if kind in (WALK_TO_ACTOR_KIND, FACE_ACTOR_KIND):
            from .scumm_project import TransferActorZClipStep
            transferred = {step.actor_id for sequence in document.interaction_sequences
                           for step in sequence.steps
                           if isinstance(step, TransferActorZClipStep) and step.room == room}
            return [(actor.display_name or actor.id, actor.id) for actor in document.actors
                    if actor.room == room or actor.id in transferred]
        if kind in (ACTOR_COSTUME_CHANGE_KIND, *COSTUME_CACHE_KINDS):
            return [(costume.name, costume.name) for costume in document.costumes]
        if kind in INVENTORY_HANDOFF_KINDS:
            return [(f"{area.name}: {item.label or item.id} ({item.id})",
                     item.id if area.name == active_room.name else f"{area.name}::{item.id}")
                    for area in document.rooms for item in area.hotspots if item.pickup]
        cycles = [(f"Zyklus: {item.name}", "cycle:" + item.name) for item in active_room.palette_cycles]
        palettes = [("Grundpalette", "palette:"), *((f"Palette: {item.name}", "palette:" + item.name)
                                                    for item in active_room.palette_sets)]
        if kind == ROOM_CYCLE_SPEED_KIND:
            return cycles
        if kind in (ROOM_PALETTE_SWITCH_KIND, ROOM_PALETTE_TRANSITION_KIND):
            return palettes
        return [*[(f"Objekt: {name}", name) for name in objects], *cycles, *palettes,
                *[(f"Inventar: {other.name} / {h.id}", f"{other.name}::{h.id}")
                  for other in document.rooms if other.name != room for h in other.hotspots if h.pickup],
                *[(f"Raum: {name}", name) for name in rooms],
                *[(f"Sound: {name}", name) for name in room_action_sound_ids(raw, room)],
                *[(f"Variable: {name}", "var:" + name) for name in game_variable_names(document)]]

    def native_selectors(raw, selected_room=None, selected_sequence=None,
                         selected_costume=None, selected_actor=None, selected_hotspot=None):
        rooms, objects, actors = project_choices(raw, selected_room)
        costumes = costume_names(raw)
        chosen_costume = selected_costume if selected_costume in costumes else (
            costumes[0] if costumes else None)
        room = selected_room if selected_room in rooms else rooms[0]
        sequences = sequence_choices(raw)
        identity = selected_sequence if selected_sequence in {value for _, value in sequences} else (
            sequences[0][1] if sequences else None)
        steps = sequence_steps(raw, identity) if identity else ()
        chosen_actor = selected_actor if selected_actor in actors else (actors[0] if actors else None)
        animations = actor_animations(raw, chosen_actor)
        return (gr.update(choices=rooms, value=room),
                gr.update(choices=objects, value=selected_hotspot if selected_hotspot in objects
                          else objects[0] if objects else None),
                gr.update(choices=[("Ego (für gesprochene Zeile)", None),
                                   *[(item, item) for item in actors]], value=chosen_actor),
                gr.update(choices=animations, value=animations[0] if animations else None),
                gr.update(choices=action_target_choices(raw, room),
                          value=objects[0] if objects else room),
                gr.update(choices=sequences, value=identity),
                gr.update(choices=[(f"{i+1}. {text}", i) for i, text in enumerate(steps)],
                          value=0 if steps else None),
                "\n".join(f"{i+1}. {text}" for i, text in enumerate(steps)) or "Noch keine Schritte",
                gr.update(choices=costumes, value=chosen_costume),
                actor_summary(raw), costume_summary(raw, chosen_costume))

    def native_load(file_path):
        if not file_path:
            raise gr.Error("Bitte native Projekt-JSON-Datei auswählen")
        try:
            raw = canonical_project_json(parse_document(Path(file_path).read_text(encoding="utf-8")))
            return (raw, False, *native_selectors(raw), "Natives Projekt geladen und validiert",
                    gr.update(choices=dialogue_speaking_template_choices(raw), value=None))
        except (OSError, ValueError) as error:
            raise gr.Error(str(error)) from error

    def native_sync(story_raw, native_raw):
        try:
            raw = compose_story_project(story_raw, native_raw)
            return (raw, True, *native_selectors(raw),
                    "Story-Räume übernommen; native Actors und Aktionen geprüft. "
                    "Beim Export wird stets die aktuelle Story neu übersetzt.",
                    gr.update(choices=dialogue_speaking_template_choices(raw), value=None))
        except ValueError as error:
            raise gr.Error(f"Story und native Aktionen sind nicht kompatibel: {error}") from error

    def native_edit(action, raw, *args, checkpoint_music_change=None, **kwargs):
        if raw is None:
            raise gr.Error("Bitte zuerst eine native Projektdatei laden")
        try:
            updated = action(raw, *args, **kwargs)
            if checkpoint_music_change is not None:
                slot, mode = checkpoint_music_change
                updated = set_checkpoint_music_mode(updated, int(slot), mode)
            if action is append_sequence_step:
                room, hotspot, verb = args[:3]
                identity = f"{room}|{hotspot}|{verb}"
                if verb in ("TalkTo", "WalkTo"):
                    identity = next(value for _, value in reversed(sequence_choices(updated))
                                    if value.startswith(identity + "|"))
                elif verb == "Use" and len(args) > 14 and args[14] is not None:
                    identity += f"|item:{args[14]}"
            else:
                identity = args[0] or ""
                room = identity.split("|", 1)[0]
                if action is duplicate_sequence_variant:
                    previous = {value for _, value in sequence_choices(raw)}
                    identity = next(value for _, value in sequence_choices(updated) if value not in previous)
                elif action in (set_sequence_condition, bind_use_sequence):
                    # Updating a guard or explicit binding changes identity, not position.
                    # Retain the edited variant instead of selecting the first sequence.
                    index = next(i for i, (_, value) in enumerate(sequence_choices(raw))
                                 if value == identity)
                    identity = sequence_choices(updated)[index][1]
            # Dialogue IDs and global settings have no interaction target.
            # For actual sequences keep its hotspot selected between edits.
            hotspot = identity.partition("|")[2].partition("|")[0] or None
            report = ("Escape-Überspringen gespeichert" if action is set_sequence_skippable
                      else "Interaktionsablauf geändert und validiert")
            return (updated, *native_selectors(updated, room, identity, selected_hotspot=hotspot), report)
        except (ValueError, OSError) as error:
            raise gr.Error(str(error)) from error

    from .studio_editable_costume import adopt_editable_costume_copy

    def native_asset_edit(action, raw, *args, **kwargs):
        if raw is None:
            raise gr.Error("Bitte zuerst die Story als natives Projekt übernehmen")
        try:
            updated = action(raw, *args, **kwargs)
            chosen = (args[2].strip() if action is adopt_editable_costume_copy else
                      args[1] if action is create_costume else args[0]
                      if action in (add_costume_frame, add_costume_layer, add_recovered_costume, add_linked_costume, set_costume_animation,
                                    set_costume_speaking_pose,
                                    set_costume_direction_speaking_pose,
                                    edit_costume_timeline) else
                      args[1] if action is add_actor else None)
            selected_actor = (args[3] if action is adopt_editable_costume_copy else
                              args[0] if action in (set_actor_initial_zclip, set_actor_talk_target, move_actor, add_actor) else None)
            actor_room = next((actor.room for actor in parse_document(updated).actors
                               if actor.id == selected_actor), None)
            return (updated, *native_selectors(updated, selected_room=actor_room,
                                              selected_costume=chosen,
                                              selected_actor=selected_actor),
                    "Actor-/Costume-Daten geändert und validiert")
        except (ValueError, OSError) as error:
            raise gr.Error(str(error)) from error

    def native_music_import(raw, room, music_id, file_path, *, assign=True):
        if raw is None or not file_path:
            raise gr.Error("Bitte zuerst ein Projekt und eine MIDI-Datei wählen")
        try:
            updated = import_room_music(raw, room, music_id, file_path, assign=assign)
            location = f"für {room}" if assign else "als auswählbares Musikstück"
            return (updated, *native_selectors(updated, selected_room=room),
                    f"MIDI {music_id} {location} gespeichert; ScummC erstellt die native SOUN-Ressource beim Export")
        except (ValueError, OSError) as error:
            raise gr.Error(str(error)) from error

    def native_midi_entry(raw, room, automatic):
        from .studio_sequences import set_room_music_entry
        if raw is None:
            raise gr.Error("Bitte zuerst ein Projekt und einen Musikraum wählen.")
        try:
            updated = set_room_music_entry(raw, room, automatic)
            mode = "beim Betreten" if automatic else "nur durch Abläufe"
            return updated, f"MIDI für {room} startet {mode}."
        except ValueError as error:
            raise gr.Error(str(error)) from error

    def native_sound_import(raw, room, sound_id, file_path):
        if raw is None or not file_path:
            raise gr.Error("Bitte zuerst ein Projekt und eine VOC-Datei wählen")
        try:
            updated = import_room_sound(raw, room, sound_id, file_path)
            return (updated, *native_selectors(updated, selected_room=room),
                    f"VOC {sound_id} für {room} gespeichert; ScummC erstellt die native SOUN-Ressource beim Export")
        except (ValueError, OSError) as error:
            raise gr.Error(str(error)) from error

    def native_background_import(raw, room, file_path, expand_width):
        if raw is None or not file_path:
            raise gr.Error("Bitte zuerst ein natives Projekt und einen PNG-Raumhintergrund wählen")
        try:
            updated = import_room_background(raw, room, file_path, expand_width)
            return (updated, *native_selectors(updated, selected_room=room),
                    f"Raumhintergrund für {room} gespeichert. Gesamtes Studio-Projekt speichern.")
        except (ValueError, OSError) as error:
            raise gr.Error(str(error)) from error

    def native_background_preview(raw, room):
        if raw is None or room is None:
            return None
        from PIL import Image
        selected = next((r for r in parse_document(raw).rooms if r.name == room), None)
        if selected is None:
            return None
        image = Image.frombytes("P", (selected.geometry.room_width, selected.geometry.room_height),
                                selected.pixels)
        image.putpalette([c for rgb in selected.palette for c in rgb])
        return image.convert("RGB")

    def native_zplane_import(raw, room, index, file_path):
        if raw is None or not file_path:
            raise gr.Error("Bitte zuerst ein natives Projekt und eine PNG-Z-Maske wählen")
        try:
            if type(index) not in (int, float) or not isfinite(index) or index != int(index):
                raise ValueError("Z-Ebenenindex muss eine ganze Zahl sein")
            updated = import_room_zplane(raw, room, int(index), file_path)
            return (updated, *native_selectors(updated, selected_room=room),
                    f"Z-Ebene {int(index)} für {room} gespeichert; ZPxx wird beim nativen Export erzeugt. "
                    "Für dauerhafte Sicherung natives Projekt-JSON exportieren.")
        except (ValueError, OSError, TypeError) as error:
            raise gr.Error(str(error)) from error

    def native_object_base_import(raw, room, hotspot, file_path):
        if not raw or not room or not hotspot or not file_path:
            raise gr.Error("Bitte natives Projekt, Objekt und PNG-Bild wählen")
        try:
            updated = import_object_base_image(raw, room, hotspot, file_path)
            return (updated, *native_selectors(updated, selected_room=room, selected_hotspot=hotspot),
                    f"IM01 für {hotspot} gespeichert. Projekt-JSON exportieren.")
        except (ValueError, OSError, TypeError) as error:
            raise gr.Error(str(error)) from error

    def native_object_open_import(raw, room, hotspot, file_path):
        if not raw or not room or not hotspot or not file_path:
            raise gr.Error("Bitte natives Projekt, Dekorationsobjekt und PNG-Bild wählen")
        try:
            updated = import_object_open_image(raw, room, hotspot, file_path)
            return (updated, *native_selectors(updated, selected_room=room),
                    f"IM02 für {hotspot} gespeichert. Projekt-JSON exportieren.")
        except (ValueError, OSError, TypeError) as error:
            raise gr.Error(str(error)) from error

    def selected_extra_image_state(value):
        return next((state for state in range(3, MAX_OBJECT_IMAGE_STATE + 1)
                     if str(value) == str(state)), None)

    def native_object_extra_import(raw, room, hotspot, state, file_path):
        state = selected_extra_image_state(state)
        if raw is None or not file_path or state is None:
            raise gr.Error("Bitte natives Projekt, Objekt, Bildzustand und PNG-Bild wählen")
        try:
            updated = import_object_state_image(raw, room, hotspot, file_path, state)
            return (updated, *native_selectors(updated, selected_room=room),
                    f"IM{state:02} für {hotspot} gespeichert. Projekt-JSON exportieren.", None)
        except (ValueError, OSError, TypeError) as error:
            raise gr.Error(str(error)) from error

    def native_object_zplane_import(raw, room, hotspot, image_state, zplane_index, file_path):
        if raw is None or not file_path:
            raise gr.Error("Bitte natives Projekt, Objekt und PNG-Maske wählen")
        try:
            updated = import_object_zplane(raw, room, hotspot, file_path, image_state, zplane_index)
            return (updated, *native_selectors(updated, selected_room=room),
                    (f"Objekt-Z-Maske für {hotspot}, IM{image_state:02} ZP{zplane_index:02} importiert. "
                     f"Native IM{image_state:02}-ZP{zplane_index:02} beim Export."
                     if image_state >= 3 else
                     f"Objekt-Z-Maske für {hotspot}, IM01 ZP03 importiert. "
                     "Native IM01-ZP03 beim Export."
                     if (image_state, zplane_index) == (1, 3) else
                     f"Objekt-Z-Maske für {hotspot}, IM01 ZP04 importiert. "
                     "Native IM01-ZP04 beim Export."
                     if (image_state, zplane_index) == (1, 4) else
                     f"Objekt-Z-Maske für {hotspot}, IM02 ZP04 importiert. "
                     "Native IM02-ZP04 beim Export."
                     if (image_state, zplane_index) == (2, 4) else
                     f"Objekt-Z-Maske für {hotspot}, IM02 ZP03 importiert. "
                     "Native IM02-ZP03 beim Export."
                     if (image_state, zplane_index) == (2, 3) else
                     f"Objekt-Z-Maske für {hotspot}, IM{image_state:02} ZP02 importiert. "
                     f"Native IM{image_state:02}-ZP02 beim Export."
                     if zplane_index == 2 else
                     f"Objekt-Z-Maske für {hotspot} importiert. IM01-Export nach nativem Projekt-JSON-Download."
                     if image_state == 1 else
                     f"Objekt-Z-Maske für {hotspot}, Bildzustand 2 importiert. "
                     "Native IM02-Maske wird beim Projekt-Export erzeugt."))
        except (ValueError, OSError, TypeError) as error:
            raise gr.Error(str(error)) from error

    def native_exit_fields(raw, room, hotspot, loaded):
        choices, obj = (), None
        values = (None, None, None, None)
        if raw is not None:
            selected = next((h for r in parse_document(raw).rooms if r.name == room
                             for h in r.hotspots if h.id == hotspot), None)
            if selected is not None:
                choices, obj = exit_arrival_objects(raw, room, hotspot)
                values = (selected.x, selected.y, *(selected.arrival_position or (None, None)))
        context = (room, hotspot, values, choices, obj)
        if loaded == context:
            # Equivalent project and selector updates must not overwrite
            # an arrival draft before it can be saved.
            return (*(gr.skip() for _ in values), gr.skip(), gr.skip())
        return (*values, gr.update(choices=list(choices), value=obj, interactive=bool(choices)), context)

    def native_exit_author(raw, room, hotspot, x, y, arrival_x, arrival_y, arrival_object):
        if raw is None:
            raise gr.Error("Bitte zuerst ein natives Projekt laden")
        try:
            if any(type(v) not in (int, float) or not isfinite(v) or v != int(v) for v in (x, y)):
                raise ValueError("Ausgangskoordinaten müssen ganze Zahlen sein")
            arrival = None
            if arrival_object is None and (arrival_x is not None or arrival_y is not None):
                if any(type(v) not in (int, float) or not isfinite(v) or v != int(v)
                       for v in (arrival_x, arrival_y)):
                    raise ValueError("Ankunft erfordert zwei ganzzahlige Zielraumkoordinaten oder zwei leere Felder")
                arrival = (int(arrival_x), int(arrival_y))
            updated = author_exit_position(raw, room, hotspot, int(x), int(y),
                                           arrival_position=arrival, arrival_object=arrival_object)
            preview, summary = native_arrival_view(updated, room, hotspot)
            return updated, f"Raumausgang {hotspot} für {room} gespeichert", preview, summary
        except (ValueError, TypeError) as error:
            raise gr.Error(str(error)) from error

    def native_connection_fields(raw, room, hotspot, loaded):
        choices, destination = (), None
        if raw is not None:
            document = parse_document(raw)
            selected = next((h for r in document.rooms if r.name == room
                             for h in r.hotspots if h.id == hotspot), None)
            choices = tuple(r.name for r in document.rooms if r.name != room)
            if selected and selected.authored_exit_connection:
                destination = selected.exit_destination
        context = (room, hotspot, choices, destination)
        if loaded == context:
            # Queued refreshes for the same object must leave its unsaved choice alone.
            return gr.skip(), gr.skip()
        return gr.update(choices=list(choices), value=destination), context

    def native_connection_author(raw, room, hotspot, destination, *, remove=False):
        if raw is None:
            raise gr.Error("Bitte zuerst ein natives Projekt laden")
        if not remove and not destination:
            raise gr.Error("Bitte zuerst den Zielraum auswählen")
        try:
            updated = author_exit_connection(raw, room, hotspot, destination)
            return updated, (f"Raumverbindung {hotspot} → {destination} gespeichert" if not remove
                             else f"Raumverbindung {hotspot} entfernt")
        except (ValueError, TypeError) as error:
            raise gr.Error(str(error)) from error

    def native_walkbox_author(raw, room, index, corners, loaded):
        if raw is None:
            raise gr.Error("Bitte zuerst ein natives Projekt laden")
        try:
            if type(index) not in (int, float) or not isfinite(index) or index != int(index):
                raise ValueError("Walkbox-Nummer muss eine ganze Zahl sein")
            if refresh_walkbox_geometry_selection(raw, room, int(index), loaded) is not None:
                raise ValueError("Bitte den geladenen Walkbox-Entwurf abwarten und Eckpunkte prüfen")
            updated = author_room_walkbox(raw, room, int(index), corners)
            return (updated, *native_selectors(updated, selected_room=room),
                    f"Walkbox {int(index)} für {room} gespeichert und validiert; BOXD wird beim Export erzeugt. "
                    "Für eine dauerhafte Datei das native Projekt-JSON exportieren.")
        except (ValueError, TypeError) as error:
            raise gr.Error(str(error)) from error

    def native_camera_author(raw, room, x, y, cues, stationary_actor, loaded):
        if raw is None:
            raise gr.Error("Bitte zuerst ein natives Projekt laden")
        try:
            if loaded != (room, *room_camera_form_values(raw, room)):
                raise ValueError("Bitte den Raum erneut auswählen und den Ego-/Kameraentwurf bearbeiten")
            values = (x, y)
            if any(type(v) not in (int, float) or not isfinite(v) or v != int(v)
                   for v in values):
                raise ValueError("Ego-Weltkoordinaten müssen ganze Zahlen sein")
            updated = author_room_camera_plan(
                raw, room, int(x), int(y), cues, stationary_actor=stationary_actor)
            return (updated, *native_selectors(updated, selected_room=room),
                    "Ego-Weltstart und native Kamerafolge übernommen. "
                    "Zum dauerhaften Speichern natives Projekt-JSON exportieren.")
        except (ValueError, TypeError) as error:
            raise gr.Error(str(error)) from error

    def native_walkbox_zplane_author(raw, room, box_index, zplane_index, loaded):
        if raw is None:
            raise gr.Error("Bitte zuerst ein natives Projekt laden")
        try:
            values = (box_index, zplane_index)
            if any(type(v) not in (int, float) or not isfinite(v) or v != int(v)
                   for v in values):
                raise ValueError("Walkbox und Z-Ebene müssen ganze Zahlen sein")
            if refresh_walkbox_mask_selection(raw, room, int(box_index), loaded) is not None:
                raise ValueError("Bitte die geladene Walkbox abwarten und Z-Ebene prüfen")
            updated = author_room_walkbox_zplane(raw, room, *map(int, values))
            return (updated, *native_selectors(updated, selected_room=room),
                    f"Walkbox {int(box_index)} verwendet Z-Ebene {int(zplane_index)}; "
                    "BOXD-Maske wird beim nativen Export erzeugt.")
        except (ValueError, TypeError) as error:
            raise gr.Error(str(error)) from error

    def native_box_routes_author(raw, room, connections, loaded):
        if raw is None:
            raise gr.Error("Bitte zuerst ein natives Projekt laden")
        try:
            current = next((r for r in parse_document(raw).rooms if r.name == room), None)
            if current is None or loaded != room_box_connections_context(raw, room):
                raise ValueError("Bitte Raum erneut auswählen und Verbindungsentwurf prüfen")
            updated = author_room_box_connections(raw, room, connections)
            _context, saved_connections, _note, _choices = refresh_room_box_connections(updated, room, None)
            return (updated, *native_selectors(updated, selected_room=room),
                    f"BOXM-Wege für {room} gespeichert: {saved_connections or 'keine'}; "
                    "native Next-Hop-Matrix wird beim Export erzeugt. "
                    "Für dauerhafte Sicherung das Projekt-JSON exportieren.")
        except (ValueError, TypeError) as error:
            raise gr.Error(str(error)) from error

    def native_walkbox_gate_author(raw, room, door_id, box_index, reversible):
        if raw is None:
            raise gr.Error("Bitte zuerst ein natives Projekt laden")
        try:
            if (type(box_index) not in (int, float) or not isfinite(box_index)
                    or box_index != int(box_index)):
                raise ValueError("Walkbox-Nummer muss eine ganze Zahl sein")
            updated = author_room_walkbox_gate(raw, room, door_id, int(box_index),
                                              reversible=bool(reversible))
            return (updated, *native_selectors(updated, selected_room=room),
                    f"Tür {door_id} " + ("wechselt nach jeder Inventar-Use-Aktion zwischen "
                    "offen und geschlossen" if reversible else "öffnet nach erfolgreicher Inventar-Use-Aktion")
                    + f"; native Walkbox {int(box_index)} und BOXM werden in SCUMM v6 neu berechnet.")
        except (ValueError, TypeError) as error:
            raise gr.Error(str(error)) from error

    def native_walkbox_gate_remove(raw, room, door_id):
        if raw is None:
            raise gr.Error("Bitte zuerst ein natives Projekt laden")
        try:
            updated = author_room_walkbox_gate(raw, room, door_id, None)
            return (updated, *native_selectors(updated, selected_room=room),
                    f"Walkbox-Zuordnung für Tür {door_id} entfernt; Use-Regel bleibt erhalten.")
        except (ValueError, TypeError) as error:
            raise gr.Error(str(error)) from error

    def native_use_rule_author(raw, room, target, item, response, source=None):
        if raw is None:
            raise gr.Error("Bitte zuerst ein natives Projekt laden")
        try:
            updated = author_use_rule(raw, room, target, item, response,
                                      source_item_id=source if source is not None else item)
            return updated, "Use-Regel gespeichert" if item is not None else "Use-Regel entfernt"
        except (ValueError, TypeError) as error:
            raise gr.Error(str(error)) from error

    def native_use_consumption_author(raw, room, target, consume, source=None):
        if raw is None:
            raise gr.Error("Bitte zuerst ein natives Projekt laden")
        try:
            updated = author_use_consumption(raw, room, target, consume, item_id=source)
            rule = next(rule for item in parse_document(updated).rooms if item.name == room
                        for rule in item.use_rules if rule.target_id == target
                        and (source is None or rule.item_id == source))
            return (updated, f"{rule.item_id} bei erfolgreichem Use mit {target}: "
                    + ("verbrauchen" if consume else "behalten"))
        except (ValueError, TypeError) as error:
            raise gr.Error(str(error)) from error

    def native_scal_author(raw, room, slot, scale1, y1, scale2, y2, box_numbers, loaded):
        if raw is None:
            raise gr.Error("Bitte zuerst ein natives Projekt laden")
        try:
            values = (slot, scale1, y1, scale2, y2)
            if any(type(value) not in (int, float) or not isfinite(value)
                   or value != int(value) for value in values):
                raise ValueError("SCAL-Slot, Skalierungen und Y-Werte müssen ganze Zahlen sein")
            current = next((r for r in parse_document(raw).rooms if r.name == room), None)
            if current is None or loaded != (room, int(slot), current.walkboxes, current.scale_curves, current.scale_slots):
                raise ValueError("Bitte Raum und SCAL-Slot erneut auswählen")
            updated = author_room_scale_curve(raw, room, *map(int, values), box_numbers)
            return (updated, *native_selectors(updated, selected_room=room),
                    f"SCAL-Kurve {int(slot)} für {room} gespeichert; native SCAL-Ressource "
                    "wird beim Export erzeugt. Für dauerhafte Sicherung Projekt-JSON exportieren.")
        except (ValueError, TypeError) as error:
            raise gr.Error(str(error)) from error

    def native_download(raw, linked, story_raw):
        if raw is None:
            raise gr.Error("Bitte zuerst eine native Projektdatei laden")
        try:
            project = compose_story_project(story_raw, raw) if linked else canonical_project_json(parse_document(raw))
        except ValueError as error:
            raise gr.Error(f"Aktuelle Story ist nicht mit nativen Aktionen kompatibel: {error}") from error
        path = Path(tempfile.mkdtemp(prefix="adventure-studio-project-")) / "project.json"
        path.write_text(project, encoding="utf-8")
        return str(path)

    def native_game(raw, scummc_path, linked, story_raw, translation_file, write_room_names,
                    write_dependency_report=False, write_linker_bundle=False, language_expansion=None):
        check_language_export(language_expansion)
        if raw is None or not scummc_path.strip():
            raise gr.Error("Native Projektdatei und ScummC-Pfad sind erforderlich")
        path = Path(tempfile.mkdtemp(prefix="adventure-studio-native-game-")) / "adventure.zip"
        try:
            catalog_raw = (Path(translation_file).read_text(encoding="utf-8")
                           if translation_file else None)
            return str(export_native_project(raw, Path(scummc_path.strip()), path,
                                             story_raw=story_raw if linked else None,
                                             language_catalog_raw=catalog_raw,
                                             write_room_names=write_room_names, write_dependency_report=write_dependency_report,
                                             write_linker_bundle=write_linker_bundle))
        except (ValueError, OSError, RuntimeError, subprocess.CalledProcessError) as error:
            raise gr.Error(f"Nativer SCUMM-Export fehlgeschlagen: {error}") from error

    def native_inspection_game(raw, scummc_path, linked, story_raw, translation_file, interaction, variable,
                               extra_values=None, boot_variable=None, boot_number=None, pause="after", recipe=None,
                               language_expansion=None):
        check_language_export(language_expansion)
        if raw is None or not scummc_path.strip():
            raise gr.Error("Bitte ein natives Projekt und die vorhandene Export-Toolchain wählen.")
        from uuid import uuid4
        from .scumm_native_inspection import NativeInspectionPoint, inspection_value_choices, name_inspection_rooms
        from .scumm_inspection_watches import NativeInspectionWatches
        path = Path(tempfile.mkdtemp(prefix="adventure-studio-diagnostic-")) / "adventure-testspiel.zip"
        try:
            document = parse_document(raw)
            captions = {value: name for name, value in inspection_value_choices(document, interaction)}
            nonce = uuid4().hex[:12]
            if recipe:
                from .scumm_recipe_inspection import recipe_watches
                point = recipe_watches(document, recipe, nonce, pause=pause)
            else:
                point = (NativeInspectionWatches.from_selection(interaction, (variable, *extra_values), nonce,
                                                               captions, pause=pause)
                         if extra_values else NativeInspectionPoint(
                             interaction, variable, nonce, captions.get(variable), pause=pause))
            point = name_inspection_rooms(document, point)
            catalog_raw = (Path(translation_file).read_text(encoding="utf-8")
                           if translation_file else None)
            game = export_native_project(raw, Path(scummc_path.strip()), path,
                                         story_raw=story_raw if linked else None, language_catalog_raw=catalog_raw,
                                         native_inspection=point,
                                         native_boot_value=(boot_variable, boot_number) if boot_variable else None)
        except (ValueError, OSError, RuntimeError, subprocess.CalledProcessError) as error:
            raise gr.Error(f"Testspiel konnte nicht gebaut werden: {error}") from error
        return str(game), point, ""

    def native_inspection_read(path, point):
        if path is None or point is None:
            raise gr.Error("Bitte das Protokoll des gerade gebauten Testspiels wählen.")
        from .scumm_native_inspection import inspection_value_pairs
        from .scumm_inspection_watches import NativeInspectionWatches, inspection_watch_groups

        def format_reading(watch, old, new):
            name = watch.caption or watch.variable
            return f"{name}: vorher {watch.display_value(old)}, nachher {watch.display_value(new)}"

        try:
            with Path(path).open(encoding="utf-8", errors="replace") as log:
                if isinstance(point, NativeInspectionWatches):
                    groups = inspection_watch_groups(log, point)
                    watches = {watch.variable: watch for watch in point.points}
                    return "\n\n".join(
                        f"Messung {i}\n" + "\n".join(
                            format_reading(watches[name], old, new) for name, old, new in row)
                        for i, row in enumerate(groups, 1))
                pairs = inspection_value_pairs(log, point)
        except (ValueError, OSError) as error:
            raise gr.Error(str(error)) from error
        return "\n".join(format_reading(point, old, new) for old, new in pairs)

    def native_animation_preview(raw, costume, animation, direction, frame_duration):
        if raw is None:
            raise gr.Error("Bitte zuerst eine native Costume erstellen oder laden")
        path = Path(tempfile.mkdtemp(prefix="adventure-studio-costume-preview-")) / "animation.gif"
        try:
            rendered = render_costume_preview(raw, costume, animation, direction,
                                              frame_duration, path)
            steps = costume_animation_steps(raw, costume, animation, direction)
            pictures = sum(step not in ("COUNT", "SHOW", "HIDE", "NOP")
                           and costume_sound_slot(step) is None for step in steps)
            return (str(rendered),
                    f"{pictures} Bildframes · {int(frame_duration)} ms pro Bild (nur Editor-Vorschau). "
                    "Tonmarken und andere native Befehle werden in der Bildvorschau nicht abgespielt.")
        except (ValueError, OSError) as error:
            raise gr.Error(f"Costume-Vorschau nicht möglich: {error}") from error

    def studio_load(file_path):
        if not file_path:
            raise gr.Error("Bitte eine Studio-Projektdatei auswählen")
        try:
            story_raw, native_raw, catalog, expansion = parse_studio_project_with_language_expansion(
                Path(file_path).read_text(encoding="utf-8"))
            catalog_path = None
            if catalog is not None:
                saved_catalog = Path(tempfile.mkdtemp(prefix="adventure-studio-language-")) / "language-catalog.json"
                saved_catalog.write_text(catalog, encoding="utf-8")
                catalog_path = str(saved_catalog)
            origin = None
            if expansion is not None:
                from .localization import parse_catalog
                origin = language_expansion_origin(parse_document(compose_story_project(story_raw, native_raw)).id,
                                                   parse_catalog(catalog))
            native_choices = native_selectors(native_raw)
            use_form = native_use_fields(native_raw, native_choices[0]["value"],
                                         native_choices[1]["value"], None, None)
            return (story_raw, None, *selectors(story_raw,native_raw), "Gemeinsames Studio-Projekt geladen",
                    native_raw, True, *native_choices,
                    "Story, Actors, Costumes und Interaktionen gemeinsam geladen",
                    gr.update(choices=dialogue_speaking_template_choices(native_raw), value=None), None,
                    gr.update(value=catalog_path, interactive=expansion is None), expansion, origin,
                    *use_form, inventory_handover_summary(native_raw))
        except (ValueError, OSError) as error:
            raise gr.Error(f"Studio-Projekt kann nicht geladen werden: {error}") from error

    def studio_download(story_raw, native_raw, translation_file, language_expansion=None, expansion_owner=None):
        try:
            catalog = Path(translation_file).read_text(encoding="utf-8") if translation_file else None
            if language_expansion is not None:
                from .localization import parse_catalog
                if native_raw is None or catalog is None or expansion_owner != language_expansion_origin(
                        parse_document(compose_story_project(story_raw, native_raw)).id, parse_catalog(catalog)):
                    raise ValueError("Bitte den Sprachentwurf mit seinem ursprünglichen Katalog speichern.")
            combined = canonical_studio_project(story_raw, native_raw, catalog, language_expansion=language_expansion)
        except (ValueError, OSError) as error:
            raise gr.Error(f"Studio-Projekt kann nicht gespeichert werden: {error}") from error
        path = Path(tempfile.mkdtemp(prefix="adventure-studio-authoring-")) / "adventure.studio.json"
        path.write_text(combined, encoding="utf-8")
        return str(path)

    with gr.Blocks(title="Adventure Studio") as app:
        gr.Markdown("# Adventure Studio\nStory schreiben, KI-Änderungen prüfen und als SCUMM-fähige Daten speichern.")
        state = gr.State(initial)
        pending = gr.State(None)
        language_expansion = gr.State(None)
        language_expansion_owner = gr.State(None)
        with gr.Row():
            story_file = gr.File(label="Story-JSON öffnen", file_types=[".json"], type="filepath", elem_id="studio-story-file")
            export_button = gr.Button("Geprüfte Story exportieren", variant="primary")
            download = gr.File(label="Story herunterladen")
        with gr.Row():
            studio_file = gr.File(label="Gemeinsames Studio-Projekt öffnen", file_types=[".json"], type="filepath", elem_id="studio-project-file")
            studio_save_button = gr.Button("Gesamtes Studio-Projekt speichern", variant="primary", elem_id="studio-project-save")
            studio_download_file = gr.File(label="Studio-Projekt herunterladen", elem_id="studio-project-download")
        from .studio_new_project_controls import build_new_project
        bind_new_project = build_new_project(gr)
        gr.Markdown("Das gemeinsame Projekt speichert Story und native Actors/Costumes/Interaktionsregeln mit eigenen Raumhintergründen und nativen Raumänderungen, ohne unveränderte generierte Bitmaps zu duplizieren. Bisherige Story- und native Projekt-JSON-Dateien bleiben separat ladbar.")
        with gr.Row():
            source_language = gr.Dropdown(label="Quellsprache der Story",
                                          choices=[("Deutsch", "de"), ("Englisch", "en"),
                                                   ("Französisch", "fr"), ("Japanisch", "ja"),
                                                   ("Polnisch", "pl")], value="de")
            translations_button = gr.Button("Übersetzungsentwurf für 5 Sprachen erzeugen")
            translations_download = gr.File(label="Übersetzungsentwurf herunterladen")
        gr.Markdown("Der Entwurf enthält fehlende Übersetzungen als `null` und ist noch kein spielbares Sprachpaket. Autorisierte Story-Texte bleiben soweit eindeutig zuordenbar in Unicode erhalten; synthetische Compilertexte und mehrdeutig normalisierte Texte können weiterhin ASCII sein.")
        with gr.Accordion("Vollständige Übersetzungen prüfen", open=False):
            translation_file = gr.File(label="Ausgefüllten Übersetzungskatalog öffnen", file_types=[".json"], type="filepath")
            translation_validate_button = gr.Button("Übersetzungen gegen aktuelle Story prüfen")
            translation_validated_download = gr.File(label="Geprüften Katalog herunterladen")
        with gr.Accordion("Spielbares SCUMM-ZIP erzeugen (experimentell)", open=False):
            gr.Markdown("In Codespaces wird ScummC einmalig beim Einrichten installiert. Lokal kann alternativ ein vorhandener ScummC-Pfad angegeben werden. Der eigentliche Build benötigt keine Downloads und arbeitet auf einer temporären Kopie.")
            scummc_path = gr.Textbox(label="ScummC-Installationsordner (in Codespaces automatisch)",
                                     value=os.environ.get("ADVENTURE_STUDIO_SCUMMC", ""), placeholder="/opt/scummc",
                                     elem_id="studio-scummc-path")
            game_export_button = gr.Button("SCUMM-ZIP bauen", elem_id="studio-story-game-export")
            game_download = gr.File(label="Spielbares Adventure herunterladen", elem_id="studio-story-game-download")
        overview = gr.Markdown()
        with gr.Tab("Projektübersicht"):
            catalog_summary = gr.Markdown()
            with gr.Row():
                with gr.Column():
                    gr.Markdown("### Mauszeiger im Spiel\nPNG wählen und den Klickpunkt in der Vorschau setzen. "
                                "Die Farben folgen der jeweiligen Raumpalette.")
                    pointer_png = gr.File(label="Zeigergrafik (PNG)", file_types=[".png"], type="filepath",
                                          elem_id="studio-pointer-png")
                    with gr.Row():
                        pointer_x = gr.Number(label="Klickpunkt X", value=0, precision=0, elem_id="studio-pointer-x")
                        pointer_y = gr.Number(label="Klickpunkt Y", value=0, precision=0, elem_id="studio-pointer-y")
                    with gr.Row():
                        pointer_save = gr.Button("Zeiger übernehmen", interactive=False, elem_id="studio-pointer-save")
                        pointer_reset = gr.Button("Standardzeiger wiederherstellen", interactive=False,
                                                  elem_id="studio-pointer-reset")
                    pointer_status = gr.Textbox(label="Mauszeiger", interactive=False, elem_id="studio-pointer-status")
                pointer_preview = gr.Image(label="Vorschau mit Klickpunkt", interactive=False,
                                           show_label=True, elem_id="studio-pointer-preview")
            from .scumm_verb_presentation import SCREEN_VERBS
            with gr.Group():
                gr.Markdown("### Bildsymbole für Spielaktionen\n"
                            "Ein vorhandenes Inventarsymbol statt Text anzeigen. "
                            "Tastenkürzel und Aktionszeile bleiben erhalten.")
                with gr.Row():
                    verb_icon_verb = gr.Dropdown(
                        label="Spielaktion", elem_id="studio-verb-icon-action",
                        choices=[(name, key) for key, name in SCREEN_VERBS.items()],
                        value=next(iter(SCREEN_VERBS)), interactive=True,
                    )
                    verb_icon_item = gr.Dropdown(label="Darstellung", elem_id="studio-verb-icon-art",
                                                 interactive=False)
                verb_icon_save = gr.Button("Darstellung übernehmen", interactive=False,
                                           elem_id="studio-verb-icon-save")
                verb_icon_status = gr.Textbox(label="Gespeicherte Darstellung", interactive=False,
                                            elem_id="studio-verb-icon-status")
            from .studio_custom_verb_controls import build_custom_verb_controls
            bind_custom_verbs = build_custom_verb_controls(gr)
            with gr.Accordion("Kapitel", open=False):
                chapter_grid = gr.Dataframe(headers=["ID", "Titel", "Inhalt"], interactive=False)
            with gr.Accordion("Szenen", open=True):
                scene_grid = gr.Dataframe(headers=["ID", "Titel", "Kapitel", "Beschreibung"], interactive=False)
                room_gallery = gr.Gallery(label="Hintergrundbilder / Raumvorschauen", columns=2,
                                          object_fit="contain", height=270)
            with gr.Accordion("Charaktere", open=False):
                character_grid = gr.Dataframe(headers=["ID", "Name", "Szene", "Bildstatus"], interactive=False)
                gr.Markdown("Porträt- und Laufanimations-Referenzen sind im Storyformat v4 vorgesehen. Bilder werden erst dargestellt, sobald eine überprüfte Asset-Datei geladen werden kann.")
            with gr.Accordion("Gegenstände und Positionen", open=False):
                item_grid = gr.Dataframe(headers=["ID", "Name", "Szene", "Rolle", "Position X,Y"], interactive=False)
            with gr.Accordion("Aktionen, Rätsel und Rezepte", open=False):
                puzzle_grid = gr.Dataframe(headers=["ID", "Titel", "Szene", "Benötigt", "Öffnet"], interactive=False)
                recipe_grid = gr.Dataframe(headers=["ID", "Titel", "Zutaten", "Ergebnis"], interactive=False)
                gr.Markdown("Die Aktionsübersicht zeigt zurzeit deklarative Tür-Rätsel und Kombinationsrezepte. Dialoge und frei definierte Aktionen folgen in einer späteren Modellversion.")
            with gr.Accordion("Dialoge und Antworten", open=False):
                dialogue_grid = gr.Dataframe(headers=["ID", "Szene", "Startknoten"], interactive=False)
                dialogue_node_grid = gr.Dataframe(headers=["ID", "Dialog", "Sprecher", "Text", "Weiter"], interactive=False)
                dialogue_choice_grid = gr.Dataframe(headers=["ID", "Knoten", "Antworttext", "Weiter/Ende", "Inventarbedingungen"], interactive=False)
                gr.Markdown("Einfache und mehrstufige Gespräche mit bis zu drei Antworten pro Stufe werden als SCUMM v6 exportiert. Inventarbedingungen gelten für Sichtbarkeit und Auswahl.")
            with gr.Accordion("Asset-Referenzen", open=False):
                asset_grid = gr.Dataframe(headers=["ID", "Zieltyp", "Ziel-ID", "Art", "Quelle"], interactive=False)
                gr.Markdown("Asset-IDs und SHA-256-Hashes sind versionierte Metadaten. Die Bilddateien selbst werden noch nicht aus externen Providern geladen.")
            with gr.Accordion("Beziehungsgraph", open=True):
                graph_view = gr.HTML(label="Story-Beziehungen")
        with gr.Tab("Szenen"):
            scene_select = gr.Dropdown(label="Szene", elem_id="story-scene-select")
            scene_title = gr.Textbox(label="Titel")
            scene_description = gr.Textbox(label="Beschreibung", lines=4)
            save_scene = gr.Button("Szenenänderung prüfen")
            preview = gr.Image(label="Raumvorschau (Hotspots markiert)", interactive=False)
            gr.Markdown("**Objekt platzieren:** Gegenstand auswählen und auf die Raumvorschau klicken. Die Position wird erst nach der Prüfung übernommen. Vollständig gestaltete Bildflächen werden im nativen Raumeditor positioniert.")
            position_item = gr.Dropdown(label="Sichtbares Objekt in dieser Szene", elem_id="story-position-item")
            position_reload = gr.Button("Gewähltes Objekt zur Positionsänderung laden", elem_id="story-position-reload")
            position_context = gr.Textbox(label="Geladenes Objekt und gespeicherte Position",interactive=False,elem_id="story-position-context")
            with gr.Row():
                position_x = gr.Number(label="X (Pixel)", precision=0, elem_id="story-position-x")
                position_y = gr.Number(label="Y (Pixel)", precision=0, elem_id="story-position-y")
            save_position = gr.Button("Position prüfen", elem_id="story-position-save")
            with gr.Accordion("Neuen erreichbaren Raum anlegen", open=False, elem_id="story-new-scene"):
                gr.Markdown("Wähle oben den vorhandenen Ausgangsraum. Der neue Raum und sein freier Hin- und Rückweg werden zusammen geprüft. Optional lässt sich ein anklickbares Dekorationsobjekt mit Beschreibung vorbereiten.")
                new_scene_id = gr.Textbox(label="Neue stabile Szenen-ID", elem_id="story-new-scene-id")
                new_scene_title = gr.Textbox(label="Szenentitel", elem_id="story-new-scene-title")
                new_scene_description = gr.Textbox(label="Szenenbeschreibung", elem_id="story-new-scene-description")
                new_scene_exit = gr.Textbox(label="Name des Zugangs", elem_id="story-new-scene-exit")
                new_scene_prop_id = gr.Textbox(label="Optionale Objekt-ID", elem_id="story-new-scene-prop-id")
                new_scene_prop_title = gr.Textbox(label="Objektname", elem_id="story-new-scene-prop-title")
                new_scene_prop_description = gr.Textbox(label="Beschreibung beim Anschauen", elem_id="story-new-scene-prop-description")
                with gr.Row():
                    new_scene_prop_x = gr.Number(label="Optionale Position X", precision=0, elem_id="story-new-scene-prop-x")
                    new_scene_prop_y = gr.Number(label="Optionale Position Y", precision=0, elem_id="story-new-scene-prop-y")
                new_scene_preview = gr.Button("Neuen Raum und Zugang gemeinsam prüfen", elem_id="story-new-scene-preview")
            with gr.Accordion("Neues Handlungskapitel anschließen", open=False, elem_id="story-chapter-continuation"):
                gr.Markdown("Wähle oben den bisherigen Raum für den neuen Zugang. Das bisherige Inventar-Spielziel bleibt als Rätsel erhalten und gibt den neuen Gegenstand. Erst damit kann die Figur das neue Kapitel betreten und das neue Spielziel erreichen. Prüfe alle Änderungen gemeinsam; vorhandene Bilder, Regieschritte und Spielzustände werden nicht ersetzt. Nur das bisherige Spielende wandert zum neuen Ziel.")
                chapter_previous_goal = gr.Textbox(label="Bisheriges Spielziel", interactive=False, elem_id="story-chapter-previous")
                with gr.Row():
                    chapter_id = gr.Textbox(label="Neue Kapitel-ID", elem_id="story-chapter-id")
                    chapter_title = gr.Textbox(label="Kapiteltitel", elem_id="story-chapter-title")
                chapter_synopsis = gr.Textbox(label="Handlung und Ziel des neuen Kapitels", lines=2, elem_id="story-chapter-synopsis")
                with gr.Row():
                    chapter_scene_id = gr.Textbox(label="Erster Raum (ID)", elem_id="story-chapter-scene-id")
                    chapter_scene_title = gr.Textbox(label="Raumtitel", elem_id="story-chapter-scene-title")
                chapter_scene_description = gr.Textbox(label="Raumbeschreibung", lines=2, elem_id="story-chapter-scene-description")
                gr.Markdown("**Sichtbare Belohnung des bisherigen Ziels und neuer Zugang**")
                with gr.Row():
                    chapter_evidence = gr.Textbox(label="Name des neuen Inventargegenstands", elem_id="story-chapter-evidence")
                    chapter_entrance = gr.Textbox(label="Name des neuen Zugangs", elem_id="story-chapter-entrance")
                chapter_evidence_description = gr.Textbox(label="Was beweist oder ermöglicht der Gegenstand?", lines=2, elem_id="story-chapter-evidence-description")
                chapter_entrance_description = gr.Textbox(label="Beschreibung des Zugangs", lines=2, elem_id="story-chapter-entrance-description")
                gr.Markdown("**Neuer Abschluss** – das neue Zielobjekt verwendet zunächst den neuen Inventargegenstand. Weitere Rätsel und Anforderungen ergänzt du im normalen Rätsel-Editor.")
                chapter_goal = gr.Textbox(label="Name des neuen Zielobjekts", elem_id="story-chapter-goal")
                chapter_goal_description = gr.Textbox(label="Beschreibung des Zielobjekts", lines=2, elem_id="story-chapter-goal-description")
                chapter_goal_text = gr.Textbox(label="Erfolgsmeldung am neuen Spielende", lines=2, elem_id="story-chapter-goal-text")
                chapter_preview = gr.Button("Kapitel, Übergabe und neues Spielziel gemeinsam prüfen", elem_id="story-chapter-preview", variant="primary")


        def inventory_preview(columns, rows):
            columns, rows = inventory_layout((columns, rows))
            slots = '<span class="inventory-layout-slot" style="border:1px solid currentColor;border-radius:4px;aspect-ratio:2"></span>' * (columns * rows)
            return (f'<div role="img" aria-label="{columns} Spalten, {rows} Zeilen; {columns * rows} sichtbare Plätze" '
                    f'style="display:grid;grid-template-columns:repeat({columns},minmax(0,1fr));gap:4px;'
                    f'max-width:{columns * 64}px">{slots}</div>'
                    f'<p>{columns * rows} sichtbare Plätze; weitere Gegenstände bleiben über die Pfeile erreichbar.</p>')

        with gr.Tab("Gegenstände"):
            item_select = gr.Dropdown(label="Gegenstand", elem_id="story-item-select")
            item_name = gr.Textbox(label="Name")
            item_description = gr.Textbox(label="Beschreibung", lines=3)
            save_item = gr.Button("Gegenstandsänderung prüfen")
            item_giver = gr.Dropdown(label="Inventarquelle (Raum, Gespräch oder Rätsel)", elem_id="story-item-giver")
            item_reward_choice = gr.Dropdown(label="Übergabe nach dieser Antwort (optional)", elem_id="story-item-reward-choice",
                                             info="Der Gegenstand bleibt bis zum Abschluss der gewählten Antwort verborgen.")
            save_item_giver = gr.Button("Inventarquelle prüfen", elem_id="story-item-giver-save")
            gr.Markdown("### Raumobjekt hinzufügen\nDekoration oder aufnehmbaren Gegenstand anlegen. Ein bewusst angelegter Pickup bleibt auch ohne Rätselreferenz erhalten.")
            new_id = gr.Textbox(label="Stabile Objekt-ID (z. B. Fridge)", elem_id="story-new-item-id")
            new_name = gr.Textbox(label="Name", elem_id="story-new-item-name")
            new_description = gr.Textbox(label="Beschreibung", elem_id="story-new-item-description")
            new_role = gr.Dropdown(label="Objektart", elem_id="story-new-item-role", choices=[("Dekoration", "decoration"),
                                   ("Inventargegenstand", "pickup")], value="decoration")
            add_item = gr.Button("Objekt hinzufügen: Vorschau", elem_id="story-new-item-preview")
            gr.Markdown("### Startinventar\nWähle die Gegenstände, die eine Figur schon beim neuen Spiel besitzt. "
                        "Sie liegen dann nicht mehr in ihren Herkunftsräumen. "
                        "Für einen Besitzerwechsel den Gegenstand zuerst bei der bisherigen Figur entfernen.")
            inventory_start_owner = gr.Dropdown(label="Figur", choices=[("Erste Spielfigur", "")], value="",
                                                visible=False, elem_id="starting-inventory-owner")
            inventory_start_loaded_owner = gr.State(None)
            inventory_start_items = gr.Dropdown(label="Gegenstände beim Spielstart", multiselect=True,
                                                interactive=False, elem_id="starting-inventory-items")
            inventory_start_save = gr.Button("Startinventar übernehmen", interactive=False,
                                             elem_id="starting-inventory-save")
            inventory_start_report = gr.Markdown("Öffne zuerst ein Studio-Projekt.",
                                                 elem_id="starting-inventory-report")
            gr.Markdown("### Inventarraster im Spiel")
            with gr.Row():
                inventory_columns = gr.Dropdown(label="Spalten", choices=list(range(1, DEFAULT_INVENTORY_LAYOUT[0]+1)),
                                                value=DEFAULT_INVENTORY_LAYOUT[0], interactive=False,
                                                elem_id="inventory-columns")
                inventory_rows = gr.Dropdown(label="Zeilen", choices=list(range(1, DEFAULT_INVENTORY_LAYOUT[1]+1)),
                                             value=DEFAULT_INVENTORY_LAYOUT[1], interactive=False,
                                             elem_id="inventory-rows")
            inventory_layout_preview = gr.HTML(inventory_preview(*DEFAULT_INVENTORY_LAYOUT),
                                               elem_id="inventory-layout-preview")
            inventory_layout_save = gr.Button("Inventarraster übernehmen", interactive=False,
                                              elem_id="inventory-layout-save")
            inventory_layout_report = gr.Markdown("Öffne zuerst ein Studio-Projekt.",
                                                  elem_id="inventory-layout-report")
        with gr.Tab("Rätsel"):
            puzzle_select = gr.Dropdown(label="Rätsel", elem_id="story-puzzle-select")
            puzzle_title = gr.Textbox(label="Rätseltitel")
            puzzle_key = gr.Dropdown(label="Gegenstand zum Benutzen", elem_id="story-puzzle-key",
                                     info="Diesen Gegenstand wählt die Spielfigur für die Aktion.")
            puzzle_items = gr.Dropdown(label="Weitere Gegenstände im Inventar", multiselect=True,
                                       elem_id="story-puzzle-carried",
                                       info="Diese Gegenstände muss sie nur dabeihaben.")
            puzzle_target_name = gr.Textbox(label="Objektname", info="Kurzer Name für die Aktionszeile; leer: automatisch.", visible=False,
                                           elem_id="story-puzzle-target-name")
            puzzle_target_description = gr.Textbox(label="Objektbeschreibung", info="Leer: Rätseltitel verwenden.", visible=False,
                                                  elem_id="story-puzzle-target-description")
            save_puzzle = gr.Button("Rätseländerung prüfen")
            with gr.Accordion("Neuen Gegenstand als Rätselbelohnung anlegen", open=False, elem_id="story-puzzle-reward"):
                gr.Markdown("Wähle oben das Quellrätsel. Die Spielfigur erhält den neuen Inventargegenstand erst nach seiner Lösung. "
                            "Der Story-Solver berücksichtigt diese Abhängigkeit; der Gegenstand kann danach andere Rätsel freischalten. "
                            "Gestalte sein Inventarbild wie gewohnt im Objekteditor.")
                puzzle_reward_id = gr.Textbox(label="Stabile Gegenstands-ID", elem_id="story-puzzle-reward-id")
                puzzle_reward_name = gr.Textbox(label="Name der Belohnung", elem_id="story-puzzle-reward-name")
                puzzle_reward_description = gr.Textbox(label="Beschreibung der Belohnung", elem_id="story-puzzle-reward-description")
                puzzle_reward_preview = gr.Button("Rätselbelohnung prüfen", elem_id="story-puzzle-reward-preview")
            with gr.Accordion("Neues örtliches Rätsel anlegen", open=False, elem_id="story-new-local-puzzle"):
                gr.Markdown("Wähle einen Raum und den Gegenstand, mit dem die Spielfigur das neue Rätsel löst. "
                            "Die Spielfigur erhält einen eigenen Interaktionspunkt, dessen Position und Bilder du im Raumeditor gestaltest. "
                            "Wenn das neue Rätsel das Spielziel wird, bleiben vorhandene Zugänge erhalten.")
                local_puzzle_room = gr.Dropdown(label="Rätselraum", elem_id="story-local-puzzle-room")
                local_puzzle_id = gr.Textbox(label="Stabile Rätsel-ID", elem_id="story-local-puzzle-id")
                local_puzzle_name = gr.Textbox(label="Name des Rätselobjekts", elem_id="story-local-puzzle-name")
                local_puzzle_description = gr.Textbox(label="Beschreibung beim Anschauen", elem_id="story-local-puzzle-description")
                local_puzzle_title = gr.Textbox(label="Erfolgsmeldung", elem_id="story-local-puzzle-title")
                local_puzzle_key = gr.Dropdown(label="Benötigter Inventargegenstand", elem_id="story-local-puzzle-key")
                local_puzzle_final = gr.Checkbox(label="Als neues Spielziel festlegen", value=False, elem_id="story-local-puzzle-final")
                local_puzzle_preview = gr.Button("Neues Rätsel und Spielziel prüfen", elem_id="story-local-puzzle-preview")
            gr.Markdown("### Inventarkombination\nWähle zwei Gegenstände und lege fest, was daraus wird.")
            recipe_title = gr.Textbox(label="Text bei erfolgreicher Kombination", elem_id="story-add-recipe-title")
            recipe_first = gr.Dropdown(label="Erster Gegenstand", elem_id="story-add-recipe-first")
            recipe_second = gr.Dropdown(label="Zweiter Gegenstand", elem_id="story-add-recipe-second")
            recipe_result_id = gr.Dropdown(label="Vorhandenes Ergebnis verwenden", elem_id="story-add-recipe-result-id",
                                           info="Optional, wenn die Kombination zu einem bereits vorhandenen Ergebnis führt.")
            with gr.Group() as recipe_new_result:
                recipe_result_name = gr.Textbox(label="Name des neuen Ergebnisses", elem_id="story-add-recipe-result-name")
                recipe_result_description = gr.Textbox(label="Beschreibung", elem_id="story-add-recipe-result-description")
                recipe_result_scene = gr.Dropdown(label="Ursprungsraum des Ergebnisses", elem_id="story-recipe-result-room",
                                                  info="Die Kombination kann auch in anderen Räumen stattfinden.")
            add_recipe = gr.Button("Kombination hinzufügen: Vorschau", elem_id="story-add-recipe")
            gr.Markdown("### Vorhandene Kombination bearbeiten")
            recipe_select = gr.Dropdown(label="Vorhandene Kombination", elem_id="story-recipe-select")
            recipe_edit_title = gr.Textbox(label="Text bei erfolgreicher Kombination", elem_id="story-recipe-title")
            recipe_edit_first = gr.Dropdown(label="Erster Gegenstand", elem_id="story-recipe-first")
            recipe_edit_second = gr.Dropdown(label="Zweiter Gegenstand", elem_id="story-recipe-second")
            recipe_edit_result = gr.Textbox(label="Ergebnis", interactive=False, elem_id="story-recipe-result")
            save_recipe = gr.Button("Rezeptänderung prüfen", elem_id="story-recipe-edit")
            with gr.Accordion("Herstellung und Zielrätsel als Kette anlegen", open=False, elem_id="story-crafting-chain"):
                gr.Markdown("Wähle zwei Zutaten, das bereits vorbereitete Ergebnisobjekt und das Rätsel, an dem das Ergebnis benutzt wird. Ein ausgewählter aufnehmbarer Ergebnisgegenstand wird zum nur herstellbaren Gegenstand; seine ID, Bilder und Beschreibung bleiben erhalten. Weitere Inventarbedingungen des Zielrätsels bleiben erhalten. Vorschau und Übernahme gelten für die gesamte Kette.")
                chain_first = gr.Dropdown(label="Erste Zutat", elem_id="story-chain-first")
                chain_second = gr.Dropdown(label="Zweite Zutat", elem_id="story-chain-second")
                chain_result = gr.Dropdown(label="Vorbereitetes Ergebnisobjekt", elem_id="story-chain-result")
                chain_puzzle = gr.Dropdown(label="Zielrätsel", elem_id="story-chain-puzzle")
                chain_text = gr.Textbox(label="Text bei erfolgreicher Herstellung", elem_id="story-chain-text")
                chain_preview = gr.Button("Gesamte Rätselkette prüfen", elem_id="story-chain-preview")

        with gr.Tab("Dialogzeilen"):
            with gr.Accordion("Neue Gesprächsfigur anlegen", open=False, elem_id="story-new-npc"):
                gr.Markdown("Wähle einen Raum, benenne die neue Figur und schreibe ihre erste Sprechzeile. Figur und Gespräch werden gemeinsam geprüft; anschließend kannst du Kostüm, Position, Antworten und Stimmen im normalen Studio gestalten.")
                npc_scene = gr.Dropdown(label="Dialograum", elem_id="story-new-npc-room")
                npc_id = gr.Textbox(label="Stabile Figuren-ID", elem_id="story-new-npc-id")
                npc_name = gr.Textbox(label="Figurenname", elem_id="story-new-npc-name")
                npc_description = gr.Textbox(label="Beschreibung der Figur", lines=2, elem_id="story-new-npc-description")
                npc_opening = gr.Textbox(label="Erste Sprechzeile", lines=3, elem_id="story-new-npc-opening")
                npc_preview = gr.Button("Figur und erstes Gespräch prüfen", elem_id="story-new-npc-preview")
            gr.Markdown("Gesprächszeilen bearbeiten und zusätzliche Antwortstufen anlegen. Antworten können zu einem vorhandenen Knoten (auch zum Gesprächseinstieg) zurückführen oder das Gespräch beenden. Änderungen werden vor der Übernahme auf Erreichbarkeit und einen möglichen Abschluss geprüft.")
            dialogue_node_select = gr.Dropdown(label="Dialogzeile", elem_id="story-dialogue-line-select")
            dialogue_text = gr.Textbox(label="Sprechtext", lines=4)
            # Gradio may still hold the previous session's list during
            # import/selection. The story service validates the actual speaker
            # against the selected dialogue's scene, not UI cache metadata.
            dialogue_speaker = gr.Dropdown(label="Sprecher dieser Zeile", allow_custom_value=True)
            dialogue_loaded = gr.Textbox(label="Geladene Dialogzeile", interactive=False,
                                       elem_id="story-dialogue-loaded")
            dialogue_reload = gr.Button("Gewählte Dialogzeile laden", elem_id="story-dialogue-load")
            save_dialogue = gr.Button("Dialogänderung prüfen")
            dialogue_next = gr.Dropdown(label="Nach dieser Sprechzeile weiter zu", choices=[("Gespräch beenden", None)],
                                        elem_id="story-dialogue-next-line")
            save_dialogue_next = gr.Button("Gesprächsverlauf prüfen", elem_id="story-dialogue-next-save")
            dialogue_facing = gr.Dropdown(label="Blickrichtung beim Sprechen",
                                          choices=[("Keine Änderung", None), ("Norden", "N"),
                                                   ("Osten", "E"), ("Süden", "S"),
                                                   ("Westen", "W")], value=None)
            save_dialogue_facing = gr.Button("Blickrichtung prüfen")
            with gr.Row():
                dialogue_list = gr.Checkbox(label="Klassische, direkt anklickbare Antwortliste",
                                            elem_id="story-dialogue-answer-list", value=False)
                save_dialogue_list = gr.Button("Antwortdarstellung prüfen",
                                               elem_id="story-dialogue-answer-list-save")
            gr.Markdown("Längere Antworten werden automatisch umgebrochen. Der Spieltext ist zugleich die "
                        "sichtbare Antwort; dafür muss kein eigenes Bild angelegt werden.")
            gr.Markdown("**Gesprächsthema:** Wähle eine Zeile des Hauptgesprächs, um ein Thema hinzuzufügen, oder eine Zeile des Themas, um es zu ändern. Mit einer Inventarbedingung erscheint das Thema erst, wenn die Spielfigur die gewählten Gegenstände hat.")
            with gr.Row():
                dialogue_topic_title = gr.Textbox(label="Thema (als Antwort im Spiel)", elem_id="story-dialogue-topic-title")
                dialogue_topic_opening = gr.Textbox(label="Erste Sprechzeile zum Thema", elem_id="story-dialogue-topic-opening")
            dialogue_topic_items = gr.Dropdown(label="Benötigte Gegenstände (optional)", multiselect=True,
                                               elem_id="story-dialogue-topic-items")
            dialogue_topic_add = gr.Button("Gesprächsthema prüfen", elem_id="story-dialogue-topic-add")
            gr.Markdown("**Nächste Sprechzeile:** Eine abschließende Zeile ohne Antworten um eine weitere gesprochene Zeile ergänzen. So lassen sich lineare Gespräche mit Sprecherwechsel direkt im Studio aufbauen.")
            with gr.Row():
                dialogue_linear_id = gr.Textbox(label="Neue Sprechzeilen-ID")
                dialogue_linear_text = gr.Textbox(label="Text der nächsten Zeile")
                dialogue_linear_speaker = gr.Dropdown(label="Nächster Sprecher (leer: bisheriger Sprecher)")
            dialogue_linear_add = gr.Button("Sprechzeile anhängen: Änderung prüfen")
            gr.Markdown("**Neue Antwort am ausgewählten Dialogknoten:** Die Zielzeile kann auch eine bestehende Frage sein. Ohne Ziel beendet die Antwort das Gespräch.")
            with gr.Row():
                dialogue_answer_id = gr.Textbox(label="Neue Antwort-ID (z. B. AskAgain)")
                dialogue_answer_text = gr.Textbox(label="Antworttext")
                dialogue_answer_target = gr.Dropdown(label="Zielknoten", choices=[("Gespräch beenden", None)])
            dialogue_answer_items = gr.Dropdown(label="Benötigte Inventargegenstände", multiselect=True)
            dialogue_answer_add = gr.Button("Antwort hinzufügen: Änderung prüfen")
            gr.Markdown("**Bestehende Antwort bearbeiten:** Antworttext und Folgeknoten ändern, ohne die stabile Antwort-ID zu verlieren.")
            dialogue_edit_choice = gr.Dropdown(label="Antwort auswählen", elem_id="story-dialogue-answer-select")
            with gr.Row():
                dialogue_edit_text = gr.Textbox(label="Antworttext bearbeiten", elem_id="story-dialogue-answer-text")
                dialogue_edit_target = gr.Dropdown(label="Weiter zu", choices=[("Gespräch beenden", None)])
            dialogue_edit_items = gr.Dropdown(label="Benötigte Inventargegenstände bearbeiten", multiselect=True)
            dialogue_edit_save = gr.Button("Antwortänderung prüfen", elem_id="story-dialogue-answer-save")
            gr.Markdown("**Antwort fortsetzen:** Eine bisher abschließende Antwort erhält eine neue gesprochene Zeile. Anschließend können an diese Zeile weitere Antworten angehängt werden.")
            with gr.Row():
                dialogue_terminal_choice = gr.Dropdown(label="Abschließende Antwort")
                dialogue_new_node_id = gr.Textbox(label="Neue Dialogknoten-ID")
                dialogue_new_node_text = gr.Textbox(label="Text der neuen Zeile")
                dialogue_new_speaker = gr.Dropdown(label="Sprecher der neuen Zeile (leer: bisheriger Sprecher)")
            dialogue_extend = gr.Button("Antwort mit neuem Knoten fortsetzen: Änderung prüfen")
        with gr.Tab("KI-Story-Regie"):
            gr.Markdown("Beschreibe die gewünschte Änderung. Die KI erzeugt nur Datenoperationen; Story-Solver und SCUMM-Compiler prüfen sie. **Wähle die gewünschten Änderungen aus, prüfe sie und übernimm nur diese Auswahl.** Für den kostenpflichtigen API-Aufruf müssen `OPENAI_API_KEY` und `pip install -e '.[studio,ai]'` konfiguriert sein.")
            ai_request = gr.Textbox(label="Was soll sich in der Story ändern?", lines=5,
                                    placeholder="Im Hafen steht ein kaputter Kühlschrank mit einer verschimmelten Ananas. Stelle ihn links neben die Tür.")
            ai_button = gr.Button("Mit KI Vorschlag erstellen")
            with gr.Accordion("Für andere KI-Anbieter: JSON-Operationen importieren", open=False):
                imported_json = gr.Textbox(label="Deklarative Operations-JSON", lines=5)
                import_button = gr.Button("JSON-Vorschlag deterministisch prüfen")
            bind_ai_review = build_ai_review_controls(gr, ai_button, ai_request, import_button, imported_json)
        with gr.Tab("Native Interaktionsabläufe"):
            gr.Markdown("Objekt-Verben mit Actor-Animationen, Pausen und Objektzuständen verknüpfen. **Story synchronisieren** erzeugt Räume aus deiner aktuellen Story und überträgt ausdrücklich nur Actors, Costumes und native Aktionsregeln aus dem geladenen Projekt. Andere native Raumänderungen werden dabei nicht übernommen. Bei inkompatiblen Referenzen wird abgebrochen.")
            native_state = gr.State(None)
            native_linked = gr.State(False)
            native_file = gr.File(label="Native Projekt-JSON öffnen", file_types=[".json"], type="filepath", elem_id="native-project-file")
            native_pending_file = gr.State(None)
            native_file_switch_status = gr.Markdown("", elem_id="native-file-switch-status")
            native_file_switch_drafts = gr.Textbox(
                label="Betroffene Dialogzeilen und Blickrichtungen",
                interactive=False, lines=4, visible=False,
                elem_id="native-file-switch-drafts")
            native_file_switch_target = gr.Dropdown(
                label="Ungespeicherten Entwurf zum Bearbeiten wählen",
                choices=[], visible=False, elem_id="native-file-switch-target")
            native_file_switch_open = gr.Button(
                "Entwurf im Dialogeditor auswählen",
                visible=False, elem_id="native-file-switch-open")
            with gr.Row():
                native_file_switch_confirm = gr.Button(
                    "Anderes Projekt laden · Entwürfe verwerfen",
                    elem_id="native-file-switch-confirm", visible=False)
                native_file_switch_cancel = gr.Button(
                    "Bisheriges Projekt behalten", elem_id="native-file-switch-cancel",
                    visible=False)
            native_sync_button = gr.Button("Aktuelle Story als natives Projekt übernehmen / aktualisieren", elem_id="native-sync")
            with gr.Accordion("Actors und Costumes erstellen", open=True):
                gr.Markdown("Ein PNG wird in eine native 32-Farben-Costume mit Transparenzfarbe umgewandelt. Bilder mit mehr als 31 sichtbaren Farben werden auf 31 Farben reduziert. Weitere Frames behalten die vorhandenen Farben; ist die Palette voll, wird der Import mit einer klaren Meldung abgelehnt.")
                with gr.Row():
                    native_costume_file = gr.File(label="Costume-PNG", file_types=[".png"], type="filepath", elem_id="native-costume-file")
                    native_costume_name = gr.Textbox(label="Neue Costume-ID", elem_id="native-costume-name")
                    native_costume_playable = gr.Checkbox(label="Spielfigur vorbereiten (Init und Laufpose)", value=False, elem_id="native-costume-playable")
                    native_costume_button = gr.Button("Costume aus PNG erstellen")
                native_costume_select = gr.Dropdown(label="Vorhandene Costume", elem_id="native-costume-select")
                native_costume_summary = gr.Textbox(label="Frames und Animationen", lines=5, interactive=False)
                from .studio_costume_resource_controls import build_costume_resource_controls
                build_costume_resource_controls(gr, native_state, native_costume_select, scummc_path)
                from .studio_costume_view_controls import build_costume_view_controls
                costume_recovery, costume_recovery_name, costume_source_file, costume_palette_file = (
                    build_costume_view_controls(gr))
                from .studio_linked_costume_controls import build_linked_costume_controls
                bind_linked_costume = build_linked_costume_controls(gr, native_state)
                from .studio_editable_costume_controls import build_editable_costume_controls
                bind_editable_costume = build_editable_costume_controls(gr, native_state)
                with gr.Row():
                    native_ego_current = gr.Textbox(label="Aktuelle Spielfigur-Costume", interactive=False, elem_id="native-ego-current")
                    native_ego_save = gr.Button("Gewählte Costume als Spielfigur", elem_id="native-ego-save")
                    native_ego_reset = gr.Button("Standard-Spielfigur wiederherstellen", elem_id="native-ego-reset")
                with gr.Row():
                    native_frame_file = gr.File(label="Weiteres Frame-PNG", file_types=[".png"], type="filepath", elem_id="native-frame-file")
                    native_frame_id = gr.Textbox(label="Neue Frame-ID", elem_id="native-frame-id")
                    native_frame_button = gr.Button("Frame zur Costume hinzufügen")
                from .studio_costume_layout_controls import build_costume_layout_controls
                bind_costume_layout = build_costume_layout_controls(gr, native_state, native_costume_select)
                gr.Markdown("**Sprechpose aus PNG:** Importiere oben ein zweites Frame und wähle es hier. Ein Klick setzt `gesture` (Index 24) und den nativen Sprechbeginn `talk_start` (Index 16) für alle vier Blickrichtungen. `talk_stop` (Index 20) verwendet die erhaltene Standpose.")
                with gr.Row():
                    native_speaking_frame = gr.Dropdown(label="Frame für die Sprechpose", elem_id="native-speaking-frame")
                    native_speaking_save = gr.Button("Frame als Sprechpose verwenden")
                gr.Markdown("**Richtungsspezifische Sprechpose:** Eine eigene PNG-Pose für Nord/Ost/Süd/West setzen. Die anderen Richtungen und die Standpose bleiben unverändert. Zuerst muss die Sprechpose oben angelegt sein.")
                with gr.Row():
                    native_speaking_direction = gr.Dropdown(label="Blickrichtung der Sprechpose", elem_id="native-speaking-direction",
                                                            choices=[("Nord", "N"), ("Ost", "E"),
                                                                     ("Süd", "S"), ("West", "W")], value="S")
                    native_direction_frame = gr.Dropdown(label="PNG-Frame dieser Richtung", elem_id="native-direction-frame")
                    native_direction_save = gr.Button("Sprechpose dieser Richtung speichern", elem_id="native-direction-save")
                gr.Markdown("**Animierte Sprechfolge:** Mehrere importierte PNG-Frame-IDs durch Komma trennen. Die native COST-Animation wiederholt die Bilder während der Dialogzeile; ihre Abspielgeschwindigkeit steuert ScummVM. Nur die gewählte Blickrichtung wird geändert, die Standpose bleibt erhalten.")
                with gr.Row():
                    native_speaking_sequence = gr.Textbox(label="Sprechframes in Reihenfolge", elem_id="native-speaking-sequence")
                    native_sequence_save = gr.Button("Animierte Sprechfolge speichern", elem_id="native-speaking-sequence-save")
                gr.Markdown("**Animation gestalten:** Frame-IDs in der gewünschten Reihenfolge durch Komma trennen. `COUNT`, `SHOW`, `HIDE` und `NOP` sind native Costume-Kommandos. Der Index muss durch vier teilbar sein; `gesture` verwendet zunächst 24.")
                gr.Markdown("**Kostümebenen:** Ergänze eine Ebene für unabhängig animiertes Zubehör. Wähle die Ebene, deren Bilder du "
                            "in der visuellen Animationsfolge bearbeiten willst. Andere Ebenen bleiben unverändert. "
                            "Wenn du den letzten Schritt einer Zubehör-Ebene entfernst, wird sie für diese Animation abgelegt.")
                with gr.Row():
                    native_costume_layer_name = gr.Textbox(label="Name der neuen Ebene", elem_id="native-layer-name")
                    native_costume_layer_before = gr.Dropdown(label="Neue Ebene einfügen", choices=[],
                                                             elem_id="native-layer-before")
                    native_costume_layer_add = gr.Button("Kostümebene hinzufügen", elem_id="native-layer-add")
                with gr.Row():
                    native_anim_layer = gr.Dropdown(label="Ebene der Animationsfolge",
                                                    choices=[("Körper", "body")], value="body",
                                                    elem_id="native-animation-layer")
                    native_anim_name = gr.Textbox(label="Animationsname", value="gesture", elem_id="native-animation-name")
                    native_anim_index = gr.Number(label="Nativer Index", value=24, precision=0, elem_id="native-animation-index")
                    native_anim_direction = gr.Dropdown(label="Animationsrichtung", choices=["N", "E", "S", "W"], value="S",
                                                        elem_id="native-animation-direction")
                    native_anim_commands = gr.Textbox(label="Frame- und COUNT-Folge", value="Pose0",
                                                     elem_id="native-animation-commands")
                    native_anim_loop = gr.Checkbox(label="Wiederholen", value=False, elem_id="native-animation-loop")
                native_anim_button = gr.Button("Animation für diese Richtung speichern", elem_id="native-animation-save")
                from .studio_named_gesture_controls import build_named_gesture_controls
                bind_named_gesture = build_named_gesture_controls(gr)
                from .studio_hero_sheet_controls import build_hero_sheet
                bind_hero_sheet = build_hero_sheet(gr)
                from .studio_standing_npc_controls import build_standing_npc
                bind_standing_npc = build_standing_npc(gr)
                from .studio_costume_skin_controls import build_costume_skin
                bind_costume_skin = build_costume_skin(gr)
                from .studio_costume_size import build_costume_size_controls
                bind_costume_size = build_costume_size_controls(gr)
                with gr.Accordion("Visuelle Animationsfolge", open=True):
                    gr.Markdown("Wähle eine vorhandene Animation, Blickrichtung und Kostümebene. Jeder Frame und jedes native COST-Kommando wird in Reihenfolge gezeigt. Du kannst einen Schritt anklicken, verschieben oder entfernen sowie einen Frame bzw. ein Kommando anhängen.")
                    native_timeline_animation = gr.Dropdown(label="Animation auswählen", elem_id="native-timeline-animation")
                    native_timeline_gallery = gr.Gallery(label="Frame- und Kommando-Timeline", columns=6,
                                                         object_fit="contain", height=180, elem_id="native-timeline-gallery")
                    native_timeline_step = gr.Dropdown(label="Schritt der Animation", elem_id="native-timeline-step")
                    native_timeline_command = gr.Dropdown(label="Frame oder Kommando hinzufügen", elem_id="native-timeline-command")
                    with gr.Row():
                        native_timeline_append = gr.Button("Anhängen", elem_id="native-timeline-append")
                        native_timeline_up = gr.Button("Nach links", elem_id="native-timeline-left")
                        native_timeline_down = gr.Button("Nach rechts", elem_id="native-timeline-right")
                        native_timeline_remove = gr.Button("Entfernen", elem_id="native-timeline-remove")
                    with gr.Row():
                        native_preview_duration = gr.Number(label="Vorschau-Millisekunden pro Bild",
                                                            value=180, precision=0)
                        native_preview_button = gr.Button("Animation abspielen")
                    native_preview_image = gr.Image(label="Animierte Costume-Vorschau (GIF)",
                                                    interactive=False, format="gif")
                    native_preview_report = gr.Markdown()
                with gr.Row():
                    native_actor_id = gr.Textbox(label="Actor-ID")
                    native_actor_name = gr.Textbox(label="Anzeigename")
                    native_actor_x = gr.Number(label="Position X", value=320, precision=0)
                    native_actor_y = gr.Number(label="Position Y", value=120, precision=0)
                    native_actor_direction = gr.Dropdown(label="Blickrichtung", choices=["N", "E", "S", "W"], value="S")
                native_actor_button = gr.Button("Actor im gewählten Raum anlegen")
                native_place_loaded = gr.State(None)
                native_place_view = gr.State(None)
                gr.Markdown("**Vorhandenen Actor positionieren:** Die gespeicherten Werte werden beim Wechsel des Actors geladen. Der Zielraum ist unabhängig vom Raum der Interaktionsbearbeitung.")
                with gr.Row():
                    native_place_actor = gr.Dropdown(label="Vorhandener Actor", elem_id="native-placement-actor")
                    native_place_room = gr.Dropdown(label="Zielraum des Actors", elem_id="native-placement-room")
                with gr.Row():
                    native_place_x = gr.Number(label="Actor-Position X", precision=0, elem_id="native-placement-x")
                    native_place_y = gr.Number(label="Actor-Position Y", precision=0, elem_id="native-placement-y")
                    native_place_direction = gr.Dropdown(label="Actor-Blickrichtung", choices=["N", "E", "S", "W"],
                                                         elem_id="native-placement-direction")
                gr.Markdown("Klick auf den gewünschten Actor-Fußpunkt im Raum: Gelb = ausgewählter Actor, Türkis = andere Actors, Weiß = Positionsentwurf. Die grünen Flächen zeigen die gespeicherten Walkboxes. Erst Speichern übernimmt den Entwurf.")
                native_place_preview = gr.Image(label="Actor-Position im Zielraum", height=300,
                                                interactive=False, format="png", elem_id="native-placement-preview")
                native_actor_move = gr.Button("Actor-Position speichern", elem_id="native-placement-save")
                from .studio_actor_start_controls import build_actor_start_controls
                bind_actor_start = build_actor_start_controls(gr, native_state, native_place_actor)
                gr.Markdown("**Animationstöne:** Für den oben gewählten Actor einen Spielton mit einer Tonmarke verbinden.")
                with gr.Row():
                    native_actor_tone_slot = gr.Dropdown(label="Tonmarke", choices=[(f"Tonmarke {n}", n) for n in COSTUME_SOUND_SLOTS],
                                                         value=1, elem_id="native-actor-tone-slot")
                    native_actor_tone_asset = gr.Dropdown(label="Ton für die Marke", elem_id="native-actor-tone-asset")
                    native_actor_tone_save = gr.Button("Animationston speichern", elem_id="native-actor-tone-save")
                with gr.Row():
                    native_talk_cue = gr.Dropdown(label="Ablauf bei Sprechanimation",
                                                  info="Spielweiter Ablauf beim Wechsel des Sprechbilds. Das normale Sprechbild bleibt erhalten.",
                                                  elem_id="native-talk-cue")
                    native_talk_cue_save = gr.Button("Sprechverhalten speichern", elem_id="native-talk-cue-save")
                with gr.Row():
                    native_walk_cue = gr.Dropdown(label="Ablauf beim Laufen",
                                                  info="Spielweiter Ablauf, wenn die Figur losläuft oder beim Laufen die Richtung wechselt.",
                                                  elem_id="native-walk-cue")
                    native_walk_cue_save = gr.Button("Laufverhalten speichern", elem_id="native-walk-cue-save")
                gr.Markdown("**Weitere Actor-Einstellungen:** Die folgenden Einstellungen beziehen sich auf den Actor im Interaktionsablauf.")
                native_actor_costume_save = gr.Button("Ausgewähltem Actor diese Costume zuweisen")
                native_actor_list = gr.Textbox(label="Actors im Projekt", lines=4, interactive=False)
                with gr.Row():
                    native_actor_zclip = gr.Dropdown(label="Initiale Actor-Z-Verdeckung", choices=[("Walkbox-Automatik", 0), *[(f"ZP{i:02d}", i) for i in range(1, 5)]], value=0)
                    native_actor_zclip_reset = gr.Checkbox(label="Z-Verdeckung bei jedem Raumbetreten zurücksetzen", value=False)
                    native_actor_zclip_save = gr.Button("Initiale Z-Verdeckung speichern")
                with gr.Row():
                    native_profile_actor = gr.Dropdown(label="Actor für Zielraumprofil")
                    native_profile_room = gr.Dropdown(label="Zielraumprofil")
                    native_profile_plane = gr.Dropdown(label="Z-Ebene im Zielraum", choices=[("Profil entfernen", None), ("Automatik", 0), *[(f"ZP{i:02d}", i) for i in range(1, 5)]])
                    native_profile_restore = gr.Checkbox(label="Zielraumprofile bei Anwesenheit beim Raumbetreten wiederherstellen", value=False)
                    native_profile_save = gr.Button("Zielraumprofil speichern")
            with gr.Row():
                native_room = gr.Dropdown(label="Raum", elem_id="native-room")
                native_hotspot = gr.Dropdown(label="Auslösendes Objekt", elem_id="native-hotspot")
                native_verb = gr.Dropdown(label="Verb", elem_id="native-action-verb",
                                          choices=list(INTERACTION_SEQUENCE_CHOICES), value="Open",
                                          info="„Andere Objektaktionen“ greift ohne eigenen Ablauf. Laufen und Aufheben bleiben unverändert.")
            gr.Markdown("**NPC-Dialog:** Actor, seinen Raum und das vorhandene Dialogobjekt auswählen. Der sichtbare Actor ersetzt dessen grafischen Platzhalter als natives Talk-Ziel.")
            with gr.Row():
                native_actor_talk_save = gr.Button("NPC-Dialog binden", elem_id="native-actor-talk-save")
                native_actor_talk_reset = gr.Button("NPC-Dialogbindung entfernen", elem_id="native-actor-talk-reset")
            gr.Markdown("**Inventar zeigen:** Vorhandenes Objekt oder NPC als Auslöser wählen. "
                        "Inventargegenstand (auch aus anderem Raum) und Antwort festlegen. "
                        "Jedes Gegenstandspaar hat eine eigene Regel; zum Anlegen eine andere Quelle wählen. "
                        "Story-generierte Rätselregeln werden nicht überschrieben.")
            native_use_context = gr.Textbox(visible=False)
            native_use_source = gr.Dropdown(label="Inventargegenstand für Use", elem_id="native-use-source")
            native_use_response = gr.Textbox(label="Antwort bei erfolgreichem Use", elem_id="native-use-response")
            with gr.Row():
                native_use_save = gr.Button("Use-Regel speichern", elem_id="native-use-save")
                native_use_remove = gr.Button("Authorierte Use-Regel entfernen", elem_id="native-use-remove")
            from .studio_story_feedback_controls import build_object_feedback_controls, build_story_subtitle_controls
            bind_object_feedback = build_object_feedback_controls(gr)
            bind_story_subtitles = build_story_subtitle_controls(gr)
            gr.Markdown("**Inventarübergabe:** Ein vorhandenes Use-Ziel im gewählten Raum auswählen. "
                        "Bei erfolgreichem Use kann der verwendete Gegenstand verbraucht werden; "
                        "weitere benötigte Gegenstände bleiben erhalten.")
            with gr.Row():
                native_use_consume = gr.Button("Use-Gegenstand verbrauchen", elem_id="native-use-consume")
                native_use_keep = gr.Button("Use-Gegenstand behalten", elem_id="native-use-keep")
            native_use_consumptions = gr.Textbox(label="Inventarübergaben: alle Use-Regeln", interactive=False,
                                                  elem_id="native-use-consumptions")
            with gr.Accordion("Visueller Raumeditor", open=True, elem_id="native-room-workspace"):
                gr.Markdown("Raum und Objekt oben auswählen. Auf der gemeinsamen Vorschau platzieren; "
                            "die passende Übernehmen-Schaltfläche speichert die Änderung.")
                native_workspace_mode = gr.Radio(
                    [("Hintergrund", "background"), ("Hotspots", "hotspots"),
                     ("Laufwege", "walkboxes"), ("Zielankunft", "arrival")],
                    value="background", label="Raumwerkzeug", elem_id="native-workspace-mode")
                native_workspace_context = gr.Textbox(label="Raum der Vorschau", interactive=False,
                                                     elem_id="native-workspace-context")
                native_workspace_image = gr.Image(label="Gemeinsame Raumvorschau", height=330,
                                                  format="png", interactive=False, elem_id="native-workspace-image")
                from .studio_indexed_room_background_controls import build_indexed_room_background_controls
                bind_indexed_background = build_indexed_room_background_controls(gr)
                from .studio_room_environment_controls import build_room_environment_controls
                bind_room_environment = build_room_environment_controls(gr)
                gr.Markdown("**R01 Raumhintergrund:** Statisches, deckendes PNG in exakter Raumgröße (maximal 8 Bit pro Kanal). Optional nach rechts erweitern: gleiche Höhe, Breite in 8-Pixel-Schritten bis 3280 Pixel. Bestehende Objekte und Walkboxes bleiben an ihrem Ort; neue Spalten vorhandener Z-Masken sind transparent. Vorhandene Paletteneinträge bleiben erhalten; zusammen höchstens 256 Farben. Im gemeinsamen Studio-Projekt speichern.")
                with gr.Row():
                    native_background_file = gr.File(label="Raumhintergrund (PNG)", file_types=[".png"], type="filepath", elem_id="native-background-file")
                    native_background_expand = gr.Checkbox(label="Raum nach rechts erweitern", value=False, elem_id="native-background-expand")
                    native_background_add = gr.Button("Raumhintergrund übernehmen", elem_id="native-background-add")
                native_background_image = gr.Image(label="Aktueller Raumhintergrund", height=200, interactive=False, elem_id="native-background-preview")
                from .studio_indexed_palette_controls import build_indexed_palette_controls
                build_indexed_palette_controls(gr)
                from .studio_shared_artwork_controls import build_shared_artwork_controls
                bind_shared_artwork, shared_artwork_outputs, reset_shared_artwork = build_shared_artwork_controls(gr)
                from .studio_full_object_artwork_controls import build_full_object_artwork
                bind_full_object_artwork = build_full_object_artwork(gr)
                from .studio_scene_artwork_controls import build_scene_artwork
                bind_new_scene_artwork = build_scene_artwork(gr)
                from .studio_room_palette_cycle_controls import build_room_palette_cycle_controls
                bind_palette_cycles = build_room_palette_cycle_controls(gr)
                from .studio_room_palette_set_controls import build_room_palette_set_controls
                bind_palette_sets = build_room_palette_set_controls(gr)
                from .scumm_room_trns import author_room_trns, selected_room_trns
                from .studio_room_trns_controls import build_room_trns_controls
                bind_room_trns = build_room_trns_controls(gr,selected_room_trns,author_room_trns)
                gr.Markdown("**Freie Raumverbindung:** Ein sichtbares Dekorationsobjekt auswählen (bei Bedarf im Tab Gegenstände anlegen und Story übernehmen). Zielraum wählen und speichern; Entfernen behält das Objekt und setzt ausgangsspezifische Position/Ankunft zurück. Story-Sync übernimmt wieder die Story-Objektposition. Generierte Rätseltüren und Rückausgänge bleiben unverändert.")
                with gr.Row():
                    native_connection_target = gr.Dropdown(label="Zielraum der freien Verbindung", elem_id="native-connection-target")
                    native_connection_save = gr.Button("Raumverbindung speichern", elem_id="native-connection-save")
                    native_connection_remove = gr.Button("Raumverbindung entfernen", elem_id="native-connection-remove")
                from .studio_room_route_controls import build_room_route_controls
                bind_room_routes = build_room_route_controls(gr)
                gr.Markdown("**Hotspots positionieren:** Objekt oben auswählen. Blau: gespeicherte Hotspots "
                            "(auch unsichtbare), orange: Auswahl, weiß: Klick-Entwurf. X/Y bezeichnen die "
                            "linke obere Ecke in Weltpixeln. Die Bildgröße bleibt unverändert. "
                            "Normale verknüpfte Story-Objekte werden über eine Story-Prüfung verschoben; "
                            "danach die Änderung bestätigen und Story-Räume erneut übernehmen. "
                            "Raumausgänge und eigenständige native Projekte lassen sich direkt speichern.")
                native_hotspot_preview = gr.Image(label="Hotspots über Raumhintergrund", height=300,
                    interactive=False, format="png", elem_id="native-hotspot-preview")
                from .studio_object_visibility_controls import build_object_visibility_controls
                bind_object_visibility = build_object_visibility_controls(gr)
                from .studio_object_class_controls import build_object_class_controls
                bind_object_classes = build_object_class_controls(gr)
                native_hotspot_size = gr.Textbox(label="Ausgewählte Objektgröße", interactive=False,
                    elem_id="native-hotspot-size")
                native_position_reload = gr.Button("Gewähltes Objekt und Ankunft laden", elem_id="native-position-reload")
                native_position_context = gr.Textbox(label="Geladenes Objekt und gespeicherte Position", interactive=False,
                                                     elem_id="native-position-context")
                with gr.Row():
                    native_exit_x = gr.Number(label="Objekt X", precision=0, elem_id="native-exit-x")
                    native_exit_y = gr.Number(label="Objekt Y", precision=0, elem_id="native-exit-y")
                    native_hotspot_save = gr.Button("Objektposition übernehmen / prüfen", elem_id="native-hotspot-save")
                    native_exit_save = gr.Button("Raumausgang platzieren", elem_id="native-exit-save")
                from .studio_object_direction_controls import build_object_direction_controls
                bind_object_direction = build_object_direction_controls(gr)
                gr.Markdown("**Ego-Ankunft im Zielraum:** Eintrittsobjekt wählen oder per Bildklick eine Position setzen. "
                            "Hellblau: normaler Raumstart; orange: gespeicherte Ankunft; weiß: Entwurf. "
                            "Laufbereiche dienen der Orientierung; ScummVM kann Positionen außerhalb "
                            "begehbarer Flächen anpassen. Ohne Objekt und Koordinaten gilt der normale "
                            "Raumstart. Erst Raumausgang platzieren speichert die Ankunft.")
                native_arrival_target = gr.Textbox(label="Zielraum und gespeicherte Ankunft", interactive=False,
                    elem_id="native-arrival-target")
                native_arrival_preview = gr.Image(label="Ankunft im Zielraum", height=300,
                    interactive=False, format="png", elem_id="native-arrival-preview")
                native_arrival_object = gr.Dropdown(label="Eintrittsobjekt im Zielraum", choices=[],
                    interactive=False, elem_id="native-arrival-object")
                with gr.Row():
                    native_arrival_x = gr.Number(label="Ankunft X", precision=0, elem_id="native-arrival-x")
                    native_arrival_y = gr.Number(label="Ankunft Y", precision=0, elem_id="native-arrival-y")
                    native_arrival_reset = gr.Button("Normalen Raumstart verwenden (Entwurf)", elem_id="native-arrival-reset")
                gr.Markdown("**Native Laufbereiche (BOXD):** Drei (Dreieck) oder vier (Viereck) Eckpunkte im Uhrzeigersinn eingeben, z. B. `0,70; 120,70; 120,150; 0,150`. Vorhandene Walkboxen bleiben inklusive ihrer Wege/Skalierung erhalten. Verliert eine bestehende BOXM-Verbindung ihre gemeinsame Kante, muss diese Verbindung vor der Geometrieänderung ausdrücklich entfernt werden. Neue Boxen benötigen später eine gesonderte BOXM-Verbindung, wenn bereits Routen existieren.")
                with gr.Row():
                    native_walkbox_index = gr.Number(label="Walkbox-Nummer (1–254)", value=1, precision=0, elem_id="native-walkbox-index")
                    native_walkbox_corners = gr.Textbox(label="3 oder 4 Eckpunkte im Uhrzeigersinn", value="", elem_id="native-walkbox-corners")
                    native_walkbox_add = gr.Button("Walkbox ins native Projekt übernehmen", elem_id="native-walkbox-add")
                    native_walkbox_remove = gr.Button("Gespeicherte Walkbox entfernen", variant="stop",
                                                       elem_id="native-walkbox-remove")
                gr.Markdown("Entfernen betrifft die ausgewählte gespeicherte Box und ihre Verbindungen. "
                            "Ohne Walkboxen kann Ego sich im Raum frei bewegen.")
                bind_walkbox_flags = build_walkbox_flag_controls(gr)
                gr.Markdown("**Laufbereichsvorschau:** Gespeicherte Weltkoordinaten, grüne Boxen, "
                            "orange ausgewählte Box, hellblaue direkte BOXM-Verbindungen, "
                            "magenta die Z-Maske der ausgewählten Box. Nummer / Z-Ebene pro Box. "
                            "Weiß: ungesicherte Eckpunkte. Für neue Geometrie zuerst Eckpunkte leeren, "
                            "dann im Uhrzeigersinn in das Bild klicken. Zum Verschieben einen vorhandenen "
                            "Eckpunkt (1–4, Reihenfolge im Textfeld) auswählen und seine neue Position anklicken. "
                            "Erst Übernehmen ändert das Projekt.")
                native_walkbox_geometry_context = gr.State(None)
                native_walkbox_geometry_selection = gr.Textbox(label="Geladener Walkbox-Entwurf", interactive=False,
                                                               elem_id="native-walkbox-selection")
                native_walkbox_preview = gr.Image(label="Walkboxes über Raumhintergrund", height=300,
                                                  interactive=False, format="png", elem_id="native-walkbox-preview")
                with gr.Row():
                    native_walkbox_corner = gr.Dropdown(label="Bildklick", choices=[("Eckpunkt hinzufügen", 0),
                        *[(f"Eckpunkt {i} verschieben", i) for i in range(1, 5)]], value=0,
                        elem_id="native-walkbox-corner")
                    native_walkbox_clear = gr.Button("Eckpunkte leeren (Entwurf)", elem_id="native-walkbox-clear")
                    native_walkbox_undo = gr.Button("Letzten Eckpunkt entfernen", elem_id="native-walkbox-undo")
                bind_walkbox_exchange = build_walkbox_exchange_controls(gr)
                bind_walkbox_scaling = build_walkbox_scaling_controls(gr)
                gr.Markdown("Diese Aktionen betreffen übernommene Laufzonen-Änderungen in diesem Raum.")
                walkbox_history = WalkboxHistoryControls(gr)
                bind_walkbox_naming = build_walkbox_naming_controls(gr)
                bind_walkbox_group = build_walkbox_group_controls(gr)
            gr.Markdown("**Native Raumverdeckung (ZPxx):** Eine PNG-Maske in exakter Raumgröße importieren. Weiß verdeckt Actors, Schwarz lässt sie sichtbar; transparente Pixel sind frei. Ebene 1 zuerst anlegen, bestehende Ebenen können ersetzt werden. Die Änderung wird erst durch den Projekt-JSON-Export dauerhaft gesichert.")
            with gr.Row():
                native_zplane_file = gr.File(label="Raum-Z-Maske (PNG)", file_types=[".png"], type="filepath", elem_id="native-zplane-file")
                native_zplane_index = gr.Number(label="Z-Ebene (1–9)", value=1, precision=0, elem_id="native-zplane-index")
                native_zplane_add = gr.Button("Z-Maske ins native Projekt übernehmen", elem_id="native-zplane-add")
            from .studio_zplane_exchange_controls import build_zplane_exchange_controls
            bind_zplane_exchange = build_zplane_exchange_controls(gr)
            gr.Markdown("**Visuelle Z-Masken-Bearbeitung:** Vorhandene Z-Ebene oben auswählen "
                        "oder die nächste freie Ebenennummer wählen und einen leeren Entwurf anlegen. "
                        "Magenta zeigt verdeckende Pixel. Bildklick setzt einen quadratischen "
                        "Pinselabdruck; Radius 0 bearbeitet genau ein Weltpixel. "
                        "Erst Entwurf übernehmen ändert das Projekt. Raum-, Ebenen- oder "
                        "Projektwechsel lädt die gespeicherte Maske erneut. Löschen ist nur für die "
                        "höchste gespeicherte, nicht referenzierte Ebene ohne offene Entwurfsänderung möglich.")
            native_zplane_draft = gr.State(None)
            native_zplane_context = gr.State(None)
            with gr.Row():
                native_zplane_brush_mode = gr.Radio(choices=["Verdecken", "Freigeben"], value="Verdecken",
                    label="Pinselmodus", elem_id="native-zplane-brush-mode")
                native_zplane_brush_radius = gr.Number(label="Pinselradius (0–32)", value=4,
                    precision=0, minimum=0, maximum=32, elem_id="native-zplane-brush-radius")
            native_zplane_preview = gr.Image(label="Z-Masken-Entwurf über Raumhintergrund", height=300,
                interactive=False, format="png", elem_id="native-zplane-preview")
            with gr.Row():
                native_zplane_draft_new = gr.Button("Neue Z-Maske anlegen (Entwurf)", elem_id="native-zplane-draft-new")
                native_zplane_draft_reset = gr.Button("Z-Masken-Entwurf verwerfen", elem_id="native-zplane-draft-reset")
                native_zplane_draft_apply = gr.Button("Z-Masken-Entwurf übernehmen", elem_id="native-zplane-draft-apply")
                native_zplane_remove = gr.Button("Gespeicherte Raum-Z-Maske löschen", elem_id="native-zplane-remove", variant="stop")
            gr.Markdown("**Objektbild-Z-Masken:** Bildzustand und Ebene wählen. Weiß verdeckt Figuren, "
                        "Schwarz oder Transparenz bleibt frei. Die Ebenen einer Maske werden der Reihe nach angelegt.")
            with gr.Row():
                native_object_zplane_state = gr.Dropdown(label="Objektbildzustand",
                    choices=[(str(state), state) for state in range(1, MAX_OBJECT_IMAGE_STATE + 1)],
                    value=None, interactive=False, allow_custom_value=True, elem_id="native-object-zplane-state")
                native_object_zplane_layer = gr.Dropdown(label="Objekt-Z-Ebene", choices=[("ZP01 (1)", 1), ("ZP02 (2)", 2), ("ZP03 (3)", 3), ("ZP04 (4)", 4)], value=1, elem_id="native-object-zplane-layer")
                native_object_zplane_file = gr.File(label="Objekt-Z-Maske (PNG)", file_types=[".png"], type="filepath", elem_id="native-object-zplane-file")
                native_object_zplane_add = gr.Button("Objekt-Z-Maske übernehmen", interactive=False,
                                                     elem_id="native-object-zplane-add")
            gr.Markdown("**Visuelle Objekt-Z-Masken-Bearbeitung:** Vorhandene Maske für gewähltes Objekt, "
                        "Bildzustand und Z-Ebene bearbeiten oder die nächste freie Ebene neu anlegen. "
                        "Magenta verdeckt. Klickpinsel in "
                        "Objektpixeln; erst Entwurf übernehmen ändert die Maske. Wechsel der Auswahl "
                        "verwirft den ungesicherten Entwurf. Löschen ist nur für die höchste "
                        "gespeicherte Ebene dieses Bildzustands ohne offene Entwurfsänderung möglich.")
            native_object_zplane_draft = gr.State(None)
            with gr.Row():
                native_object_zplane_mode = gr.Radio(choices=["Verdecken", "Freigeben"], value="Verdecken",
                    label="Objekt-Pinselmodus", elem_id="native-object-zplane-brush-mode")
                native_object_zplane_radius = gr.Number(label="Objekt-Pinselradius (0–32)", value=1,
                    precision=0, minimum=0, maximum=32, elem_id="native-object-zplane-brush-radius")
            native_object_zplane_preview = gr.Image(label="Objekt-Z-Masken-Entwurf", height=240,
                interactive=False, format="png", elem_id="native-object-zplane-preview")
            with gr.Row():
                native_object_zplane_new = gr.Button("Neue Objekt-Z-Maske anlegen (Entwurf)",
                    elem_id="native-object-zplane-draft-new")
                native_object_zplane_reset = gr.Button("Objekt-Masken-Entwurf verwerfen",
                    elem_id="native-object-zplane-draft-reset")
                native_object_zplane_apply = gr.Button("Objekt-Masken-Entwurf übernehmen",
                    elem_id="native-object-zplane-draft-apply")
                native_object_zplane_remove = gr.Button("Gespeicherte Objekt-Z-Maske löschen",
                    elem_id="native-object-zplane-remove", variant="stop")
            gr.Markdown("**Eigenes Grundbild (IM01):** PNG in exakter Objektgröße, deckend und aus der vorhandenen Raumpalette. Ersetzt nur das Bild des gewählten Objekts; Position, Verben und Masken bleiben erhalten.")
            with gr.Row():
                native_object_base_file = gr.File(label="Grundbild (PNG)", file_types=[".png"], type="filepath", elem_id="native-object-base-file")
                native_object_base_add = gr.Button("IM01 übernehmen", elem_id="native-object-base-add")
            with gr.Row():
                native_object_open_file = gr.File(label="Zweites Bild für Dekorationsobjekt (PNG)", file_types=[".png"], type="filepath", elem_id="native-object-open-file")
                native_object_open_add = gr.Button("IM02 übernehmen", elem_id="native-object-open-add")
            gr.Markdown("**Weitere Objektbilder:** Ein vorhandenes Bild ersetzen oder den nächsten "
                        "Zustand hinzufügen. PNG in Objektgröße mit Farben aus der Raumpalette.")
            with gr.Row():
                native_object_extra_state = gr.Dropdown(label="Bildzustand zum Hinzufügen oder Ersetzen",
                    choices=[(str(state), state) for state in range(3, MAX_OBJECT_IMAGE_STATE + 1)],
                    value=None, interactive=False, allow_custom_value=True, elem_id="native-object-extra-state")
                native_object_third_file = gr.File(label="Objektbild (PNG)", file_types=[".png"], type="filepath", elem_id="native-object-third-file")
                native_object_third_add = gr.Button("Objektbild übernehmen", interactive=False,
                                                    elem_id="native-object-third-add")
            from .studio_object_initial_image import build_initial_image_control
            bind_initial_image = build_initial_image_control(gr)
            from .studio_object_image_walk_point import build_image_walk_point_control
            bind_image_walk_point = build_image_walk_point_control(gr)
            from .studio_object_background_key_controls import build_object_background_key_controls
            bind_object_background_key = build_object_background_key_controls(gr)
            from .studio_indexed_object_controls import build_indexed_object_controls
            from .studio_indexed_object_review import apply_indexed_object
            bind_indexed_object = build_indexed_object_controls(gr, apply_indexed_object)
            from .studio_linked_object_controls import build_linked_object_controls
            bind_linked_object = build_linked_object_controls(gr)
            gr.Markdown("**Z-Ebene pro Walkbox:** Nach dem PNG-Import eine vorhandene Z-Ebene "
                        "1–9 einer Walkbox zuweisen. Wert 0 deaktiviert die Verdeckung für "
                        "diese Box. Mehrere Masken werden als native ZP01/ZP02/... ausgegeben.")
            with gr.Row():
                native_zplane_box_index = gr.Number(label="Walkbox für Z-Ebene", value=1,
                                                     precision=0, elem_id="native-zplane-box-index")
                native_zplane_box_layer = gr.Number(label="Z-Ebene (0 = ohne)", value=None,
                                                     precision=0, elem_id="native-zplane-box-layer")
                native_zplane_box_add = gr.Button("Z-Ebene der Walkbox zuweisen",
                                                  elem_id="native-zplane-box-add")
            native_walkbox_mask_context = gr.State(None)
            native_walkbox_mask_selection = gr.Textbox(label="Geladene Walkbox für Z-Ebene", interactive=False,
                                                       elem_id="native-zplane-box-selection")
            gr.Markdown("**Native Walkbox-Wege (BOXM):** Nach dem Anlegen von mindestens zwei benachbarten Walkboxen Verbindungen als `1-2; 2-3` eingeben. Nur gemeinsame Kanten können verbunden werden. Aus den Verbindungen entstehen native kürzeste Next-Hop-Wege. Leere Eingabe entfernt alle Verbindungen; getrennte Boxen bleiben unerreichbar.")
            with gr.Row():
                native_box_routes_connections = gr.Textbox(label="Walkbox-Verbindungen", value="", elem_id="native-box-routes-connections")
            native_box_routes_load = gr.Button("Wegenetz des gewählten Raums laden", elem_id="native-box-routes-load")
            native_box_routes_loaded = gr.State(None)
            native_box_routes_view = gr.State(None)
            gr.Markdown("Zwei Walkboxen nacheinander anklicken oder per Auswahlfeld bestimmen. Gelb = erste Box, Weiß = zweite Box und ausgewählte Verbindung, Cyan = weitere Entwurfsverbindungen. Gemeinsame Grenzen sind beim Klick mehrdeutig. Erst Übernehmen speichert das Wegenetz.")
            native_box_routes_preview = gr.Image(label="Walkbox-Verbindungsentwurf", height=300,
                interactive=False, format="png", visible=False, elem_id="native-box-routes-preview")
            with gr.Row():
                native_box_routes_first = gr.Dropdown(label="Erste Walkbox", choices=[], elem_id="native-box-routes-first")
                native_box_routes_second = gr.Dropdown(label="Zweite Walkbox", choices=[], elem_id="native-box-routes-second")
                native_box_routes_link = gr.Button("Verbinden (Entwurf)", elem_id="native-box-routes-link")
                native_box_routes_unlink = gr.Button("Trennen (Entwurf)", elem_id="native-box-routes-unlink")
            native_box_routes_draft_note = gr.Textbox(label="Verbindungsentwurf", interactive=False,
                                                     elem_id="native-box-routes-draft-note")
            native_box_routes_add = gr.Button("BOXM-Verbindungen übernehmen", elem_id="native-box-routes-add")
            native_box_routes_note = gr.Textbox(label="Gespeichertes Wegenetz", interactive=False,
                                               elem_id="native-box-routes-note")
            gr.Markdown("**R06 Weltfeste Z-Maske bei Kamerafahrt:** Ego-Weltposition und native "
                        "Kameracues für den ausgewählten Raum speichern. "
                        "Beispiel: `set:160;hold:120;pan:480;wait;pan:160;wait`. "
                        "Die Eingabe wird im Projekt-JSON und ScummC-v6-Export erhalten.")
            native_camera_loaded = gr.State(None)
            native_camera_reload = gr.Button("Gewählten Raumstart und Kamerafolge laden", elem_id="native-camera-reload")
            native_camera_context = gr.Textbox(label="Geladener Kameraraum", interactive=False, elem_id="native-camera-context")
            gr.Markdown("Normalen Ego-Raumstart per Bildklick festlegen: Gelb = gespeichert, Weiß = Entwurf, Grün = Walkboxes. Ausgangsspezifische Ankünfte bleiben unverändert. Erst Übernehmen speichert den Entwurf.")
            native_camera_preview = gr.Image(label="Ego-Raumstart", height=300,
                                             interactive=False, format="png", elem_id="native-camera-ego-preview")
            with gr.Row():
                native_camera_ego_x = gr.Number(label="Ego-Start Welt-X", value=390,
                                                precision=0, elem_id="native-camera-ego-x")
                native_camera_ego_y = gr.Number(label="Ego-Start Welt-Y", value=100,
                                                precision=0, elem_id="native-camera-ego-y")
                native_camera_cues = gr.Textbox(
                    label="Kameracues", value="set:160;hold:120;pan:480;wait;pan:160;wait",
                    elem_id="native-camera-cues")
                native_camera_stationary = gr.Checkbox(
                    label="Ego während der Kamerafahrt stehen lassen (Demo-Lauf entfernen)",
                    value=True, elem_id="native-camera-stationary")
            gr.Markdown("**Kamerafolge bearbeiten:** set = Position setzen, pan = schwenken, wait = auf Kamera warten, hold = native Ticks warten, follow_ego = Ego verfolgen. Die Schaltflächen ändern nur den Kameracue-Entwurf. Erst Übernehmen speichert die Folge.")
            native_camera_cue_view = gr.State(None)
            with gr.Row():
                native_camera_cue_index = gr.Dropdown(label="Kameraschritt auswählen", choices=[],
                                                      elem_id="native-camera-cue-index")
                native_camera_cue_operation = gr.Dropdown(label="Kameraoperation",
                    choices=["set", "pan", "wait", "hold", "follow_ego"], value="follow_ego",
                    elem_id="native-camera-cue-operation")
                native_camera_cue_value = gr.Number(label="Welt-X (set/pan) / Ticks (hold)",
                    value=None, precision=0, elem_id="native-camera-cue-value")
            native_camera_cue_preview = gr.Image(label="Kameraziel (cyan: Bildausschnitt, weiß: Wunsch-X, gelb: begrenzte Mitte)",
                height=300, interactive=False, format="png", visible=False, elem_id="native-camera-cue-preview")
            native_camera_cue_note = gr.Textbox(label="Kameraentwurf", interactive=False)
            with gr.Row():
                native_camera_cue_append = gr.Button("Kameraschritt anhängen", elem_id="native-camera-cue-append")
                native_camera_cue_replace = gr.Button("Kameraschritt ersetzen", elem_id="native-camera-cue-replace")
                native_camera_cue_up = gr.Button("Nach oben", elem_id="native-camera-cue-up")
                native_camera_cue_down = gr.Button("Nach unten", elem_id="native-camera-cue-down")
                native_camera_cue_remove = gr.Button("Entfernen", elem_id="native-camera-cue-remove")
            native_camera_add = gr.Button("Native Kamerafolge übernehmen", variant="primary",
                                           elem_id="native-camera-add")
            gr.Markdown("**Türgesteuerte Walkbox:** Eine vorhandene Tür mit einer Inventar-Use-Regel "
                        "und einem Open-State kann eine anfangs gesperrte Walkbox freischalten. "
                        "Die unveränderte SCUMM-v6-Runtime berechnet Wege aus Box-Geometrie und Flags neu. "
                        "In Räumen mit Tür-Gates müssen die direkten BOXM-Verbindungen daher der nativen "
                        "Nachbarschaft entsprechen. Maximal 63 eigene Walkboxen; die komprimierte "
                        "Matrix muss auch bei geöffneten Gates sicher in den nativen Puffer passen. "
                        "Abweichungen oder nicht sicher abschätzbare Puffergrößen verhindern den "
                        "spielbaren Export; das Projekt bleibt bearbeitbar. "
                        "Entfernen löst nur die Walkbox-Zuordnung; Tür und Use-Regel bleiben erhalten.")
            with gr.Row():
                native_gate_door = gr.Dropdown(label="Tür-Objekt-ID (Use-Ziel)", choices=[],
                                               elem_id="native-gate-door-id")
                native_gate_box = gr.Number(label="Freizugebende Walkbox", value=None,
                                            precision=0, elem_id="native-gate-box-index")
                native_gate_reversible = gr.Checkbox(
                    label="Tür durch erneutes Verwenden wieder schließen/öffnen", value=False,
                    elem_id="native-gate-reversible")
                native_gate_add = gr.Button("Tür mit Walkbox verbinden",
                                            elem_id="native-gate-add")
                native_gate_remove = gr.Button("Walkbox-Zuordnung entfernen", elem_id="native-gate-remove", interactive=False)
            gr.Markdown("**Native Perspektive (SCAL):** Skalierung 1–255 zwischen zwei Y-Werten. "
                        "Die Liste enthält alle Walkboxen für den gewählten Slot 1–4. "
                        "Entfernte Nummern lösen dessen Zuordnung und nutzen wieder ihre feste Skalierung. "
                        "Eine bestehende Kurve darf ohne Zuordnung bleiben (leere Liste). "
                        "Andere Boxen, BOXM-Wege und Kurven bleiben erhalten. "
                        "Beim Raum- oder Slotwechsel werden vorhandene Werte und Zuordnungen geladen.")
            with gr.Row():
                native_scal_slot = gr.Number(label="SCAL-Slot (1–4)", value=1, precision=0,
                                             elem_id="native-scal-slot")
                native_scal_s1 = gr.Number(label="Skalierung oben (1–255)", value=80,
                                           precision=0, elem_id="native-scal-scale1")
                native_scal_y1 = gr.Number(label="Y oben", value=70, precision=0,
                                           elem_id="native-scal-y1")
                native_scal_s2 = gr.Number(label="Skalierung unten (1–255)", value=255,
                                           precision=0, elem_id="native-scal-scale2")
                native_scal_y2 = gr.Number(label="Y unten", value=155, precision=0,
                                           elem_id="native-scal-y2")
            with gr.Row():
                native_scal_boxes = gr.Textbox(label="Walkbox-Nummern (z. B. 1,2)", value="1,2",
                                               elem_id="native-scal-boxes")
            native_scal_loaded = gr.State(None)
            native_scal_view = gr.State(None)
            native_scal_sample = gr.State(None)
            native_scal_pick_mode = gr.Dropdown(label="Bildklick", choices=[
                ("Y oben", "upper"), ("Y unten", "lower"), ("Figurengröße prüfen", "sample")],
                value="sample", elem_id="native-scal-pick-mode")
            with gr.Row():
                native_scal_actor = gr.Dropdown(label="Actor für Perspektivprobe (auch aus anderen Räumen)",
                    choices=[("Referenzfigur", "")], value="", elem_id="native-scal-actor")
                native_scal_animation = gr.Dropdown(label="Costume-Animation (nur Vorschau)", choices=["stand"],
                    value="stand", elem_id="native-scal-animation")
                native_scal_direction = gr.Dropdown(label="Blickrichtung der Animation", choices=["S"],
                    value="S", elem_id="native-scal-direction")
                native_scal_zclip = gr.Dropdown(label="Z-Verdeckung (nur Actor-Vorschau)",
                    choices=[("Walkbox (0)", 0), ("Ohne Maske (nur Vorschau)", -1)],
                    value=0, elem_id="native-scal-zclip")
            native_scal_frame = gr.Dropdown(label="Bildframe der Animation", choices=[("Erster Bildframe", "")],
                value="", elem_id="native-scal-frame")
            native_scal_actor_stack = gr.State(None)
            native_scal_actor_stack_text = gr.Textbox(label="Actor-Posen (nur Vorschau; ID:X,Y,Richtung,Z[,Animation,Frame])",
                interactive=False, elem_id="native-scal-actor-stack")
            with gr.Row():
                native_scal_actor_set = gr.Button("Actor-Probeziel übernehmen", elem_id="native-scal-actor-stack-set")
                native_scal_actor_remove = gr.Button("Actor aus Probe entfernen", elem_id="native-scal-actor-stack-remove")
                native_scal_actor_clear = gr.Button("Actor-Posen leeren", elem_id="native-scal-actor-stack-clear")
            gr.Markdown("Actor, Animation, Richtung und Bildframe wählen, Probeziel im Bild anklicken und übernehmen. "
                        "Nur echte Bildframes sind auswählbar; Steuerbefehle und Animationstiming werden nicht ausgeführt. "
                        "Jeder Actor erhält seine eigene Position, Walkbox-Skalierung und Z-Ebene. "
                        "Zeichnung nach Y, bei Gleichstand Eingabereihenfolge (nur Editor).")
            with gr.Row():
                native_scal_object = gr.Dropdown(label="Objekt zur Kompositionsprobe", choices=[("Kein Objekt", "")],
                    value="", elem_id="native-scal-object")
                native_scal_object_state = gr.Dropdown(label="Objektbildzustand (nur Vorschau)", choices=[("1 – IM01", 1)],
                    value=1, elem_id="native-scal-object-state")
            native_scal_stack = gr.State(None)
            native_scal_stack_text = gr.Textbox(label="Kompositionsfolge (zuerst → zuletzt gezeichnet)",
                interactive=False, elem_id="native-scal-object-stack")
            with gr.Row():
                native_scal_stack_set = gr.Button("Objekt übernehmen", elem_id="native-scal-object-stack-set")
                native_scal_stack_earlier = gr.Button("Früher zeichnen", elem_id="native-scal-object-stack-earlier")
                native_scal_stack_later = gr.Button("Später zeichnen", elem_id="native-scal-object-stack-later")
                native_scal_stack_remove = gr.Button("Objekt entfernen", elem_id="native-scal-object-stack-remove")
                native_scal_stack_clear = gr.Button("Folge leeren", elem_id="native-scal-object-stack-clear")
            gr.Markdown("Leere Folge: Einzelobjekt direkt prüfen. Sonst die ausgewählten Bildzustände mit Objekt übernehmen in die Vorschaufolge schreiben. Die explizite Reihenfolge gilt nur für diese statische Editorprobe; keine Änderung von Spielzuständen oder nativer Zeichenreihenfolge.")
            native_scal_show_geometry = gr.Checkbox(label="Walkboxen und SCAL-Anker einblenden", value=True,
                elem_id="native-scal-show-geometry")
            native_scal_preview = gr.Image(label="SCAL-Entwurf (Cyan: oberer Anker und Slot-Boxen; Gelb: unterer Anker)",
                height=300, interactive=False, format="png", visible=False, elem_id="native-scal-preview")
            native_scal_preview_note = gr.Textbox(label="Perspektivprobe (Standpose, keine Runtime-Simulation)",
                interactive=False, elem_id="native-scal-preview-note")
            native_scal_add = gr.Button("SCAL-Perspektive übernehmen", elem_id="native-scal-add")
            from .studio_midi_tracks_controls import build_midi_track_controls
            bind_midi_tracks = build_midi_track_controls(gr)
            with gr.Row():
                native_music_file = gr.File(label="Musik als MIDI importieren", elem_id="native-music-file", file_types=[".mid", ".midi"], type="filepath")
                native_music_id = gr.Textbox(label="Musik-ID", value="RoomTheme")
                native_music_add = gr.Button("MIDI dem Raum zuweisen")
                native_music_layer = gr.Button("Als zusätzliches Musikstück speichern", elem_id="native-music-layer")
            gr.Markdown("Zugewiesene Raummusik im gewählten Raum automatisch starten oder nur gezielt aus einer Interaktion/Regie verwenden. Das MIDI-Stück bleibt zugewiesen.")
            with gr.Row():
                midi_entry_manual = gr.Button("MIDI nur durch Abläufe starten", elem_id="native-midi-entry-manual")
                midi_entry_auto = gr.Button("MIDI beim Betreten starten", elem_id="native-midi-entry-auto")
            with gr.Row():
                native_music_group_name = gr.Textbox(label="Name der Musikgruppe", placeholder="z. B. Alarmmusik",
                                                     elem_id="native-music-group-name")
                native_music_group_add = gr.Button("Musikgruppe anlegen", elem_id="native-music-group-add")
            with gr.Row():
                native_sound_file = gr.File(label="Soundeffekt als VOC importieren", file_types=[".voc"], type="filepath", elem_id="native-voc-file")
                native_sound_id = gr.Textbox(label="Sound-ID", value="EffectSound", elem_id="native-voc-id")
                native_sound_add = gr.Button("VOC dem Raum zuweisen")
            bind_raw_pcm = build_raw_pcm_controls(gr)
            from .studio_original_audio_controls import build_original_audio
            bind_original_audio = build_original_audio(gr)
            from .studio_room_ambience_controls import build_room_ambience
            bind_room_ambience = build_room_ambience(gr)
            bind_device_sound = build_device_sound_controls(gr)
            from .studio_room_cue_controls import build_room_cue_controls
            bind_room_cues = build_room_cue_controls(gr)
            from .studio_state_list_controls import build_state_list_controls
            bind_state_lists = build_state_list_controls(gr)
            from .studio_state_grid_controls import build_state_grid_controls
            bind_state_grids = build_state_grid_controls(gr)
            bind_named_calculations = build_named_calculation_controls(gr)
            from .studio_sequences import (ROOM_COLOR_KIND, ROOM_BRIGHTNESS_KIND, ROOM_TINT_KIND,
                                            ROOM_PALETTE_ACTION_KINDS, ROOM_PALETTE_TRANSFER_LABELS, render_room_palette_action_preview,
                                            ACTOR_PALETTE_KIND, actor_palette_form_summary,
                                            ACTOR_FIXED_SCALE_KIND, ACTOR_WALKBOX_SCALE_KIND, ACTOR_SCALE_KINDS,
                                            ACTOR_WALK_PACE_KIND, ACTOR_ANIM_CADENCE_KIND, ACTOR_PACING_KINDS)
            with gr.Row():
                native_kind = gr.Dropdown(label="Aktion hinzufügen / bearbeiten", elem_id="native-action-kind", choices=["Actor animieren", "Gesprochene Zeile", THOUGHT_KIND, "Actor versetzen", SWITCH_PLAYER_KIND, *SAVED_ACTOR_POSITION_KINDS, "Actor laufen lassen", *MOVEMENT_ANIMATION_KINDS, *NAMED_TARGET_KINDS, STOP_ACTOR_KIND, ACTOR_LEAVE_KIND, ACTOR_RESET_KIND, "Auf Actor warten", WAIT_ACTOR_REDRAW_KIND, WAIT_ACTOR_DRAW_IDLE_KIND, WAIT_ANIMATION_MARKER_KIND, WAIT_ROOM_OBJECT_KIND, "Kamera folgt Actor", CAMERA_FOLLOW_EGO_KIND, *CAMERA_POSITION_KINDS, *CAMERA_SAVED_KINDS, CAMERA_BOUND_KIND, CAMERA_RELEASE_KIND, "Auf Kamera warten", "Bildschirmwackeln starten", "Bildschirmwackeln stoppen", DRAW_SCREEN_RECTANGLE_KIND, RESTORE_SCREEN_RECTANGLE_KIND, SCREEN_OVERLAY_KIND, CAPTURE_PLAYFIELD_CURSOR, OBJECT_IMAGE_CURSOR, RESTORE_PROJECT_CURSOR, VERB_PRESENTATION_KIND, *ACTION_BAR_POSITION_LABELS.values(), *ACTION_BAR_SLOT_LABELS.values(), ACTION_ROOM_IMAGE_KIND, RESTORE_ACTION_LABEL_KIND, "Bild ausblenden", "Bild einblenden", "Raumwechsel-Effekte einstellen", *ROOM_PALETTE_ACTION_KINDS, ROOM_SHADOW_KIND, ROOM_CYCLE_SPEED_KIND, ROOM_PALETTE_SWITCH_KIND, ROOM_PALETTE_TRANSITION_KIND, "Actor drehen", ACTOR_RENAME_KIND, TURN_FIGURE_KIND, HOLD_FIGURE_FACING_KIND, RELEASE_FIGURE_FACING_KIND, *ACTOR_PATH_KINDS, *ACTOR_SCALE_KINDS, *ACTOR_PACING_KINDS, *COSTUME_CACHE_KINDS, ACTOR_COSTUME_CHANGE_KIND, ACTOR_PALETTE_KIND, ACTOR_DRAW_LAYER_KIND, ACTOR_ELEVATION_KIND, ACTOR_SHADOW_ON_KIND, ACTOR_SHADOW_OFF_KIND, ACTOR_VALUE_SET_KIND, ACTOR_APPROACH_WIDTH_SET, "Actor Sprechfarbe", "Actor Sprechtext-Position", "Actor Z-Clipping", "Actor-Raumtransfer mit Z-Clipping", "Warten", FRAME_WAIT_KIND, "Objekt-Zeitfenster starten", START_ROOM_OBJECT_KIND, STOP_ROOM_OBJECT_KIND, "Objekt versetzen", STAMP_ROOM_OBJECT, REMOVE_PLACED_PROP_KIND, "Objekt umbenennen", "Objektzustand setzen", "Objekt anklickbar", "Objekt unanklickbar", "Objektklasse setzen", "Objektklasse entfernen", "Spielvariable setzen", "Spielvariable ändern", *PUZZLE_FLAG_ACTIONS, *value_source_actions, "Spielvariable zufällig setzen", SHUFFLE_STATE_LIST_KIND, *VERB_SNAPSHOT_LABELS.values(), "Gegenstand aufnehmen", *INVENTORY_HANDOFF_KINDS, "Inventar kombinieren", *ROOM_CACHE_KINDS, "Raum wechseln", REMAP_SHARED_ROOM_ROUTE_KIND, *PLAY_MENU_KINDS, *TEXT_CHARSET_LABELS.values(), TEXT_CHARSET_PRELOAD_KIND, TEXT_CHARSET_RELEASE_KIND, TEXT_CHARSET_COLORS_KIND, *GAMEPLAY_CONTROL_LABELS.values(), *CHECKPOINT_LABELS.values(), "Spiel beenden", "Musik starten", "Musik stoppen", STOP_ALL_MUSIC_KIND, MASTER_MUSIC_LEVEL_SET, MUSIC_LEVEL_KIND, *MUSIC_GROUP_ACTIONS, *MUSIC_PART_ACTIONS.values(), *MUSIC_PLAYBACK_ACTIONS.values(), MUSIC_LOOP_KIND, MUSIC_LOOP_CLEAR_KIND, *MUSIC_POSITION_KINDS, QUEUE_MUSIC_KIND, CLEAR_MUSIC_QUEUE_KIND, *SOUND_EFFECT_KINDS, *ROOM_CUE_KINDS, STOP_OTHER_SCRIPTS_KIND, *ROOM_NOTICE_KINDS], value="Actor animieren")
                native_actor = gr.Dropdown(label="Actor", elem_id="native-action-actor")
                native_group_track = gr.Dropdown(label="Laufendes Musikstück", visible=False,
                                                    elem_id="native-action-music-track")
                native_animation = gr.Dropdown(label="Costume-Animation", elem_id="native-action-animation")
                native_target = gr.Dropdown(label="Zielobjekt / Zielraum / Spielvariable (var:Name)", allow_custom_value=True, elem_id="native-action-target")
                native_cue_target = gr.Radio(label="Hintergrundablauf", visible=False, elem_id="native-action-cue")
                native_amount = gr.Number(label="Sekunden / Objektzustand (0 = ausgeblendet) / Z-Clipping (0–4) / Raumprofil (-1) / Sprechfarbe (0–255) / Objektklasse (1–32) / Variablenwert (-32768–32767) / Blendeffekt", value=1, precision=0, elem_id="native-action-amount")
            with gr.Group(visible=False) as named_call_panel:
                named_call_formula = gr.Dropdown(label="Berechnung", elem_id="native-action-formula")
                with gr.Row():
                    named_call_values = [
                        gr.Dropdown(label=f"Eingabe {index + 1}", visible=False, allow_custom_value=True,
                                    elem_id=f"native-action-formula-input-{index + 1}")
                        for index in range(FORMULA_INPUT_COUNT)
                    ]
            bind_grid_address = build_grid_address_controls(gr)
            native_palette_query_color = gr.ColorPicker(label="Suchfarbe", value="#000000", visible=False,
                                                        elem_id="native-palette-query-color")
            native_fade_help = gr.Markdown(visible=False, elem_id="native-action-fade-help")
            native_cycle_speed_help = gr.Markdown(visible=False, elem_id="native-cycle-speed-info")
            native_actor_pacing_help = gr.Markdown(visible=False, elem_id="native-actor-pacing-info")
            native_actor_scale_help = gr.Markdown(visible=False, elem_id="native-actor-scale-info")
            native_actor_palette_help = gr.Markdown(visible=False, elem_id="native-actor-palette-info")
            with gr.Row():
                native_move_x = gr.Number(label="Actor-/Objekt-/Kamera-Ziel X / Sprechtext-Offset X / Zeitfenster aktiv", elem_id="native-action-x", value=320, precision=0)
                native_move_y = gr.Number(label="Actor-/Objekt-Ziel Y / Sprechtext-Offset Y / Zeitfenster abgelaufen", elem_id="native-action-y", value=100, precision=0)
                native_face_direction = gr.Dropdown(label="Blickrichtung (Actor drehen)", elem_id="native-action-face-direction",
                                                    choices=["N", "E", "S", "W"], value="S")
            with gr.Row(visible=False) as native_rectangle_end:
                native_rectangle_x = gr.Number(label="Bildecke 2: X", precision=0, elem_id="native-rectangle-x")
                native_rectangle_y = gr.Number(label="Bildecke 2: Y", precision=0, elem_id="native-rectangle-y")
            with gr.Row(visible=False) as native_cursor_hotspot:
                native_cursor_hotspot_x = gr.Number(label="Klickpunkt im Ausschnitt: X", precision=0, value=0,
                                                   elem_id="native-cursor-hotspot-x")
                native_cursor_hotspot_y = gr.Number(label="Klickpunkt im Ausschnitt: Y", precision=0, value=0,
                                                   elem_id="native-cursor-hotspot-y")
            with gr.Group(visible=False) as native_overlay_image:
                native_overlay_name = gr.Textbox(label="Gespeichertes Bild", interactive=False,
                                                  elem_id="native-overlay-name")
                native_overlay_file = gr.File(label="Bild auswählen oder ersetzen (PNG)",
                                               file_types=[".png"], type="filepath",
                                               elem_id="native-overlay-file")
            native_snapshot_verbs = gr.CheckboxGroup(label="Spielaktionen im Menüsatz", visible=False,
                choices=[(label, name) for name, label in SCREEN_VERBS.items()], elem_id="native-snapshot-verbs")
            native_movement_view = gr.State(None)
            native_movement_draft = gr.State(None)
            native_movement_selection = gr.Textbox(label="Geladener Bewegungsentwurf",
                interactive=False, elem_id="native-action-movement-selection")
            native_transfer_plane = gr.Dropdown(label="Z-Verdeckung im Zielraum", choices=[], visible=False,
                                                elem_id="native-action-transfer-plane")
            native_movement_preview = gr.Image(label="Bewegungsziel (Walkboxes grün, Ziel weiß, Z-Maske magenta, Objektursprung gelb; Kameraausschnitt cyan)", height=300,
                                               interactive=False, format="png", visible=False, elem_id="native-action-movement-preview")
            native_camera_pan_info = gr.Textbox(label="Kameraausschnitt (geometrische Vorschau)", interactive=False, visible=False,
                                                elem_id="native-action-camera-pan-info")
            native_subtitle = gr.Textbox(label="Untertitel für gesprochene Zeile (Ziel leer = ohne VOC, maximal 160 Zeichen)",
                                         placeholder="Text, den die Spielfigur spricht", elem_id="native-action-subtitle")
            with gr.Row():
                native_choice_picker = gr.Dropdown(label="Spielwert zur Liste hinzufügen", visible=False,
                                                   elem_id="native-choice-member")
                native_choice_fallback = gr.Dropdown(label="Spielwert als Ersatzwert", visible=False,
                                                     elem_id="native-choice-fallback")
            checkpoint_music = gr.Radio(
                CHECKPOINT_MUSIC_CHOICES, value="default", visible=False, label="Musik beim Laden",
                info="Gilt für Sichern und Laden mit derselben Nummer. Für bereits veröffentlichte Zwischenstände eine neue Nummer verwenden, wenn sich die Einstellung ändert.",
                elem_id="native-checkpoint-sound-mode")
            with gr.Group(visible=False) as speech_placement:
                speech_alignment = gr.Radio(
                    [("Bei der Figur", "default"), ("Fest, linksbündig", "left"), ("Fest, zentriert", "center")],
                    value="default", label="Sprechtext anzeigen", elem_id="native-speech-position")
                with gr.Row(visible=False) as speech_coordinates:
                    speech_x = gr.Number(label="Abstand von links (X)", precision=0, elem_id="native-speech-x")
                    speech_y = gr.Number(label="Abstand von oben (Y)", precision=0, elem_id="native-speech-y")
                    speech_right = gr.Textbox(label="Rechter Textrand (X, optional)",
                                               placeholder="Standard", elem_id="native-speech-right")
            with gr.Group(visible=False) as native_notice:
                native_shared_layout_help = gr.Markdown(
                    "Gilt ab hier für Raummeldungen und gesprochene Zeilen ohne eigene Position. "
                    "Eine spätere Textvorgabe ändert die Einstellung erneut.",
                    visible=False, elem_id="native-shared-text-layout-help")
                native_notice_text = gr.Textbox(label="Text der Raummeldung", lines=2,
                                                elem_id="native-notice-text")
                with gr.Group(visible=False) as native_notice_live:
                    native_notice_value = gr.Dropdown(label="Spiel- oder Textwert aus dem Spiel (optional)",
                                                      elem_id="native-notice-value")
                    native_notice_suffix = gr.Textbox(label="Text danach (optional)",
                                                      elem_id="native-notice-suffix")
                notice_parts, notice_composer_outputs, render_notice_parts, bind_notice_composer = build_notice_composer(gr)
                native_verb_availability = gr.Radio(
                    label="Verfügbarkeit im Spiel",
                    choices=[("Unverändert", "unchanged"),
                             *[(label, mode) for mode, label in VERB_AVAILABILITY_LABELS.items()]],
                    value="unchanged", visible=False, elem_id="native-verb-availability")
                native_verb_background = gr.Textbox(
                    label="Texthintergrund beim Neuzeichnen (Palettenplatz)",
                    placeholder="Leer: unverändert", visible=False,
                    info="Färbt nur den bisherigen Bereich der Textbeschriftung, nicht die ganze Leiste.",
                    elem_id="native-verb-background")
                with gr.Group() as native_notice_position:
                    gr.Markdown("Ohne Position erscheint der Text am Standardort. Für einen eigenen Ort beide Werte eintragen.")
                    with gr.Row():
                        native_notice_x = gr.Number(label="Abstand von links (X)", precision=0, elem_id="native-notice-x")
                        native_notice_y = gr.Number(label="Abstand von oben (Y)", precision=0, elem_id="native-notice-y")
                    with gr.Row(visible=False) as native_raster_layout:
                        native_raster_alignment = gr.Radio(
                            label="Ausrichtung am X-Punkt",
                            choices=[("Standard", "default"), ("Linksbündig", "left"), ("Zentriert", "center")],
                            value="default", elem_id="native-raster-alignment")
                        # The number widget silently turns a missing value into zero.
                        native_raster_clip = gr.Textbox(label="Rechter Textrand (X, optional)",
                                                        value="", placeholder="Kein rechter Rand",
                                                        elem_id="native-raster-clip")
                        native_raster_imprint = gr.Checkbox(
                            label="Text im Raumbild behalten", value=True, elem_id="native-raster-imprint",
                            info="Aus: Der Text verschwindet, wenn der Bereich neu gezeichnet wird.")
            with gr.Group(visible=False) as native_shadow_source:
                gr.Markdown("**Betroffene Palettenplätze** · Beide Felder leer lassen, um alle Plätze einzubeziehen.")
                with gr.Row():
                    native_shadow_first = gr.Textbox(label="Erster betroffener Platz", value="",
                                                    elem_id="native-shadow-first")
                    native_shadow_last = gr.Textbox(label="Letzter betroffener Platz", value="",
                                                   elem_id="native-shadow-last")
            with gr.Group(visible=False) as native_room_light:
                gr.Markdown("Ändert die Raumpalette im Spiel. Vorschau mit der Grundpalette; "
                            "Objekte mit demselben Palettenplatz können sich ebenfalls ändern.")
                native_light_review = gr.Button("Farbwirkung ansehen", elem_id="native-light-preview")
                with gr.Row():
                    native_light_before = gr.Image(label="Originaler Hintergrund", interactive=False,
                                                   format="png", elem_id="native-light-before")
                    native_light_after = gr.Image(label="Hintergrund mit Änderung", interactive=False,
                                                  format="png", elem_id="native-light-after")
            gr.Markdown("**Actor laufen lassen** startet den nativen Weg zum Ziel. Mit **Auf Actor warten** kannst du die nachfolgenden Schritte bis zum Ende seiner Laufbewegung anhalten. Beide Aktionen wirken nur auf anwesende Actors, auch nach authoriertem Raumtransfer.")
            gr.Markdown("**Actor-Raumtransfer mit Z-Clipping:** Actor, Zielraum, X/Y und Ziel-Z-Ebene wählen. Transfer am Ende der Sequenz, optional gefolgt von einem Raumwechsel.")
            gr.Markdown("**Actor Z-Clipping:** 1–4 erzwingt eine vorhandene Raum-Z-Maske; 0 stellt die automatische Walkbox-Verdeckung wieder her. -1 stellt das authorierte Z-Clipping-Profil des aktuellen Raums wieder her. Die Aktion wirkt nur auf einen im aktuellen Raum anwesenden Actor, auch nach authoriertem Raumtransfer.")
            gr.Markdown("**Actor Sprechfarbe / Sprechtext-Position:** Nativen Palettenindex (0–255) beziehungsweise X/Y-Offset relativ zur Figur einstellen. Die Werte wirken auf folgende Actor-Sprechtexte und bleiben bis zur nächsten Änderung erhalten.")
            gr.Markdown("**Objekt versetzen:** Ziel im Bild wählen oder X/Y als Vielfache von 8 eingeben. "
                        "Bei einer freistehenden Requisite aus einem anderen Raum bleiben ihr ursprünglicher Platz "
                        "und ihre Beschreibung erhalten. Hier verwendet sie die Farben des Zielraums und bleibt bis "
                        "zum Verlassen dieses Raums. Bildzustand 1 gilt für dieselbe Requisite auch im Ursprungsraum.")
            gr.Markdown("**Objekt anklickbar / unanklickbar:** Ändert die native Untouchable-Klasse (32), ohne den Bildzustand zu ändern. **Objektklasse setzen / entfernen:** Andere native oder spielinterne Klassen 1–32 einzeln ändern; bestehende Klassen bleiben erhalten.")
            gr.Markdown("**Use-Folgesequenz:** Vorhandenes Use-Ziel wählen und Verb Use verwenden. "
                        "Die Schritte laufen ausschließlich nach erfolgreicher Inventarprüfung und der ursprünglichen Antwort. "
                        "Die Inventarbedingungen stammen aus der bestehenden Use-Regel.")
            gr.Markdown("**Spielvariable setzen:** Im Zielfeld `var:Quest` eingeben oder auswählen und einen ganzzahligen Wert setzen. Variablen beginnen bei 0. Vorhandene Variablen und Plätze aus Wertelisten kannst du auswählen und als Bedingung verwenden.")
            gr.Markdown(f"**Objekt-Zeitfenster starten:** Zielobjekt, Dauer (1–{MAX_OBJECT_WINDOW_SECONDS} Sekunden), X = aktiver Bildzustand (0/2/3), Y = abgelaufener Bildzustand. Einziger Schritt einer nicht überspringbaren Interaktion; wiederholter Start während des aktiven Fensters wird abgewiesen. Ein verlassener Raum setzt ein noch aktives Fenster beim Wiederbetreten auf abgelaufen.")
            gr.Markdown("**Spielvariable ändern:** Positive oder negative Differenz zum aktuellen Wert. Vergleichsoperatoren gelten für Spielvariablen; alternative Bedingungen dürfen sich nicht überschneiden.")
            native_add = gr.Button("Schritt an Interaktion anhängen", variant="primary", elem_id="native-action-add")
            gr.Markdown("**Story-Spielende inszenieren:** Das bestehende örtliche Spielziel als Regieablauf übernehmen. "
                        "Gestalte seine sichtbare Schlussreaktion mit den normalen Actions. "
                        "Rätselvoraussetzung und abschließendes Spielende bleiben geschützt.")
            with gr.Row():
                native_finale_promote = gr.Button("Story-Spielende inszenieren",elem_id="native-finale-promote")
                native_finale_reset = gr.Button("Schlussregie verwerfen und Story-Ende wiederherstellen",elem_id="native-finale-reset")
            with gr.Accordion("Story-Rätselbelohnung inszenieren", open=False, elem_id="native-reward-staging"):
                gr.Markdown("Nach dem erfolgreichen Inventarrätsel beginnt die Regie. "
                            "Der vorhandene Auslöser, seine Voraussetzungen und die Belohnung bleiben unverändert. "
                            "Eine bereits vorhandene Regie wird geöffnet, nicht ersetzt.")
                native_reward_stage = gr.Dropdown(label="Story-Rätsel mit Belohnung", choices=[],
                                                  elem_id="native-reward-stage")
                native_reward_stage_info = gr.Textbox(label="Auslöser, Voraussetzungen und Übergabe", interactive=False,
                                                      lines=3, elem_id="native-reward-stage-info")
                native_reward_stage_line = gr.Textbox(label="Erste gesprochene Zeile (nur für neue Regie)", lines=2,
                                                      elem_id="native-reward-stage-line")
                native_reward_stage_start = gr.Button("Belohnungsregie öffnen oder beginnen",
                                                      elem_id="native-reward-stage-start")
            native_sequence = gr.Dropdown(label="Vorhandene Interaktion", elem_id="native-condition-sequence")
            from .scumm_cue_condition import BRANCH_CUE_KIND
            from .scumm_cue_cases import CASES_CUE_KIND
            from .studio_interaction_decision_controls import build_interaction_decision_controls
            bind_interaction_decisions = build_interaction_decision_controls(gr)
            native_add_selected = gr.Button("Schritt an ausgewählte Variante anhängen", elem_id="native-action-add-selected")
            gr.Markdown("Bei Use gilt die oben gewählte Inventarquelle. Eine bestehende eindeutige Altsequenz kann vor Anlage einer weiteren Use-Regel explizit gebunden werden.")
            native_bind_use = gr.Button("Vorhandene Use-Sequenz an ihre Quelle binden", elem_id="native-bind-use")
            numeric_comparisons = VALUE_COMPARISON_OPERATORS[:-1]
            membership_label = ("ist einer von", "one_of")

            def condition_members(elem_id):
                return gr.Textbox(label="Erlaubte Werte", lines=3, visible=False, elem_id=elem_id,
                                  info="Eine ganze Zahl pro Zeile oder einen Spielwert hinzufügen. Leer bedeutet: kein Treffer.")

            with gr.Row():
                native_condition_object = gr.Dropdown(
                    label="Interaktion nur bei Objektzustand, Spielvariable oder nativer Bedingung", choices=[("Immer ausführen", None)], allow_custom_value=True, elem_id="native-condition-object")
                native_condition_operator = gr.Dropdown(label="Vergleich",
                    choices=numeric_comparisons, value="==", elem_id="native-condition-operator")
                native_condition_state = gr.Number(label="Wert (bei Ja/Nein-Bedingungen: 0 oder 1)",
                                                   value=0, precision=0, elem_id="native-condition-state")
                native_condition_rhs = gr.Dropdown(label="Vergleichen mit", visible=False, elem_id="native-condition-rhs")
                native_condition_members = condition_members("native-condition-members")
                # Gradio may still hold the previous list when submitted; the selected
                # resource and draft revision are checked against the project on save.
                native_condition_box = gr.Dropdown(label="Laufbox (für Actor auf Laufbox)", choices=[],
                                                   allow_custom_value=True, elem_id="native-condition-box")
            with gr.Row():
                native_point_x = gr.Number(label="Raumpunkt X", precision=0, visible=False,
                                           elem_id="native-condition-point-x")
                native_point_y = gr.Number(label="Raumpunkt Y", precision=0, visible=False,
                                           elem_id="native-condition-point-y")
            native_condition_loaded = gr.State(None)
            native_condition_selection = gr.Textbox(label="Geladener Bedingungsentwurf", interactive=False,
                                                     elem_id="native-condition-selection")
            with gr.Row():
                native_second_target = gr.Dropdown(label="Zweite Bedingung (optional)", choices=[("Keine", None)], elem_id="native-second-target")
                native_second_value = gr.Number(label="Zweiter Wert (Objektzustand, 0 = ausgeblendet)", value=0, precision=0, elem_id="native-second-value")
                native_second_rhs = gr.Dropdown(label="Vergleichen mit", visible=False, elem_id="native-condition-second-rhs")
                native_second_members = condition_members("native-condition-second-members")
                native_second_operator = gr.Dropdown(label="Zweiter Vergleich", choices=numeric_comparisons, value="==", elem_id="native-second-operator")
                native_condition_join = gr.Dropdown(label="Verknüpfung", choices=[("UND", "and"), ("ODER", "or")], value="and", elem_id="native-condition-join")
            native_extra_draft = gr.State(None)
            with gr.Group(visible=False) as native_extra_group:
                gr.Markdown("**Weitere Bedingungen** · Jede Zeile verknüpft das bisherige Ergebnis mit der nächsten Bedingung.")
                native_extra_pick = gr.Dropdown(label="Weitere Bedingung", choices=[],
                                                elem_id="native-condition-row")
                with gr.Row():
                    native_extra_join = gr.Dropdown(label="Verknüpfung mit bisherigen Bedingungen",
                                                     choices=[("UND", "and"), ("ODER", "or")],
                                                     value="and", elem_id="native-condition-row-join")
                    native_extra_target = gr.Dropdown(label="Objektzustand oder Spielvariable", choices=[],
                                                       elem_id="native-condition-row-target")
                    native_extra_operator = gr.Dropdown(label="Vergleich",
                        choices=numeric_comparisons, value="==", elem_id="native-condition-row-operator")
                    native_extra_value = gr.Number(label="Wert", value=0, precision=0,
                                                    elem_id="native-condition-row-value")
                    native_extra_rhs = gr.Dropdown(label="Vergleichen mit", visible=False, elem_id="native-condition-row-rhs")
                    native_extra_members = condition_members("native-condition-row-members")
                with gr.Row():
                    native_extra_apply = gr.Button("Zeile übernehmen", elem_id="native-condition-row-apply")
                    native_extra_remove = gr.Button("Gewählte Zeile entfernen", interactive=False,
                                                     elem_id="native-condition-row-remove")
                with gr.Group(visible=False, elem_id="native-condition-groups") as native_groups:
                    gr.Markdown("**Bedingungen gruppieren** · Eine Gruppe zählt als eine gemeinsame Voraussetzung.")
                    native_group_preview = gr.Markdown(elem_id="native-condition-group-preview")
                    with gr.Row():
                        native_group_first = gr.Dropdown(label="Erste Bedingung der Gruppe", elem_id="native-condition-group-first")
                        native_group_last = gr.Dropdown(label="Letzte Bedingung der Gruppe", elem_id="native-condition-group-last")
                        native_group_add = gr.Button("Zeilen gruppieren", elem_id="native-condition-group-add")
                    with gr.Row():
                        native_group_pick = gr.Dropdown(label="Vorhandene Gruppe", elem_id="native-condition-group-pick")
                        native_group_remove = gr.Button("Gruppe auflösen", elem_id="native-condition-group-remove")
                gr.Markdown("Die Zeilen werden erst mit „Bedingung speichern“ oder beim Duplizieren der Variante übernommen.")
            with gr.Row():
                native_condition_save = gr.Button("Bedingung speichern", elem_id="native-condition-save")
                native_variant_add = gr.Button("Alternative Zustandsvariante duplizieren", elem_id="native-variant-add")
            with gr.Row(visible=False) as native_fallback_row:
                native_fallback = gr.Checkbox(label="Wenn keine Variante passt: normale Ersatzreaktion",
                    info="Gilt für alle Varianten dieser Aktion. Eine ausdrücklich angelegte Sonst-Variante hat Vorrang.",
                    elem_id="native-unmatched-fallback")
                native_fallback_save = gr.Button("Ersatzreaktion speichern", elem_id="native-unmatched-fallback-save")
            native_fallback_loaded = gr.Textbox(visible=False, elem_id="native-unmatched-fallback-context")
            gr.Markdown("Bei TalkTo, Use und WalkTo sind mehrere eindeutige Varianten möglich, auch mit UND/ODER. Wenn zwei Varianten gleichzeitig passen könnten, lehnt das Studio die Änderung ab.")
            with gr.Row():
                native_exit_inventory = gr.Dropdown(label="WalkTo: zusätzlich benötigtes Inventar", multiselect=True, choices=[])
                native_exit_inventory_save = gr.Button("Inventarbedingung speichern")
            with gr.Row():
                native_skippable = gr.Checkbox(label="Mit Escape überspringbar", value=False)
                native_skip_save = gr.Button("Skip-Einstellung speichern")
            with gr.Row():
                native_scene_block = gr.Checkbox(label="Eingaben während der Szene sperren",
                                                 elem_id="native-scene-block-input", interactive=False)
                native_scene_hide = gr.Checkbox(label="Mauszeiger während der Szene ausblenden",
                                                elem_id="native-scene-hide-cursor", interactive=False)
                native_scene_pause = gr.Checkbox(label="Laufende Hintergrundabläufe pausieren",
                                                 info="Ihre Skript-Wartezeiten bleiben stehen. Eingaben warten bis zum Szenenende; Musik läuft weiter.",
                                                 elem_id="native-scene-pause-background", interactive=False)
                native_scene_input_save = gr.Button("Szenenbedienung speichern",
                                                    elem_id="native-scene-input-save", interactive=False)
            native_scene_input_loaded = gr.State(None)
            with gr.Group():
                native_playfield_variant = gr.Markdown("**Spielbild während der Szene**", elem_id="native-playfield-variant")
                gr.Markdown("Zwei Kanten im 200 Pixel hohen Spielbild angeben oder beide Felder für die Standardansicht leer lassen. Während eines abweichenden Spielbilds sind Spieleingaben gesperrt; danach kehrt die Spielleiste zurück.")
                with gr.Row():
                    native_playfield_top = gr.Number(label="Obere Bildkante", interactive=False,
                                                     elem_id="native-playfield-top")
                    native_playfield_bottom = gr.Number(label="Untere Bildkante", interactive=False,
                                                        elem_id="native-playfield-bottom")
                    native_playfield_save = gr.Button("Spielbild speichern", interactive=False,
                                                      elem_id="native-playfield-save")
                native_playfield_loaded = gr.State(None)
            gr.Markdown("Beim Überspringen übernimmt SCUMM die **letzten Objektzustände, Actor-Zielpositionen und Blickrichtungen sowie Inventaraufnahmen und -kombinationen** der Sequenz. Für *Inventar kombinieren* ein Ergebnisobjekt mit vorhandener Raum-Kombinationsregel wählen. *Raum wechseln*, *Neues Spiel starten* und *Spiel beenden* müssen jeweils der letzte Schritt sein; sie erfolgen nach dem normalen Ablauf oder nach Escape und dem Setzen aller Endzustände. Spiel beenden schließt das native Spiel.")
            gr.Markdown("*Raum vorladen* bereitet einen Raum vor, ohne ihn zu betreten. *Raum im Speicher halten* schützt einen vorgeladenen Raum vor Verdrängung, bis du den Schutz aufhebst. Die Tür bleibt unverändert. *Raum zur Freigabe vormerken* ändert nur die Reihenfolge bei Speicherdruck; der Schutz bleibt bestehen. Escape übernimmt den letzten Schutz, ohne Vorladen oder Vormerken zu wiederholen.")
            gr.Markdown("*Bildschirmwackeln starten/stoppen* schaltet den nativen Effekt. Für einen kurzen Stoß dazwischen *Warten* einfügen. Beim Überspringen gilt der zuletzt gewählte Zustand.")
            gr.Markdown("*Kostüm vorladen* bereitet ein Kostüm vor, ohne es einer Figur anzuziehen. Der sichtbare Wechsel bleibt ein eigener Schritt.")
            gr.Markdown("Raummusik startet beim Betreten. Zusätzlich gespeicherte Musikstücke lassen sich in Szenen einzeln starten, stoppen oder leiser stellen. Beim Escape erreicht jedes gewählte Stück den letzten Zustand der Szene.")
            gr.Markdown("*Sound vorladen* bereitet einen zugewiesenen Ton vor, spielt ihn aber nicht ab. *Sound starten* und *Sound stoppen* steuern die Wiedergabe. Mit *Sound im Speicher halten* schützt du einen Ton vor Verdrängung, bis du den Schutz aufhebst. Vormerken macht den Ton nur zur Freigabe bei Speicherdruck bereit. Escape übernimmt Wiedergabe und Speicherschutz, ohne Vorladen oder Vormerken zu wiederholen.")
            native_step = gr.Dropdown(label="Schritt auswählen", elem_id="native-action-step-pick")
            native_step_loaded = gr.State(None)
            native_step_selection = gr.Textbox(label="Geladener Aktionsschritt", interactive=False,
                                               elem_id="native-action-step-selection")
            with gr.Group(visible=False, elem_id="native-cue-start-values") as cue_start_panel:
                gr.Markdown("**Startwerte für diesen Aufruf**")
                gr.Markdown("Ohne eigene Auswahl übernimmt die Eingabe ihren gewohnten Spielwert.")
                with gr.Row():
                    cue_start_input = gr.Dropdown(label="Eingabe", elem_id="native-cue-start-input")
                    cue_start_source = gr.Dropdown(label="Wert beim Start", elem_id="native-cue-start-source")
                    cue_start_number = gr.Number(label="Feste Zahl", visible=False, precision=0,
                                                 elem_id="native-cue-start-number")
                cue_start_save = gr.Button("Startwert speichern", elem_id="native-cue-start-save")
            with gr.Row(visible=False) as cue_result_panel:
                cue_result_target = gr.Dropdown(label="Sofortiges Ergebnis speichern in",
                                                elem_id="native-cue-result-target")
                cue_result_save = gr.Button("Ergebnisziel speichern", elem_id="native-cue-result-save")
            native_steps = gr.Textbox(label="Geordnete Schritte", lines=6, interactive=False, elem_id="native-action-steps")
            from .studio_cutscene_controls import bind_cutscene_preview, build_cutscene_reorder
            bind_cutscene_preview(gr, native_state, native_sequence)
            bind_cutscene_reorder = build_cutscene_reorder(gr)
            from .studio_scene_block_controls import build_scene_block
            bind_scene_block = build_scene_block(gr)
            gr.Markdown("**Mehrsprachige VOC-Zeile:** Wähle eine *Gesprochene Zeile*, dann ergänze pro Sprache einen Untertitel und eine importierte VOC-Aufnahme. Die sichtbaren Sprachkürzel im Spiel schalten die Variante um; nicht übersetzte Zeilen verwenden die Standardsprache.")
            with gr.Row():
                native_default_voice = gr.Textbox(label="Standardsprache (ISO-Code, z. B. en)", value="en")
                native_default_voice_save = gr.Button("Standardsprache speichern")
            with gr.Row():
                native_voice_language = gr.Textbox(label="Weitere Sprache (z. B. de)", value="de")
                native_voice_sound = gr.Dropdown(label="VOC der Sprachvariante")
            native_voice_text = gr.Textbox(label="Übersetzter Untertitel")
            with gr.Row():
                native_voice_add = gr.Button("Sprachvariante hinzufügen / aktualisieren")
                native_voice_remove = gr.Button("Sprachvariante entfernen")
            from .studio_role_voice_controls import build_role_voice_controls
            bind_role_voices = build_role_voice_controls(gr)
            from .studio_classic_voice_controls import build_classic_voice_controls
            bind_classic_voice = build_classic_voice_controls(gr)
            gr.Markdown("**Dialog-Stimmen:** Ordne einer NPC-Gesprächszeile eine zuvor importierte VOC-Aufnahme zu. Zuerst die Standardsprache, danach weitere Sprachen auswählen. Der gesprochene Text stammt aus der Story-Übersetzung.")
            native_dialogue_line = gr.Dropdown(label="NPC-Dialogzeile (Öffnung oder Antwort)", elem_id="native-dialogue-voice-line")
            with gr.Row():
                native_dialogue_language = gr.Textbox(label="Sprache der Aufnahme (z. B. en)", value="en", elem_id="native-dialogue-voice-language")
                native_dialogue_sound = gr.Dropdown(label="VOC-Aufnahme für Dialogzeile")
            with gr.Row():
                native_dialogue_voice_save = gr.Button("Dialogaufnahme zuweisen / ersetzen")
                native_dialogue_voice_remove = gr.Button("Dialogaufnahme entfernen", elem_id="native-dialogue-voice-remove")
            gr.Markdown("**Sprecher-Animation:** Wähle eine Dialogzeile mit nativem Actor und eine seiner indizierten Costume-Animationen. Der Actor startet die Geste während der Sprechzeile. Für die Rückkehr zur Standpose muss zusätzlich die Costume-Animation `stand` den nativen Stand-Index 12 besitzen (bei neuen PNG-Costumes automatisch). Beide Animationen müssen die gewünschte Blickrichtung unterstützen.")
            with gr.Row():
                native_dialogue_animation_line = gr.Dropdown(label="Sprecher-Dialogzeile", elem_id="native-dialogue-line")
                native_dialogue_animation = gr.Dropdown(label="Costume-Animation", elem_id="native-dialogue-animation")
            with gr.Row():
                native_dialogue_speaking_frame = gr.Dropdown(label="PNG-Sprechpose dieser Zeile (gespeicherte Pose vorausgewählt)", elem_id="native-dialogue-pose")
                native_dialogue_speaking_apply = gr.Button("PNG-Sprechpose dieser Zeile zuweisen", elem_id="native-dialogue-pose-apply")
            gr.Markdown("**Eigene animierte Sprechfolge für diese Zeile:** Importierte PNG-Frame-IDs in Abspielreihenfolge durch Komma trennen. Die Folge kann für alle Richtungen oder gezielt für die unten gewählte Richtung gespeichert werden. Andere Richtungen, Dialogzeilen und globale Sprechframes bleiben erhalten. Die Geschwindigkeit bestimmt ScummVM.")
            with gr.Row():
                native_dialogue_speaking_sequence = gr.Textbox(label="Sprechframes dieser Dialogzeile", elem_id="native-dialogue-speaking-sequence")
                native_dialogue_sequence_apply = gr.Button("Für alle Richtungen speichern", elem_id="native-dialogue-sequence-apply")
                native_dialogue_draft_discard = gr.Button(
                    "Entwurf verwerfen · gespeicherte Folge laden",
                    elem_id="native-dialogue-draft-discard")
            native_dialogue_draft_save_status = gr.Markdown(
                "Bitte eine Sprecher-Dialogzeile auswählen",
                elem_id="native-dialogue-draft-save-status")
            native_dialogue_draft_session = gr.State({"target": None, "drafts": {}, "file": None})
            with gr.Accordion("Offene Sprechfolgenentwürfe wieder öffnen", open=False):
                gr.Markdown("Zeigt ungespeicherte Dialogzeilen und Blickrichtungen dieser Sitzung. "
                            "**Liste aktualisieren** berücksichtigt auch die gerade bearbeitete Folge. "
                            "Das Öffnen speichert nichts im Projekt.")
                native_drafts_refresh = gr.Button(
                    "Offene Entwürfe anzeigen", elem_id="native-drafts-refresh")
                native_drafts_target = gr.Dropdown(
                    label="Ungespeicherte Sprechfolge", choices=[],
                    elem_id="native-drafts-target")
                native_drafts_open = gr.Button(
                    "Ausgewählten Entwurf öffnen", elem_id="native-drafts-open")
                native_drafts_discard_confirm = gr.Checkbox(
                    label="Ausgewählten ungespeicherten Entwurf wirklich verwerfen",
                    value=False, elem_id="native-drafts-discard-confirm")
                native_drafts_discard = gr.Button(
                    "Nur diesen Entwurf verwerfen", elem_id="native-drafts-discard")
                native_drafts_save_confirm = gr.Checkbox(
                    label="Alle offenen Entwürfe ins native Projekt übernehmen",
                    value=False, elem_id="native-drafts-save-confirm")
                native_drafts_save = gr.Button(
                    "Alle offenen Sprechfolgen speichern", elem_id="native-drafts-save")
                native_drafts_status = gr.Markdown("", elem_id="native-drafts-status")
            native_dialogue_session_unsaved = gr.Textbox(
                value="0", interactive=False, show_label=False,
                elem_id="native-dialogue-session-unsaved")
            native_dialogue_saved_sequence = gr.Textbox(
                value="", interactive=False, show_label=False,
                elem_id="native-dialogue-saved-sequence")
            gr.Markdown("**Sprechfolge per Klick bearbeiten:** PNG-Frame auswählen, "
                        "hinzufügen und einen nummerierten Schritt zum Verschieben "
                        "oder Entfernen auswählen. Wiederholte Frames sind erlaubt. "
                        "Erst **Speichern** oder **Vorlage merken** übernimmt den Entwurf.")
            with gr.Row():
                native_dialogue_draft_frame = gr.Dropdown(
                    label="Verfügbarer PNG-Sprechframe", choices=[],
                    elem_id="native-dialogue-draft-frame")
                native_dialogue_draft_add = gr.Button(
                    "Frame anhängen", elem_id="native-dialogue-draft-add")
            native_dialogue_draft_frame_preview = gr.Image(
                label="Ausgewählter PNG-Frame · echte Costume-Pixel vor dem Anhängen",
                interactive=False, type="pil", height=270,
                elem_id="native-dialogue-draft-frame-preview")
            with gr.Row():
                native_dialogue_draft_step = gr.Dropdown(
                    label="Schritt der aktuellen Sprechfolge", choices=[],
                    elem_id="native-dialogue-draft-step")
                native_dialogue_draft_up = gr.Button(
                    "Schritt nach oben", elem_id="native-dialogue-draft-up")
                native_dialogue_draft_down = gr.Button(
                    "Schritt nach unten", elem_id="native-dialogue-draft-down")
                native_dialogue_draft_remove = gr.Button(
                    "Schritt entfernen", elem_id="native-dialogue-draft-remove")
                native_dialogue_draft_replace = gr.Button(
                    "Schritt durch gewählten Frame ersetzen",
                    elem_id="native-dialogue-draft-replace")
            with gr.Row():
                native_dialogue_draft_insert_before = gr.Button(
                    "Frame vor Schritt einfügen",
                    elem_id="native-dialogue-draft-insert-before")
                native_dialogue_draft_insert_after = gr.Button(
                    "Frame nach Schritt einfügen",
                    elem_id="native-dialogue-draft-insert-after")
                native_dialogue_draft_duplicate = gr.Button(
                    "Schritt duplizieren",
                    elem_id="native-dialogue-draft-duplicate")
            native_dialogue_draft_step_preview = gr.Image(
                label="Ausgewählter Sprechschritt · echte Costume-Pixel vor dem Verschieben",
                interactive=False, type="pil", height=270,
                elem_id="native-dialogue-draft-step-preview")
            with gr.Row():
                native_dialogue_draft_duration = gr.Number(
                    label="Sprechentwurf: Millisekunden pro Bild", value=180,
                    precision=0, elem_id="native-dialogue-draft-duration")
                native_dialogue_draft_play = gr.Button(
                    "Ungespeicherte Sprechfolge abspielen",
                    elem_id="native-dialogue-draft-play")
            native_dialogue_draft_animation = gr.Image(
                label="Sprechentwurf · echte Costume-Pixel · nur Editor-GIF",
                interactive=False, format="gif",
                elem_id="native-dialogue-draft-animation")
            native_dialogue_draft_animation_status = gr.Markdown(
                elem_id="native-dialogue-draft-animation-status")
            with gr.Accordion("Sprechfolge als Vorlage für weitere Dialogzeilen", open=False):
                gr.Markdown("Benannte Vorlagen werden **im nativen Projekt-JSON** "
                            "gespeichert und sind nach erneutem Laden verfügbar. "
                            "Sie gelten für Dialogzeilen **derselben Costume**. "
                            "Gespeichert werden importierte PNG-Frame-IDs aus "
                            "dem Feld oben, nicht Sprite-Sheet-Zellnummern. "
                            "Die Übernahme speichert die Folge für **alle "
                            "Richtungen** der Zielzeile; andere Zeilen bleiben "
                            "unverändert. Ältere Projekte ohne Vorlagen "
                            "lassen sich weiterhin laden. **Umbenennen** nutzt "
                            "den Namen links als neuen Namen der ausgewählten "
                            "Vorlage. **Löschen** entfernt nur die Vorlage; "
                            "bereits zugewiesene Dialoganimationen bleiben "
                            "unverändert. **Vorlage aktualisieren** übernimmt "
                            "die Sprechframes aus dem Feld oben in die "
                            "ausgewählte Vorlage, ohne bestehende "
                            "Dialoganimationen zu verändern. **Zum Bearbeiten "
                            "laden** setzt nur das Sprechframes-Feld und "
                            "speichert noch nichts im Projekt. Die "
                            "Vorlagenvorschau zeigt Costume, Frame-Reihenfolge "
                            "und Kompatibilität vor der Anwendung.")
                with gr.Row():
                    native_dialogue_template_name = gr.Textbox(
                        label="Name der Sprechfolgenvorlage",
                        elem_id="native-dialogue-template-name")
                    native_dialogue_template_save = gr.Button(
                        "Aktuelle Sprechfolge als Vorlage merken",
                        elem_id="native-dialogue-template-save")
                with gr.Row():
                    native_dialogue_template_select = gr.Dropdown(
                        label="Gespeicherte Sprechfolgenvorlage", choices=[],
                        elem_id="native-dialogue-template-select")
                    native_dialogue_template_apply = gr.Button(
                        "Vorlage auf gewählte Dialogzeile anwenden",
                        interactive=False, elem_id="native-dialogue-template-apply")
                native_dialogue_template_preview = gr.Textbox(
                    label="Vorlagenvorschau · Costume, Frames und Zielprüfung",
                    value="Bitte eine gespeicherte Vorlage auswählen",
                    lines=6, interactive=False,
                    elem_id="native-dialogue-template-preview")
                with gr.Row():
                    native_dialogue_template_duration = gr.Number(
                        label="Vorlagenvorschau: Millisekunden pro Bild",
                        value=180, precision=0,
                        elem_id="native-dialogue-template-duration")
                    native_dialogue_template_play = gr.Button(
                        "Vorlage als Animation abspielen",
                        elem_id="native-dialogue-template-play")
                native_dialogue_template_animation = gr.Image(
                    label="Gespeicherte Frame-Folge · echte Costume-Pixel · Editor-GIF",
                    interactive=False, format="gif",
                    elem_id="native-dialogue-template-animation")
                native_dialogue_template_animation_status = gr.Markdown(
                    elem_id="native-dialogue-template-animation-status")
                with gr.Row():
                    native_dialogue_template_load = gr.Button(
                        "Ausgewählte Vorlage zum Bearbeiten laden",
                        elem_id="native-dialogue-template-load")
                    native_dialogue_template_update = gr.Button(
                        "Ausgewählte Vorlage mit Sprechframes aktualisieren",
                        elem_id="native-dialogue-template-update")
                with gr.Row():
                    native_dialogue_template_rename = gr.Button(
                        "Ausgewählte Vorlage umbenennen",
                        elem_id="native-dialogue-template-rename")
                    native_dialogue_template_delete = gr.Button(
                        "Ausgewählte Vorlage löschen",
                        elem_id="native-dialogue-template-delete")
                native_dialogue_template_status = gr.Markdown(
                    "Noch keine Sprechfolgenvorlage im Projekt",
                    elem_id="native-dialogue-template-status")
            native_dialogue_speaking_preview = gr.Image(
                label="PNG-Sprechpose · echte Costume-Pixel (Editor-Vorschau)",
                interactive=False, type="pil", height=270,
                elem_id="native-dialogue-pose-preview")
            native_dialogue_direction = gr.Dropdown(
                label="Blickrichtung der gespeicherten Sprechanimation",
                choices=[("Nord", "N"), ("Ost", "E"), ("Süd", "S"), ("West", "W")],
                value="S", elem_id="native-dialogue-direction")
            with gr.Accordion("PNG-Datei direkt für diese Dialogzeile importieren", open=False):
                gr.Markdown("Importiere eine **neue PNG-Datei** in die eigene Costume der gewählten Sprecherfigur. Der Frame wird sofort an die Sprech- oder Abschlussfolge **dieser Zeile und Blickrichtung** angehängt. Bestehende Frames und die anderen Richtungen bleiben erhalten. Falls mehrere Figuren dieselbe Costume nutzen, **erst unten eine private Kopie für den gewählten Sprecher erstellen**. Andere Figuren behalten die bisherige Costume. Bei ungültigen Pixeln oder voller nativer Palette wird nichts gespeichert.")
                native_dialogue_costume_isolation = gr.Textbox(
                    label="Vorschau: Costume dieser Sprecherfigur trennen",
                    interactive=False, elem_id="native-dialogue-costume-isolation")
                native_dialogue_costume_isolate = gr.Button(
                    "Eigene Costume für diese Sprecherfigur erstellen",
                    elem_id="native-dialogue-costume-isolate")
                with gr.Row():
                    native_dialogue_png_file = gr.File(
                        label="Neues PNG-Bild", file_types=[".png"], type="filepath",
                        elem_id="native-dialogue-png-file")
                    native_dialogue_png_id = gr.Textbox(
                        label="Neue native Frame-ID", elem_id="native-dialogue-png-id")
                    native_dialogue_png_target = gr.Dropdown(
                        label="An welche Folge anhängen?",
                        choices=["Sprechfolge", "Abschlussfolge"], value="Sprechfolge",
                        elem_id="native-dialogue-png-target")
                native_dialogue_png_import = gr.Button(
                    "PNG importieren und Frame anhängen", elem_id="native-dialogue-png-import")
                gr.Markdown("**Mehrere PNGs in einem Schritt:** Dateien auswählen, sortieren, ausschließen, wieder aufnehmen, ein Bild ersetzen oder dessen native Frame-ID ändern. **Sprite-Sheet-Frames hinzufügen** zerlegt ein PNG-Raster; die Schnittvorschau zeigt vorher exakt die Rastergrenzen und Einzelbilder. **Klick auf ein Vorschaubild** wechselt zwischen Übernehmen und Überspringen. Mit **Zelle nach vorne/hinten** bestimmst du die Abspielreihenfolge. **Zelle nochmals abspielen** fügt ein weiteres Abspielbild der gewählten Zelle hinzu; **Wiederholung entfernen** nimmt eine Kopie zurück. **Sheet-Folge abspielen** zeigt die fertige Sequenz vor dem Import als Editor-GIF. Außenränder (je Seite) und Zellabstände in Pixeln werden berücksichtigt. **Freie Frame-ID vergeben** löst den Konflikt des gewählten Bilds; **Alle Frame-ID-Konflikte beheben** repariert den gesamten vorbereiteten Stapel, ohne bereits freie IDs zu verändern. Die ursprünglichen Upload-Dateikarten bleiben unverändert; verbindlich sind die **Importauswahl und Bildvorschau** unten. Nur eine neue Mehrfach-Dateiauswahl setzt die Bearbeitung zurück. Ungültige PNGs, doppelte IDs oder eine volle Palette verhindern den gesamten Import ohne Teiländerungen.")
                native_dialogue_png_batch_files = gr.File(
                    label="Mehrere PNG-Dateien in Abspielreihenfolge", file_types=[".png"],
                    file_count="multiple", type="filepath", elem_id="native-dialogue-png-batch-files")
                with gr.Row():
                    native_dialogue_sprite_sheet = gr.File(
                        label="PNG-Sprite-Sheet (gleichmäßiges Raster)",
                        file_types=[".png"], type="filepath", file_count="single",
                        elem_id="native-dialogue-sprite-sheet")
                    native_dialogue_sprite_columns = gr.Number(
                        label="Spalten", value=2, precision=0,
                        elem_id="native-dialogue-sprite-columns")
                    native_dialogue_sprite_rows = gr.Number(
                        label="Zeilen", value=1, precision=0,
                        elem_id="native-dialogue-sprite-rows")
                    native_dialogue_sprite_add = gr.Button(
                        "Sprite-Sheet-Frames hinzufügen",
                        elem_id="native-dialogue-sprite-add")
                with gr.Row():
                    native_dialogue_sprite_margin_x = gr.Number(
                        label="Außenrand links/rechts (px)", value=0, precision=0,
                        elem_id="native-dialogue-sprite-margin-x")
                    native_dialogue_sprite_margin_y = gr.Number(
                        label="Außenrand oben/unten (px)", value=0, precision=0,
                        elem_id="native-dialogue-sprite-margin-y")
                    native_dialogue_sprite_gap_x = gr.Number(
                        label="Horizontaler Zellabstand (px)", value=0, precision=0,
                        elem_id="native-dialogue-sprite-gap-x")
                    native_dialogue_sprite_gap_y = gr.Number(
                        label="Vertikaler Zellabstand (px)", value=0, precision=0,
                        elem_id="native-dialogue-sprite-gap-y")
                native_dialogue_sprite_preview_status = gr.Markdown(
                    "Bitte ein PNG-Sprite-Sheet auswählen",
                    elem_id="native-dialogue-sprite-preview-status")
                native_dialogue_sprite_skipped = gr.State([])
                native_dialogue_sprite_order = gr.State([])
                native_dialogue_sprite_repeats = gr.State({})
                with gr.Row():
                    native_dialogue_sprite_preview_overlay = gr.Image(
                        label="Schnittvorschau: Raster auf dem Original-PNG",
                        interactive=False, height=220,
                        elem_id="native-dialogue-sprite-preview-overlay")
                    native_dialogue_sprite_preview_tiles = gr.Gallery(
                        label="Geplante Einzelbilder (noch nicht hinzugefügt)",
                        columns=4, object_fit="contain", height=220,
                        elem_id="native-dialogue-sprite-preview-tiles")
                with gr.Row():
                    native_dialogue_sprite_selected = gr.Dropdown(
                        label="Sprite-Sheet-Zelle für Abspielreihenfolge", choices=[],
                        elem_id="native-dialogue-sprite-selected")
                    native_dialogue_sprite_move_up = gr.Button(
                        "Zelle nach vorne", elem_id="native-dialogue-sprite-move-up")
                    native_dialogue_sprite_move_down = gr.Button(
                        "Zelle nach hinten", elem_id="native-dialogue-sprite-move-down")
                with gr.Row():
                    native_dialogue_sprite_repeat_add = gr.Button(
                        "Zelle nochmals abspielen", elem_id="native-dialogue-sprite-repeat-add")
                    native_dialogue_sprite_repeat_remove = gr.Button(
                        "Wiederholung entfernen", elem_id="native-dialogue-sprite-repeat-remove")
                native_dialogue_sprite_timeline = gr.Textbox(
                    label="Freie Abspielsequenz (Zellnummern mit Komma, z. B. 1,2,1)",
                    placeholder="Leer: Knöpfe für Reihenfolge und Wiederholung verwenden",
                    elem_id="native-dialogue-sprite-timeline")
                with gr.Row():
                    native_dialogue_sprite_undo = gr.Button(
                        "Letzte Bildfolgen-Änderung rückgängig machen",
                        interactive=False, elem_id="native-dialogue-sprite-undo")
                    native_dialogue_sprite_redo = gr.Button(
                        "Rückgängig gemachte Änderung wiederherstellen",
                        interactive=False, elem_id="native-dialogue-sprite-redo")
                    native_dialogue_sprite_undo_history = gr.State(None)
                native_dialogue_sprite_history_status = gr.Markdown(
                    "Bildfolgenverlauf: noch keine Bearbeitung · bis zu 20 Schritte",
                    elem_id="native-dialogue-sprite-history-status")
                native_dialogue_sprite_history_position = gr.Dropdown(
                    label="Bildfolgenverlauf: Bearbeitungsstand direkt auswählen",
                    choices=[], interactive=False,
                    elem_id="native-dialogue-sprite-history-position")
                gr.Markdown("Eine eingetragene **freie Abspielsequenz** gilt für Vorschau und Import anstelle der Knopf-Reihenfolge. Jede übernommene Zelle muss mindestens einmal vorkommen; ausgeschlossene Zellen sind nicht erlaubt. Feld leeren, um zur Knopf-Reihenfolge zurückzukehren. Ein neues Raster setzt das Feld zurück. **Rückgängig** und **Wiederherstellen** durchlaufen bis zu 20 Bearbeitungsschritte. Über **Bildfolgenverlauf** kann ein Stand direkt ausgewählt werden; die Einträge benennen die Änderung anhand der Bildanzahl. Neue Änderungen verwerfen den Redo-Zweig, und ein Raster- oder Zellauswahlwechsel beendet den alten Verlauf.")
                with gr.Row():
                    native_dialogue_sprite_position = gr.Dropdown(
                        label="Position in der Abspielsequenz (0 = Anfang)", choices=[],
                        elem_id="native-dialogue-sprite-position")
                    native_dialogue_sprite_insert = gr.Button(
                        "Gewählte Zelle hier einfügen",
                        elem_id="native-dialogue-sprite-insert")
                    native_dialogue_sprite_remove_position = gr.Button(
                        "Bild an Position entfernen",
                        elem_id="native-dialogue-sprite-remove-position")
                    native_dialogue_sprite_reset_timeline = gr.Button(
                        "Freie Folge zurücksetzen",
                        elem_id="native-dialogue-sprite-reset-timeline")
                with gr.Row():
                    native_dialogue_sprite_move_position_up = gr.Button(
                        "Abspielbild nach vorne",
                        elem_id="native-dialogue-sprite-move-position-up")
                    native_dialogue_sprite_move_position_down = gr.Button(
                        "Abspielbild nach hinten",
                        elem_id="native-dialogue-sprite-move-position-down")
                with gr.Row():
                    native_dialogue_sprite_block_end = gr.Dropdown(
                        label="Blockende (einschließlich)", choices=[],
                        elem_id="native-dialogue-sprite-block-end")
                    native_dialogue_sprite_move_block_up = gr.Button(
                        "Bildblock nach vorne",
                        elem_id="native-dialogue-sprite-move-block-up")
                    native_dialogue_sprite_move_block_down = gr.Button(
                        "Bildblock nach hinten",
                        elem_id="native-dialogue-sprite-move-block-down")
                    native_dialogue_sprite_remove_block = gr.Button(
                        "Bildblock entfernen",
                        elem_id="native-dialogue-sprite-remove-block")
                with gr.Row():
                    native_dialogue_sprite_copy_destination = gr.Dropdown(
                        label="Bildblock-Zielposition (0 = Anfang, vor dem Verschieben)",
                        choices=[], elem_id="native-dialogue-sprite-copy-destination")
                    native_dialogue_sprite_copy_block = gr.Button(
                        "Bildblock hier kopieren",
                        elem_id="native-dialogue-sprite-copy-block")
                    native_dialogue_sprite_relocate_block = gr.Button(
                        "Bildblock hierhin verschieben",
                        elem_id="native-dialogue-sprite-relocate-block")
                with gr.Row():
                    native_dialogue_sprite_block_repetitions = gr.Number(
                        label="Zusätzliche Blockkopien (1 = einmal einfügen)",
                        value=2, precision=0,
                        elem_id="native-dialogue-sprite-block-repetitions")
                    native_dialogue_sprite_repeat_block = gr.Button(
                        "Bildblock mehrfach einfügen",
                        elem_id="native-dialogue-sprite-repeat-block")
                gr.Markdown("**Ohne Zellnummern:** Oben eine Quellzelle auswählen, hier die gewünschte Position wählen und einfügen. Position 0 setzt vor das erste Bild; eine Position ab 1 setzt dahinter ein. Entfernen löscht nur zusätzliche Kopien, nicht das letzte Bild einer ausgewählten Zelle.")
                gr.Markdown("**Abspielfolge umordnen:** Ein Bild in der Leiste anklicken und mit den beiden Abspielbild-Knöpfen um genau eine Position verschieben. Auch wiederholte Zellen lassen sich einzeln bewegen.")
                gr.Markdown("**Bildblock verschieben:** Erstes Bild in der Leiste anklicken, dann das letzte Bild im Feld *Blockende* auswählen. Die beiden Bildblock-Knöpfe verschieben alle Bilder dazwischen gemeinsam um einen Platz.")
                gr.Markdown("**Bildblock wiederholen:** Startbild und Blockende wählen, danach bei *Bildblock-Zielposition* das Einfügeziel festlegen. Die ursprünglichen Bilder bleiben erhalten; die Kopie kann auch innerhalb des ursprünglichen Blocks eingefügt werden.")
                gr.Markdown("**Bildblock entfernen:** Startbild und Blockende wählen, dann *Bildblock entfernen* drücken. Der gesamte Abschnitt wird nur entfernt, wenn jede übernommene Quellzelle mindestens einmal in der verbleibenden Folge vorkommt.")
                gr.Markdown("**Bildblock frei verschieben:** Startbild und Blockende wählen, danach die Zielposition in der ursprünglichen Folge festlegen (0 = vor dem ersten Bild, N = nach Bild N). Der Block wird dort ohne Kopie eingesetzt; Ziele im ausgewählten Block belassen die Folge unverändert.")
                gr.Markdown("**Bildblock mehrfach wiederholen:** Start, Ende, Zielposition und eine positive Anzahl zusätzlicher Kopien wählen. Die gesamte erweiterte Abspielfolge erscheint in der Bildleiste, bevor sie als native COST-Frames übernommen wird. Für die temporäre PNG-Vorbereitung gilt eine Editor-Sicherheitsgrenze von 2048 Abspielbildern (kein SCUMM-v6-Limit).")
                native_dialogue_sprite_playback_frames = gr.Gallery(
                    label="Tatsächliche Abspielfolge · Bild anklicken, um Position zu wählen",
                    columns=6, object_fit="contain", height=190,
                    elem_id="native-dialogue-sprite-playback-frames")
                with gr.Row():
                    native_dialogue_sprite_duration = gr.Number(
                        label="Sheet-Vorschau: Millisekunden pro Bild", value=180,
                        precision=0, elem_id="native-dialogue-sprite-duration")
                    native_dialogue_sprite_play = gr.Button(
                        "Sheet-Folge abspielen", elem_id="native-dialogue-sprite-play")
                native_dialogue_sprite_animation = gr.Image(
                    label="Ausgewählte Sheet-Zellen · nur Editor-GIF",
                    interactive=False, format="gif",
                    elem_id="native-dialogue-sprite-animation")
                native_dialogue_sprite_animation_status = gr.Markdown(
                    elem_id="native-dialogue-sprite-animation-status")
                native_dialogue_png_batch_order = gr.State(None)
                native_dialogue_png_batch_paths = gr.State(None)
                native_dialogue_png_batch_frame_ids = gr.State({})
                native_dialogue_png_batch_selected = gr.Dropdown(
                    label="PNG in der Importauswahl bearbeiten", choices=[],
                    elem_id="native-dialogue-png-batch-selected")
                with gr.Row():
                    native_dialogue_png_batch_id = gr.Textbox(
                        label="Native Frame-ID des gewählten PNGs",
                        elem_id="native-dialogue-png-batch-id")
                    native_dialogue_png_batch_set_id = gr.Button(
                        "Frame-ID übernehmen", elem_id="native-dialogue-png-batch-set-id")
                    native_dialogue_png_batch_suggest_id = gr.Button(
                        "Freie Frame-ID vergeben", elem_id="native-dialogue-png-batch-suggest-id")
                native_dialogue_png_batch_resolve_ids = gr.Button(
                    "Alle Frame-ID-Konflikte beheben",
                    elem_id="native-dialogue-png-batch-resolve-ids")
                with gr.Row():
                    native_dialogue_png_batch_up = gr.Button(
                        "↑ Nach oben", elem_id="native-dialogue-png-batch-up")
                    native_dialogue_png_batch_down = gr.Button(
                        "↓ Nach unten", elem_id="native-dialogue-png-batch-down")
                    native_dialogue_png_batch_remove = gr.Button(
                        "Aus Import entfernen", elem_id="native-dialogue-png-batch-remove")
                with gr.Row():
                    native_dialogue_png_batch_replacement = gr.File(
                        label="Ersatz-PNG für das gewählte Bild", file_types=[".png"],
                        file_count="single", type="filepath",
                        elem_id="native-dialogue-png-batch-replacement")
                    native_dialogue_png_batch_replace = gr.Button(
                        "Gewähltes PNG ersetzen", elem_id="native-dialogue-png-batch-replace")
                native_dialogue_png_batch_excluded = gr.Dropdown(
                    label="Ausgeschlossene PNGs wieder aufnehmen", choices=[],
                    elem_id="native-dialogue-png-batch-excluded")
                native_dialogue_png_batch_restore = gr.Button(
                    "Ausgewähltes PNG wieder aufnehmen",
                    elem_id="native-dialogue-png-batch-restore")
                native_dialogue_png_batch_plan = gr.Textbox(
                    label="Verbindliche Importauswahl: Reihenfolge und native Frame-IDs",
                    interactive=False,
                    lines=4, elem_id="native-dialogue-png-batch-plan")
                native_dialogue_png_batch_gallery = gr.Gallery(
                    label="PNG-Miniaturen in nativer Abspielreihenfolge (vor dem Import)",
                    columns=6, object_fit="contain", height=180,
                    elem_id="native-dialogue-png-batch-gallery")
                native_dialogue_png_batch_image_issues = gr.Textbox(
                    label="Bildbezogene Importkonflikte (⚠️ markiert betroffene Miniaturen)",
                    lines=2, interactive=False,
                    elem_id="native-dialogue-png-batch-image-issues")
                with gr.Row():
                    native_dialogue_png_batch_previous = gr.Button(
                        "← Vorheriges Bild", elem_id="native-dialogue-png-batch-previous")
                    native_dialogue_png_batch_next = gr.Button(
                        "Nächstes Bild →", elem_id="native-dialogue-png-batch-next")
                native_dialogue_png_batch_frame_image = gr.Image(
                    label="Gewähltes PNG vor dem Import", interactive=False, height=180,
                    elem_id="native-dialogue-png-batch-frame-image")
                native_dialogue_png_batch_frame_status = gr.Markdown()
                with gr.Row():
                    native_dialogue_png_batch_duration = gr.Number(
                        label="Editor-Vorschau: Millisekunden pro Bild", value=180,
                        precision=0, elem_id="native-dialogue-png-batch-duration")
                    native_dialogue_png_batch_play = gr.Button(
                        "Importfolge vorab abspielen", elem_id="native-dialogue-png-batch-play")
                native_dialogue_png_batch_animation = gr.Image(
                    label="Noch nicht importierte PNG-Folge · nur Editor-GIF",
                    interactive=False, format="gif", elem_id="native-dialogue-png-batch-animation")
                native_dialogue_png_batch_animation_status = gr.Markdown()
                native_dialogue_png_batch_readiness = gr.Markdown(
                    "Bitte PNGs und eine native Dialogzeile auswählen",
                    elem_id="native-dialogue-png-batch-readiness")
                native_dialogue_png_batch_import = gr.Button(
                    "Alle PNGs als geordnete Folge importieren",
                    interactive=False, elem_id="native-dialogue-png-batch-import")
            native_dialogue_direction_sequence_apply = gr.Button(
                "Nur Sprechfolge dieser Blickrichtung speichern",
                elem_id="native-dialogue-direction-sequence-apply")
            with gr.Accordion("Grafische Sprechfolge dieser Zeile und Blickrichtung", open=True):
                gr.Markdown("Wähle ein Frame in der Timeline. Füge importierte PNG-Frames an, ändere ihre Reihenfolge oder entferne sie. Jede Änderung wird sofort für **diese Zeile und Richtung** gespeichert. Die GIF-Geschwindigkeit dient ausschließlich der Editor-Vorschau; das native Timing bestimmt ScummVM.")
                native_dialogue_timeline_gallery = gr.Gallery(
                    label="PNG-Framefolge · native COST-Reihenfolge", columns=6,
                    object_fit="contain", height=180, elem_id="native-dialogue-timeline-gallery")
                with gr.Row():
                    native_dialogue_timeline_step = gr.Dropdown(
                        label="Gewähltes Frame", elem_id="native-dialogue-timeline-step")
                    native_dialogue_timeline_add_frame = gr.Dropdown(
                        label="PNG-Frame anhängen", elem_id="native-dialogue-timeline-add-frame")
                with gr.Row():
                    native_dialogue_timeline_append = gr.Button("Frame anhängen", elem_id="native-dialogue-timeline-append")
                    native_dialogue_timeline_left = gr.Button("Nach links", elem_id="native-dialogue-timeline-left")
                    native_dialogue_timeline_right = gr.Button("Nach rechts", elem_id="native-dialogue-timeline-right")
                    native_dialogue_timeline_remove = gr.Button("Entfernen", elem_id="native-dialogue-timeline-remove")
                with gr.Row():
                    native_dialogue_timeline_duration = gr.Number(
                        label="Editor-Vorschau: Millisekunden pro Bild", value=180, precision=0,
                        elem_id="native-dialogue-timeline-duration")
                    native_dialogue_timeline_play = gr.Button("Sprechfolge abspielen", elem_id="native-dialogue-timeline-play")
                native_dialogue_timeline_preview_image = gr.Image(
                    label="Animierte Sprechfolge · nur Editor-GIF", interactive=False,
                    format="gif", elem_id="native-dialogue-timeline-preview")
                native_dialogue_timeline_preview_status = gr.Markdown()
            native_dialogue_direction_preview = gr.Image(
                label="Native Sprechanimation · gewählte Blickrichtung (Einzelbild-Vorschau)",
                interactive=False, type="pil", height=270,
                elem_id="native-dialogue-direction-preview")
            native_dialogue_direction_status = gr.Textbox(
                label="Richtungsvorschau-Status", interactive=False,
                elem_id="native-dialogue-direction-status")
            native_dialogue_reset = gr.Checkbox(label="Nach der Sprechzeile zur Standpose zurückkehren",
                                                value=True, elem_id="native-dialogue-reset")
            native_dialogue_cue_context = gr.State(None)
            with gr.Accordion("Native Sprechphasen dieser Dialogzeile", open=True):
                gr.Markdown("**Textbeginn → Vorlauf → native Sprechgeste → Mindestlaufzeit → Ende des Dialogtexts abwarten → Standpose.** Beide Werte sind ganze native `delay`-Ticks des SCUMM-v6-Skripts, keine Millisekunden oder automatische Wort-Synchronisation. Bei 0 entfällt die jeweilige Verzögerung. Erst eine Sprechanimation zuweisen, dann die Phasen speichern.")
                with gr.Row():
                    native_dialogue_phase_start = gr.Number(
                        label="Vorlauf bis Sprechgeste (native Ticks)", precision=0,
                        value=1, elem_id="native-dialogue-phase-start")
                    native_dialogue_phase_minimum = gr.Number(
                        label="Mindestlaufzeit vor Dialogende-Wait (native Ticks)",
                        precision=0, value=60, elem_id="native-dialogue-phase-minimum")
                    native_dialogue_phase_save = gr.Button(
                        "Sprechphasen dieser Zeile speichern",
                        elem_id="native-dialogue-phase-save")
                native_dialogue_phase_status = gr.Textbox(label="Gespeicherte Sprechphasen",
                    interactive=False, elem_id="native-dialogue-phase-status")
            with gr.Accordion("Optionale Abschlussgeste dieser Dialogzeile", open=True):
                gr.Markdown("Nach dem tatsächlichen Ende des Dialogtexts (`waitForMessage`) startet die optionale native Abschlussgeste. Du kannst eine bestehende Costume-Animation wählen **oder hier direkt eine eigene PNG-Framefolge für die gewählte Blickrichtung erstellen**. Andere Richtungen und Dialogzeilen bleiben erhalten. Die Laufzeit wird in nativen Skript-Ticks angegeben.")
                with gr.Row():
                    native_dialogue_ending_animation = gr.Dropdown(
                        label="Costume-Abschlussanimation", elem_id="native-dialogue-ending-animation")
                    native_dialogue_ending_ticks = gr.Number(
                        label="Abschlussgeste zeigen (native Ticks)", value=12, precision=0,
                        elem_id="native-dialogue-ending-ticks")
                native_dialogue_ending_gallery = gr.Gallery(
                    label="Abschluss-PNG-Folge · gewählte Blickrichtung", columns=6,
                    object_fit="contain", height=180, elem_id="native-dialogue-ending-gallery")
                with gr.Row():
                    native_dialogue_ending_step = gr.Dropdown(
                        label="Abschlussframe", elem_id="native-dialogue-ending-step")
                    native_dialogue_ending_frame = gr.Dropdown(
                        label="Importiertes PNG-Frame anhängen", elem_id="native-dialogue-ending-frame")
                with gr.Row():
                    native_dialogue_ending_append = gr.Button(
                        "Abschlussframe anhängen", elem_id="native-dialogue-ending-append")
                    native_dialogue_ending_left = gr.Button(
                        "Nach links", elem_id="native-dialogue-ending-left")
                    native_dialogue_ending_right = gr.Button(
                        "Nach rechts", elem_id="native-dialogue-ending-right")
                    native_dialogue_ending_delete_frame = gr.Button(
                        "Frame entfernen", elem_id="native-dialogue-ending-delete-frame")
                with gr.Row():
                    native_dialogue_ending_preview_duration = gr.Number(
                        label="Editor-Vorschau: ms pro Bild", value=180, precision=0,
                        elem_id="native-dialogue-ending-preview-duration")
                    native_dialogue_ending_play = gr.Button(
                        "Abschlussfolge abspielen", elem_id="native-dialogue-ending-play")
                native_dialogue_ending_preview = gr.Image(
                    label="Abschlussfolge · nur Editor-GIF", interactive=False,
                    format="gif", elem_id="native-dialogue-ending-preview")
                with gr.Row():
                    native_dialogue_ending_save = gr.Button(
                        "Abschlussgeste dieser Zeile speichern", elem_id="native-dialogue-ending-save")
                    native_dialogue_ending_remove = gr.Button(
                        "Abschlussgeste entfernen", elem_id="native-dialogue-ending-remove")
                native_dialogue_ending_status = gr.Textbox(label="Gespeicherte Abschlussgeste",
                    interactive=False, elem_id="native-dialogue-ending-status")
            with gr.Row():
                native_dialogue_animation_save = gr.Button("Sprechanimation zuweisen")
                native_dialogue_animation_remove = gr.Button("Sprechanimation entfernen", elem_id="native-dialogue-animation-remove")
            with gr.Row():
                native_replace = gr.Button("Ausgewählten Schritt mit Formularwerten ersetzen", elem_id="native-action-replace")
                native_up = gr.Button("Schritt nach oben", elem_id="native-action-step-up")
                native_down = gr.Button("Schritt nach unten")
                native_remove = gr.Button("Schritt entfernen")
            native_report = gr.Textbox(label="Projektstatus", interactive=False, elem_id="native-project-report")
            with gr.Row():
                native_json_button = gr.Button("Validiertes Projekt herunterladen", elem_id="native-project-export-button")
                native_json_download = gr.File(label="Native Projekt-JSON", elem_id="native-project-export-file")
            native_translation_file = gr.File(
                label="Optional: vollständiger Story-Sprachkatalog (language-catalog.json)",
                file_types=[".json"], type="filepath", elem_id="native-localization-catalog")
            gr.Markdown("Der Sprachkatalog bleibt beim Speichern im gemeinsamen Studio-Projekt. Der native Export übersetzt Story-Texte und VOC-Untertitel gemeinsam. Die Quellsprache muss der VOC-Standardsprache entsprechen; jede VOC-Sprache muss im Katalog stehen.")
            from .studio_language_catalog_controls import build_language_catalog_controls
            bind_language_editor = build_language_catalog_controls(gr)
            build_charset_preview_controls(gr, native_translation_file, native_state, scummc_path)
            native_write_room_names = gr.Checkbox(
                label="Raumnamen im Paket mitgeben", value=False, elem_id="native-export-write-room-names")
            native_export_dependencies = gr.Checkbox(
                label="Ressourcen-Abhängigkeiten im ZIP mitgeben", value=False,
                info="Listet Skripte und Ressourcen auf, die ScummC für die einzelnen Räume eingelesen hat.",
                elem_id="native-export-dependencies")
            native_export_linker_bundle = gr.Checkbox(
                label="Linker-Eingaben zum Nachbauen mitgeben", value=False, elem_id="native-export-linker-bundle",
                info="Legt die tatsächlich verwendeten Spielobjekte und geprüften Linker-Einstellungen separat im ZIP ab.")
            native_game_button = gr.Button("Natives SCUMM-ZIP bauen", elem_id="native-game-export-button")
            native_game_download = gr.File(label="SCUMM-Spiel", elem_id="native-game-export-file")
            gr.Markdown("**Testspiel prüfen:** Hier hält nur das separate Testspiel an. Der normale Export bleibt unverändert.")
            native_inspection_recipe = gr.Dropdown(
                label="Inventarkombination prüfen", elem_id="native-inspection-recipe",
                info="Optional. Misst beide Zutaten und das Ergebnis. Ohne Auswahl gilt der aktuelle Interaktionsablauf.")
            native_inspection_value = gr.Dropdown(label="Messwert beobachten", elem_id="native-inspection-value")
            native_inspection_extra = gr.Dropdown(label="Weitere Messwerte", multiselect=True,
                                                   elem_id="native-inspection-extra")
            with gr.Row():
                native_boot_variable = gr.Dropdown(label="Spielwert beim Teststart vorbelegen",
                                                   elem_id="native-inspection-boot-variable",
                                                   info="Optional. Ändert nur das separate Testspiel.")
                native_boot_number = gr.Number(label="Wert beim Teststart", value=0, precision=0,
                                               visible=False, elem_id="native-inspection-boot-number")
            native_inspection_pause = gr.Radio(
                label="Im Test anhalten",
                choices=[("Vor der Aktion", "before"), ("Nach der Aktion", "after")],
                value="after", elem_id="native-inspection-pause")
            native_inspection_build = gr.Button("Testspiel mit Messpunkt bauen", elem_id="native-inspection-build")
            native_inspection_download = gr.File(label="Separates SCUMM-Testspiel", elem_id="native-inspection-file")
            native_inspection_log = gr.File(label="Protokoll des Testspiels", type="filepath", elem_id="native-inspection-log")
            native_inspection_result = gr.Textbox(label="Gemessene Spielwerte", interactive=False,
                                                  elem_id="native-inspection-result")
            native_inspection_point = gr.State(None)
            from .studio_export_inspection_controls import build_export_inspection_controls
            build_export_inspection_controls(gr, native_game_download)
        report = gr.Textbox(label="Deterministischer Änderungs- und Prüfbericht", lines=7, interactive=False, elem_id="story-change-report")
        confirm_button = gr.Button("Geprüfte Änderung jetzt übernehmen", variant="primary")

        refreshed = [scene_select, item_select, puzzle_select, position_item, overview, scene_title,
                     scene_description, item_name, item_description, item_giver, item_reward_choice, puzzle_title, puzzle_key, puzzle_items, puzzle_target_name, puzzle_target_description,
                     position_x, position_y, position_context, preview, dialogue_node_select, dialogue_text,
                     dialogue_speaker, dialogue_loaded,
                     catalog_summary, chapter_grid, scene_grid,
                     character_grid, item_grid, puzzle_grid, recipe_grid, dialogue_grid,
                     dialogue_node_grid, dialogue_choice_grid, asset_grid, room_gallery, graph_view,
                     recipe_select, recipe_edit_title, recipe_edit_first, recipe_edit_second, recipe_edit_result,
                     recipe_result_scene, dialogue_topic_title, dialogue_topic_opening, dialogue_topic_items,
                     recipe_first, recipe_second, recipe_result_id, recipe_new_result]
        app.load(selectors, inputs=[state], outputs=refreshed)
        def load_and_clear(file_path, expansion=None):
            if expansion is not None:
                raise gr.Error("Bitte den Sprachentwurf zuerst abschließen oder das gemeinsame Projekt speichern und wechseln.")
            raw, *rest = load_file(file_path)
            return (raw, None, *rest)

        story_review_queue = "story-review-commit"
        story_file.change(load_and_clear, inputs=[story_file, language_expansion],
                          outputs=[state, pending, *refreshed, report], concurrency_id=story_review_queue)
        scene_select.input(scene_fields, inputs=[state, scene_select], outputs=[scene_title, scene_description])
        scene_select.input(lambda raw,sid,native,linked: safe_render_scene(raw,sid,authored_room_widths(native,linked)),
                           inputs=[state, scene_select,native_state,native_linked], outputs=[preview])
        def update_room_objects(raw, scene_id, native_raw, linked):
            widths=authored_room_widths(native_raw,linked)
            choices = room_items(raw, scene_id)
            item_id = choices[0][1] if choices else None
            return gr.update(choices=choices, value=item_id), *position_fields(raw, item_id or "",widths), position_context_label(raw,item_id or "",widths)

        def loaded_position(raw,item_id,native_raw,linked):
            widths=authored_room_widths(native_raw,linked)
            return (*position_fields(raw,item_id or "",widths),position_context_label(raw,item_id or "",widths))

        def reload_position(raw,scene_id,item_id,native_raw,linked):
            if item_id not in {identity for _, identity in room_items(raw,scene_id)}:
                raise gr.Error("Bitte ein Objekt der gewählten Szene auswählen.")
            x,y,label=loaded_position(raw,item_id,native_raw,linked)
            return x,y,"Entwurf geladen – " + label

        scene_select.input(update_room_objects, inputs=[state, scene_select,native_state,native_linked],
                            outputs=[position_item, position_x, position_y, position_context],concurrency_id="story-position")
        position_item.input(loaded_position, inputs=[state, position_item,native_state,native_linked],
                             outputs=[position_x, position_y, position_context],concurrency_id="story-position")
        position_reload.click(reload_position, [state, scene_select, position_item,native_state,native_linked],
                              [position_x, position_y, position_context], concurrency_id="story-position")
        preview.select(choose_pixel, inputs=[state, scene_select, position_item,native_state,native_linked],
                       outputs=[position_x, position_y])
        item_select.input(item_fields, inputs=[state, item_select], outputs=[item_name, item_description])
        item_select.input(lambda raw, item: (gr.update(**item_giver_fields(raw, item)),
                                             gr.update(**item_reward_choice_fields(raw, item))),
                           inputs=[state, item_select], outputs=[item_giver, item_reward_choice])
        item_giver.input(lambda raw, item, giver: gr.update(**item_reward_choice_fields(raw, item, giver or "")),
                         [state, item_select, item_giver], [item_reward_choice])
        puzzle_select.input(puzzle_editor, inputs=[state, puzzle_select],
                            outputs=[puzzle_title, puzzle_key, puzzle_items, puzzle_target_name, puzzle_target_description])
        puzzle_key.input(puzzle_carried_choices, [state, puzzle_key, puzzle_items], [puzzle_items])
        recipe_select.input(recipe_editor, inputs=[state, recipe_select],
                             outputs=[recipe_edit_title, recipe_edit_first, recipe_edit_second, recipe_edit_result])
        def load_dialogue_form(raw, node_id):
            return (dialogue_line_fields(raw, node_id),
                    gr.update(**dialogue_speaker_fields(raw, node_id)), node_id or "")
        dialogue_form = [dialogue_text, dialogue_speaker, dialogue_loaded]
        dialogue_node_select.input(load_dialogue_form, [state, dialogue_node_select], dialogue_form,
                                   concurrency_id="story-dialogue-form")
        dialogue_reload.click(load_dialogue_form, [state, dialogue_node_select], dialogue_form,
                              concurrency_id="story-dialogue-form")
        def dialogue_next_fields(raw, node_id):
            story = parse_story_document(raw)
            node = next((n for n in story.dialogue_nodes if n.id == node_id), None)
            if node is None or any(c.node_id == node_id for c in story.dialogue_choices):
                return gr.update(choices=[("Gespräch beenden", None)], value=None, interactive=False), gr.update(interactive=False)
            choices = [("Gespräch beenden", None)] + [(n.id + ": " + n.text, n.id)
                       for n in story.dialogue_nodes if n.dialogue_id == node.dialogue_id and n.id != node.id]
            return gr.update(choices=choices, value=node.next_node_id, interactive=True), gr.update(interactive=True)

        gr.on([state.change, dialogue_node_select.change], dialogue_next_fields,
              [state, dialogue_node_select], [dialogue_next, save_dialogue_next],
              show_progress="hidden", trigger_mode="always_last")
        def dialogue_list_fields(raw, node_id):
            if not raw or not node_id:
                return gr.update(value=False, interactive=False)
            story = parse_story_document(raw)
            node = next((n for n in story.dialogue_nodes if n.id == node_id), None)
            dialogue = next((d for d in story.dialogues if node and d.id == node.dialogue_id), None)
            return gr.update(value=dialogue.answer_list if dialogue else False, interactive=dialogue is not None)

        gr.on([state.change, dialogue_node_select.change], dialogue_list_fields,
              [state, dialogue_node_select], [dialogue_list], show_progress="hidden",
              trigger_mode="always_last")
        dialogue_node_select.change(dialogue_facing_fields,
                                    inputs=[state, dialogue_node_select], outputs=[dialogue_facing])
        def next_linear_speakers(raw, node_id):
            options = dialogue_speaker_fields(raw, node_id)
            return gr.update(choices=[("Bisherigen Sprecher übernehmen", None)] + options["choices"],
                             value=None)
        dialogue_node_select.change(next_linear_speakers,
                                    inputs=[state, dialogue_node_select], outputs=[dialogue_linear_speaker])
        from .studio_service import add_npc_conversation
        def npc_room_choices(raw, selected):
            choices = [(scene.title, scene.id) for scene in parse_story_document(raw).scenes] if raw else []
            return gr.update(choices=choices, value=selected if selected in dict(choices).values() else None)
        gr.on([state.change, app.load], npc_room_choices, [state, npc_scene], [npc_scene],
              queue=False, show_progress="hidden", trigger_mode="always_last")
        npc_preview.click(lambda *args: propose(add_npc_conversation, *args),
                          [state, npc_scene, npc_id, npc_name, npc_description, npc_opening], [pending, report],
                          concurrency_id=story_review_queue)
        from .studio_service import add_connected_scene
        new_scene_preview.click(lambda *args: propose(add_connected_scene, *args),
            [state,scene_select,new_scene_id,new_scene_title,new_scene_description,new_scene_exit,
             new_scene_prop_id,new_scene_prop_title,new_scene_prop_description,new_scene_prop_x,new_scene_prop_y],[pending,report],
            concurrency_id=story_review_queue)
        from .studio_service import append_story_chapter
        def chapter_goal_context(raw):
            if not raw:
                return ""
            story = parse_story_document(raw)
            goal = next(p for p in story.puzzles if p.id == story.final_puzzle_id)
            return f"{goal.id}: {goal.title}" if goal.requires else f"{goal.id}: Dieses Spielziel ist kein Inventarrätsel; bitte zuerst eine Inventarbelohnung als Ziel vorbereiten."
        gr.on([state.change, app.load], chapter_goal_context, [state], [chapter_previous_goal],
              queue=False, show_progress="hidden", trigger_mode="always_last")
        def propose_chapter(raw, native_raw, linked, *args):
            proposal, description = propose(append_story_chapter, raw, *args)
            if native_raw and linked:
                previous = parse_document(native_raw)
                if any(s.story_finale for s in previous.interaction_sequences):
                    try:
                        compose_story_project(proposal.edit.story_json, native_raw)
                    except ValueError as error:
                        raise gr.Error(str(error)) from error
                    description += "\nDie bisherige Schlussregie bleibt erhalten; nur ihr Spielende wird zum neuen Kapitelziel verlagert."
            return proposal, description
        chapter_preview.click(propose_chapter,
            [state, native_state, native_linked, scene_select, chapter_id, chapter_title, chapter_synopsis,
             chapter_scene_id, chapter_scene_title, chapter_scene_description,
             chapter_evidence, chapter_evidence_description, chapter_entrance, chapter_entrance_description,
             chapter_goal, chapter_goal_description, chapter_goal_text], [pending, report],
            concurrency_id=story_review_queue)
        save_scene.click(lambda *args: propose(change_scene, *args),
                         [state, scene_select, scene_title, scene_description], [pending, report])
        save_item.click(lambda *args: propose(change_item, *args),
                        [state, item_select, item_name, item_description], [pending, report])
        save_item_giver.click(lambda *args: propose(change_item_giver, *args),
                              [state, item_select, item_giver, item_reward_choice], [pending, report])
        add_item.click(lambda *args: propose(add_room_item, *args),
                       [state, scene_select, new_id, new_name, new_description, new_role], [pending, report])
        save_puzzle.click(propose_puzzle, [state, puzzle_select, puzzle_title, puzzle_key, puzzle_items, puzzle_target_name, puzzle_target_description],
                          [pending, report])
        from .studio_service import add_local_puzzle, add_puzzle_reward
        puzzle_reward_preview.click(lambda *args: propose(add_puzzle_reward, *args),
                                    [state, puzzle_select, puzzle_reward_id, puzzle_reward_name, puzzle_reward_description],
                                    [pending, report], concurrency_id=story_review_queue)

        def local_puzzle_choices(raw, room, item):
            if not raw:
                return gr.update(choices=[], value=None), gr.update(choices=[], value=None)
            story = parse_story_document(raw)
            rooms = [(s.title, s.id) for s in story.scenes]
            items = puzzle_inventory_choices(story)
            return (gr.update(choices=rooms, value=room if room in {v for _,v in rooms} else None),
                    gr.update(choices=items, value=item if item in {v for _,v in items} else None))

        gr.on([state.change, app.load], local_puzzle_choices,
              [state, local_puzzle_room, local_puzzle_key], [local_puzzle_room, local_puzzle_key],
              show_progress="hidden", trigger_mode="always_last")
        local_puzzle_preview.click(lambda *args: propose(add_local_puzzle, *args),
                                   [state, local_puzzle_room, local_puzzle_id, local_puzzle_name, local_puzzle_description, local_puzzle_title,
                                    local_puzzle_key, local_puzzle_final], [pending, report],
                                   concurrency_id=story_review_queue)
        recipe_result_id.change(lambda result: gr.update(visible=not result),
                                [recipe_result_id], [recipe_new_result], queue=False, show_progress="hidden")
        add_recipe.click(lambda *args: propose(add_named_inventory_recipe, *args),
                         [state, recipe_title, recipe_first, recipe_second,
                          recipe_result_id, recipe_result_name, recipe_result_description, recipe_result_scene], [pending, report])
        from .studio_service import author_crafting_puzzle
        def crafting_chain_choices(raw, first, second, result, target):
            if not raw:
                return tuple(gr.update(choices=[], value=None) for _ in range(4))
            story = parse_story_document(raw)
            choices = recipe_item_choices(story, {"pickup", "crafted"})
            results = [pair for pair in choices if not next(i for i in story.items if i.id == pair[1]).given_by]
            rooms = {scene.id: scene.title for scene in story.scenes}
            puzzles = [(f"{p.title} ({rooms[p.scene_id]})", p.id) for p in story.puzzles]
            return tuple(gr.update(choices=opts,value=value if value in {i for _,i in opts} else None)
                         for opts,value in ((choices,first),(choices,second),(results,result),(puzzles,target)))
        chain_controls = [chain_first,chain_second,chain_result,chain_puzzle]
        gr.on([state.change, app.load], crafting_chain_choices, [state,*chain_controls], chain_controls,
              show_progress="hidden", trigger_mode="always_last")
        chain_preview.click(lambda *args: propose(author_crafting_puzzle, *args),
                            [state,chain_puzzle,chain_first,chain_second,chain_result,chain_text],[pending,report],
                            concurrency_id=story_review_queue)
        save_recipe.click(lambda *args: propose(change_inventory_recipe, *args),
                          [state, recipe_select, recipe_edit_title, recipe_edit_first, recipe_edit_second], [pending, report])
        from .studio_service import change_dialogue_next
        save_dialogue_next.click(lambda *args: propose(change_dialogue_next, *args),
                                 [state, dialogue_node_select, dialogue_next], [pending, report],
                                 concurrency_id=story_review_queue)
        def propose_dialogue_line(raw, node, text, speaker, loaded):
            if not node or node != loaded:
                raise gr.Error("Bitte die gewählte Dialogzeile laden und den Sprechtext bearbeiten.")
            return propose(change_dialogue_line, raw, node, text, speaker)
        save_dialogue.click(propose_dialogue_line,
                            [state, dialogue_node_select, dialogue_text, dialogue_speaker, dialogue_loaded],
                            [pending, report], concurrency_id="story-dialogue-form")
        save_dialogue_list.click(lambda *args: propose(change_dialogue_answer_list, *args),
                                 [state, dialogue_node_select, dialogue_list], [pending, report])
        save_dialogue_facing.click(lambda *args: propose(change_dialogue_facing, *args),
                                   [state, dialogue_node_select, dialogue_facing], [pending, report])
        dialogue_linear_add.click(lambda *args: propose(extend_dialogue_line, *args),
                                  [state, dialogue_node_select, dialogue_linear_id,
                                   dialogue_linear_text, dialogue_linear_speaker], [pending, report])
        state.change(lambda raw: gr.update(
            choices=[("Gespräch beenden", None)] + [(node.id, node.id)
                for node in parse_story_document(raw).dialogue_nodes] if raw else [("Gespräch beenden", None)],
            value=None), [state], [dialogue_answer_target])
        state.change(lambda raw: gr.update(
            choices=[(f"{choice.id}: {choice.text[:48]}", choice.id)
                     for choice in parse_story_document(raw).dialogue_choices
                     if choice.next_node_id is None] if raw else (), value=None),
            [state], [dialogue_terminal_choice])
        def next_speaker_choices(raw, choice_id):
            story = parse_story_document(raw)
            choice = next((c for c in story.dialogue_choices if c.id == choice_id), None)
            if choice is None:
                return gr.update(choices=[], value=None)
            parent = next(n for n in story.dialogue_nodes if n.id == choice.node_id)
            dialogue = next(d for d in story.dialogues if d.id == parent.dialogue_id)
            return gr.update(choices=[("Vorherigen Sprecher übernehmen", None)] +
                             [(c.name, c.id) for c in story.characters
                              if c.scene_id == dialogue.scene_id], value=None)
        dialogue_terminal_choice.change(next_speaker_choices,
                                        inputs=[state, dialogue_terminal_choice],
                                        outputs=[dialogue_new_speaker])
        def answer_inventory(raw, choice_id=None):
            if not raw:
                return gr.update(choices=[], value=[])
            story = parse_story_document(raw)
            choice = next((c for c in story.dialogue_choices if c.id == choice_id), None)
            return gr.update(choices=[(i.name, i.id) for i in story.items
                                      if i.role in ("pickup", "crafted")],
                             value=list(choice.requires_inventory) if choice else [])
        app.load(answer_inventory, [state], [dialogue_answer_items])
        def topic_fields(raw, node_id):
            if not raw:
                return "", "", gr.update(choices=[], value=[])
            story = parse_story_document(raw)
            nodes = {node.id: node for node in story.dialogue_nodes}
            node = nodes.get(node_id)
            topic = next((d for d in story.dialogues if node and d.id == node.dialogue_id
                          and d.topic_title is not None), None)
            items = [(i.name, i.id) for i in story.items if i.role in ("pickup", "crafted")]
            return (topic.topic_title if topic else "",
                    nodes[topic.entry_node_id].text if topic else "",
                    gr.update(choices=items, value=list(topic.requires_inventory) if topic else []))
        topic_inputs = [state, dialogue_node_select]
        topic_outputs = [dialogue_topic_title, dialogue_topic_opening, dialogue_topic_items]
        # Load the topic with the story and only refresh for an explicit
        # new selection. Delayed state/change events must not erase a draft.
        dialogue_node_select.input(topic_fields, topic_inputs, topic_outputs,
                                   queue=False, show_progress="hidden", trigger_mode="always_last")
        dialogue_topic_add.click(lambda *args: propose(save_dialogue_topic, *args),
                                 [*topic_inputs, *topic_outputs], [pending, report])
        state.change(answer_inventory, [state], [dialogue_answer_items])
        dialogue_answer_add.click(lambda *args: propose(add_dialogue_choice, *args),
                                  [state, dialogue_node_select, dialogue_answer_id,
                                   dialogue_answer_text, dialogue_answer_target, dialogue_answer_items], [pending, report])
        state.change(lambda raw: gr.update(
            choices=[(f"{choice.id}: {choice.text[:48]}", choice.id)
                     for choice in parse_story_document(raw).dialogue_choices] if raw else [], value=None),
            [state], [dialogue_edit_choice])
        def selected_answer(raw, choice_id):
            answer_text, target = dialogue_choice_fields(raw, choice_id)
            return answer_text, gr.update(**target), answer_inventory(raw, choice_id)
        dialogue_edit_choice.change(selected_answer, [state, dialogue_edit_choice],
                                    [dialogue_edit_text, dialogue_edit_target, dialogue_edit_items])
        dialogue_edit_save.click(lambda *args: propose(change_dialogue_choice, *args),
                                 [state, dialogue_edit_choice, dialogue_edit_text,
                                  dialogue_edit_target, dialogue_edit_items], [pending, report])
        dialogue_extend.click(lambda *args: propose(extend_dialogue_choice, *args),
                              [state, dialogue_terminal_choice, dialogue_new_node_id,
                               dialogue_new_node_text, dialogue_new_speaker], [pending, report])
        save_position.click(propose_position, [state, position_item, position_x, position_y, native_state, position_context, scene_select,native_linked],
                            [pending, report], concurrency_id="story-position")
        bind_ai_review(state, pending, refreshed, report, confirm, story_review_queue, native_state, native_linked)
        confirm_button.click(confirm, [state, pending,native_state,native_linked], [state, pending, *refreshed, report],
                             concurrency_id=story_review_queue)
        export_button.click(export_story, inputs=[state], outputs=[download])
        translations_button.click(export_translations, inputs=[state, source_language], outputs=[translations_download])
        translation_validate_button.click(validate_translations, inputs=[state, translation_file],
                                          outputs=[translation_validated_download])
        game_export_button.click(export_scumm, inputs=[state, scummc_path, language_expansion], outputs=[game_download])
        def inventory_start_loaded(raw, actor):
            document = parse_document(raw) if raw else None
            first = ("Erste Spielfigur", "")
            if document is None:
                return (gr.update(choices=[first], value="", visible=False),
                        gr.update(choices=[], value=[], interactive=False), gr.update(interactive=False),
                        "Öffne zuerst ein Studio-Projekt.", None)
            names = [entry.display_name or entry.id for entry in document.actors]
            actors = [first, *((name if names.count(name) == 1 and name != first[0] else f"{name} ({entry.id})",
                                entry.id) for entry, name in zip(document.actors, names))]
            actor = actor if any(actor == key for _, key in actors) else ""
            labels = dict((ref, label) for label, ref in starting_inventory_choices(document))
            owned = starting_inventory_for(document, actor)
            unavailable = set(document.starting_inventory).difference(owned)
            choices = [(label, ref) for ref, label in labels.items() if ref not in unavailable]
            stored = ", ".join(labels[ref] for ref in owned)
            return (gr.update(choices=actors, value=actor, visible=len(actors) > 1),
                    gr.update(choices=choices, value=list(owned), interactive=bool(choices)),
                    gr.update(interactive=bool(choices)),
                    f"Gespeichertes Startinventar: {stored}" if stored else "Gespeichertes Startinventar: leer.",
                    actor)

        def save_inventory_start(raw, owner, loaded, items):
            if not raw:
                raise gr.Error("Öffne zuerst ein Studio-Projekt.")
            if owner != loaded:
                raise gr.Error("Bitte warte, bis das Startinventar der gewählten Figur angezeigt wird.")
            try:
                return canonical_project_json(assign_starting_inventory(parse_document(raw), owner, items))
            except ValueError as error:
                raise gr.Error(str(error)) from error

        gr.on([native_state.change, inventory_start_owner.input], inventory_start_loaded,
              [native_state, inventory_start_owner],
              [inventory_start_owner, inventory_start_items, inventory_start_save,
               inventory_start_report, inventory_start_loaded_owner],
              trigger_mode="always_last", show_progress="hidden",
              concurrency_id="native-step-editor", concurrency_limit=1)
        inventory_start_save.click(save_inventory_start, [native_state, inventory_start_owner,
                                                           inventory_start_loaded_owner, inventory_start_items],
                                   [native_state], concurrency_id="native-step-editor", concurrency_limit=1)

        def inventory_layout_loaded(raw):
            columns, rows = (parse_document(raw).inventory_layout if raw else DEFAULT_INVENTORY_LAYOUT)
            return (gr.update(value=columns, interactive=bool(raw)),
                    gr.update(value=rows, interactive=bool(raw)),
                    inventory_preview(columns, rows), gr.update(interactive=bool(raw)),
                    f"Gespeichertes Raster: {columns} × {rows}" if raw else "Öffne zuerst ein Studio-Projekt.")

        def save_inventory_layout(raw, columns, rows):
            if not raw:
                raise gr.Error("Öffne zuerst ein Studio-Projekt.")
            try:
                layout = inventory_layout((columns, rows))
                return canonical_project_json(replace(parse_document(raw), inventory_layout=layout))
            except ValueError as error:
                raise gr.Error(str(error)) from error

        native_state.change(inventory_layout_loaded, [native_state],
                            [inventory_columns, inventory_rows, inventory_layout_preview,
                             inventory_layout_save, inventory_layout_report],
                            show_progress="hidden", concurrency_id="native-step-editor", concurrency_limit=1)
        gr.on([inventory_columns.input, inventory_rows.input], inventory_preview,
              [inventory_columns, inventory_rows], [inventory_layout_preview],
              queue=False, show_progress="hidden")
        inventory_layout_save.click(save_inventory_layout, [native_state, inventory_columns, inventory_rows],
                                    [native_state], concurrency_id="native-step-editor", concurrency_limit=1)
        from .scumm_verb_presentation import VerbIconBinding

        # The picker owns its selection. A delayed project or save refresh
        # must not send an older selection back to this same input.
        verb_icon_fields = [verb_icon_item, verb_icon_save, verb_icon_status]

        def verb_icon_current(raw, verb):
            if not raw:
                return gr.update(interactive=False), gr.update(interactive=False), "Öffne zuerst ein Studio-Projekt."
            project = parse_document(raw)
            selected = verb if verb in SCREEN_VERBS else next(iter(SCREEN_VERBS))
            images = {spot.id: spot.label for room in project.rooms for spot in room.hotspots if spot.pickup}
            bindings = {binding.verb: binding.item_id for binding in project.verb_icons}
            picked = bindings.get(selected)
            return (
                gr.update(choices=[("Text anzeigen", ""), *((name, key) for key, name in sorted(images.items()))],
                          value=picked or "", interactive=True),
                gr.update(interactive=True),
                f"{SCREEN_VERBS[selected]}: {images[picked]}" if picked else f"{SCREEN_VERBS[selected]}: Text",
            )

        def save_verb_icon(raw, verb, item):
            if not raw or verb not in SCREEN_VERBS:
                raise gr.Error("Öffne ein Studio-Projekt und wähle eine Spielaktion.")
            project = parse_document(raw)
            icons = tuple(binding for binding in project.verb_icons if binding.verb != verb)
            if item:
                icons = (*icons, VerbIconBinding(verb, item))
            try:
                updated = canonical_project_json(replace(project, verb_icons=icons))
                return (updated, *verb_icon_current(updated, verb))
            except ValueError as error:
                raise gr.Error(str(error)) from error

        native_state.change(verb_icon_current, [native_state, verb_icon_verb], verb_icon_fields,
                            concurrency_id="native-step-editor", concurrency_limit=1, show_progress="hidden")
        verb_icon_verb.change(verb_icon_current, [native_state, verb_icon_verb], verb_icon_fields,
                             concurrency_id="native-step-editor", concurrency_limit=1, show_progress="hidden")
        verb_icon_save.click(save_verb_icon, [native_state, verb_icon_verb, verb_icon_item],
                             [native_state, *verb_icon_fields],
                             concurrency_id="native-step-editor", concurrency_limit=1)

        bind_custom_verbs(native_state, native_verb, native_sequence, native_translation_file, state, native_linked)
        load_language_editor, language_editor_outputs = bind_language_editor(
            state, native_state, native_linked, native_translation_file, language_expansion, language_expansion_owner)

        from .scumm_cursor import import_cursor_png, preview_cursor

        pointer_seen = gr.State(None)
        pointer_outputs = [pointer_png, pointer_x, pointer_y, pointer_preview,
                           pointer_status, pointer_save, pointer_reset, pointer_seen]

        def current_pointer(raw):
            document = parse_document(raw)
            return document, (document.id, document.cursor_appearance, document.rooms[0].palette)

        def pointer_fields(raw, seen=None):
            if not raw:
                return None, 0, 0, None, "Öffne zuerst ein Studio-Projekt.", gr.update(
                    interactive=False), gr.update(interactive=False), None
            document, context = current_pointer(raw)
            if seen == context:
                return (gr.skip(),) * len(pointer_outputs)
            pointer = document.cursor_appearance
            return (None, pointer.x if pointer else 0, pointer.y if pointer else 0,
                    preview_cursor(pointer, context[2]) if pointer else None,
                    "Eigener Mauszeiger gespeichert." if pointer else "Standardzeiger aktiv.",
                    gr.update(interactive=True), gr.update(interactive=bool(pointer)), context)

        def pointer_choice(raw, path, x, y):
            if not raw:
                raise gr.Error("Öffne zuerst ein Studio-Projekt.")
            document, context = current_pointer(raw)
            if any(type(n) not in (int, float) or not float(n).is_integer() for n in (x, y)):
                raise gr.Error("Gib ganze Pixelkoordinaten für den Klickpunkt ein.")
            x, y = int(x), int(y)
            pointer = document.cursor_appearance
            try:
                if path:
                    pointer = import_cursor_png(path, context[2], x, y)
                elif pointer:
                    pointer = replace(pointer, x=x, y=y)
            except ValueError as error:
                raise gr.Error(str(error)) from error
            return document, context, pointer

        def preview_pointer_draft(raw, path, x, y):
            if not raw or (path is None and not parse_document(raw).cursor_appearance):
                return None
            _, context, pointer = pointer_choice(raw, path, x, y)
            return preview_cursor(pointer, context[2])

        def pick_pointer(raw, path, x, y, selected: gr.SelectData):
            if not raw or (path is None and not parse_document(raw).cursor_appearance):
                return gr.skip(), gr.skip(), gr.skip()
            _, context, pointer = pointer_choice(raw, path, x, y)
            preview = preview_cursor(pointer, context[2])
            px, py = selected.index
            anchor = (px * pointer.width // preview.width, py * pointer.height // preview.height)
            _, _, pointer = pointer_choice(raw, path, *anchor)
            return (*anchor, preview_cursor(pointer, context[2]))

        def commit_pointer(raw, path, x, y, seen, reset=False):
            if not raw:
                raise gr.Error("Öffne zuerst ein Studio-Projekt.")
            document, context = current_pointer(raw)
            if context != seen:
                raise gr.Error("Lade zuerst den Zeiger dieses Projekts.")
            pointer = None
            if not reset:
                _, _, pointer = pointer_choice(raw, path, x, y)
                if pointer is None:
                    raise gr.Error("Wähle zuerst ein PNG für den Mauszeiger.")
            updated = canonical_project_json(replace(document, cursor_appearance=pointer))
            return (updated, *pointer_fields(updated))

        native_state.change(pointer_fields, [native_state, pointer_seen], pointer_outputs,
                            concurrency_id="native-step-editor", concurrency_limit=1, show_progress="hidden")
        pointer_png.upload(lambda raw, path: (0, 0, preview_pointer_draft(raw, path, 0, 0)),
                           [native_state, pointer_png], [pointer_x, pointer_y, pointer_preview],
                           show_progress="hidden")
        gr.on([pointer_x.input, pointer_y.input, pointer_png.clear], preview_pointer_draft,
              [native_state, pointer_png, pointer_x, pointer_y], [pointer_preview], show_progress="hidden")
        pick_pointer.__annotations__["selected"] = gr.SelectData
        pointer_preview.select(pick_pointer, [native_state, pointer_png, pointer_x, pointer_y],
                               [pointer_x, pointer_y, pointer_preview], show_progress="hidden")
        pointer_save.click(commit_pointer, [native_state, pointer_png, pointer_x, pointer_y, pointer_seen],
                           [native_state, *pointer_outputs], concurrency_id="native-step-editor", concurrency_limit=1)
        pointer_reset.click(lambda raw, seen: commit_pointer(raw, None, 0, 0, seen, reset=True),
                            [native_state, pointer_seen], [native_state, *pointer_outputs],
                            concurrency_id="native-step-editor", concurrency_limit=1)
        native_outputs = [native_room, native_hotspot, native_actor, native_animation,
                          native_target, native_sequence, native_step, native_steps,
                          native_costume_select, native_actor_list, native_costume_summary]
        scal_form_outputs = [native_scal_s1, native_scal_y1, native_scal_s2, native_scal_y2, native_scal_boxes,
                             native_scal_loaded, native_scal_sample]

        camera_fields = [native_camera_ego_x, native_camera_ego_y,
                         native_camera_cues, native_camera_stationary,
                         native_camera_preview, native_camera_loaded, native_camera_cue_index,
                         native_camera_cue_operation, native_camera_cue_value]

        def native_load_with_drafts(path, scal_slot):
            result = native_load(path)
            # Publish the form with the accepted project. A later refresh
            # must not overwrite edits made after the loaded status appears.
            raw, room = result[0], result[2]["value"]
            scal = native_scal_fields(raw, room, scal_slot, None)
            return (*result, {"target": None, "drafts": {}, "file": path},
                    *scal, *native_camera_fields(raw, room), *reset_shared_artwork(),
                    None, "", gr.update(value="", visible=False),
                    gr.update(choices=[], value=None, visible=False),
                    gr.update(visible=False),
                    gr.update(visible=False), gr.update(visible=False))

        native_file_outputs = [native_state, native_linked, *native_outputs,
                               native_report, native_dialogue_template_select, native_dialogue_draft_session,
                               *scal_form_outputs, *camera_fields, *shared_artwork_outputs,
                               native_pending_file, native_file_switch_status,
                               native_file_switch_drafts,
                               native_file_switch_target, native_file_switch_open,
                               native_file_switch_confirm, native_file_switch_cancel]

        def request_native_file_load(path, raw, line, direction, sequence, session, scal_slot, expansion=None):
            if path and expansion is not None:
                raise gr.Error("Bitte den Sprachentwurf zuerst abschließen oder das gemeinsame Projekt speichern und wechseln.")
            if not path:
                return (gr.skip(),) * len(native_file_outputs)
            entries = (unsaved_dialogue_speaking_draft_entries(
                raw, line, direction, sequence, session)
                if raw and path and path != (session or {}).get("file") else ())
            if entries:
                options = [(label, json.dumps([line_id, facing]))
                           for label, line_id, facing in entries]
                return ((gr.skip(),) * (len(native_file_outputs) - 7) +
                        (path,
                         "⚠️ **Ungespeicherte NPC-Sprechfolgen:** Das neue Projekt ist "
                         "noch nicht geladen. Bestätigen verwirft die Entwürfe; "
                         "Abbrechen behält das bisherige Projekt.",
                         gr.update(value="\n".join(label for label, _, _ in entries),
                                   visible=True),
                         gr.update(choices=options, value=options[0][1], visible=True),
                         gr.update(visible=True),
                         gr.update(visible=True), gr.update(visible=True)))
            return native_load_with_drafts(path, scal_slot)

        walkbox_history.reset_on_load(
            native_file.change, request_native_file_load,
            [native_file, native_state, native_dialogue_animation_line,
             native_dialogue_direction, native_dialogue_speaking_sequence,
             native_dialogue_draft_session, native_scal_slot, language_expansion], native_file_outputs, native_state)
        walkbox_history.reset_on_load(native_file_switch_confirm.click, native_load_with_drafts,
                                      [native_pending_file, native_scal_slot], native_file_outputs, native_state)

        def open_unsaved_speaking_target(raw, line, direction, sequence, session,
                                         selected):
            try:
                target_line, target_direction = json.loads(selected)
            except (TypeError, ValueError) as error:
                raise gr.Error("Bitte einen ungespeicherten Entwurf auswählen") from error
            allowed = {(target_id, facing) for _label, target_id, facing in
                       unsaved_dialogue_speaking_draft_entries(
                           raw, line, direction, sequence, session)}
            if (target_line, target_direction) not in allowed:
                raise gr.Error("Der gewählte Entwurf ist nicht mehr ungespeichert")
            view = dialogue_animation_update(raw, target_line, target_direction)
            restored, updated = switch_dialogue_speaking_draft(
                raw, target_line, target_direction, sequence, session)
            return (gr.update(value=target_line), gr.update(value=target_direction),
                    *view[:5], restored, view[-1], updated,
                    "**Entwurf ausgewählt.** [Zum Sprechfolgeneditor](#native-dialogue-line) "
                    "und dort ausdrücklich speichern, bevor das neue Projekt geladen wird.")

        native_file_switch_open.click(
            open_unsaved_speaking_target,
            [native_state, native_dialogue_animation_line, native_dialogue_direction,
             native_dialogue_speaking_sequence, native_dialogue_draft_session,
             native_file_switch_target],
            [native_dialogue_animation_line, native_dialogue_direction,
             native_dialogue_animation, native_dialogue_reset,
             native_dialogue_speaking_frame, native_dialogue_speaking_preview,
             native_dialogue_direction_preview, native_dialogue_speaking_sequence,
             native_dialogue_direction_status, native_dialogue_draft_session,
             native_file_switch_status])

        def list_unsaved_speaking_targets(raw, line, direction, sequence, session):
            entries = unsaved_dialogue_speaking_draft_entries(
                raw, line, direction, sequence, session)
            choices = [(label, json.dumps([target_id, facing]))
                       for label, target_id, facing in entries]
            return (gr.update(choices=choices,
                              value=choices[0][1] if choices else None),
                    f"**{len(entries)} offene Sprechfolgenentwürfe.** "
                    "Zum Speichern einen Entwurf öffnen und die Speicheraktion im Editor ausführen."
                    if entries else "Keine ungespeicherten Sprechfolgenentwürfe.")

        native_drafts_refresh.click(
            list_unsaved_speaking_targets,
            [native_state, native_dialogue_animation_line, native_dialogue_direction,
             native_dialogue_speaking_sequence, native_dialogue_draft_session],
            [native_drafts_target, native_drafts_status])

        def open_listed_speaking_target(raw, line, direction, sequence, session, selected):
            selected_view = open_unsaved_speaking_target(
                raw, line, direction, sequence, session, selected)
            return (*selected_view[:-1],
                    "**Entwurf geöffnet.** Die Sprechfolge ist weiterhin ungespeichert; "
                    "bitte im Dialogeditor ausdrücklich speichern.")

        native_drafts_open.click(
            open_listed_speaking_target,
            [native_state, native_dialogue_animation_line, native_dialogue_direction,
             native_dialogue_speaking_sequence, native_dialogue_draft_session,
             native_drafts_target],
            [native_dialogue_animation_line, native_dialogue_direction,
             native_dialogue_animation, native_dialogue_reset,
             native_dialogue_speaking_frame, native_dialogue_speaking_preview,
             native_dialogue_direction_preview, native_dialogue_speaking_sequence,
             native_dialogue_direction_status, native_dialogue_draft_session,
             native_drafts_status])

        def discard_listed_speaking_target(raw, line, direction, sequence, session,
                                           selected, confirmed):
            if not confirmed:
                raise gr.Error("Bitte das Verwerfen dieses Entwurfs zuerst bestätigen")
            try:
                target_line, target_direction = json.loads(selected)
                saved_or_current, updated = discard_selected_dialogue_speaking_draft(
                    raw, line, direction, sequence, session,
                    target_line, target_direction)
            except (TypeError, ValueError) as error:
                raise gr.Error(f"Entwurf nicht verworfen: {error}") from error
            target_choices, _ = list_unsaved_speaking_targets(
                raw, line, direction, saved_or_current, updated)
            return (saved_or_current, updated, target_choices,
                    gr.update(value=False),
                    "**Entwurf verworfen.** Andere ungespeicherte Sprechfolgen bleiben erhalten.")

        native_drafts_discard.click(
            discard_listed_speaking_target,
            [native_state, native_dialogue_animation_line, native_dialogue_direction,
             native_dialogue_speaking_sequence, native_dialogue_draft_session,
             native_drafts_target, native_drafts_discard_confirm],
            [native_dialogue_speaking_sequence, native_dialogue_draft_session,
             native_drafts_target, native_drafts_discard_confirm,
             native_drafts_status])

        def save_listed_speaking_drafts(raw, line, direction, sequence, session,
                                       confirmed, room, selected_sequence, costume, actor):
            if not confirmed:
                raise gr.Error("Bitte die Übernahme aller offenen Entwürfe bestätigen")
            try:
                updated_raw, saved, updated, count = save_all_dialogue_speaking_drafts(
                    raw, line, direction, sequence, session)
            except ValueError as error:
                raise gr.Error(str(error)) from error
            return (updated_raw, *native_selectors(
                        updated_raw, room, selected_sequence, costume, actor),
                    saved, updated,
                    f"{count} NPC-Sprechfolge(n) ins native Projekt übernommen und validiert. "
                    "Für eine dauerhafte Projektdatei bitte Native Projekt-JSON exportieren.",
                    gr.update(choices=[], value=None), gr.update(value=False),
                    f"**{count} Sprechfolgen gespeichert.** Keine offenen Entwürfe mehr. "
                    "Bitte das native Projekt-JSON exportieren.")

        native_drafts_save_event = native_drafts_save.click(
            save_listed_speaking_drafts,
            [native_state, native_dialogue_animation_line, native_dialogue_direction,
             native_dialogue_speaking_sequence, native_dialogue_draft_session,
             native_drafts_save_confirm, native_room, native_sequence,
             native_costume_select, native_actor],
            [native_state, *native_outputs, native_dialogue_speaking_sequence,
             native_dialogue_draft_session, native_report, native_drafts_target,
             native_drafts_save_confirm, native_drafts_status])

        def cancel_native_file_load():
            return None, "Projektwechsel abgebrochen; bisherige Entwürfe bleiben erhalten.", \
                gr.update(value="", visible=False), \
                gr.update(choices=[], value=None, visible=False), \
                gr.update(visible=False), \
                gr.update(visible=False), gr.update(visible=False)

        native_file_switch_cancel.click(
            cancel_native_file_load,
            outputs=[native_pending_file, native_file_switch_status,
                     native_file_switch_drafts,
                     native_file_switch_target, native_file_switch_open,
                     native_file_switch_confirm, native_file_switch_cancel])

        def refresh_pending_speaking_drafts(raw, line, direction, sequence,
                                            session, pending, selected):
            if not pending:
                return (gr.skip(),) * 7
            updated = record_dialogue_speaking_draft(
                raw, line, direction, sequence, session)
            entries = unsaved_dialogue_speaking_draft_entries(
                raw, line, direction, sequence, updated)
            if not entries:
                return (updated,
                        "**Alle Sprechfolgen gespeichert.** Das neue Projekt ist noch "
                        "nicht geladen. Du kannst den Wechsel jetzt bestätigen oder abbrechen.",
                        gr.update(value="", visible=False),
                        gr.update(choices=[], value=None, visible=False),
                        gr.update(visible=False),
                        gr.update(visible=True), gr.update(visible=True))
            options = [(label, json.dumps([target_id, facing]))
                       for label, target_id, facing in entries]
            valid = {value for _, value in options}
            return (updated,
                    f"⚠️ **Noch {len(entries)} ungespeicherte Sprechfolge(n).** "
                    "Das neue Projekt ist noch nicht geladen.",
                    gr.update(value="\n".join(label for label, _, _ in entries),
                              visible=True),
                    gr.update(choices=options,
                              value=selected if selected in valid else options[0][1],
                              visible=True),
                    gr.update(visible=True),
                    gr.update(visible=True), gr.update(visible=True))

        pending_draft_refresh_inputs = [
            native_state, native_dialogue_animation_line, native_dialogue_direction,
            native_dialogue_speaking_sequence, native_dialogue_draft_session,
            native_pending_file, native_file_switch_target]
        pending_draft_refresh_outputs = [
            native_dialogue_draft_session, native_file_switch_status,
            native_file_switch_drafts, native_file_switch_target,
            native_file_switch_open, native_file_switch_confirm,
            native_file_switch_cancel]
        native_drafts_save_event.then(
            refresh_pending_speaking_drafts,
            pending_draft_refresh_inputs, pending_draft_refresh_outputs)
        native_sync_button.click(native_sync, [state, native_state],
                                 [native_state, native_linked, *native_outputs, native_report,
                                  native_dialogue_template_select])
        bind_room_cues(native_state, native_room)
        bind_state_lists(native_state)
        bind_state_grids(native_state)
        bind_named_calculations(native_state)
        bind_midi_tracks(native_state, native_room, native_music_id, native_music_import,
                         native_outputs, native_report)
        native_music_add.click(native_music_import,
                               [native_state, native_room, native_music_id, native_music_file],
                               [native_state, *native_outputs, native_report])
        def native_music_import_layer(raw, room, music_id, file_path):
            return native_music_import(raw, room, music_id, file_path, assign=False)

        native_music_layer.click(native_music_import_layer,
                                 [native_state, native_room, native_music_id, native_music_file],
                                 [native_state, *native_outputs, native_report])
        midi_entry_manual.click(lambda raw, room: native_midi_entry(raw, room, False),
                                [native_state, native_room], [native_state, native_report])
        midi_entry_auto.click(lambda raw, room: native_midi_entry(raw, room, True),
                              [native_state, native_room], [native_state, native_report])

        def native_music_group_create(raw, label):
            if raw is None:
                raise gr.Error("Bitte zuerst ein Studio-Projekt öffnen.")
            try:
                return create_music_group(raw, label), "", "Musikgruppe angelegt."
            except ValueError as error:
                raise gr.Error(str(error)) from error

        native_music_group_add.click(native_music_group_create, [native_state, native_music_group_name],
                                     [native_state, native_music_group_name, native_report])
        native_sound_add.click(native_sound_import,
                               [native_state, native_room, native_sound_id, native_sound_file],
                               [native_state, *native_outputs, native_report])
        bind_raw_pcm(native_state, native_room, native_report, native_selectors, native_outputs)
        bind_original_audio(native_state, native_room, native_report, native_selectors, native_outputs)
        bind_room_ambience(native_state, native_report)
        bind_new_project(native_state)
        bind_device_sound(native_state, native_room, native_report, room_device_sound_scope,
                          assign_room_device_sound, native_selectors, native_outputs)
        native_connection_save.click(native_connection_author,
                                     [native_state, native_room, native_hotspot, native_connection_target],
                                     [native_state, native_report])
        native_connection_remove.click(lambda raw, room, hotspot: native_connection_author(
                                           raw, room, hotspot, None, remove=True),
                                       [native_state, native_room, native_hotspot],
                                       [native_state, native_report])
        # Room and hotspot arrive in separate browser updates. These read-only
        # previews already ignore mismatched pairs; leave write validation intact.
        bind_room_routes(native_state, native_room, native_hotspot, native_report)
        native_connection_loaded = gr.State()
        gr.on([native_state.change, native_room.change, native_hotspot.change],
              native_connection_fields, [native_state, native_room, native_hotspot, native_connection_loaded],
              [native_connection_target, native_connection_loaded], preprocess=False,
              trigger_mode="always_last", show_progress="hidden")
        native_exit_save.click(native_exit_author,
                               [native_state, native_room, native_hotspot, native_exit_x, native_exit_y,
                                native_arrival_x, native_arrival_y, native_arrival_object],
                               [native_state, native_report, native_arrival_preview, native_arrival_target],
                               concurrency_id="native-position-edit", concurrency_limit=1)
        native_exit_loaded = gr.State()
        def native_position_label(context):
            room, hotspot, geometry, _, _ = context
            return f"{room} / {hotspot}: {geometry[0]},{geometry[1]}" if geometry[0] is not None else ""

        def native_position_form(raw, room, hotspot, loaded):
            fields = native_exit_fields(raw, room, hotspot, loaded)
            return (*fields, gr.skip() if fields[-1] == gr.skip() else native_position_label(fields[-1]))

        def native_position_load(raw, room, hotspot):
            fields = native_exit_fields(raw, room, hotspot, None)
            label = native_position_label(fields[-1])
            if not label:
                raise gr.Error("Bitte ein Objekt des gewählten Raums wählen.")
            return (*fields, "Entwurf geladen – " + label)

        position_outputs = [native_exit_x, native_exit_y, native_arrival_x, native_arrival_y,
                            native_arrival_object, native_exit_loaded, native_position_context]
        gr.on([native_state.change, native_room.change, native_hotspot.change],
              native_position_form, [native_state, native_room, native_hotspot, native_exit_loaded],
              position_outputs, preprocess=False, trigger_mode="always_last", show_progress="hidden",
              concurrency_id="native-position-edit", concurrency_limit=1)
        native_position_reload.click(native_position_load, [native_state, native_room, native_hotspot],
                                     position_outputs, show_progress="hidden",
                                     concurrency_id="native-position-edit", concurrency_limit=1)
        def native_arrival_view(raw, room, hotspot):
            info = exit_arrival_info(raw, room, hotspot) if raw else None
            if info is None:
                return None, ""
            destination, saved, default = info
            description = (f"{destination}: Ankunft {saved[0]},{saved[1]}" if saved is not None
                           else f"{destination}: Raumstart {default[0]},{default[1]}")
            choices, selected = exit_arrival_objects(raw, room, hotspot)
            if selected is not None:
                label = next(label for label, obj in choices if obj == selected)
                description = f"{destination}: Ankunft an {label}"
            return render_exit_arrival_preview(raw, room, hotspot), description

        def native_arrival_object_pick(raw, room, hotspot, obj):
            return None, None, render_exit_arrival_preview(raw, room, hotspot, draft_object=obj)

        def native_arrival_pick(raw, room, hotspot, evt: gr.SelectData):
            if not raw:
                raise gr.Error("Bitte zuerst ein natives Projekt laden")
            try:
                x, y = exit_arrival_click_position(raw, room, hotspot, evt.index)
                return x, y, render_exit_arrival_preview(raw, room, hotspot, (x, y)), None
            except ValueError as error:
                raise gr.Error(str(error)) from error

        def native_arrival_clear(raw, room, hotspot):
            info = exit_arrival_info(raw, room, hotspot) if raw else None
            if info is None:
                raise gr.Error("Bitte einen vorhandenen Raumausgang wählen")
            return None, None, render_exit_arrival_preview(raw, room, hotspot, info[2]), None

        gr.on([native_state.change, native_room.change, native_hotspot.change],
              native_arrival_view, [native_state, native_room, native_hotspot], [native_arrival_preview, native_arrival_target],
              preprocess=False, trigger_mode="always_last", show_progress="hidden")
        native_arrival_pick.__annotations__["evt"] = gr.SelectData
        native_arrival_preview.select(native_arrival_pick, [native_state, native_room, native_hotspot],
                                      [native_arrival_x, native_arrival_y, native_arrival_preview, native_arrival_object])
        native_arrival_object.input(native_arrival_object_pick,
            [native_state, native_room, native_hotspot, native_arrival_object],
            [native_arrival_x, native_arrival_y, native_arrival_preview])
        gr.on([native_arrival_x.input, native_arrival_y.input], lambda: None, outputs=native_arrival_object)
        native_arrival_reset.click(native_arrival_clear, [native_state, native_room, native_hotspot],
                                   [native_arrival_x, native_arrival_y, native_arrival_preview, native_arrival_object])

        def native_hotspot_view(raw, room, hotspot):
            if not raw or not room:
                return None, ""
            geometry = native_hotspot_geometry(raw, room, hotspot)
            size = f"{geometry[2]} × {geometry[3]} Pixel" if geometry else ""
            return render_native_hotspot_preview(raw, room, hotspot), size

        def native_hotspot_pick(raw, room, hotspot, evt: gr.SelectData):
            if not raw:
                raise gr.Error("Bitte zuerst ein natives Projekt laden")
            try:
                x, y = native_hotspot_click_position(raw, room, hotspot, evt.index)
                return x, y, render_native_hotspot_preview(raw, room, hotspot, (x, y))
            except ValueError as error:
                raise gr.Error(str(error)) from error

        def native_hotspot_position_save(raw, linked, story_raw, room, hotspot, x, y, loaded):
            if not raw:
                raise gr.Error("Bitte zuerst ein natives Projekt laden")
            try:
                if any(type(v) not in (int, float) or not isfinite(v) or v != int(v) for v in (x, y)):
                    raise ValueError("Objektposition erfordert zwei ganzzahlige Koordinaten")
                selected = next((h for r in parse_document(raw).rooms if r.name == room
                                 for h in r.hotspots if h.id == hotspot), None)
                if selected is None:
                    raise ValueError("Bitte einen vorhandenen Hotspot auswählen")
                if loaded != native_exit_fields(raw, room, hotspot, None)[-1]:
                    raise ValueError("Bitte die Positionsdaten des gewählten Objekts abwarten.")
                if (linked and not selected.authored_image_bounds and selected.exit_destination is None
                        and hotspot in {identifier for _, identifier in room_items(story_raw, room)}):
                    proposal = prepare_native_story_position(story_raw, raw, room, hotspot, int(x), int(y))
                    return (gr.skip(), proposal, "VORSCHAU – noch nicht übernommen:\n" + report_text(proposal.edit.report),
                            "Story-Position prüfen, Änderung bestätigen und Story-Räume erneut übernehmen")
                updated = author_hotspot_position(raw, room, hotspot, int(x), int(y))
                return updated, gr.skip(), gr.skip(), f"Hotspot {hotspot} für {room} gespeichert"
            except ValueError as error:
                raise gr.Error(str(error)) from error

        gr.on([native_state.change, native_room.change, native_hotspot.change],
              native_hotspot_view, [native_state, native_room, native_hotspot], [native_hotspot_preview, native_hotspot_size],
              preprocess=False, trigger_mode="always_last", show_progress="hidden")
        native_hotspot_pick.__annotations__["evt"] = gr.SelectData
        native_hotspot_preview.select(native_hotspot_pick, [native_state, native_room, native_hotspot],
                                      [native_exit_x, native_exit_y, native_hotspot_preview])
        native_hotspot_save.click(native_hotspot_position_save,
            [native_state, native_linked, state, native_room, native_hotspot, native_exit_x, native_exit_y, native_exit_loaded],
            [native_state, pending, report, native_report],
            concurrency_id="native-position-edit", concurrency_limit=1)
        bind_palette_cycles(native_state, native_room, state, native_linked)
        bind_palette_sets(native_state, native_room)
        bind_room_trns(native_state,native_room,native_report)
        bind_object_feedback(native_state, native_room, native_hotspot, native_report)
        bind_story_subtitles(native_state, native_room, native_report)
        bind_object_visibility(native_state, native_room, native_hotspot, native_report)
        bind_object_classes(native_state, native_room, native_hotspot, native_report)
        bind_object_direction(native_state, native_room, native_hotspot, native_report)
        bind_object_background_key(native_state, native_room, native_hotspot)
        bind_indexed_object(native_state, native_room, native_hotspot, native_selectors, native_outputs, native_report)
        bind_shared_artwork(native_state, native_room, native_hotspot, native_report)
        bind_full_object_artwork(native_state, native_room, native_hotspot, native_report, state, native_linked)
        bind_new_scene_artwork(native_state, native_room, native_report, state, native_linked)
        bind_linked_object(native_state, native_room, native_hotspot, native_selectors, native_outputs, native_report)
        native_background_add.click(native_background_import,
                                    [native_state, native_room, native_background_file, native_background_expand],
                                    [native_state, *native_outputs, native_report])
        native_room.change(native_background_preview, [native_state, native_room], [native_background_image])
        native_state.change(native_background_preview, [native_state, native_room], [native_background_image])
        bind_indexed_background(native_state, native_room, native_selectors, native_outputs, native_report)
        bind_room_environment(native_state, native_room, native_selectors, native_outputs, native_report)
        bind_zplane_exchange(native_state, native_room, native_zplane_index,
                             native_selectors, native_outputs, native_report)
        native_zplane_add.click(native_zplane_import,
                                [native_state, native_room, native_zplane_index, native_zplane_file],
                                [native_state, *native_outputs, native_report])

        def native_zplane_editor_load(raw, room, index, previous=None):
            if (not raw or not room or type(index) not in (int, float)
                    or not isfinite(index) or index != int(index)):
                return None, None, None
            refreshed = refresh_room_zplane_selection(raw, room, int(index), previous)
            if refreshed is None:
                return gr.skip(), gr.skip(), gr.skip()
            context, draft = refreshed
            return draft, render_room_zplane_draft(raw, draft) if draft is not None else None, context

        def native_zplane_editor_new(raw, room, index):
            if (not raw or not room or type(index) not in (int, float)
                    or not isfinite(index) or index != int(index)):
                raise gr.Error("Bitte Raum und nächste freie Z-Ebenennummer wählen")
            try:
                draft = new_room_zplane_draft(raw, room, int(index))
                return draft, render_room_zplane_draft(raw, draft), room_zplane_selection_key(raw, room, int(index))
            except ValueError as error:
                raise gr.Error(str(error)) from error

        def native_zplane_editor_click(raw, room, index, draft, radius, mode, evt: gr.SelectData):
            if (not raw or draft is None or draft[:2] != (room, index)
                    or type(radius) not in (int, float) or not isfinite(radius)
                    or radius != int(radius) or mode not in ("Verdecken", "Freigeben")):
                raise gr.Error("Bitte einen Z-Masken-Entwurf und einen gültigen Pinsel wählen")
            try:
                changed = paint_room_zplane_draft(raw, draft, evt.index, int(radius), mode == "Verdecken")
                return changed, render_room_zplane_draft(raw, changed)
            except ValueError as error:
                raise gr.Error(str(error)) from error

        def native_zplane_editor_apply(raw, room, index, draft):
            if not raw or draft is None or draft[:2] != (room, index):
                raise gr.Error("Bitte einen Z-Masken-Entwurf bearbeiten")
            try:
                updated = commit_room_zplane_draft(raw, draft)
                return (updated, *native_selectors(updated, selected_room=room),
                        f"Z-Masken-Entwurf für {room}, Ebene {int(index)} gespeichert")
            except ValueError as error:
                raise gr.Error(str(error)) from error

        def native_zplane_editor_remove(raw, room, index, draft):
            if not raw or draft is None or draft[:2] != (room, index):
                raise gr.Error("Bitte eine gespeicherte Raum-Z-Maske auswählen")
            try:
                updated = remove_room_zplane(raw, draft)
                return updated, None, None, f"Raum-Z-Maske für {room}, Ebene {int(index)} gelöscht"
            except ValueError as error:
                raise gr.Error(str(error)) from error

        # Serialize notifications and edits to the same draft. A redundant
        # refresh must not overwrite an unsaved new or painted mask.
        mask_selection = [native_state, native_room, native_zplane_index]
        mask_outputs = [native_zplane_draft, native_zplane_preview, native_zplane_context]
        native_zplane_remove.click(native_zplane_editor_remove,
            [*mask_selection, native_zplane_draft],
            [native_state, native_zplane_draft, native_zplane_preview, native_report],
            concurrency_id="room-zplane-editor", concurrency_limit=1)
        gr.on([control.change for control in mask_selection], native_zplane_editor_load,
              [*mask_selection, native_zplane_context], mask_outputs,
              concurrency_id="room-zplane-editor", concurrency_limit=1,
              trigger_mode="always_last", show_progress="hidden")
        native_zplane_draft_new.click(native_zplane_editor_new,
            mask_selection, mask_outputs, concurrency_id="room-zplane-editor", concurrency_limit=1)
        native_zplane_draft_reset.click(native_zplane_editor_load,
            mask_selection, mask_outputs, concurrency_id="room-zplane-editor", concurrency_limit=1)
        native_zplane_editor_click.__annotations__["evt"] = gr.SelectData
        native_zplane_preview.select(native_zplane_editor_click,
            [*mask_selection, native_zplane_draft, native_zplane_brush_radius, native_zplane_brush_mode],
            [native_zplane_draft, native_zplane_preview],
            concurrency_id="room-zplane-editor", concurrency_limit=1)
        native_zplane_draft_apply.click(native_zplane_editor_apply,
            [*mask_selection, native_zplane_draft],
            [native_state, *native_outputs, native_report],
            concurrency_id="room-zplane-editor", concurrency_limit=1)
        def native_object_mask_load(raw, room, hotspot, state, layer):
            draft = load_object_zplane_draft(raw, room, hotspot, state, layer) if raw else None
            return draft, render_object_zplane_draft(raw, draft) if draft is not None else None

        def native_object_mask_new(raw, room, hotspot, state, layer):
            if not raw:
                raise gr.Error("Bitte zuerst ein natives Projekt laden")
            try:
                draft = new_object_zplane_draft(raw, room, hotspot, state, layer)
                return draft, render_object_zplane_draft(raw, draft)
            except ValueError as error:
                raise gr.Error(str(error)) from error

        def native_object_mask_click(raw, room, hotspot, state, layer, draft, radius, mode, evt: gr.SelectData):
            if (not raw or draft is None or draft[:4] != (room, hotspot, state, layer)
                    or type(radius) not in (int, float) or not isfinite(radius)
                    or radius != int(radius) or mode not in ("Verdecken", "Freigeben")):
                raise gr.Error("Bitte Objekt-Z-Masken-Entwurf und gültigen Pinsel wählen")
            try:
                changed = paint_object_zplane_draft(raw, draft, evt.index, int(radius), mode == "Verdecken")
                return changed, render_object_zplane_draft(raw, changed)
            except ValueError as error:
                raise gr.Error(str(error)) from error

        def native_object_mask_apply(raw, room, hotspot, state, layer, draft):
            if not raw or draft is None or draft[:4] != (room, hotspot, state, layer):
                raise gr.Error("Bitte einen Objekt-Z-Masken-Entwurf bearbeiten")
            try:
                updated = commit_object_zplane_draft(raw, draft)
                return updated, f"Objekt-Z-Masken-Entwurf für {hotspot}, IM{state:02} ZP{layer:02} gespeichert"
            except ValueError as error:
                raise gr.Error(str(error)) from error

        def native_object_mask_remove(raw, room, hotspot, state, layer, draft):
            if not raw or draft is None or draft[:4] != (room, hotspot, state, layer):
                raise gr.Error("Bitte eine gespeicherte Objekt-Z-Maske auswählen")
            try:
                updated = remove_object_zplane(raw, draft)
                return updated, None, None, f"Objekt-Z-Maske für {hotspot}, IM{state:02} ZP{layer:02} gelöscht"
            except ValueError as error:
                raise gr.Error(str(error)) from error

        object_mask_inputs = [native_state, native_room, native_hotspot,
                              native_object_zplane_state, native_object_zplane_layer]
        object_mask_outputs = [native_object_zplane_draft, native_object_zplane_preview]
        gr.on([control.change for control in object_mask_inputs], native_object_mask_load,
              object_mask_inputs, object_mask_outputs, preprocess=False,
              trigger_mode="always_last", show_progress="hidden")
        native_object_zplane_new.click(native_object_mask_new, object_mask_inputs, object_mask_outputs)
        native_object_zplane_reset.click(native_object_mask_load, object_mask_inputs, object_mask_outputs)
        native_object_mask_click.__annotations__["evt"] = gr.SelectData
        native_object_zplane_preview.select(native_object_mask_click,
            [*object_mask_inputs, native_object_zplane_draft, native_object_zplane_radius, native_object_zplane_mode],
            object_mask_outputs)
        native_object_zplane_apply.click(native_object_mask_apply,
            [*object_mask_inputs, native_object_zplane_draft], [native_state, native_report])
        native_object_zplane_remove.click(native_object_mask_remove,
            [*object_mask_inputs, native_object_zplane_draft],
            [native_state, *object_mask_outputs, native_report])
        native_object_zplane_file.change(
            lambda path: gr.update(interactive=bool(path)),
            [native_object_zplane_file], [native_object_zplane_add],
            queue=False, show_progress="hidden")
        gr.on([native_object_third_file.change, native_object_extra_state.change],
              lambda path, state: gr.update(interactive=bool(path) and selected_extra_image_state(state) is not None),
              [native_object_third_file, native_object_extra_state], [native_object_third_add],
              preprocess=False, queue=False, trigger_mode="always_last", show_progress="hidden")
        native_object_zplane_add.click(native_object_zplane_import,
                                       [native_state, native_room, native_hotspot, native_object_zplane_state, native_object_zplane_layer, native_object_zplane_file],
                                       [native_state, *native_outputs, native_report])
        native_object_base_add.click(native_object_base_import,
                                     [native_state, native_room, native_hotspot, native_object_base_file],
                                     [native_state, *native_outputs, native_report])
        bind_initial_image(native_state, native_room, native_hotspot, native_report)
        bind_image_walk_point(native_state, native_room, native_hotspot, native_report)
        object_image_context = gr.State(None)

        def object_image_selectors(raw, room_id, object_id, edit, mask, previous=None):
            doc = parse_document(raw) if raw else None
            room = next((r for r in doc.rooms if r.name == room_id), None) if doc else None
            obj = next((h for h in room.hotspots if h.id == object_id), None) if room else None
            states = [number for number, _ in obj.image_states()] if obj else []
            context = (room_id, object_id, tuple(states))
            # The action and condition editors also publish native_state. A
            # read-only refresh must not restore a choice from before a click.
            if context == previous:
                return gr.skip(), gr.skip(), gr.skip()
            if previous is not None and previous[:2] != context[:2]:
                edit, mask = None, None
            choices = [(("Grundbild (1)" if number == 1 else "Offenes Bild (2)" if number == 2
                        else "Drittes Bild (3)" if number == 3 else f"Bildzustand {number}"), number)
                       for number in states]
            more = [(f"Bildzustand {number} ersetzen", number) for number in states if number >= 3]
            next_state = max(states, default=0) + 1
            if 3 <= next_state <= MAX_OBJECT_IMAGE_STATE:
                more.append((f"Bildzustand {next_state} hinzufügen", next_state))
            options = {value for _, value in more}
            return (gr.update(choices=more, interactive=bool(more), allow_custom_value=True,
                              value=edit if edit in options else min(options, default=None)),
                    gr.update(choices=choices, interactive=bool(choices), allow_custom_value=True,
                              value=mask if mask in states else (states[0] if states else None)), context)

        image_select_outputs = [native_object_extra_state, native_object_zplane_state, object_image_context]
        # Refresh the choices when the selected object or its image list changes.
        gr.on([native_state.change, native_room.change, native_hotspot.change],
              object_image_selectors,
              [native_state, native_room, native_hotspot, native_object_extra_state, native_object_zplane_state,
               object_image_context], image_select_outputs,
              preprocess=False, trigger_mode="always_last", show_progress="hidden")
        def add_second_image(raw, room, hotspot, path, mask):
            result = native_object_open_import(raw, room, hotspot, path)
            updated, report = result[0], result[-1]
            return (updated, report, *object_image_selectors(updated, room, hotspot, None, mask))

        def add_more_images(raw, room, hotspot, state, path, mask):
            result = native_object_extra_import(raw, room, hotspot, state, path)
            updated, report, cleared = result[0], result[-2], result[-1]
            return (updated, report, cleared, *object_image_selectors(updated, room, hotspot, state, mask))

        native_object_open_add.click(add_second_image,
            [native_state, native_room, native_hotspot, native_object_open_file, native_object_zplane_state],
            [native_state, native_report, *image_select_outputs])
        native_object_third_add.click(add_more_images,
            [native_state, native_room, native_hotspot, native_object_extra_state,
             native_object_third_file, native_object_zplane_state],
            [native_state, native_report, native_object_third_file, *image_select_outputs])
        # Save geometry and the dependent route form in the same response.
        # The report must not advertise completion while a queued old-form
        # refresh is still able to clear a newly typed connection.
        box_route_outputs = [native_box_routes_connections, native_box_routes_note,
                             native_box_routes_loaded, native_box_routes_first,
                             native_box_routes_second]

        def save_walkbox_and_routes(raw, room, index, corners, loaded):
            outcome = native_walkbox_author(raw, room, index, corners, loaded)
            return (*outcome, *native_box_routes_fields(outcome[0], room, None),
                    *native_walkbox_geometry(outcome[0], room, index, None))

        def remove_walkbox_and_routes(raw, room, index, loaded):
            if not raw:
                raise gr.Error("Bitte zuerst ein natives Projekt laden")
            try:
                if type(index) not in (int, float) or not isfinite(index) or index != int(index):
                    raise ValueError("Walkbox-Nummer muss eine ganze Zahl sein")
                index = int(index)
                if refresh_walkbox_geometry_selection(raw, room, index, loaded) is not None:
                    raise ValueError("Bitte die ausgewählte gespeicherte Walkbox abwarten")
                updated = remove_room_walkbox(raw, room, index)
                selected = next(item for item in parse_document(updated).rooms if item.name == room)
                next_index = max(1, min(index, len(selected.walkboxes)))
                suffix = "" if selected.walkboxes else " Ohne Walkboxen bewegt sich Ego frei."
                status = f"Walkbox {index} aus {room} entfernt.{suffix}"
                return (updated, status, next_index, *native_box_routes_fields(updated, room, None),
                        *native_walkbox_geometry(updated, room, next_index, None))
            except ValueError as error:
                raise gr.Error(str(error)) from error

        walkbox_history.track(native_walkbox_remove.click, remove_walkbox_and_routes,
                                    [native_state, native_room, native_walkbox_index,
                                     native_walkbox_geometry_context],
                                    [native_state, native_report, native_walkbox_index, *box_route_outputs,
                                     native_walkbox_corners, native_walkbox_corner,
                                     native_walkbox_geometry_context, native_walkbox_geometry_selection],
                                    concurrency_id="box-routes-editor", concurrency_limit=1)

        bind_walkbox_flags(native_state, native_room, native_walkbox_index, native_report, walkbox_history)
        bind_walkbox_exchange(native_state, native_room, native_report, walkbox_history)
        bind_walkbox_scaling(native_state, native_room, native_walkbox_index, native_report, walkbox_history)
        walkbox_history.bind(native_state, native_room, native_report, native_walkbox_index)
        bind_walkbox_naming(native_state, native_room, native_walkbox_index, native_report, walkbox_history)
        bind_walkbox_group(native_state, native_room, native_report, walkbox_history)

        def save_routes_and_refresh(raw, room, connections, loaded):
            outcome = native_box_routes_author(raw, room, connections, loaded)
            return (*outcome, *native_box_routes_fields(outcome[0], room, None))

        walkbox_history.track(native_walkbox_add.click, save_walkbox_and_routes,
                                 [native_state, native_room, native_walkbox_index, native_walkbox_corners,
                                  native_walkbox_geometry_context],
                                 [native_state, *native_outputs, native_report, *box_route_outputs,
                                  native_walkbox_corners, native_walkbox_corner, native_walkbox_geometry_context,
                                  native_walkbox_geometry_selection],
                                 concurrency_id="box-routes-editor", concurrency_limit=1)
        def save_walkbox_mask(raw, room, index, layer, loaded):
            outcome = native_walkbox_zplane_author(raw, room, index, layer, loaded)
            return (*outcome, *native_walkbox_mask(outcome[0], room, index, None))

        walkbox_history.track(native_zplane_box_add.click, save_walkbox_mask,
                                    [native_state, native_room, native_zplane_box_index,
                                     native_zplane_box_layer, native_walkbox_mask_context],
                                    [native_state, *native_outputs, native_report, native_zplane_box_layer,
                                     native_walkbox_mask_context, native_walkbox_mask_selection],
                                    concurrency_id="walkbox-mask-assignment", concurrency_limit=1)
        walkbox_history.track(native_box_routes_add.click, save_routes_and_refresh,
                                    [native_state, native_room, native_box_routes_connections, native_box_routes_loaded],
                                    [native_state, *native_outputs, native_report, *box_route_outputs],
                                    concurrency_id="box-routes-editor", concurrency_limit=1)
        native_camera_add.click(native_camera_author,
                                [native_state, native_room, native_camera_ego_x,
                                 native_camera_ego_y, native_camera_cues,
                                 native_camera_stationary, native_camera_loaded],
                                [native_state, *native_outputs, native_report])
        walkbox_history.track(native_gate_add.click, native_walkbox_gate_author,
                              [native_state, native_room, native_gate_door, native_gate_box, native_gate_reversible],
                              [native_state, *native_outputs, native_report])
        walkbox_history.track(native_gate_remove.click, native_walkbox_gate_remove,
                                 [native_state, native_room, native_gate_door],
                                 [native_state, *native_outputs, native_report])
        def native_use_fields(raw, room, target, source, previous):
            document = parse_document(raw) if raw else None
            if document is None:
                return gr.update(choices=[], value=None), "", None
            sources = tuple((f"{r.name}: {h.label}", h.id if r.name == room else f"{r.name}::{h.id}")
                            for r in document.rooms for h in r.hotspots if h.pickup)
            rules = [(rule.item_id, rule.response) for r in document.rooms if r.name == room
                     for rule in r.use_rules if rule.target_id == target]
            context = json.dumps((room, target, sources, rules), ensure_ascii=False)
            if previous == context:
                # A queued refresh of the context the editor already shows
                # must not overwrite the chosen source or an unsaved answer.
                return gr.skip(), gr.skip(), gr.skip()
            selected, response = next((rule for rule in rules if rule[0] == source),
                                      rules[0] if rules else (None, ""))
            return gr.update(choices=list(sources), value=selected), response, context

        def native_use_rule_edit(raw, room, target, source, response, remove=False):
            result = native_use_rule_author(raw, room, target, None if remove else source, response, source)
            # Publish the rule, the edited operand and its answer together.
            # State refreshes then see the same context and leave the form alone.
            return (*result, *native_use_fields(result[0], room, target,
                                               None if remove else source, None),
                    inventory_handover_summary(result[0]))
        # Loading/refreshing publishes the selected source and its answer together.
        # Only a committed user selection should replace text in the current form.
        # All answers for this target are already present, so the browser can
        # resolve the selection without a server response arriving out of order.
        use_answer_js = """(room, target, source, snapshot, current) => {
            if (!snapshot) return current;
            const [loadedRoom, loadedTarget, , rules] = JSON.parse(snapshot);
            if (loadedRoom !== room || loadedTarget !== target) return current;
            return rules.find(([item]) => item === source)?.[1] ?? "";
        }"""
        native_use_source.input(
            fn=None, inputs=[native_room, native_hotspot, native_use_source, native_use_context, native_use_response],
            outputs=[native_use_response], js=use_answer_js, queue=False, show_progress="hidden")
        native_use_form = [native_use_source, native_use_response, native_use_context]
        gr.on([native_state.change, native_room.change, native_hotspot.change],
              native_use_fields, [native_state, native_room, native_hotspot, native_use_source, native_use_context],
              native_use_form, preprocess=False, trigger_mode="always_last", show_progress="hidden")
        native_use_save.click(native_use_rule_edit,
                              [native_state, native_room, native_hotspot, native_use_source, native_use_response],
                              [native_state, native_report, *native_use_form, native_use_consumptions],
                              show_progress="minimal", show_progress_on=[native_use_consumptions])
        native_use_remove.click(lambda raw, room, target, source: native_use_rule_edit(raw, room, target, source, "", True),
                                [native_state, native_room, native_hotspot, native_use_source],
                                [native_state, native_report, *native_use_form, native_use_consumptions],
                                show_progress="minimal", show_progress_on=[native_use_consumptions])

        def native_use_consumption_edit(raw, room, target, source, consumes):
            result = native_use_consumption_author(raw, room, target, consumes, source)
            return (*result, inventory_handover_summary(result[0]))

        native_use_consume.click(
            lambda raw, room, target, source: native_use_consumption_edit(raw, room, target, source, True),
            [native_state, native_room, native_hotspot, native_use_source],
            [native_state, native_report, native_use_consumptions],
            show_progress="minimal", show_progress_on=[native_use_consumptions])
        native_use_keep.click(
            lambda raw, room, target, source: native_use_consumption_edit(raw, room, target, source, False),
            [native_state, native_room, native_hotspot, native_use_source],
            [native_state, native_report, native_use_consumptions],
            show_progress="minimal", show_progress_on=[native_use_consumptions])
        native_state.change(inventory_handover_summary,
                            [native_state], [native_use_consumptions], show_progress="hidden")
        walkbox_history.track(native_scal_add.click, native_scal_author,
                              [native_state, native_room, native_scal_slot, native_scal_s1,
                               native_scal_y1, native_scal_s2, native_scal_y2, native_scal_boxes, native_scal_loaded],
                              [native_state, *native_outputs, native_report])
        native_costume_button.click(lambda *args: native_asset_edit(create_costume, *args),
                                    [native_state, native_costume_file, native_costume_name, native_costume_playable],
                                    [native_state, *native_outputs, native_report])
        costume_recovery.click(lambda *args: native_asset_edit(add_recovered_costume, *args),
                               [native_state, costume_recovery_name, costume_source_file, costume_palette_file],
                               [native_state, *native_outputs, native_report])
        bind_linked_costume(native_asset_edit, [native_state, *native_outputs, native_report])
        bind_editable_costume(native_asset_edit, [native_state, *native_outputs, native_report])
        native_frame_button.click(lambda *args: native_asset_edit(add_costume_frame, *args),
                                  [native_state, native_costume_select, native_frame_file, native_frame_id],
                                  [native_state, *native_outputs, native_report])
        bind_costume_layout(native_report)
        bind_named_gesture(native_state, native_costume_select, native_costume_summary)
        bind_hero_sheet(native_state, native_costume_select, native_report, state, native_linked)
        bind_standing_npc(native_state, native_costume_select, native_report)
        bind_costume_skin(native_state, native_costume_select, native_report)
        bind_costume_size(native_state, native_costume_select, native_report)
        native_speaking_save.click(lambda *args: native_asset_edit(set_costume_speaking_pose, *args),
                                   [native_state, native_costume_select, native_speaking_frame],
                                   [native_state, *native_outputs, native_report])
        native_direction_save.click(lambda *args: native_asset_edit(set_costume_direction_speaking_pose, *args),
                                    [native_state, native_costume_select, native_speaking_direction,
                                     native_direction_frame],
                                    [native_state, *native_outputs, native_report])
        native_sequence_save.click(lambda *args: native_asset_edit(set_costume_direction_speaking_sequence, *args),
                                   [native_state, native_costume_select, native_speaking_direction,
                                    native_speaking_sequence],
                                   [native_state, *native_outputs, native_report])
        def direction_frame_choices(raw, name, direction):
            if not raw:
                return gr.update(choices=[], value=None)
            frames = costume_frame_names(raw, name)
            selected = costume_direction_speaking_frame(raw, name, direction)
            return gr.update(choices=frames, value=selected)
        for source in (native_state, native_costume_select, native_speaking_direction):
            source.change(direction_frame_choices,
                          [native_state, native_costume_select, native_speaking_direction],
                          [native_direction_frame])
        def direction_sequence(raw, name, direction):
            if not raw or not name:
                return ""
            return ", ".join(costume_animation_steps(raw, name, "gesture", direction))
        for source in (native_state, native_costume_select, native_speaking_direction):
            source.change(direction_sequence,
                          [native_state, native_costume_select, native_speaking_direction],
                          [native_speaking_sequence])
        def speaking_frame_choices(raw, name):
            frames = costume_frame_names(raw, name) if raw and name else ()
            return gr.update(choices=frames, value=frames[-1] if frames else None)
        native_state.change(speaking_frame_choices, [native_state, native_costume_select],
                            [native_speaking_frame])
        native_costume_select.change(speaking_frame_choices, [native_state, native_costume_select],
                                     [native_speaking_frame])
        def costume_layers(raw, name, selected, before):
            layers = costume_layer_names(raw, name) if raw and name else ()
            default = "body" if "body" in layers else (layers[0] if layers else None)
            named = [("Körper" if key == "body" else key, key) for key in layers]
            positions = [(f"Vor {label}", key) for label, key in named]
            selection = (gr.update(choices=named) if selected in layers
                         else gr.update(choices=named, value=default))
            before_choices = [*positions, ("Ganz hinten", "")]
            insertion = (gr.update(choices=before_choices) if before in (*layers, "")
                         else gr.update(choices=before_choices, value=default or ""))
            return selection, insertion

        gr.on([native_state.change, native_costume_select.change],
              costume_layers, [native_state, native_costume_select, native_anim_layer, native_costume_layer_before],
              [native_anim_layer, native_costume_layer_before], preprocess=False,
              trigger_mode="always_last", show_progress="hidden")
        def costume_layer_track(raw, name, animation, facing, layer):
            if not raw or not name or not layer:
                return gr.skip(), gr.skip()
            selected = next((c for c in parse_document(raw).costumes if c.name == name), None)
            motion = next((a for a in selected.animations if a.name == animation), None) if selected else None
            direction = next((d for d in motion.directions if d.direction == facing), None) if motion else None
            if direction is not None and layer == "body":
                return ", ".join(direction.commands), direction.loop
            track = next((t for t in direction.layers if t.layer == layer), None) if direction else None
            return (", ".join(track.commands), track.loop) if track else ("", False)

        gr.on([native_anim_layer.input, native_anim_direction.input, native_anim_name.change],
              costume_layer_track, [native_state, native_costume_select, native_anim_name,
                                     native_anim_direction, native_anim_layer],
              [native_anim_commands, native_anim_loop], trigger_mode="always_last", show_progress="hidden")
        native_costume_layer_add.click(lambda raw, name, layer, before: native_asset_edit(
                                      add_costume_layer, raw, name, layer, before or None),
                                      [native_state, native_costume_select, native_costume_layer_name,
                                       native_costume_layer_before], [native_state, *native_outputs, native_report])
        def save_costume_animation(raw, name, animation, index, direction, commands, loop, layer):
            result = native_asset_edit(set_costume_animation, raw, name, animation, index,
                                       direction, commands, loop, layer)
            action = "gespeichert" if commands.strip() else "geleert"
            return (*result[:-1], f"Kostümebene {layer}: {animation} / {direction} {action}.")

        native_anim_button.click(save_costume_animation,
                                 [native_state, native_costume_select, native_anim_name,
                                  native_anim_index, native_anim_direction, native_anim_commands,
                                  native_anim_loop, native_anim_layer], [native_state, *native_outputs, native_report])
        native_costume_select.change(lambda raw, name: costume_summary(raw, name)
                                     if raw is not None else "Bitte ein Projekt laden",
                                     [native_state, native_costume_select], [native_costume_summary])
        timeline_options = gr.State(((), ()))

        def timeline_choices(raw, name, current, previous):
            costume = (next((item for item in parse_document(raw).costumes if item.name == name), None)
                       if raw and name else None)
            animations = tuple(item.name for item in costume.animations) if costume else ()
            commands = ((*((frame.id, frame.id) for frame in costume.frames),
                         *((name, name) for name in ("COUNT", "SHOW", "HIDE", "NOP")),
                         *((f"Tonmarke {n}", costume_sound_marker(n)) for n in COSTUME_SOUND_SLOTS))
                        if costume else ())
            selected = (current if current in animations else "gesture" if "gesture" in animations
                        else animations[0] if animations else None)
            # Saving or editing a track does not alter available animations
            # or frames. Do not write a stale selection back to either dropdown.
            return (gr.skip() if animations == previous[0] else gr.update(choices=list(animations), value=selected),
                    gr.skip() if commands == previous[1] else gr.update(choices=list(commands),
                                                                       value=commands[0][1] if commands else None),
                    (animations, commands))

        gr.on([native_state.change, native_costume_select.change], timeline_choices,
              [native_state, native_costume_select, native_timeline_animation, timeline_options],
              [native_timeline_animation, native_timeline_command, timeline_options],
              preprocess=False, trigger_mode="always_last", show_progress="hidden")

        def timeline_editor(raw, name, animation_name, direction, layer):
            if raw is None or not name or not animation_name or not layer:
                return "", 24, "", False
            costume = next((item for item in parse_document(raw).costumes if item.name == name), None)
            animation = next((item for item in costume.animations if item.name == animation_name), None) if costume else None
            commands, loop = costume_layer_track(raw, name, animation_name, direction, layer)
            return (animation_name, animation.index if animation and animation.index is not None else 24,
                    commands, loop)

        def timeline_view(raw, name, animation, direction, layer):
            if raw is None or not name or not animation or not layer:
                return [], gr.update(choices=[], value=None)
            steps = costume_animation_steps(raw, name, animation, direction, layer)
            return (costume_timeline_images(raw, name, animation, direction, layer),
                    gr.update(choices=[(f"{i+1}. {step}", str(i)) for i, step in enumerate(steps)],
                              value="0" if steps else None))

        timeline_context = [native_state, native_costume_select, native_timeline_animation,
                            native_anim_direction, native_anim_layer]
        timeline_cards = [native_timeline_gallery, native_timeline_step]
        timeline_form = [native_anim_name, native_anim_index, native_anim_commands, native_anim_loop]

        # Draw from the same authoritative selection and project state as the
        # form in one response; a second browser event cannot arrive earlier.
        def open_timeline(*context):
            return (*timeline_editor(*context), *timeline_view(*context))

        native_timeline_animation.input(
            open_timeline, timeline_context, [*timeline_form, *timeline_cards],
            trigger_mode="always_last", show_progress="hidden")
        gr.on([native_state.change, native_costume_select.change,
               native_anim_direction.input, native_anim_layer.input],
              timeline_view, timeline_context, timeline_cards,
              trigger_mode="always_last", show_progress="hidden")

        def select_timeline_step(evt: gr.SelectData):
            return evt.index if type(evt.index) is int else None

        def select_costume_timeline_step(evt: gr.SelectData):
            return str(evt.index) if type(evt.index) is int else None

        select_costume_timeline_step.__annotations__["evt"] = gr.SelectData
        native_timeline_gallery.select(select_costume_timeline_step, outputs=[native_timeline_step])

        def timeline_edit(raw, name, animation, direction, layer, step, operation, command):
            if not layer:
                raise gr.Error("Bitte zuerst eine Kostümebene auswählen")
            result = native_asset_edit(edit_costume_timeline, raw, name, animation, direction,
                                       int(step) if step is not None else None, operation, command, layer=layer)
            context = (result[0], name, animation, direction, layer)
            feedback = {"Anhängen": "Schritt angehängt.", "Nach oben": "Schritt nach links verschoben.",
                        "Nach unten": "Schritt nach rechts verschoben.", "Entfernen": "Schritt entfernt."}
            return (*result[:-1], feedback[operation], *open_timeline(*context))

        timeline_outputs = [native_state, *native_outputs, native_report, *timeline_form, *timeline_cards]
        for button, operation in ((native_timeline_append, "Anhängen"),
                                  (native_timeline_up, "Nach oben"),
                                  (native_timeline_down, "Nach unten"),
                                  (native_timeline_remove, "Entfernen")):
            button.click(lambda raw, name, animation, direction, layer, step, command,
                         op=operation: timeline_edit(raw, name, animation, direction, layer,
                                                     step, op, command),
                         [*timeline_context, native_timeline_step, native_timeline_command], timeline_outputs)
        native_preview_button.click(native_animation_preview,
                                    [native_state, native_costume_select, native_timeline_animation,
                                     native_anim_direction, native_preview_duration],
                                    [native_preview_image, native_preview_report])
        native_actor_button.click(lambda raw, actor_id, costume, room, x, y, direction, name:
                                  native_asset_edit(add_actor, raw, actor_id, costume, room,
                                                    x, y, direction, name),
                                  [native_state, native_actor_id, native_costume_select,
                                   native_room, native_actor_x, native_actor_y,
                                   native_actor_direction, native_actor_name],
                                  [native_state, *native_outputs, native_report])
        def native_placement_fields(raw, actor_id):
            document = parse_document(raw) if raw is not None else None
            actor = next((a for a in document.actors if a.id == actor_id), None) if document else None
            return (gr.update(choices=[r.name for r in document.rooms] if document else [],
                              value=actor.room if actor else None),
                    actor.x if actor else None, actor.y if actor else None,
                    actor.direction if actor else None,
                    (actor.id, actor.room, actor.x, actor.y, actor.direction) if actor else None,
                    render_actor_placement_preview(raw, actor.id, actor.room) if actor else None,
                    (actor.id, actor.room) if actor else None)

        native_place_available = gr.State(())

        def native_placement_choices(raw, selected, previous):
            actors = tuple(a.id for a in parse_document(raw).actors) if raw is not None else ()
            # A project save doesn't change who is available. Don't echo a
            # stale actor selection after the user has chosen another figure.
            if actors == previous:
                return gr.skip(), gr.skip()
            actor_id = selected if selected in actors else (actors[0] if actors else None)
            return gr.update(choices=list(actors), value=actor_id), actors

        placement_fields = [native_place_room, native_place_x, native_place_y,
                            native_place_direction, native_place_loaded,
                            native_place_preview, native_place_view]
        native_state.change(native_placement_choices, [native_state, native_place_actor, native_place_available],
                            [native_place_actor, native_place_available],
                            trigger_mode="always_last", show_progress="hidden")
        gr.on([native_state.change, native_place_actor.change], native_placement_fields,
              [native_state, native_place_actor], placement_fields,
              trigger_mode="always_last", show_progress="hidden")
        def native_placement_room_view(raw, actor_id, room):
            document = parse_document(raw) if raw is not None else None
            actor = next((a for a in document.actors if a.id == actor_id), None) if document else None
            image = render_actor_placement_preview(raw, actor_id, room) if actor else None
            x, y = (actor.x, actor.y) if actor and actor.room == room else (None, None)
            return x, y, image, (actor_id, room) if image is not None else None

        native_place_room.input(native_placement_room_view, [native_state, native_place_actor, native_place_room],
                               [native_place_x, native_place_y, native_place_preview, native_place_view])

        def native_placement_pick(raw, actor_id, room, view, evt: gr.SelectData):
            if not raw or view != (actor_id, room):
                raise gr.Error("Bitte zuerst den Zielraum auswählen")
            try:
                x, y = actor_placement_click_position(raw, actor_id, room, evt.index)
                return x, y, render_actor_placement_preview(raw, actor_id, room, (x, y))
            except ValueError as error:
                raise gr.Error(str(error)) from error

        native_placement_pick.__annotations__["evt"] = gr.SelectData
        native_place_preview.select(native_placement_pick,
            [native_state, native_place_actor, native_place_room, native_place_view],
            [native_place_x, native_place_y, native_place_preview])

        def native_placement_numeric_view(raw, actor_id, room, view, x, y):
            if not raw or view != (actor_id, room):
                return gr.skip()
            draft = None
            if all(type(v) in (int, float) and isfinite(v) and v == int(v) for v in (x, y)):
                try:
                    draft = actor_placement_click_position(raw, actor_id, room, (int(x), int(y)))
                except ValueError:
                    pass  # Keep saved markers visible while an incomplete number is edited.
            return render_actor_placement_preview(raw, actor_id, room, draft)

        for control in (native_place_x, native_place_y):
            control.input(native_placement_numeric_view,
                [native_state, native_place_actor, native_place_room, native_place_view, native_place_x, native_place_y],
                [native_place_preview])

        def native_placement_save(raw, actor_id, room, x, y, direction, loaded, view):
            if view != (actor_id, room):
                raise gr.Error("Bitte zuerst den Zielraum auswählen")
            document = parse_document(raw) if raw is not None else None
            actor = next((a for a in document.actors if a.id == actor_id), None) if document else None
            if actor is None or loaded != (actor.id, actor.room, actor.x, actor.y, actor.direction):
                raise gr.Error("Bitte den Actor erneut auswählen und seine Position bearbeiten")
            return native_asset_edit(move_actor, raw, actor_id, room, x, y, direction)

        native_actor_move.click(native_placement_save,
                                [native_state, native_place_actor, native_place_room, native_place_x,
                                 native_place_y, native_place_direction, native_place_loaded, native_place_view],
                                [native_state, *native_outputs, native_report])
        def native_actor_cue_fields(raw, actor_id, field):
            document = parse_document(raw) if raw is not None else None
            actor = next((a for a in document.actors if a.id == actor_id), None) if document else None
            choices = [("Kein Ablauf", "-")]
            if actor:
                choices += [(f"{cue.label} ({cue.room})", cue.id) for cue in document.room_cues
                            if cue.scope == "game"]
            return gr.update(choices=choices, value=(getattr(actor, field) or "-") if actor else "-",
                             interactive=bool(actor))

        def native_actor_cue_edit(raw, actor_id, cue_id, setter, field, message):
            if raw is None:
                raise gr.Error("Bitte zuerst ein natives Projekt öffnen")
            try:
                updated = setter(raw, actor_id, None if cue_id == "-" else cue_id)
            except ValueError as error:
                raise gr.Error(str(error)) from error
            return updated, native_actor_cue_fields(updated, actor_id, field), message

        for field, component, button, setter, message in (
            ("talk_cue", native_talk_cue, native_talk_cue_save, set_actor_talk_cue, "Sprechverhalten gespeichert."),
            ("walk_cue", native_walk_cue, native_walk_cue_save, set_actor_walk_cue, "Laufverhalten gespeichert."),
        ):
            load_cue = lambda raw, actor_id, field=field: native_actor_cue_fields(raw, actor_id, field)
            native_state.change(load_cue, [native_state, native_place_actor], [component])
            native_place_actor.change(load_cue, [native_state, native_place_actor], [component])
            button.click(
                lambda raw, actor_id, cue_id, setter=setter, field=field, message=message:
                native_actor_cue_edit(raw, actor_id, cue_id, setter, field, message),
                [native_state, native_place_actor, component], [native_state, component, native_report],
            )
        native_ego_save.click(lambda raw, costume: native_asset_edit(set_ego_costume, raw, costume),
                              [native_state, native_costume_select],
                              [native_state, *native_outputs, native_report])
        native_ego_reset.click(lambda raw: native_asset_edit(set_ego_costume, raw, None),
                               [native_state], [native_state, *native_outputs, native_report])
        native_state.change(lambda raw: (parse_document(raw).ego_costume or "Standard") if raw is not None else "Standard",
                            [native_state], [native_ego_current])
        def actor_tone_fields(raw, actor_id, slot):
            if raw is None:
                return gr.update(choices=[], value=None)
            document = parse_document(raw)
            actor = next((item for item in document.actors if item.id == actor_id), None)
            choices = [("Ohne Ton", None), *((asset.id, asset.id)
                       for asset in (*document.sound_assets, *document.device_sound_assets))]
            selected = (next((binding.sound_id for binding in actor.costume_sounds if binding.slot == slot), None)
                        if actor is not None else None)
            return gr.update(choices=choices, value=selected)

        gr.on([native_state.change, native_place_actor.change, native_actor_tone_slot.change],
              actor_tone_fields, [native_state, native_place_actor, native_actor_tone_slot],
              [native_actor_tone_asset], queue=False, show_progress="hidden")
        native_actor_tone_save.click(
            lambda raw, actor_id, slot, sound: native_asset_edit(set_actor_costume_sound, raw, actor_id, slot, sound),
            [native_state, native_place_actor, native_actor_tone_slot, native_actor_tone_asset],
            [native_state, *native_outputs, native_report])
        native_actor_costume_save.click(
            lambda raw, actor_id, costume: native_asset_edit(
                set_actor_costume, raw, actor_id, costume),
            [native_state, native_actor, native_costume_select],
            [native_state, *native_outputs, native_report])
        native_actor_talk_save.click(
            lambda raw, actor_id, room, hotspot: native_asset_edit(
                set_actor_talk_target, raw, actor_id, room, hotspot),
            [native_state, native_actor, native_room, native_hotspot],
            [native_state, *native_outputs, native_report])
        native_actor_talk_reset.click(
            lambda raw, actor_id: native_asset_edit(set_actor_talk_target, raw, actor_id, None, None),
            [native_state, native_actor],
            [native_state, *native_outputs, native_report])
        bind_actor_start(native_report)
        native_actor_zclip_save.click(
            lambda raw, actor_id, plane, reset: native_asset_edit(set_actor_initial_zclip, raw, actor_id, plane, reset),
            [native_state, native_actor, native_actor_zclip, native_actor_zclip_reset],
            [native_state, *native_outputs, native_report])
        def native_profile_choices(raw):
            if raw is None:
                return gr.update(choices=[]), gr.update(choices=[])
            doc = parse_document(raw)
            return gr.update(choices=[a.id for a in doc.actors]), gr.update(choices=[r.name for r in doc.rooms])

        def native_profile_value(raw, actor_id, room):
            if raw is None:
                return None, False
            actor = next((a for a in parse_document(raw).actors if a.id == actor_id), None)
            return (dict(actor.room_zclips).get(room), actor.restore_profile_on_entry) if actor else (None, False)

        native_state.change(native_profile_choices, [native_state], [native_profile_actor, native_profile_room])
        native_profile_actor.change(native_profile_value, [native_state, native_profile_actor, native_profile_room], [native_profile_plane, native_profile_restore])
        native_profile_room.change(native_profile_value, [native_state, native_profile_actor, native_profile_room], [native_profile_plane, native_profile_restore])
        native_profile_save.click(lambda raw, actor, room, plane, restore: native_asset_edit(set_actor_room_zclip, raw, actor, room, plane, restore),
                                  [native_state, native_profile_actor, native_profile_room, native_profile_plane, native_profile_restore],
                                  [native_state, *native_outputs, native_report])
        def native_room_update(raw, room, kind):
            if raw is None:
                return gr.update(), gr.update(), gr.update(), gr.update()
            rooms, objects, actors = project_choices(raw, room)
            animations = actor_animations(raw, actors[0] if actors else None)
            return (gr.update(choices=objects, value=objects[0] if objects else None),
                    gr.update(choices=action_target_choices(raw, room, kind),
                              value=None if kind in ("Gesprochene Zeile", THOUGHT_KIND, MODAL_TEXT_KIND, "Objekt umbenennen", OBJECT_MOVEMENT_KIND, STAMP_ROOM_OBJECT, *CAMERA_SAVED_KINDS, *SAVED_ACTOR_POSITION_KINDS, *value_source_actions, SHUFFLE_STATE_LIST_KIND, ROOM_CYCLE_SPEED_KIND, ROOM_PALETTE_SWITCH_KIND, ROOM_PALETTE_TRANSITION_KIND, ACTOR_COSTUME_CHANGE_KIND, *COSTUME_CACHE_KINDS, *ROOM_CACHE_KINDS, *NAMED_TARGET_KINDS, WAIT_ROOM_OBJECT_KIND, START_ROOM_OBJECT_KIND, STOP_ROOM_OBJECT_KIND, REMOVE_PLACED_PROP_KIND, *SOUND_EFFECT_KINDS, *MUSIC_GROUP_ACTIONS, *MUSIC_PART_ACTIONS.values(), *MUSIC_PLAYBACK_ACTIONS.values(), QUEUE_MUSIC_KIND)
                              else "fixed" if kind == MASTER_MUSIC_LEVEL_SET
                              else "text-default" if kind in ROOM_TEXT_LAYOUT_KINDS
                              else objects[0] if objects else room),
                    gr.update(choices=action_source_choices(raw, room, kind),
                              value=actors[0] if actors and kind not in (*value_source_actions, *MUSIC_GROUP_ACTIONS, QUEUE_MUSIC_KIND, THOUGHT_KIND) else None),
                    gr.update(choices=animations, value=animations[0] if animations else None)
                    if kind not in (NAMED_CALCULATION_KIND, CALCULATE_GAME_VALUE_KIND, GAME_VALUE_GAP_KIND, ROOM_POINT_DISTANCE_KIND) else gr.skip())

        def native_action_actor_ids(raw, room, kind):
            document = parse_document(raw)
            if kind in ("Actor-Raumtransfer mit Z-Clipping", ACTOR_LEAVE_KIND, ACTOR_COSTUME_CHANGE_KIND, PLACE_OBJECT_KIND, *SAVED_ACTOR_POSITION_KINDS, *INVENTORY_HANDOFF_KINDS):
                actors = tuple(a.id for a in document.actors)
            elif kind in (*speech_actions, "Actor Z-Clipping", "Actor laufen lassen", *NAMED_TARGET_KINDS, STOP_ACTOR_KIND, "Auf Actor warten", WAIT_ACTOR_REDRAW_KIND, WAIT_ACTOR_DRAW_IDLE_KIND, WAIT_ANIMATION_MARKER_KIND, "Actor animieren", *MOVEMENT_ANIMATION_KINDS, "Actor drehen", TURN_FIGURE_KIND, *ACTOR_SCALE_KINDS, *ACTOR_PACING_KINDS, ACTOR_PALETTE_KIND, ACTOR_DRAW_LAYER_KIND, ACTOR_ELEVATION_KIND, ACTOR_SHADOW_ON_KIND, ACTOR_SHADOW_OFF_KIND, ACTOR_VALUE_READ_KIND, ACTOR_VALUE_SET_KIND, "Actor Sprechfarbe", "Actor Sprechtext-Position", "Kamera folgt Actor", "Actor versetzen"):
                from .scumm_project import TransferActorZClipStep
                transferred = {step.actor_id for sequence in document.interaction_sequences
                               for step in sequence.steps
                               if isinstance(step, TransferActorZClipStep) and step.room == room}
                actors = tuple(a.id for a in document.actors if a.room == room or a.id in transferred)
            else:
                actors = project_choices(raw, room)[2]
            return actors

        def action_source_choices(raw, room, kind):
            if kind in MUSIC_GROUP_ACTIONS:
                return []
            if kind == SWITCH_PLAYER_KIND:
                return [("Ursprüngliche Spielfigur", ORIGINAL_PLAYER),
                        *((actor.display_name or actor.id, actor.id) for actor in parse_document(raw).actors)]
            if kind == ACTOR_RENAME_KIND:
                return [(actor.display_name or actor.id, actor.id) for actor in parse_document(raw).actors]
            if kind == CAPTION_COPY_KIND:
                return glyph_code_choices(parse_document(raw))
            if kind in CAPTION_ACTIONS:
                return ([(name, name) for name in caption_value_names(parse_document(raw))]
                        if kind == CAPTION_APPLY_KIND else [])
            if kind == REMAP_SHARED_ROOM_ROUTE_KIND:
                return [(item.label, item.id) for item in parse_document(raw).shared_room_routes]
            if kind in (ACTION_ROOM_IMAGE_KIND, RESTORE_ACTION_LABEL_KIND):
                # The control is hidden and ignored when restoring the label.
                # Retain this room's valid sources while switching actions:
                # a browser may still submit the previous value once.
                area = next((item for item in parse_document(raw).rooms if item.name == room), None)
                return [(f"{h.label or h.id} ({h.id})", h.id) for h in area.hotspots
                        if h.sprite_pixels is not None] if area else []
            if kind == HELD_KEY_ACTION:
                return [(label, label) for label in HELD_KEY_NAMES]
            if kind in (ACTOR_VALUE_READ_KIND, ACTOR_VALUE_SET_KIND, ACTOR_APPROACH_WIDTH_SET, ACTOR_APPROACH_WIDTH_READ, ACTOR_RESET_KIND, HOLD_FIGURE_FACING_KIND, RELEASE_FIGURE_FACING_KIND, *ACTOR_PATH_KINDS):
                return [(actor.id, actor.id) for actor in parse_document(raw).actors]
            if kind in ROOM_BOX_ACTIONS:
                return walkbox_condition_choices(parse_document(raw), room)
            if kind == ACTION_POSITION_KIND:
                actions = [*SCREEN_VERBS.items(), *((a.id, a.label) for a in parse_document(raw).custom_verbs)]
                return [(f"{label} · {axis_label}", f"{verb}:{axis}")
                        for verb, label in actions for axis, (axis_label, _) in ACTION_POSITION_AXES.items()]
            if kind == ACTOR_AT_POINT_KIND:
                return [("Beliebige Figur", ANY_ACTOR), *((a.display_name or a.id, a.id) for a in parse_document(raw).actors)]
            if kind in (SCREEN_ACTION_VALUE_KIND, PLAYFIELD_PIXEL_VALUE, PALETTE_LOOKUP_KIND):
                return []
            if kind == CALENDAR_VALUE_KIND:
                return [(label, part) for part, (label, _) in CALENDAR_PARTS.items()]
            if kind == MUSIC_QUEUE_VALUE_KIND:
                return [(label, label) for label, _ in MUSIC_QUEUE_QUERIES.values()]
            if kind in (MUSIC_STATUS_VALUE_KIND, QUEUE_MUSIC_KIND):
                return [(asset.id, asset.id) for asset in parse_document(raw).music_assets]
            if kind == GAME_STATE_VALUE_KIND:
                return list(game_state_source_choices(parse_document(raw), room))
            if kind == OBJECT_DIRECTION_VALUE_KIND:
                d = parse_document(raw)
                area = next((item for item in d.rooms if item.name == room), None)
                return [(h.label or h.id, h.id) for h in area.hotspots] if area else []
            if kind == ROOM_POSITION_VALUE_KIND:
                d = parse_document(raw)
                area = next((item for item in d.rooms if item.name == room), None)
                actors = [(a.display_name or a.id, a.id) for a in d.actors]
                objects = [(h.label or h.id, h.id) for h in area.hotspots] if area else []
                return [
                    *[(f"{label} · {axis.upper()} (Figur)", f"actor:{axis}:{subject}")
                      for label, subject in actors for axis in ("x", "y")],
                    *[(f"{label} · {caption}", f"{family}:{axis}:{subject}")
                      for label, subject in objects
                      for family, axis, caption in (
                          ("object", "x", "X (Objekt-Anlaufpunkt)"),
                          ("object", "y", "Y (Objekt-Anlaufpunkt)"),
                          *(("object-image", axis, caption) for axis, caption in OBJECT_IMAGE_MEASURES.items()),
                      )],
                ]
            if kind in value_source_actions:
                return action_target_choices(raw, room, kind)
            if kind in speech_actions:
                allowed = set(native_action_actor_ids(raw, room, kind))
                actors = [(a.display_name or a.id, a.id) for a in parse_document(raw).actors if a.id in allowed]
                return [("Spielfigur", current_speaker), *actors]
            return [("Ego (für gesprochene Zeile)", None),
                    *((name, name) for name in native_action_actor_ids(raw, room, kind))]

        def native_transfer_actor_choices(raw, room, kind, selected):
            if raw is None or kind in MUSIC_GROUP_ACTIONS:
                return gr.skip()
            choices = action_source_choices(raw, room, kind)
            if kind == RESTORE_ACTION_LABEL_KIND:
                return gr.update(choices=choices, value=None)
            if kind in (*value_source_actions, REMAP_SHARED_ROOM_ROUTE_KIND, ACTION_ROOM_IMAGE_KIND, SWITCH_PLAYER_KIND):
                return (gr.update(choices=choices) if any(value == selected for _, value in choices)
                        else gr.update(choices=choices, value=None))
            actors = [value for _, value in choices if value is not None]
            if kind in speech_actions:
                return (gr.update(choices=choices) if selected in actors
                        else gr.update(choices=choices, value=current_speaker))
            # A late refresh may describe a previous valid actor. Update the
            # choices without restoring that value over the user's new choice.
            if kind in NAMED_TARGET_KINDS or selected in actors:
                return gr.update(choices=choices)
            fallback = actors[0] if actors else None
            return gr.update(choices=choices, value=fallback)

        # A queued choice refresh may contain the old actor value after the
        # room's choices have changed. This read-only callback validates the
        # selection against the authoritative document instead of the stale UI.
        # Loading an authored step sets its Actor choices and value together.
        # Only a manual action-kind change needs a separate refresh.
        native_kind.input(native_transfer_actor_choices,
                          [native_state, native_room, native_kind, native_actor], [native_actor],
                          preprocess=False, queue=False, trigger_mode="always_last", show_progress="hidden")

        def action_runtime_help(kind):
            if kind == TEXT_CHARSET_RELEASE_KIND:
                return gr.update(value="Direkt nach „Standard-Spielschrift verwenden“ und einer festen "
                                       "Raummeldung einsetzen. Die sichtbare Schrift bleibt gleich.", visible=True)
            if kind == TEXT_CHARSET_PRELOAD_KIND:
                return gr.update(value="Bereitet die alternative Schrift vor. Die angezeigte Schrift "
                                       "ändert sich erst mit „Alternative Spielschrift verwenden“.", visible=True)
            if kind == MUSIC_PLAYBACK_ACTIONS["tempo"]:
                return gr.update(value="0 % hält den Takt an; ein Ton kann noch stehen bleiben. "
                                       "100 % setzt im normalen Tempo fort. Das Stück wird nicht neu gestartet.",
                                 visible=True)
            if kind == MUSIC_PLAYBACK_ACTIONS["pitch"]:
                return gr.update(value="Verschiebt die Tonhöhe gegenüber dem Original. "
                                       "0 Halbtöne stellt die ursprüngliche Tonhöhe wieder her.", visible=True)
            if kind == MUSIC_PLAYBACK_ACTIONS["pan"]:
                return gr.update(value="Verschiebt ein laufendes Stück im Stereo-Klangbild. "
                                       "Negative Werte verschieben nach links, positive nach rechts. "
                                       "0 stellt die Verteilung aus der MIDI-Datei wieder her.", visible=True)
            if kind == MUSIC_PLAYBACK_ACTIONS["branch_hook"]:
                return gr.update(value="Die Musik läuft bis zur passenden eingebetteten Marke weiter "
                                       "und folgt dann der dort festgelegten Fortsetzung. "
                                       "Ohne passende Marke läuft sie unverändert weiter.", visible=True)
            if kind == MUSIC_PLAYBACK_ACTIONS["priority"]:
                return gr.update(value="Bei knappen Wiedergabeplätzen hat das laufende Stück mit dem "
                                       "höheren Wert Vorrang. Unveränderte Stücke starten normalerweise "
                                       "mit 128. Der Vorrang ändert nicht die Lautstärke.", visible=True)
            if kind in MUSIC_PART_ACTIONS.values():
                return gr.update(value="Ändert nur den gewählten Kanal eines bereits laufenden MIDI-Stücks.",
                                 visible=True)
            if kind == WAIT_ACTOR_DRAW_IDLE_KIND:
                return gr.update(value="Speichert 1, wenn die Figur gerade kein neues Zeichnen anfordert. "
                                       "Speichert 0 bei Fristablauf oder wenn die Figur nicht zeichnen kann. "
                                       "Die Interaktion muss ohne Escape-Überspringen laufen. "
                                       "Dies ist kein Wartepunkt für das Ende einer Animation.", visible=True)
            if kind == WAIT_ACTOR_REDRAW_KIND:
                return gr.update(value="Wartet, bis die Figur im aktuellen Raum neu gezeichnet ist. "
                                       "Wartet nicht auf das Ende ihrer Animation oder Bewegung.", visible=True)
            if kind == TURN_FIGURE_KIND:
                return gr.update(value="Startet eine Wendung am aktuellen Platz. Mit „Auf Actor warten“ "
                                       "läuft die Szene erst nach der Wendung weiter.", visible=True)
            if kind in ACTOR_PATH_KINDS:
                return gr.update(value="Gilt nur für die gewählte Figur. Die Engine setzt die erzwungene "
                                       "Verdeckung zurück; beim erneuten Binden gelten Laufbereiche und Perspektive wieder.",
                                 visible=True)
            if kind in (HOLD_FIGURE_FACING_KIND, RELEASE_FIGURE_FACING_KIND):
                return gr.update(value="Steuert automatische und gestartete Wendungen; "
                                       "eine ausdrücklich sofort gesetzte Blickrichtung bleibt möglich.", visible=True)
            if any(operation.startswith("hard_") and label == kind
                   for operation, label in GAMEPLAY_CONTROL_LABELS.items()):
                return gr.update(value="Ersetzt ältere Sperren für genau diesen Kanal. "
                                       "Der andere Kanal bleibt unverändert.", visible=True)
            if kind == CAPTION_COPY_KIND:
                return gr.update(value="Die Zeichen bis zum ersten leeren Codeplatz werden übernommen. "
                                       "Bei einem Steuerzeichen oder zu langem Text bleibt der vorige Textwert unverändert.",
                                 visible=True)
            if kind in (ACTOR_APPROACH_WIDTH_SET, ACTOR_APPROACH_WIDTH_READ):
                return gr.update(value="Die Breite bestimmt, wie weit andere Figuren ohne ausdrücklich gewählten "
                                       "Abstand vor dieser Figur stehen bleiben. Das Kostümbild bleibt unverändert.",
                                 visible=True)
            if kind == STOP_OTHER_SCRIPTS_KIND:
                return gr.update(value="Beendet alle anderen laufenden Abläufe, auch im Hintergrund. "
                                       "Deren Abbruchschritte laufen nicht. Dieser Ablauf geht weiter.",
                                 visible=True)
            if kind == MASTER_MUSIC_LEVEL_SET:
                return gr.update(value="Gilt für alle MIDI-Musikstücke. Spieltöne und Stimmen behalten ihren Pegel. "
                                       "Wenn du einen Spielwert auswählst, gilt dieser statt der festen Zahl.",
                                 visible=True)
            if kind == STOP_ALL_MUSIC_KIND:
                return gr.update(value="Stoppt alle MIDI-Musikstücke. Spieltöne und Sprachausgabe werden nicht abgeschnitten.",
                                 visible=True)
            if kind == "Musik stoppen":
                return gr.update(value="Wähle ein Musikstück für einen gezielten Stopp. Ohne Auswahl stoppt dieser bisherige Befehl auch die Spieltöne.",
                                 visible=True)
            if kind == CHOICE_GAME_VALUE_KIND:
                return gr.update(value="Die Auswahl 1 verwendet die erste Zeile, 2 die zweite und so weiter. "
                                       "Pro Zeile eine Zahl eingeben oder einen Spielwert hinzufügen. "
                                       "Bei einer leeren Liste oder ungültigen Auswahl gilt der Ersatzwert. Ohne Ersatzwert bleibt das Ziel unverändert.",
                                 visible=True)
            if kind == ACTOR_ELEVATION_KIND:
                return gr.update(value="Positive Werte heben das Bild an, negative senken es ab. "
                                       "Bodenposition, Laufzone und Größe bleiben unverändert.", visible=True)
            if kind == ACTOR_DRAW_LAYER_KIND:
                return gr.update(value="0 zeichnet nach Bodenhöhe. Kleinere Werte zeichnen weiter vorn, "
                                       "größere weiter hinten. Die Raumverdeckung bleibt unverändert.", visible=True)
            if kind == MUSIC_WAIT_KIND:
                return gr.update(value="Die Szene wartet auf die laufende Raummusik. Ist der Schlag "
                                       "schon erreicht, stoppt die Musik oder springt sie zurück, "
                                       "läuft die Szene sofort weiter.", visible=True)
            if kind == "Raumwechsel-Effekte einstellen":
                from .scumm_room_transitions import room_transition_choices
                entry = "; ".join(f"{number} = {label}" for label, number in room_transition_choices(incoming=True))
                exit_choice = "; ".join(f"{number} = {label}" for label, number in room_transition_choices(incoming=False))
                return gr.update(value=f"**Gilt für folgende Raumwechsel**, bis eine andere Einstellung gesetzt wird. "
                                        f"\n\n**Einblenden:** {entry}.\n\n**Ausblenden:** {exit_choice}. "
                                        "0 und 0 setzen keinen Übergang.", visible=True)
            if kind == ACTOR_RESET_KIND:
                return gr.update(value="Ein vollständiger Reset stellt die SCUMM-Standardwerte wieder her, "
                                       "nicht die Projekt-Startwerte. Raum, Position und Kostüm bleiben gleich.",
                                 visible=True)
            if kind == ACTOR_LEAVE_KIND:
                return gr.update(value="Die Figur verlässt die aktuelle Szene, behält aber Kostüm und Inventar. "
                                       "Die gesteuerte Spielfigur bleibt im Raum. Mit „An einem Raumobjekt platzieren“ "
                                       "kann die Figur zurückkehren.", visible=True)
            if kind == STOP_ACTOR_KIND:
                return gr.update(value="Beendet den laufenden Weg am aktuellen Platz. "
                                       "Die Figur nimmt ihre Ruheanimation ein.", visible=True)
            if kind == WAIT_ANIMATION_MARKER_KIND:
                return gr.update(value="Die Szene läuft weiter, sobald die Figur den Marker erreicht, "
                                       "den Raum verlässt oder die maximale Wartezeit abläuft.", visible=True)
            if kind == SHUFFLE_STATE_LIST_KIND:
                return gr.update(value="Die gewählten Plätze werden neu gemischt. Werte bleiben erhalten; "
                                       "Plätze außerhalb der Auswahl ändern sich nicht.", visible=True)
            if kind in MOVEMENT_ANIMATION_KINDS:
                return gr.update(value="Wählt eine Animation für die nächste Bewegung oder Ruhepose. "
                                       "Die Figur bewegt sich dadurch nicht. Ein Kostümwechsel lädt wieder "
                                       "die Standardanimationen dieses Kostüms.", visible=True)
            if kind == WAIT_ROOM_OBJECT_KIND:
                return gr.update(value="Die Szene läuft weiter, sobald das andere Objekt seine Aktion beendet "
                                       "oder die Frist abläuft. Die Warteaktion stoppt das Objekt nicht.", visible=True)
            if kind == REMOVE_PLACED_PROP_KIND:
                return gr.update(value="Entfernt nur die im aktuellen Raum eingesetzte Requisite. "
                                       "Im Ursprungsraum bleibt sie unverändert.", visible=True)
            if kind == STOP_ROOM_OBJECT_KIND:
                return gr.update(value="Bricht die laufende Aktion des gewählten Raumobjekts ab. "
                                       "Bereits ausgeführte Schritte und andere Abläufe bleiben bestehen.", visible=True)
            if kind == START_ROOM_OBJECT_KIND:
                return gr.update(value="Startet die vorhandene Aktion eines anderen Raumobjekts. "
                                       "Wenn es bereits aktiv ist, läuft seine Aktion weiter.", visible=True)
            if kind == ROOM_CUE_WAIT:
                return gr.update(value="Die Szene läuft weiter, wenn dieser Hintergrundablauf endet "
                                       "oder die Frist abläuft. Die Warteaktion stoppt ihn nicht.", visible=True)
            if kind not in ("Bild ausblenden", "Bild einblenden"):
                return gr.update(visible=False)
            direction = ("129 = sofort in Raumfarbe 0 ausblenden; nur mit schwarzer Raumfarbe 0 wird das Bild schwarz. 0 blendet nicht sichtbar aus."
                         if kind == "Bild ausblenden"
                         else "0 oder 129 = sofort sichtbar; 130–133 sind zusätzlich als Scroll-Effekte möglich.")
            return gr.update(value=f"**Blendeffekt:** 128 = Pixelblende; 1–6, 134 und 135 = weitere Muster. {direction}",
                             visible=True)

        native_kind.change(action_runtime_help, [native_kind], [native_fade_help],
                           trigger_mode="always_last", show_progress="hidden")

        def native_action_field_labels(kind):
            if kind in CAPTION_ACTIONS:
                return (*[gr.update(visible=False) for _ in range(3)],
                        gr.update(label="Text", visible=kind == CAPTION_SET_KIND), gr.update(visible=False),
                        gr.update(label="Spielaktion" if kind == CAPTION_APPLY_KIND else "Name des Textwerts",
                                  visible=True, allow_custom_value=kind in (CAPTION_SET_KIND, CAPTION_COPY_KIND)),
                        gr.update(label="Zeichencodes aus Liste oder Tabellenzeile" if kind == CAPTION_COPY_KIND else "Textwert",
                                  visible=kind in (CAPTION_APPLY_KIND, CAPTION_COPY_KIND)),
                        gr.update(visible=False))
            if kind == ACTOR_RESET_KIND:
                return (*[gr.update(visible=False) for _ in range(5)],
                        gr.update(label="Was soll zurückgesetzt werden?", visible=True, allow_custom_value=False),
                        gr.update(label="Figur", visible=True), gr.update(visible=False))
            if kind in (STOP_ACTOR_KIND, ACTOR_LEAVE_KIND, *MOVEMENT_ANIMATION_KINDS):
                return (*[gr.update(visible=False) for _ in range(6)],
                        gr.update(label="Figur", visible=True), gr.update(visible=kind not in (STOP_ACTOR_KIND, ACTOR_LEAVE_KIND)))
            if kind == CHOICE_GAME_VALUE_KIND:
                return (gr.update(label="Ersatzwert (optional)", visible=True),
                        gr.update(visible=False), gr.update(visible=False),
                        gr.update(label="Auswahlliste (eine Zeile pro Platz)", lines=4,
                                  placeholder="Zum Beispiel: 41, 7 und 83 in drei Zeilen", visible=True),
                        gr.update(visible=False),
                        gr.update(label="Zielwert (neue Variable als var:Name)", visible=True),
                        gr.update(label="Auswahlwert (Platznummer)", visible=True), gr.update(visible=False))
            if kind == CAMERA_BOUND_KIND:
                return (gr.update(visible=False),
                        gr.update(label="Linke Kameragrenze (X)", visible=True, precision=0),
                        gr.update(label="Rechte Kameragrenze (X)", visible=True, precision=0),
                        *[gr.update(visible=False) for _ in range(5)])
            if kind == CAMERA_RELEASE_KIND:
                return tuple(gr.update(visible=False) for _ in range(8))
            if kind in CAMERA_SAVED_KINDS:
                return (*[gr.update(visible=False) for _ in range(5)],
                        gr.update(label="X-Spielwert", visible=True, allow_custom_value=False),
                        gr.update(visible=False), gr.update(visible=False))
            if kind in SAVED_ACTOR_POSITION_KINDS:
                return (*[gr.update(visible=False) for _ in range(5)],
                        gr.update(label="X-Spielwert", visible=True, allow_custom_value=False),
                        gr.update(label="Figur", visible=True), gr.update(visible=True))
            if kind == ROOM_POINT_DISTANCE_KIND:
                return (gr.update(visible=False),
                        gr.update(label="Fester Raumpunkt: X", visible=True, precision=0),
                        gr.update(label="Fester Raumpunkt: Y", visible=True, precision=0),
                        gr.update(visible=False), gr.update(visible=False),
                        gr.update(label="Abstand speichern in", visible=True),
                        gr.update(label="Gemerkter Raumpunkt: X-Spielwert", visible=True),
                        gr.update(visible=True))
            if kind == NAMED_CALCULATION_KIND:
                return (*[gr.update(visible=False) for _ in range(5)],
                        gr.update(label="Ergebnis speichern in", visible=True, allow_custom_value=False),
                        gr.update(visible=False), gr.update(visible=False))
            if kind == CALCULATE_GAME_VALUE_KIND:
                return (*[gr.update(visible=False) for _ in range(5)],
                        gr.update(label="Ergebnis speichern in", visible=True, allow_custom_value=False),
                        gr.update(label="Erster Spielwert oder Zahl", visible=True, allow_custom_value=True),
                        gr.update(visible=True))
            if kind == GAME_VALUE_GAP_KIND:
                return (*[gr.update(visible=False) for _ in range(5)],
                        gr.update(label="Abweichung speichern in", visible=True),
                        gr.update(label="Erster Spielwert", visible=True), gr.update(visible=True))
            if kind == HELD_KEY_ACTION:
                return (*[gr.update(visible=False) for _ in range(5)],
                        gr.update(label="Zielwert (0 = losgelassen, 1 = gehalten)", visible=True,
                                  allow_custom_value=True),
                        gr.update(label="Spieltaste", visible=True), gr.update(visible=False))
            if kind in (ACTOR_APPROACH_WIDTH_SET, ACTOR_APPROACH_WIDTH_READ):
                read = kind == ACTOR_APPROACH_WIDTH_READ
                return (gr.update(label="Annäherungsbreite", visible=not read, precision=0),
                        *[gr.update(visible=False) for _ in range(4)],
                        gr.update(label="Zielwert", visible=read, allow_custom_value=True),
                        gr.update(label="Figur", visible=True), gr.update(visible=False))
            if kind in (ACTOR_VALUE_READ_KIND, ACTOR_VALUE_SET_KIND):
                read = kind == ACTOR_VALUE_READ_KIND
                return (gr.update(label="Zahlenwert", visible=not read, precision=0),
                        gr.update(label="Platz der Figur (1–27)", visible=True, precision=0),
                        gr.update(visible=False), gr.update(visible=False), gr.update(visible=False),
                        gr.update(label="Figurenwert speichern in", visible=read, allow_custom_value=True),
                        gr.update(label="Figur", visible=True), gr.update(visible=False))
            if kind in ROOM_BOX_ACTIONS:
                query = ROOM_BOX_ACTIONS[kind]
                point = query is not RoomBoxQueryKind.ATTRIBUTES
                label = {RoomBoxQueryKind.CONTAINS: "Ergebnis speichern (0 = nein, 1 = ja)",
                         RoomBoxQueryKind.FIND: "Laufbereichsnummer speichern (−1 = kein Treffer)",
                         RoomBoxQueryKind.ATTRIBUTES: "Laufbereich-Eigenschaften speichern"}[query]
                return (gr.update(visible=False),
                        gr.update(label="Raumpunkt: X", visible=point, precision=0),
                        gr.update(label="Raumpunkt: Y", visible=point, precision=0),
                        gr.update(visible=False), gr.update(visible=False),
                        gr.update(label=label, visible=True, allow_custom_value=True),
                        gr.update(label="Laufbereich", visible=query is not RoomBoxQueryKind.FIND),
                        gr.update(visible=False))
            if kind == PALETTE_LOOKUP_KIND:
                return (*[gr.update(visible=False) for _ in range(5)],
                        gr.update(label="Zielwert", visible=True, allow_custom_value=True),
                        gr.update(visible=False), gr.update(visible=False))
            if kind == ACTOR_AT_POINT_KIND:
                return (gr.update(visible=False),
                        gr.update(label="Raumpunkt: X", visible=True, precision=0),
                        gr.update(label="Raumpunkt: Y", visible=True, precision=0),
                        gr.update(visible=False), gr.update(visible=False),
                        gr.update(label="Ergebnis speichern (0 oder 1)", visible=True,
                                  allow_custom_value=True),
                        gr.update(label="Figur (leer: beliebige Figur)", visible=True),
                        gr.update(visible=False))
            if kind == PLAYFIELD_PIXEL_VALUE:
                return (gr.update(visible=False),
                        gr.update(label="Punkt im Spielbild: X", visible=True, precision=0),
                        gr.update(label="Punkt im Spielbild: Y", visible=True, precision=0),
                        gr.update(visible=False), gr.update(visible=False),
                        gr.update(label="Palettenindex speichern in (0–255)", visible=True,
                                  allow_custom_value=True),
                        gr.update(visible=False), gr.update(visible=False))
            if kind == SCREEN_ACTION_VALUE_KIND:
                return (*[gr.update(visible=False) for _ in range(5)],
                        gr.update(label="Zielwert (neue Variable als var:Name)", visible=True,
                                  allow_custom_value=True),
                        gr.update(visible=False), gr.update(visible=False))
            if kind == MASTER_MUSIC_LEVEL_SET:
                return (gr.update(label="Fester Musik-Gesamtpegel (0–127)", visible=True, precision=0),
                        *[gr.update(visible=False) for _ in range(4)],
                        gr.update(label="Pegel übernehmen aus", visible=True, allow_custom_value=False),
                        gr.update(visible=False), gr.update(visible=False))
            if kind == MASTER_MUSIC_LEVEL_READ:
                return (*[gr.update(visible=False) for _ in range(5)],
                        gr.update(label="Gesamtpegel speichern in", visible=True, allow_custom_value=True),
                        gr.update(visible=False), gr.update(visible=False))
            if kind in value_source_actions:
                return (*[gr.update(visible=False) for _ in range(5)],
                        gr.update(label=("Status speichern: 0 = aus, 1 = aktiv, 2 = wartet"
                                         if kind == MUSIC_STATUS_VALUE_KIND else "Zielwert (neue Variable als var:Name)"),
                                  visible=True, allow_custom_value=True),
                        gr.update(label={GAME_STATE_VALUE_KIND: "Objektzustand oder Inventaranzahl",
                                         ROOM_POSITION_VALUE_KIND: "Position oder Objektmaß",
                                         OBJECT_DIRECTION_VALUE_KIND: "Raumobjekt (West 0, Ost 1, Süd 2, Nord 3)",
                                         CALENDAR_VALUE_KIND: "Teil der lokalen Spieluhr",
                                         ACTION_POSITION_KIND: "Spielaktion und Koordinate",
                                         MUSIC_STATUS_VALUE_KIND: "Musikstück",
                                         MUSIC_QUEUE_VALUE_KIND: "Welche Vormerkungsinformation?"}.get(kind, "Wert übernehmen aus"),
                                  visible=True), gr.update(visible=False))
            if kind == SHUFFLE_STATE_LIST_KIND:
                return (gr.update(label="Erster Platz", visible=True),
                        gr.update(label="Letzter Platz", precision=0, visible=True),
                        *[gr.update(visible=False) for _ in range(3)],
                        gr.update(label="Werteliste", visible=True, allow_custom_value=False),
                        gr.update(visible=False), gr.update(visible=False))
            if kind == "Spielvariable zufällig setzen":
                return (gr.update(label="Kleinster Zufallswert", visible=True),
                        gr.update(label="Größter Zufallswert", precision=0, visible=True),
                        *[gr.update(visible=False) for _ in range(3)],
                        gr.update(label="Spielvariable (neue Variable als var:Name)", visible=True, allow_custom_value=True),
                        gr.update(visible=False), gr.update(visible=False))
            if kind == VERB_PRESENTATION_KIND:
                return (*[gr.update(visible=False) for _ in range(3)],
                        gr.update(label="Neuer Name (leer: unverändert)", placeholder="Name im Spiel", visible=True),
                        gr.update(visible=False), gr.update(label="Spielverb", visible=True, allow_custom_value=False),
                        gr.update(visible=False), gr.update(visible=False))
            if kind in ROOM_NOTICE_KINDS:
                if kind == MODAL_TEXT_KIND:
                    target = gr.update(label="Gedrückte Taste speichern in (optional)", visible=True,
                                       allow_custom_value=True, info="Einen Spielwert wählen oder benennen. Eingabe: 13; Escape: 27.")
                    return (*[gr.update(visible=False) for _ in range(5)], target,
                            gr.update(visible=False), gr.update(visible=False))
                target = (gr.update(label="Farbe aus der Spielpalette", visible=True, allow_custom_value=False)
                          if kind in ROOM_TEXT_LAYOUT_KINDS else gr.update(visible=False))
                return (*[gr.update(visible=False) for _ in range(5)], target,
                        gr.update(visible=False), gr.update(visible=False))
            if kind in (ACTOR_DRAW_LAYER_KIND, ACTOR_ELEVATION_KIND):
                label = ("Höhe über dem Boden (Pixel, 0 = Bodenhöhe)" if kind == ACTOR_ELEVATION_KIND
                         else "Zeichenreihenfolge (0 = nach Bodenhöhe)")
                return (gr.update(label=label, precision=0, visible=True),
                        *[gr.update(visible=False) for _ in range(5)],
                        gr.update(label="Figur", visible=True), gr.update(visible=False))
            if kind == WAIT_ROOM_OBJECT_KIND:
                return (gr.update(label="Maximale Wartezeit (Sekunden)", precision=0, visible=True),
                        *[gr.update(visible=False) for _ in range(4)],
                        gr.update(label="Anderes Objekt im Raum", visible=True, allow_custom_value=False),
                        gr.update(visible=False), gr.update(visible=False))
            if kind == ROOM_CUE_WAIT:
                return (gr.update(label="Maximale Wartezeit (Sekunden)", visible=True),
                        *[gr.update(visible=False) for _ in range(7)])
            if kind in ROOM_CUE_KINDS:
                return (*[gr.update(visible=False) for _ in range(5)],
                        gr.update(visible=False),
                        gr.update(visible=False), gr.update(visible=False))
            if kind in (START_ROOM_OBJECT_KIND, STOP_ROOM_OBJECT_KIND, REMOVE_PLACED_PROP_KIND):
                return (*[gr.update(visible=False) for _ in range(5)],
                        gr.update(label="Zielobjekt und Aktion" if kind == START_ROOM_OBJECT_KIND else
                                        "Eingesetzte Requisite" if kind == REMOVE_PLACED_PROP_KIND else
                                        "Anderes Objekt im Raum", visible=True, allow_custom_value=False),
                        gr.update(visible=False), gr.update(visible=False))
            if kind == "Objektzustand setzen":
                return (gr.update(label="Objektzustand", precision=0, visible=True),
                        *[gr.update(visible=False) for _ in range(4)],
                        gr.update(label="Zielobjekt", visible=True, allow_custom_value=False),
                        gr.update(visible=False), gr.update(visible=False))
            if kind == STAMP_ROOM_OBJECT:
                return (gr.update(label="Bildzustand (0 = Standardbild)", visible=True,
                                  info="X und Y leer lassen, um am aktuellen Ort zu zeichnen."),
                        gr.update(label="Ziel-X im Acht-Pixel-Raster", precision=0, visible=True),
                        gr.update(label="Ziel-Y im Acht-Pixel-Raster", precision=0, visible=True),
                        gr.update(visible=False), gr.update(visible=False),
                        gr.update(label="Raumobjekt mit Bild", visible=True, allow_custom_value=False),
                        gr.update(visible=False), gr.update(visible=False))
            if kind == OBJECT_MOVEMENT_KIND:
                return (gr.update(visible=False), gr.update(label="Ziel-X", precision=0, visible=True),
                        gr.update(label="Ziel-Y", precision=0, visible=True),
                        gr.update(visible=False), gr.update(visible=False),
                        gr.update(label="Raumobjekt oder Requisite", visible=True, allow_custom_value=False),
                        gr.update(visible=False), gr.update(visible=False))
            if kind == ACTOR_RENAME_KIND:
                return (*[gr.update(visible=False) for _ in range(3)],
                        gr.update(label="Neuer Figurenname", placeholder="Name, der im Spiel sichtbar wird", visible=True),
                        gr.update(visible=False), gr.update(visible=False),
                        gr.update(label="Figur", visible=True), gr.update(visible=False))
            if kind == "Objekt umbenennen":
                return (*[gr.update(visible=False) for _ in range(3)],
                        gr.update(label="Neuer Objektname", placeholder="Name, der im Spiel sichtbar wird", visible=True),
                        gr.update(visible=False), gr.update(label="Objekt im Raum", visible=True,
                                                          allow_custom_value=False),
                        gr.update(visible=False), gr.update(visible=False))
            amount = "Sekunden / Objektzustand (0 = ausgeblendet) / Z-Clipping (0–4) / Raumprofil (-1) / Sprechfarbe (0–255) / Objektklasse (1–32) / Variablenwert (-32768–32767) / Blendeffekt"
            x = "Actor-/Objekt-/Kamera-Ziel X / Sprechtext-Offset X / Zeitfenster aktiv"
            y = "Actor-/Objekt-Ziel Y / Sprechtext-Offset Y / Zeitfenster abgelaufen"
            text, placeholder = ("Untertitel für gesprochene Zeile (Ziel leer = ohne VOC, maximal 160 Zeichen)",
                                 "Text, den die Spielfigur spricht")
            if kind == "Raumwechsel-Effekte einstellen":
                x, y = "Einblenden beim Raumwechsel", "Ausblenden beim Raumwechsel"
            elif kind == ROOM_CYCLE_SPEED_KIND:
                amount = "Zyklusgeschwindigkeit (0 = Pause)"
            elif kind == ACTOR_WALK_PACE_KIND:
                x, y = "Horizontale Schrittweite (X)", "Vertikale Schrittweite (Y)"
            elif kind == ACTOR_ANIM_CADENCE_KIND:
                amount = "Ticks pro Kostümframe (0–255)"
            elif kind == ACTOR_FIXED_SCALE_KIND:
                amount = "Native Figurengröße (0–255)"
            elif kind == ACTOR_PALETTE_KIND:
                amount, x = "Sichtbarer Kostümfarbplatz", "Raumfarbplatz (−1 = Originalfarbe)"
            elif kind in ROOM_PALETTE_ACTION_KINDS:
                x, y = "Erster Palettenplatz (0–255)", "Letzter Palettenplatz (0–255)"
                amount = "Palettenplatz (0–255)" if kind == ROOM_COLOR_KIND else "Helligkeitsfaktor (255 = normal)"
                if kind == ROOM_COLOR_KIND:
                    text, placeholder = "Neue Farbe als Hexwert", "#c81efa"
                else:
                    text, placeholder = "Rot-, Grün- und Blaufaktor (255 = normal)", "128, 64, 255"
            if kind in ROOM_PALETTE_TRANSFER_LABELS.values():
                copy = kind == ROOM_PALETTE_TRANSFER_LABELS["copy"]
                return (gr.update(visible=False),
                        gr.update(label="Farbquelle (0–255)" if copy else "Erster Palettenplatz (0–255)", visible=True, precision=0),
                        gr.update(label="Farbziel (0–255)" if copy else "Zweiter Palettenplatz (0–255)", visible=True, precision=0),
                        gr.update(visible=False), gr.update(visible=True), *[gr.update(visible=False) for _ in range(3)])
            if kind in MUSIC_PLAYBACK_ACTIONS.values():
                label = {
                    MUSIC_PLAYBACK_ACTIONS["tempo"]: "Tempo (%; 100 = normal)",
                    MUSIC_PLAYBACK_ACTIONS["pitch"]: "Halbtöne (−12 bis +12)",
                    MUSIC_PLAYBACK_ACTIONS["pan"]: "Stereo (−64 links bis +63 rechts)",
                    MUSIC_PLAYBACK_ACTIONS["priority"]: "Vorrang (0–255; 128 = normal)",
                    MUSIC_PLAYBACK_ACTIONS["branch_hook"]: "Verzweigungsmarke (1–127)",
                }[kind]
                return (gr.update(label=label, visible=True, precision=0),
                        *[gr.update(visible=False) for _ in range(4)],
                        gr.update(label="Laufendes Musikstück", visible=True, allow_custom_value=False),
                        gr.update(visible=False), gr.update(visible=False))
            if kind in MUSIC_PART_ACTIONS.values():
                return (gr.update(label="MIDI-Kanal-Lautstärke (%)", visible=kind == MUSIC_PART_ACTIONS["level"]),
                        *[gr.update(visible=False) for _ in range(4)],
                        gr.update(label="MIDI-Kanal im laufenden Musikstück", visible=True, allow_custom_value=False),
                        gr.update(visible=False), gr.update(visible=False))
            if kind in MUSIC_GROUP_ACTIONS:
                return (gr.update(label=("Gleichzeitige Stücke (1–8)" if kind == SET_MUSIC_GROUP_CAPACITY
                                         else "Gruppenlautstärke (%)"), visible=kind != ASSIGN_MUSIC_GROUP),
                        *[gr.update(visible=False) for _ in range(4)],
                        gr.update(label="Musikgruppe", visible=True, allow_custom_value=False),
                        gr.update(visible=False),
                        gr.update(visible=False))
            if kind in MUSIC_MIX_KINDS:
                level = kind == MUSIC_LEVEL_KIND
                return (gr.update(label="Zielpegel der Musik (%)", visible=level),
                        gr.update(label="Überblendzeit in Sekunden (0 = sofort)", precision=2, visible=level),
                        *[gr.update(visible=False) for _ in range(3)],
                        gr.update(label="Musikstück", visible=True, allow_custom_value=False),
                        gr.update(visible=False), gr.update(visible=False))
            if kind == MUSIC_LOOP_KIND:
                return (gr.update(label="Zusätzliche Wiederholungen", visible=True),
                        gr.update(label="Erster Schlag der Phrase", precision=0, visible=True),
                        gr.update(label="Freigabe vor Schlag", visible=True),
                        *[gr.update(visible=False) for _ in range(5)])
            if kind in (MUSIC_LOOP_CLEAR_KIND, CLEAR_MUSIC_QUEUE_KIND, STOP_ALL_MUSIC_KIND):
                return tuple(gr.update(visible=False) for _ in range(8))
            if kind == QUEUE_MUSIC_KIND:
                return (gr.update(label="Beim nächsten Erreichen dieses Schlags", visible=True),
                        *[gr.update(visible=False) for _ in range(4)],
                        gr.update(label="Zu startendes Musikstück", visible=True, allow_custom_value=False),
                        gr.update(label="Stück, das den Schlag vorgibt", visible=True), gr.update(visible=False))
            if kind in MUSIC_POSITION_KINDS:
                return (gr.update(label="Zielschlag der Musik", visible=True),
                        *[gr.update(visible=False) for _ in range(4)],
                        gr.update(label="Musikstück", visible=True, allow_custom_value=False),
                        gr.update(visible=False), gr.update(visible=False))
            if kind == WAIT_ACTOR_DRAW_IDLE_KIND:
                return (gr.update(label="Frist in Spielaktualisierungen (1–120)", visible=True, precision=0),
                        *[gr.update(visible=False) for _ in range(4)],
                        gr.update(label="Zeichenstatus speichern (Zielwert oder var:Name)", visible=True,
                                  allow_custom_value=True),
                        gr.update(label="Figur", visible=True), gr.update(visible=False))
            if kind == WAIT_ANIMATION_MARKER_KIND:
                return (gr.update(label="Erreichte Animationsmarker", visible=True),
                        gr.update(label="Maximale Wartezeit (Sekunden)", precision=0, visible=True),
                        *[gr.update(visible=False) for _ in range(4)],
                        gr.update(label="Figur", visible=True), gr.update(visible=False))
            if kind in NAMED_TARGET_KINDS:
                target_label = "Zielfigur" if kind in (WALK_TO_ACTOR_KIND, FACE_ACTOR_KIND) else "Zielobjekt im Raum"
                return (gr.update(label="Versatz (Pixel, 0 = automatisch)", visible=kind == WALK_TO_ACTOR_KIND),
                        *[gr.update(visible=False) for _ in range(4)],
                        gr.update(label=target_label, visible=True, allow_custom_value=False),
                        gr.update(label="Figur", visible=True), gr.update(visible=False))
            if kind == REMAP_SHARED_ROOM_ROUTE_KIND:
                return (*[gr.update(visible=False) for _ in range(5)],
                        gr.update(label="Neuer Zielraum", visible=True, allow_custom_value=False),
                        gr.update(label="Gemeinsames Raumziel", visible=True), gr.update(visible=False))
            if kind == FRAME_WAIT_KIND:
                return (gr.update(label="Spielbilder (0–65535)", visible=True, precision=0),
                        *[gr.update(visible=False) for _ in range(7)])
            if kind in ROOM_CACHE_KINDS:
                return (*[gr.update(visible=False) for _ in range(5)],
                        gr.update(label=("Raum zum Vorladen" if kind == ROOM_PRELOAD_KIND else
                                         "Raum zum Vormerken" if kind == ROOM_EVICTION_HINT_KIND else "Raum für Speicherschutz"), visible=True, allow_custom_value=False),
                        gr.update(visible=False), gr.update(visible=False))
            if kind in SOUND_EFFECT_KINDS:
                return (*[gr.update(visible=False) for _ in range(5)],
                        gr.update(label="Ton in diesem Raum", visible=True, allow_custom_value=False),
                        gr.update(visible=False), gr.update(visible=False))
            if kind in COSTUME_CACHE_KINDS:
                target_label = "Kostüm zum Vorladen" if kind == COSTUME_PRELOAD_KIND else "Kostüm"
                return (*[gr.update(visible=False) for _ in range(5)],
                        gr.update(label=target_label, visible=True, allow_custom_value=False),
                        gr.update(visible=False), gr.update(visible=False))
            if kind in (ACTOR_COSTUME_CHANGE_KIND, *INVENTORY_HANDOFF_KINDS):
                target_label = "Neues Kostüm" if kind == ACTOR_COSTUME_CHANGE_KIND else "Inventargegenstand"
                return (*[gr.update(visible=False) for _ in range(5)],
                        gr.update(label=target_label, visible=True), gr.update(label="Figur", visible=True), gr.update(visible=False))
            return (gr.update(label=amount, visible=kind not in (ROOM_TINT_KIND, ROOM_PALETTE_SWITCH_KIND, ACTOR_WALKBOX_SCALE_KIND, ACTOR_WALK_PACE_KIND)),
                    gr.update(label=x, precision=0, visible=kind not in (ROOM_COLOR_KIND, ROOM_CYCLE_SPEED_KIND, ROOM_PALETTE_SWITCH_KIND, *ACTOR_SCALE_KINDS, ACTOR_ANIM_CADENCE_KIND)),
                    gr.update(label=y, visible=kind not in (ROOM_COLOR_KIND, ROOM_CYCLE_SPEED_KIND, ROOM_PALETTE_SWITCH_KIND, ACTOR_PALETTE_KIND, *ACTOR_SCALE_KINDS, ACTOR_ANIM_CADENCE_KIND)),
                    gr.update(label=text, placeholder=placeholder,
                              visible=kind not in (ROOM_BRIGHTNESS_KIND, ROOM_CYCLE_SPEED_KIND, ROOM_PALETTE_SWITCH_KIND, ACTOR_PALETTE_KIND, *ACTOR_SCALE_KINDS, *ACTOR_PACING_KINDS)),
                    gr.update(visible=kind in ROOM_PALETTE_ACTION_KINDS),
                    gr.update(label="Zielobjekt / Zielraum / Spielvariable (var:Name)", visible=True, allow_custom_value=True),
                    gr.update(label="Actor", visible=True),
                    gr.update(visible=True))

        def native_cue_options(raw, room, kind):
            if kind not in ROOM_CUE_KINDS:
                return gr.update(visible=False)
            choices = action_target_choices(raw, room, kind) if raw else []
            # An action-kind refresh owns the available choices, not the
            # author's draft selection. A late response must not clear it.
            return gr.update(visible=True, choices=choices,
                             label="Spielweiter Hintergrundablauf" if kind in SCRIPT_CACHE_LABELS.values()
                             else "Hintergrundablauf")

        def action_animation_choices(raw, actor, kind, current):
            if kind == CALCULATE_GAME_VALUE_KIND:
                choices = live_value_choices(parse_document(raw)) if raw is not None else []
                return gr.update(label="Zweiter Spielwert oder Zahl", visible=True, interactive=True,
                                 allow_custom_value=True, choices=choices, value=current)
            if kind in (CALCULATE_GAME_VALUE_KIND, GAME_VALUE_GAP_KIND, ROOM_POINT_DISTANCE_KIND, *SAVED_ACTOR_POSITION_KINDS):
                choices = live_value_choices(parse_document(raw)) if raw is not None else []
                return gr.update(label=("Gemerkter Raumpunkt: Y-Spielwert" if kind == ROOM_POINT_DISTANCE_KIND else
                                        "Y-Spielwert" if kind in SAVED_ACTOR_POSITION_KINDS else "Zweiter Spielwert"),
                                 visible=True, interactive=True, allow_custom_value=False,
                                 choices=choices, value=current if current in {v for _, v in choices} else None)
            if kind not in ("Actor animieren", *MOVEMENT_ANIMATION_KINDS):
                # Gradio pre-processes even hidden inputs. Ignore a stale
                # animation value during this transition; the step does not use it.
                return gr.update(visible=False, interactive=True, allow_custom_value=True, value=None)
            animations = actor_animations(raw, actor, movement_role=kind in MOVEMENT_ANIMATION_KINDS) if raw is not None else ()
            label = "Kostümanimation" if kind in MOVEMENT_ANIMATION_KINDS else "Costume-Animation"
            return gr.update(label=label, visible=True, interactive=True, allow_custom_value=False, choices=animations,
                             value=current if current in animations else animations[0] if animations else None)

        def action_field_labels(kind, raw=None, room=None, actor=None, animation=None):
            if kind in PUZZLE_FLAG_ACTIONS:
                fields = [gr.update(visible=False) for _ in action_field_outputs]
                fields[5] = gr.update(visible=True, label="Spielmarke wählen oder benennen",
                                      allow_custom_value=True)
                return tuple(fields)
            if kind == SWITCH_PLAYER_KIND:
                hidden = [gr.update(visible=False) for _ in action_field_outputs]
                hidden[6] = gr.update(visible=True, label="Neue Spielfigur")
                return tuple(hidden)
            if kind == ROOM_PALETTE_TRANSITION_KIND:
                hidden = [gr.update(visible=False) for _ in action_field_outputs]
                hidden[0] = gr.update(visible=True, label="Dauer (Sekunden)", precision=2,
                                      info="Die Überblendung läuft weiter, während weitere Schritte ausgeführt werden.")
                hidden[1] = gr.update(visible=True, label="Erster Farbplatz", precision=0)
                hidden[2] = gr.update(visible=True, label="Letzter Farbplatz (bis 254)", precision=0)
                hidden[5] = gr.update(visible=True, label="Zielpalette", allow_custom_value=False)
                return tuple(hidden)
            if kind == SCREEN_OVERLAY_KIND:
                hidden = [gr.update(visible=False) for _ in action_field_outputs]
                hidden[0] = gr.update(visible=True, label="Anzeigedauer (Sekunden)", info=None)
                hidden[1] = gr.update(visible=True, label="Abstand von links (X)", precision=0)
                hidden[2] = gr.update(visible=True, label="Abstand von oben (Y)", precision=0)
                return tuple(hidden)
            if kind == OBJECT_IMAGE_CURSOR:
                hidden = [gr.update(visible=False) for _ in action_field_outputs]
                hidden[0] = gr.update(visible=True, label="Durchsichtige Farbe (0–255)",
                                      info="255 ist die normale Transparenz.")
                hidden[1] = gr.update(visible=True, label="Klickpunkt: X", precision=0)
                hidden[2] = gr.update(visible=True, label="Klickpunkt: Y", precision=0)
                hidden[5] = gr.update(visible=True, label="Objektbild", allow_custom_value=False)
                return tuple(hidden)
            if kind in (DRAW_SCREEN_RECTANGLE_KIND, RESTORE_SCREEN_RECTANGLE_KIND, CAPTURE_PLAYFIELD_CURSOR):
                hidden = [gr.update(visible=False) for _ in action_field_outputs]
                hidden[0] = (gr.update(visible=True, label="Durchsichtige Farbe (0–255)",
                                       info="255 ist die normale Transparenz. Koordinaten beziehen sich auf das sichtbare Spielbild.")
                             if kind == CAPTURE_PLAYFIELD_CURSOR else gr.update(
                                 visible=True, label="Farbindex (0–255)",
                                 info="Farbe aus der aktuellen Spielpalette. Die Fläche gehört zum Bildschirm, nicht zum Raum.")
                             if kind == DRAW_SCREEN_RECTANGLE_KIND else gr.update(visible=False))
                hidden[1] = gr.update(visible=True, label="Bildecke 1: X", precision=0)
                hidden[2] = gr.update(visible=True, label="Bildecke 1: Y", precision=0)
                hidden[-2] = gr.update(visible=True)
                return tuple(hidden)
            if kind in VERB_SNAPSHOT_LABELS.values():
                hidden = [gr.update(visible=False) for _ in action_field_outputs]
                hidden[0] = gr.update(visible=True, label="Menüsatz-Nummer (1–255)",
                                      info="Beim Merken und Zurückholen dieselbe Nummer und dieselben Aktionen wählen.")
                extra = parse_document(raw).custom_verbs if raw else ()
                hidden[-1] = gr.update(visible=True,
                    choices=[*((label, name) for name, label in SCREEN_VERBS.items()),
                             *((verb.label, verb.id) for verb in extra)])
                return tuple(hidden)
            if kind in speech_actions:
                hidden = [gr.update(visible=False) for _ in action_field_outputs]
                thought = kind == THOUGHT_KIND
                hidden[3] = gr.update(visible=True, label="Gedanke" if thought else "Gesprochener Text",
                                      placeholder="", lines=2)
                hidden[5] = gr.update(visible=not thought, label="Aufnahme (optional)", allow_custom_value=False)
                hidden[6] = gr.update(visible=True, label="Figur")
                return tuple(hidden)
            if kind in (*ACTION_BAR_POSITION_LABELS.values(), *ACTION_BAR_SLOT_LABELS.values(), ACTION_ROOM_IMAGE_KIND, RESTORE_ACTION_LABEL_KIND):
                hidden = [gr.update(visible=False) for _ in action_field_outputs]
                hidden[5] = gr.update(visible=True, label="Eigene Spielaktion", allow_custom_value=False)
                if kind == ACTION_BAR_POSITION_LABELS["move"]:
                    hidden[1] = gr.update(visible=True, label="X-Anker in der Spielleiste (0–319)")
                    hidden[2] = gr.update(visible=True, label="Y-Oberkante in der Spielleiste (144–199)")
                if kind == ACTION_ROOM_IMAGE_KIND:
                    hidden[6] = gr.update(visible=True, label="Bild aus diesem Raum")
                return tuple(hidden)
            if kind in (ACTOR_SHADOW_ON_KIND, ACTOR_SHADOW_OFF_KIND, HOLD_FIGURE_FACING_KIND,
                        RELEASE_FIGURE_FACING_KIND, TURN_FIGURE_KIND, *ACTOR_PATH_KINDS):
                hidden = [gr.update(visible=False) for _ in action_field_outputs]
                hidden[6] = gr.update(visible=True, label="Figur")
                if kind == TURN_FIGURE_KIND:
                    hidden[8] = gr.update(visible=True, label="Zielrichtung")
                return tuple(hidden)
            if kind == ROOM_SHADOW_KIND:
                hidden = [gr.update(visible=False) for _ in action_field_outputs]
                hidden[1] = gr.update(visible=True, precision=0, label="Erster Vergleichsfarbplatz")
                hidden[2] = gr.update(visible=True, precision=0, label="Letzter Vergleichsfarbplatz")
                hidden[3] = gr.update(visible=True, label="Rot-, Grün- und Blaufaktor (256 = unverändert)",
                                      placeholder="128, 128, 128")
                return tuple(hidden)
            if kind == TEXT_CHARSET_COLORS_KIND:
                hidden = [gr.update(visible=False) for _ in action_field_outputs]
                hidden[3] = gr.update(visible=True, label="Raumfarben für Schriftfarbplätze 0 bis 15",
                    info="16 Palettennummern von 0 bis 255 in der Reihenfolge der Schriftfarbplätze, mit Kommas getrennt.",
                    placeholder="0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15", lines=2)
                return tuple(hidden)
            if kind in (*PLAY_MENU_KINDS, *TEXT_CHARSET_LABELS.values(), TEXT_CHARSET_PRELOAD_KIND, TEXT_CHARSET_RELEASE_KIND, *GAMEPLAY_CONTROL_LABELS.values(), RESTORE_PROJECT_CURSOR, STOP_OTHER_SCRIPTS_KIND):
                return tuple(gr.update(visible=False) for _ in action_field_outputs)
            if kind in CHECKPOINT_LABELS.values():
                return (gr.update(label="Zwischenstand-Nummer (0–255)", visible=True, precision=0,
                                  info="Nur als letzter Schritt. Sichern ersetzt einen früheren Zwischenstand "
                                       "mit derselben Nummer, keinen manuellen Spielstand."),
                        *(gr.update(visible=False) for _ in action_field_outputs[1:]))
            updates = list(native_action_field_labels(kind))
            updates[0].setdefault("info", None)
            updates[0].setdefault("precision", 0)
            if kind not in ("Objekt umbenennen", OBJECT_MOVEMENT_KIND, STAMP_ROOM_OBJECT, SHUFFLE_STATE_LIST_KIND, WAIT_ROOM_OBJECT_KIND, START_ROOM_OBJECT_KIND, STOP_ROOM_OBJECT_KIND, REMOVE_PLACED_PROP_KIND, *NAMED_TARGET_KINDS, *ROOM_CUE_KINDS):
                updates[5].setdefault("allow_custom_value", True)
            if kind != MODAL_TEXT_KIND:
                updates[5].setdefault("info", None)
            updates[3].setdefault("lines", 1)
            updates[6].setdefault("allow_custom_value", kind == CALCULATE_GAME_VALUE_KIND)
            updates[7] = action_animation_choices(raw, actor, kind, animation)
            text_label = ("Text im Bild" if kind == RASTER_TEXT_KIND else
                          "Text des Bestätigungsfensters" if kind == MODAL_TEXT_KIND else
                          "Text im Testprotokoll" if kind == DEBUG_CHECKPOINT_KIND else
                          "Taste (leer: unverändert)" if kind == VERB_PRESENTATION_KIND else "Text der Raummeldung")
            text_placeholder = "Zum Beispiel x; Keine Taste entfernt die Belegung" if kind == VERB_PRESENTATION_KIND else ""
            return (*updates, gr.update(visible=kind not in ("Objekt umbenennen", ACTOR_RENAME_KIND, MASTER_MUSIC_LEVEL_SET, ACTOR_APPROACH_WIDTH_SET, OBJECT_MOVEMENT_KIND, STAMP_ROOM_OBJECT, *CAMERA_SAVED_KINDS, *SAVED_ACTOR_POSITION_KINDS, ACTOR_DRAW_LAYER_KIND, ACTOR_ELEVATION_KIND, *MOVEMENT_ANIMATION_KINDS, VERB_PRESENTATION_KIND, *value_source_actions, "Spielvariable zufällig setzen", SHUFFLE_STATE_LIST_KIND, WAIT_ROOM_OBJECT_KIND, START_ROOM_OBJECT_KIND, STOP_ROOM_OBJECT_KIND, REMOVE_PLACED_PROP_KIND, STOP_ACTOR_KIND, ACTOR_LEAVE_KIND, ACTOR_RESET_KIND, *ROOM_NOTICE_KINDS, *ROOM_CUE_KINDS, *NAMED_TARGET_KINDS)),
                    native_cue_options(raw, room, kind),
                    gr.update(label=text_label, placeholder=text_placeholder, visible=kind not in TEXT_DEFAULT_KINDS),
                    gr.update(visible=kind not in (*POSITIONLESS_NOTICE_KINDS, VERB_PRESENTATION_KIND)),
                    gr.update(visible=kind in ROOM_NOTICE_KINDS or kind == VERB_PRESENTATION_KIND),
                    gr.update(visible=kind == VERB_PRESENTATION_KIND),
                    gr.update(visible=kind == VERB_PRESENTATION_KIND),
                    gr.update(visible=kind in ROOM_TEXT_LAYOUT_KINDS),
                    gr.update(visible=False), gr.update(visible=False))

        # Paint the selected action's fields without waiting behind preview work.
        action_field_outputs = [native_amount, native_move_x, native_move_y, native_subtitle, native_room_light,
                                native_target, native_actor, native_animation, native_face_direction, native_cue_target,
                                native_notice_text, native_notice_position, native_notice, native_verb_availability,
                                native_verb_background, native_raster_layout, native_rectangle_end, native_snapshot_verbs]
        native_kind.change(lambda kind: gr.update(visible=kind == ROOM_SHADOW_KIND),
                           [native_kind], [native_shadow_source], preprocess=False, queue=False,
                           trigger_mode="always_last", show_progress="hidden")
        native_kind.input(lambda: ("", ""), [], [native_shadow_first, native_shadow_last],
                          queue=False, show_progress="hidden")

        native_kind.change(lambda kind: gr.update(visible=kind in TEXT_DEFAULT_KINDS, value=(
            "Gilt ab hier für Bildtexte ohne eigene Angaben. Raummeldungen und gesprochene Zeilen bleiben unverändert."
            if kind == RASTER_TEXT_LAYOUT_KIND else
            "Gilt ab hier für Raummeldungen und gesprochene Zeilen ohne eigene Position.")),
                           [native_kind], [native_shared_layout_help], preprocess=False, queue=False,
                           trigger_mode="always_last", show_progress="hidden")

        native_kind.change(lambda kind: gr.update(visible=kind in speech_actions),
                           [native_kind], [speech_placement], preprocess=False, queue=False,
                           trigger_mode="always_last", show_progress="hidden")
        speech_alignment.change(lambda alignment: gr.update(visible=alignment != "default"),
                                [speech_alignment], [speech_coordinates], preprocess=False, queue=False,
                                trigger_mode="always_last", show_progress="hidden")
        native_kind.input(lambda: ("default", None, None, "", ""), [],
                          [speech_alignment, speech_x, speech_y, speech_right, native_raster_clip], queue=False, show_progress="hidden")

        native_kind.change(lambda kind: (gr.update(visible=kind in ROOM_TEXT_LAYOUT_KINDS),
                                             gr.update(visible=kind == RASTER_TEXT_KIND)),
                           [native_kind], [native_raster_clip, native_raster_imprint],
                           preprocess=False, queue=False, trigger_mode="always_last", show_progress="hidden")

        def notice_value_choices(raw):
            choices = [("Kein Spielwert", None)]
            if raw:
                document = parse_document(raw)
                choices += [(name, "var:" + name) for name in game_variable_names(document)]
                choices += [(f"Textwert: {name}", f"caption:{name}") for name in caption_value_names(document)]
            return choices

        def notice_composer_choices(raw, room):
            return [*notice_value_choices(raw), *notice_name_choices(raw, room)]

        bind_notice_composer(native_state, native_room, native_kind, ROOM_NOTICE_KIND, notice_composer_choices)

        def show_notice_value(kind, raw):
            return (gr.update(visible=kind == ROOM_NOTICE_KIND),
                    gr.update(choices=notice_value_choices(raw)) if kind == ROOM_NOTICE_KIND else gr.skip())

        native_kind.change(show_notice_value, [native_kind, native_state],
                           [native_notice_live, native_notice_value], queue=False, show_progress="hidden")
        native_kind.input(lambda: (None, ""), [],
                          [native_notice_value, native_notice_suffix], queue=False, show_progress="hidden")

        native_kind.change(lambda kind: gr.update(visible=kind == SCREEN_OVERLAY_KIND),
                           [native_kind], [native_overlay_image], preprocess=False,
                           queue=False, trigger_mode="always_last", show_progress="hidden")

        native_kind.change(lambda kind: gr.update(visible=kind == PALETTE_LOOKUP_KIND),
                           [native_kind], [native_palette_query_color], preprocess=False,
                           queue=False, trigger_mode="always_last", show_progress="hidden")

        def music_action_defaults(kind):
            if kind == MUSIC_LEVEL_KIND:
                return gr.update(value=50), gr.update(value=1), gr.skip()
            if kind == MUSIC_LOOP_KIND:
                return gr.update(value=1), gr.update(value=1), gr.update(value=3)
            # Position actions share the already editable number. A queued
            # reset after the new label appears would discard the typed beat.
            return gr.skip(), gr.skip(), gr.skip()

        def action_position_fields(kind):
            if kind == ACTION_BAR_POSITION_LABELS["restore_position"]:
                return gr.update(visible=False), gr.update(visible=False)
            if kind == ACTION_BAR_POSITION_LABELS["move"]:
                return (gr.update(visible=True, label="X-Anker in der Spielleiste (0–319)"),
                        gr.update(visible=True, label="Y-Oberkante in der Spielleiste (144–199)"))
            return gr.skip(), gr.skip()

        native_kind.input(action_position_fields, [native_kind], [native_move_x, native_move_y],
                          preprocess=False, queue=False, show_progress="hidden")

        native_kind.input(music_action_defaults, [native_kind], [native_amount, native_move_x, native_move_y],
                          trigger_mode="always_last", show_progress="hidden")

        def cycle_speed_hint(kind, speed):
            if kind != ROOM_CYCLE_SPEED_KIND:
                return gr.update(visible=False)
            try:
                if type(speed) is float and speed.is_integer():
                    speed = int(speed)
                ticks = native_cycle_ticks(speed)
                message = f"Farbwechsel alle {ticks} Ticks." if ticks else "Der Farbzyklus wird angehalten."
            except ValueError as exc:
                message = str(exc)
            return gr.update(value=f"**Farbzyklus:** {message}", visible=True)

        gr.on([native_kind.change, native_amount.change], cycle_speed_hint, [native_kind, native_amount],
              [native_cycle_speed_help], trigger_mode="always_last", show_progress="hidden")

        def actor_pacing_hint(kind):
            if kind == ACTOR_WALK_PACE_KIND:
                return gr.update(value="Ändert die Bewegung im Raum, nicht die Kostümanimation. "
                                       "Die Einstellung gilt bis zur nächsten Tempoaktion.", visible=True)
            if kind == ACTOR_ANIM_CADENCE_KIND:
                return gr.update(value="Weniger Ticks bedeuten schnellere Kostümbilder. "
                                       "0 und 1 wechseln bei jedem Tick; 0 pausiert nicht.", visible=True)
            return gr.update(visible=False)

        native_kind.change(actor_pacing_hint, [native_kind], [native_actor_pacing_help],
                           trigger_mode="always_last", show_progress="hidden")

        def actor_scale_hint(kind):
            if kind not in ACTOR_SCALE_KINDS:
                return gr.update(visible=False)
            mode = ("Feste Größe: Die Figur ignoriert Walkboxen, bis sie wieder aktiviert werden."
                    if kind == ACTOR_FIXED_SCALE_KIND else
                    "Die Figur folgt wieder den Walkboxen und übernimmt deren Perspektive.")
            return gr.update(value=f"{mode} Der Wechsel setzt die erzwungene Z-Verdeckung zurück. "
                                   "Beim Aktivieren kann die Figur auf eine erlaubte Position rücken.",
                             visible=True)

        native_kind.change(actor_scale_hint, [native_kind], [native_actor_scale_help],
                           trigger_mode="always_last", show_progress="hidden")

        def actor_palette_hint(raw, room, kind, actor, costume_slot, room_slot):
            if kind != ACTOR_PALETTE_KIND or not raw:
                return gr.update(visible=False)
            return gr.update(value=actor_palette_form_summary(raw, room, actor, costume_slot, room_slot),
                             visible=True)

        actor_palette_inputs = [native_state, native_room, native_kind, native_actor, native_amount, native_move_x]
        gr.on([c.change for c in actor_palette_inputs], actor_palette_hint, actor_palette_inputs,
              [native_actor_palette_help], preprocess=False,
              trigger_mode="always_last", show_progress="hidden")

        def native_action_initial_values(kind):
            if kind == OBJECT_IMAGE_CURSOR:
                return 255, 0, 0, ""
            if kind == STAMP_ROOM_OBJECT:
                return 1, None, None, ""
            if kind == CHOICE_GAME_VALUE_KIND:
                return None, gr.skip(), gr.skip(), ""
            # Marker waits keep the editable numbers. A queued default after
            # their labels are visible can replace an already entered value.
            if kind == WALK_TO_ACTOR_KIND:
                return 0, gr.skip(), gr.skip(), gr.skip()
            if kind == ACTOR_WALK_PACE_KIND:
                return 1, 8, 2, ""
            if kind == ACTOR_ANIM_CADENCE_KIND:
                return 0, 0, 0, ""
            if kind == WAIT_ACTOR_DRAW_IDLE_KIND:
                return 24, gr.skip(), gr.skip(), gr.skip()
            if kind == ACTOR_FIXED_SCALE_KIND:
                return 255, 0, 0, ""
            if kind == ACTOR_PALETTE_KIND:
                return 0, -1, 0, ""
            # Room colors keep the draft. A separate preset response can arrive
            # after the author has entered a palette slot and hex color.
            if kind in (ROOM_BRIGHTNESS_KIND, ROOM_TINT_KIND):
                return 255, 0, 255, "128, 64, 255" if kind == ROOM_TINT_KIND else ""
            return (gr.skip(),) * 4

        native_kind.input(native_action_initial_values, [native_kind],
                          [native_amount, native_move_x, native_move_y, native_subtitle],
                          queue=False, trigger_mode="always_last", show_progress="hidden")

        def preview_room_light(*args):
            try:
                return render_room_palette_action_preview(*args)
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc

        native_light_review.click(preview_room_light,
                                  [native_state, native_room, native_kind, native_amount,
                                   native_move_x, native_move_y, native_subtitle],
                                  [native_light_before, native_light_after])

        def refresh_action_target_options(raw, room, kind, current, source_id=None):
            if raw is None or kind in ROOM_CUE_KINDS:
                return gr.skip()
            choices = action_target_choices(raw, room, kind, source_id)
            if kind in ROOM_TEXT_LAYOUT_KINDS and current not in {value for _, value in choices}:
                return gr.update(choices=choices, value="text-default")
            if kind in (*MUSIC_GROUP_ACTIONS, *MUSIC_PART_ACTIONS.values(), *MUSIC_PLAYBACK_ACTIONS.values()) and current not in {value for _, value in choices}:
                return gr.update(choices=choices, value=None)
            if kind == MODAL_TEXT_KIND and current not in {value for _, value in choices}:
                return gr.update(choices=choices, value=None)
            if kind == MASTER_MUSIC_LEVEL_SET and current not in {value for _, value in choices}:
                return gr.update(choices=choices, value="fixed")
            if kind == ACTOR_RESET_KIND and current not in {mode for _, mode in choices}:
                return gr.update(choices=choices, value="keep_heading")
            if kind in ("Gesprochene Zeile", THOUGHT_KIND, "Objekt umbenennen", "Objektzustand setzen", OBJECT_IMAGE_CURSOR, OBJECT_MOVEMENT_KIND, STAMP_ROOM_OBJECT, *CAMERA_SAVED_KINDS, *SAVED_ACTOR_POSITION_KINDS, *value_source_actions, SHUFFLE_STATE_LIST_KIND, ROOM_CYCLE_SPEED_KIND, ROOM_PALETTE_SWITCH_KIND, ROOM_PALETTE_TRANSITION_KIND, ACTOR_COSTUME_CHANGE_KIND, *COSTUME_CACHE_KINDS, VERB_PRESENTATION_KIND, *ACTION_BAR_POSITION_LABELS.values(), *ACTION_BAR_SLOT_LABELS.values(), ACTION_ROOM_IMAGE_KIND, RESTORE_ACTION_LABEL_KIND, *ROOM_CACHE_KINDS, *INVENTORY_HANDOFF_KINDS, WAIT_ROOM_OBJECT_KIND, START_ROOM_OBJECT_KIND, STOP_ROOM_OBJECT_KIND, REMOVE_PLACED_PROP_KIND, *SOUND_EFFECT_KINDS, *MUSIC_MIX_KINDS, *MUSIC_POSITION_KINDS, QUEUE_MUSIC_KIND) and current not in {value for _, value in choices}:
                return gr.update(choices=choices, value=None)
            return gr.update(choices=choices)

        def native_action_labels(kind, raw=None, room=None, actor=None, animation=None,
                                 target=None, source_id=None):
            updates = list(action_field_labels(kind, raw, room, actor, animation))
            if kind in OBJECT_CLASS_ACTIONS:
                updates[0] = gr.update(visible=not class_action_named(kind, target),
                                       label="Objektklasse (1–32)", precision=0)
                updates[5] = gr.update(label="Objekt und Eigenschaft", visible=True, allow_custom_value=False)
            # The target label and options must arrive together. A delayed
            # second update could otherwise clear a target already selected.
            choices = refresh_action_target_options(raw, room, kind, target, source_id)
            if "__type__" in updates[5] and "choices" in choices:
                updates[5].update(choices)
            return tuple(updates)

        # Actor previews and room refreshes can publish actor choices while
        # an author is choosing a MIDI track. Keep that selection independent.
        def group_track_field(raw, kind):
            choices = [(asset.id, asset.id) for asset in parse_document(raw).music_assets] if raw else []
            return gr.update(choices=choices, visible=kind == ASSIGN_MUSIC_GROUP)

        gr.on([native_state.change, native_kind.change], group_track_field,
              [native_state, native_kind], [native_group_track], preprocess=False,
              queue=False, trigger_mode="always_last", show_progress="hidden")

        native_kind.change(native_action_labels,
                           [native_kind, native_state, native_room, native_actor, native_animation,
                            native_target, native_hotspot], action_field_outputs,
                           preprocess=False, queue=False, trigger_mode="always_last", show_progress="hidden")

        native_target.input(lambda kind, target: gr.update(visible=not class_action_named(kind, target))
                            if kind in OBJECT_CLASS_ACTIONS else gr.skip(),
                            [native_kind, native_target], [native_amount], queue=False, show_progress="hidden")

        def shuffle_range_defaults(raw, kind, target):
            if raw and kind == SHUFFLE_STATE_LIST_KIND:
                item = next((entry for entry in parse_document(raw).state_lists if entry.id == target), None)
                if item is not None:
                    return 1, len(item.values)
            return gr.skip(), gr.skip()

        native_target.input(shuffle_range_defaults, [native_state, native_kind, native_target],
                            [native_amount, native_move_x], queue=False, show_progress="hidden")

        def refresh_action_actor_options(raw, room, kind):
            # These text steps have no actor field. A late state refresh must
            # not replace the choices for a speech step just selected by hand.
            if raw is None or kind in (*ROOM_TEXT_LAYOUT_KINDS, *MUSIC_GROUP_ACTIONS):
                return gr.skip()
            return gr.update(choices=action_source_choices(raw, room, kind))

        # A document refresh may update which actors are available, but a
        # queued refresh must never restore the actor from the previous step.
        native_state.change(refresh_action_actor_options, [native_state, native_room, native_kind],
                            [native_actor], preprocess=False, show_progress="hidden")
        # native_selectors already refreshes these fields on programmatic room changes.
        # A queued duplicate refresh can overwrite the next user hotspot selection.
        native_room_selection = native_room.input(
            native_room_update, [native_state, native_room, native_kind],
            [native_hotspot, native_target, native_actor, native_animation])
        native_room_selection.then(
            native_transfer_actor_choices, [native_state, native_room, native_kind, native_actor],
            [native_actor], preprocess=False, show_progress="hidden")
        def native_camera_fields(raw, room, loaded=None):
            retry = (gr.skip(),) * len(camera_fields)
            if raw is None:
                return None, None, "", False, None, None, gr.update(choices=[], value=None), "follow_ego", None
            try:
                rooms = parse_document(raw).rooms
                if room not in {item.name for item in rooms} and loaded is not None:
                    return retry
                selected = room if any(item.name == room for item in rooms) else rooms[0].name
                values = room_camera_form_values(raw, selected)
                context = (selected, *values)
                if context == loaded:
                    # Updating another room field, or publishing the same room
                    # in two responses, must not replace an in-progress draft.
                    return retry
                choices = [(f"{i + 1}. {camera_cue_text(cue)}", i) for i, cue in
                           enumerate(room_camera_cue_steps(raw, selected, values[2]))]
                return (*values, render_ego_start_preview(raw, selected), context,
                        gr.update(choices=choices, value=None), "follow_ego", None)
            except (ValueError, IndexError) as error:
                raise gr.Error(str(error)) from error

        gr.on([native_room.change, native_state.change], native_camera_fields,
              [native_state, native_room, native_camera_loaded], camera_fields,
              preprocess=False, trigger_mode="always_last", show_progress="hidden")

        def reload_camera_form(raw, room):
            fields = native_camera_fields(raw, room)
            context = fields[5]
            return (*fields, context[0] if context else "")

        native_camera_reload.click(reload_camera_form, [native_state, native_room],
                                   [*camera_fields, native_camera_context], preprocess=False)
        native_camera_loaded.change(lambda loaded: loaded[0] if loaded else "",
                                   native_camera_loaded, native_camera_context,
                                   preprocess=False, show_progress="hidden")

        def native_camera_pick(raw, room, loaded, evt: gr.SelectData):
            if not raw or loaded != (room, *room_camera_form_values(raw, room)):
                raise gr.Error("Bitte zuerst den Raum auswählen")
            try:
                x, y = ego_start_click_position(raw, room, evt.index)
                return x, y, render_ego_start_preview(raw, room, (x, y))
            except ValueError as error:
                raise gr.Error(str(error)) from error

        native_camera_pick.__annotations__["evt"] = gr.SelectData
        native_camera_preview.select(native_camera_pick,
            [native_state, native_room, native_camera_loaded],
            [native_camera_ego_x, native_camera_ego_y, native_camera_preview])

        def native_camera_numeric_preview(raw, room, loaded, x, y):
            if not raw or loaded != (room, *room_camera_form_values(raw, room)):
                return gr.skip()
            draft = None
            if all(type(v) in (int, float) and isfinite(v) and v == int(v) for v in (x, y)):
                try:
                    draft = ego_start_click_position(raw, room, (int(x), int(y)))
                except ValueError:
                    pass  # Keep the stored position visible for incomplete numeric drafts.
            return render_ego_start_preview(raw, room, draft)

        for control in (native_camera_ego_x, native_camera_ego_y):
            control.input(native_camera_numeric_preview,
                [native_state, native_room, native_camera_loaded, native_camera_ego_x, native_camera_ego_y],
                [native_camera_preview])
        def camera_cue_check(raw, room, loaded):
            if not raw or loaded != (room, *room_camera_form_values(raw, room)):
                raise ValueError("Bitte zuerst den Raum erneut auswählen")

        def camera_cue_choices(raw, room, loaded, cues, selected):
            try:
                camera_cue_check(raw, room, loaded)
                steps = room_camera_cue_steps(raw, room, cues)
                choices = [(f"{i + 1}. {camera_cue_text(cue)}", i) for i, cue in enumerate(steps)]
                return gr.update(choices=choices, value=selected if selected in range(len(steps)) else None), (
                    f"{len(steps)} native Kameraschritte im Entwurf; noch nicht übernommen.")
            except ValueError as error:
                return gr.update(choices=[], value=None), str(error)

        # Manual text edits invalidate the selected index. Structured edits return
        # their own choices and selection atomically, without a second refresh.
        for trigger, event in ((native_camera_cues, "input"), (native_camera_loaded, "change")):
            getattr(trigger, event)(
                lambda raw, room, loaded, cues: camera_cue_choices(raw, room, loaded, cues, None),
                [native_state, native_room, native_camera_loaded, native_camera_cues],
                [native_camera_cue_index, native_camera_cue_note])

        def camera_cue_select(raw, room, loaded, cues, index):
            try:
                camera_cue_check(raw, room, loaded)
                steps = room_camera_cue_steps(raw, room, cues)
                if index is None:
                    return "follow_ego", None
                if type(index) is not int or not 0 <= index < len(steps):
                    raise ValueError("Bitte einen vorhandenen Kameraschritt auswählen")
                cue = steps[index]
                return cue.operation, cue.ticks if cue.operation == "hold" else cue.x
            except ValueError as error:
                raise gr.Error(str(error)) from error

        native_camera_cue_index.input(camera_cue_select,
            [native_state, native_room, native_camera_loaded, native_camera_cues, native_camera_cue_index],
            [native_camera_cue_operation, native_camera_cue_value])

        def camera_cue_preview(raw, room, loaded, kind, value):
            if kind not in ("set", "pan"):
                return gr.update(value=None, visible=False), None
            try:
                camera_cue_check(raw, room, loaded)
            except ValueError:
                return gr.update(value=None, visible=False), None
            world_x = None
            if type(value) in (int, float) and isfinite(value) and value == int(value):
                try:
                    camera_pan_viewport(raw, room, int(value))
                    world_x = int(value)
                except ValueError:
                    pass
            return gr.update(value=render_camera_pan_preview(raw, room, world_x), visible=True), (loaded, kind)

        for trigger in (native_camera_loaded, native_camera_cue_operation, native_camera_cue_value):
            trigger.change(camera_cue_preview,
                [native_state, native_room, native_camera_loaded, native_camera_cue_operation, native_camera_cue_value],
                [native_camera_cue_preview, native_camera_cue_view])

        def camera_cue_pick(raw, room, loaded, kind, view, evt: gr.SelectData):
            try:
                camera_cue_check(raw, room, loaded)
                if kind not in ("set", "pan") or view != (loaded, kind):
                    raise ValueError("Bitte zuerst eine Kameraposition im Raum auswählen")
                return camera_pan_click_x(raw, room, evt.index)
            except ValueError as error:
                raise gr.Error(str(error)) from error

        camera_cue_pick.__annotations__["evt"] = gr.SelectData
        native_camera_cue_preview.select(camera_cue_pick,
            [native_state, native_room, native_camera_loaded, native_camera_cue_operation, native_camera_cue_view],
            [native_camera_cue_value])

        def camera_cue_edit(action, raw, room, loaded, cues, index, kind, value):
            try:
                camera_cue_check(raw, room, loaded)
                if type(value) in (int, float) and isfinite(value) and value == int(value):
                    value = int(value)
                updated = edit_room_camera_cues(raw, room, cues, action, index, kind, value)
                next_index = (index - 1 if action == "up" else index + 1 if action == "down"
                              else index if action == "replace" else None)
                choices, note = camera_cue_choices(raw, room, loaded, updated, next_index)
                return updated, choices, note
            except ValueError as error:
                raise gr.Error(str(error)) from error

        for control, action in ((native_camera_cue_append, "append"), (native_camera_cue_replace, "replace"),
                                (native_camera_cue_up, "up"), (native_camera_cue_down, "down"),
                                (native_camera_cue_remove, "remove")):
            control.click(lambda *args, op=action: camera_cue_edit(op, *args),
                [native_state, native_room, native_camera_loaded, native_camera_cues,
                 native_camera_cue_index, native_camera_cue_operation, native_camera_cue_value],
                [native_camera_cues, native_camera_cue_index, native_camera_cue_note])

        def native_walkbox_fields(raw, room, index, field):
            if (raw is None or type(index) not in (int, float)
                    or not isfinite(index) or index != int(index) or not 1 <= index <= 254):
                return gr.skip()
            rooms = parse_document(raw).rooms
            selected = room if any(item.name == room for item in rooms) else rooms[0].name
            return room_walkbox_form_values(raw, selected, int(index))[field]

        def native_walkbox_preview_image(raw, room, index):
            if raw is None or room is None:
                return None
            if not any(item.name == room for item in parse_document(raw).rooms):
                return None
            selected = int(index) if (type(index) in (int, float) and isfinite(index)
                                      and index == int(index)) else None
            return render_room_walkbox_preview(raw, room, selected)

        gr.on([native_room.change, native_state.change, native_walkbox_index.change],
              native_walkbox_preview_image, [native_state, native_room, native_walkbox_index],
              [native_walkbox_preview], concurrency_id="box-routes-editor",
              concurrency_limit=1, trigger_mode="always_last", show_progress="hidden")

        def native_walkbox_draft(raw, room, index, text, point, corner=None):
            if raw is None or room is None:
                raise gr.Error("Bitte zuerst ein natives Projekt und einen Raum wählen")
            try:
                draft = edit_room_walkbox_draft(raw, room, text, point, corner=corner)
                selected = int(index) if (type(index) in (int, float) and isfinite(index)
                                          and index == int(index)) else None
                return draft, render_room_walkbox_preview(raw, room, selected, draft)
            except ValueError as error:
                raise gr.Error(str(error)) from error

        def native_walkbox_click(raw, room, index, text, corner, evt: gr.SelectData):
            if not isinstance(evt.index, (tuple, list)) or len(evt.index) != 2:
                raise gr.Error("Keine Pixelkoordinate ermittelt")
            return native_walkbox_draft(raw, room, index, text, evt.index, corner or None)

        def native_workspace_show(raw, room, mode, hotspot, index):
            selected = int(index) if (type(index) in (int, float) and isfinite(index)
                                      and index == int(index)) else None
            image, shown = room_workspace_preview(raw, room, mode, hotspot=hotspot, walkbox=selected)
            if not shown:
                return None, ("Bitte einen Ausgang wählen" if mode == "arrival" and room else "")
            if mode == "arrival":
                return image, f"{room} → {shown} (Zielankunft)"
            return image, shown

        def native_workspace_click(raw, room, mode, hotspot, index, text, corner, evt: gr.SelectData):
            if mode == "hotspots":
                x, y, image = native_hotspot_pick(raw, room, hotspot, evt)
                return image, x, y, gr.skip(), gr.skip(), gr.skip(), gr.skip()
            if mode == "arrival":
                x, y, image, cleared = native_arrival_pick(raw, room, hotspot, evt)
                return image, gr.skip(), gr.skip(), x, y, gr.skip(), cleared
            if mode == "walkboxes":
                draft, image = native_walkbox_click(raw, room, index, text, corner, evt)
                return image, gr.skip(), gr.skip(), gr.skip(), gr.skip(), draft, gr.skip()
            return (gr.skip(),) * 7

        gr.on([native_state.change, native_room.change, native_workspace_mode.input,
               native_hotspot.change, native_walkbox_index.change],
              native_workspace_show,
              [native_state, native_room, native_workspace_mode, native_hotspot, native_walkbox_index],
              [native_workspace_image, native_workspace_context], preprocess=False,
              trigger_mode="always_last", show_progress="hidden")
        native_workspace_click.__annotations__["evt"] = gr.SelectData
        native_workspace_image.select(native_workspace_click,
            [native_state, native_room, native_workspace_mode, native_hotspot, native_walkbox_index,
             native_walkbox_corners, native_walkbox_corner],
            [native_workspace_image, native_exit_x, native_exit_y, native_arrival_x, native_arrival_y,
             native_walkbox_corners, native_arrival_object], concurrency_id="box-routes-editor", concurrency_limit=1)

        native_walkbox_click.__annotations__["evt"] = gr.SelectData
        native_walkbox_preview.select(native_walkbox_click,
                                      [native_state, native_room, native_walkbox_index, native_walkbox_corners,
                                       native_walkbox_corner],
                                      [native_walkbox_corners, native_walkbox_preview],
                                      concurrency_id="box-routes-editor", concurrency_limit=1)
        native_walkbox_clear.click(
            lambda raw, room, index: (*native_walkbox_draft(raw, room, index, "", None), 0),
            [native_state, native_room, native_walkbox_index],
            [native_walkbox_corners, native_walkbox_preview, native_walkbox_corner],
            concurrency_id="box-routes-editor", concurrency_limit=1)
        native_walkbox_undo.click(
            lambda raw, room, index, text: native_walkbox_draft(raw, room, index, text, None),
            [native_state, native_room, native_walkbox_index, native_walkbox_corners],
            [native_walkbox_corners, native_walkbox_preview],
            concurrency_id="box-routes-editor", concurrency_limit=1)

        def native_walkbox_geometry(raw, room, index, previous):
            if (not raw or not room or type(index) not in (int, float)
                    or not isfinite(index) or index != int(index) or not 1 <= index <= 254
                    or not any(item.name == room for item in parse_document(raw).rooms)):
                return "", 0, None, ""
            refreshed = refresh_walkbox_geometry_selection(raw, room, int(index), previous)
            if refreshed is None:
                return (gr.skip(),) * 4
            context, corners = refreshed
            return corners, 0, context, f"{room}: Walkbox {int(index)}"

        def native_walkbox_mask(raw, room, index, previous):
            if (not raw or not room or type(index) not in (int, float)
                    or not isfinite(index) or index != int(index) or not 1 <= index <= 254):
                return None, None, ""
            if not any(item.name == room for item in parse_document(raw).rooms):
                return None, None, ""
            refreshed = refresh_walkbox_mask_selection(raw, room, int(index), previous)
            if refreshed is None:
                return gr.skip(), gr.skip(), gr.skip()
            context, layer = refreshed
            return layer, context, f"{room}: Walkbox {int(index)}" if layer is not None else ""

        gr.on([native_room.change, native_state.change, native_walkbox_index.change],
              native_walkbox_geometry,
              [native_state, native_room, native_walkbox_index, native_walkbox_geometry_context],
              [native_walkbox_corners, native_walkbox_corner, native_walkbox_geometry_context,
               native_walkbox_geometry_selection],
              concurrency_id="box-routes-editor", concurrency_limit=1,
              trigger_mode="always_last", show_progress="hidden")
        gr.on([native_room.change, native_state.change, native_zplane_box_index.change],
              native_walkbox_mask,
              [native_state, native_room, native_zplane_box_index, native_walkbox_mask_context],
              [native_zplane_box_layer, native_walkbox_mask_context, native_walkbox_mask_selection],
              concurrency_id="walkbox-mask-assignment", concurrency_limit=1,
              trigger_mode="always_last", show_progress="hidden")

        def native_box_routes_fields(raw, room, previous):
            if raw is None:
                return "", "", None, gr.update(choices=[], value=None), gr.update(choices=[], value=None)
            rooms = parse_document(raw).rooms
            selected = next((r for r in rooms if r.name == room), rooms[0])
            refreshed = refresh_room_box_connections(raw, selected.name, previous)
            if refreshed is None:
                return (gr.skip(),) * 5
            context, text, note, choices = refreshed
            return (text, note, context,
                    gr.update(choices=choices, value=None), gr.update(choices=choices, value=None))

        gr.on([native_room.change, native_state.change], native_box_routes_fields,
              [native_state, native_room, native_box_routes_loaded],
              box_route_outputs,
              concurrency_id="box-routes-editor", concurrency_limit=1,
              trigger_mode="always_last", show_progress="hidden")

        native_box_routes_load.click(lambda raw, room: native_box_routes_fields(raw, room, None),
                                     [native_state, native_room], box_route_outputs,
                                     concurrency_id="box-routes-editor", concurrency_limit=1)

        def box_routes_check(raw, room, loaded):
            selected = next((r for r in parse_document(raw).rooms if r.name == room), None) if raw else None
            if selected is None or loaded != room_box_connections_context(raw, room):
                raise ValueError("Bitte zuerst Raum erneut auswählen")
            return selected

        def box_routes_preview(raw, room, loaded, text, first, second):
            try:
                selected = box_routes_check(raw, room, loaded)
                if len(selected.walkboxes) < 2:
                    return gr.update(value=None, visible=False), None, "Mindestens zwei Walkboxen anlegen"
                image = render_room_box_links_preview(raw, room, text, first, second)
                reviewed = "; ".join(part.strip() for part in text.split(";") if part.strip()) or "keine"
                return (gr.update(value=image, visible=True), loaded,
                        f"{room}: {len(selected.walkboxes)} Walkboxen; Auswahl {first or '-'} / {second or '-'}; gültiger Entwurf: {reviewed}, noch nicht übernommen")
            except ValueError as error:
                return gr.update(value=None, visible=False), None, str(error)

        gr.on([native_box_routes_loaded.change, native_box_routes_connections.change,
               native_box_routes_first.input, native_box_routes_second.input],
              box_routes_preview,
              [native_state, native_room, native_box_routes_loaded, native_box_routes_connections,
               native_box_routes_first, native_box_routes_second],
              [native_box_routes_preview, native_box_routes_view, native_box_routes_draft_note],
              concurrency_id="box-routes-editor", concurrency_limit=1,
              trigger_mode="always_last", show_progress="hidden")

        def box_routes_pick(raw, room, loaded, view, text, first, second, evt: gr.SelectData):
            try:
                box_routes_check(raw, room, loaded)
                if view != loaded:
                    raise ValueError("Bitte zuerst gültigen Verbindungsentwurf anzeigen")
                index = walkbox_link_click_index(raw, room, evt.index)
                if first is None or second is not None:
                    first, second = index, None
                elif first == index:
                    raise ValueError("Bitte eine andere Walkbox auswählen")
                else:
                    second = index
                return first, second, *box_routes_preview(raw, room, loaded, text, first, second)
            except ValueError as error:
                raise gr.Error(str(error)) from error

        box_routes_pick.__annotations__["evt"] = gr.SelectData
        native_box_routes_preview.select(box_routes_pick,
            [native_state, native_room, native_box_routes_loaded, native_box_routes_view,
             native_box_routes_connections, native_box_routes_first, native_box_routes_second],
            [native_box_routes_first, native_box_routes_second, native_box_routes_preview,
             native_box_routes_view, native_box_routes_draft_note],
            concurrency_id="box-routes-editor", concurrency_limit=1, show_progress="hidden")

        def box_routes_edit(raw, room, loaded, text, first, second, connect):
            try:
                box_routes_check(raw, room, loaded)
                return edit_room_box_links(raw, room, text, first, second, connect)
            except ValueError as error:
                raise gr.Error(str(error)) from error

        for button, connect in ((native_box_routes_link, True), (native_box_routes_unlink, False)):
            button.click(lambda *args, op=connect: box_routes_edit(*args, op),
                [native_state, native_room, native_box_routes_loaded, native_box_routes_connections,
                 native_box_routes_first, native_box_routes_second], [native_box_routes_connections])

        def native_gate_fields(raw, room, door):
            if raw is None:
                return gr.update(choices=[], value=None), None, False, gr.update(interactive=False)
            rooms = parse_document(raw).rooms
            selected = room if any(item.name == room for item in rooms) else rooms[0].name
            choices, door, box, reversible = room_walkbox_gate_form_values(raw, selected, door)
            return gr.update(choices=choices, value=door), box, reversible, gr.update(interactive=box is not None)

        def native_gate_selection(raw, room, door):
            return native_gate_fields(raw, room, door)[1:]

        for control in (native_room, native_state):
            control.change(native_gate_fields, [native_state, native_room, native_gate_door],
                           [native_gate_door, native_gate_box, native_gate_reversible, native_gate_remove])
        native_gate_door.input(native_gate_selection, [native_state, native_room, native_gate_door],
                               [native_gate_box, native_gate_reversible, native_gate_remove])

        def native_scal_fields(raw, room, slot, loaded):
            if (raw is None or type(slot) not in (int, float)
                    or not isfinite(slot) or slot != int(slot) or not 1 <= slot <= 4):
                return (*(gr.skip(),) * 5, None, None)
            rooms = parse_document(raw).rooms
            selected = next((r for r in rooms if r.name == room), rooms[0])
            identity = (selected.name, int(slot), selected.walkboxes, selected.scale_curves, selected.scale_slots)
            if identity == loaded:
                # An unrelated native edit must not erase the in-progress curve or sample.
                return (gr.skip(),) * 7
            return (*room_scale_form_values(raw, selected.name, int(slot)), identity, None)

        scal_form_inputs = [native_state, native_room, native_scal_slot, native_scal_loaded]
        for control in (native_room, native_state, native_scal_slot):
            control.change(native_scal_fields, scal_form_inputs, scal_form_outputs,
                           concurrency_id="scal-form", trigger_mode="always_last", show_progress="hidden")
        # A manual Room selection can change choices without dispatching Dropdown.change.
        native_room_selection.then(native_scal_fields, scal_form_inputs, scal_form_outputs,
                                   concurrency_id="scal-form", show_progress="hidden")

        def scal_actor_choices(raw, selected):
            choices = [("Referenzfigur", "")]
            if raw:
                choices += [(a.id, a.id) for a in parse_document(raw).actors
                            if actor_pose_animation_choices(raw, a.id)]
            return gr.update(choices=choices, value=selected if selected in {v for _, v in choices} else "")

        native_state.change(scal_actor_choices, [native_state, native_scal_actor], [native_scal_actor])

        def scal_frame_update(raw, actor_id, animation, direction):
            frames = actor_pose_frame_choices(raw, actor_id, animation, direction) if raw and actor_id else ()
            return gr.update(choices=[("Erster Bildframe", ""), *[(f, f) for f in frames]], value="")

        def scal_direction_update(raw, actor_id, animation, direction):
            choices = actor_pose_directions(raw, actor_id, animation) if raw and actor_id else ("S",)
            selected = direction if direction in choices else (choices[0] if choices else None)
            return gr.update(choices=choices, value=selected), scal_frame_update(raw, actor_id, animation, selected)

        def scal_animation_update(raw, actor_id, animation, direction):
            choices = actor_pose_animation_choices(raw, actor_id) if raw and actor_id else ("stand",)
            selected = animation if animation in choices else ("stand" if "stand" in choices else
                       (choices[0] if choices else None))
            return gr.update(choices=choices, value=selected), *scal_direction_update(raw, actor_id, selected, direction)

        for control in (native_state, native_scal_actor):
            control.change(scal_animation_update,
                [native_state, native_scal_actor, native_scal_animation, native_scal_direction],
                [native_scal_animation, native_scal_direction, native_scal_frame])
        native_scal_animation.input(scal_direction_update,
            [native_state, native_scal_actor, native_scal_animation, native_scal_direction],
            [native_scal_direction, native_scal_frame])
        native_scal_direction.input(scal_frame_update,
            [native_state, native_scal_actor, native_scal_animation, native_scal_direction], [native_scal_frame])

        def scal_zclip_choices(raw, room):
            selected = next((r for r in parse_document(raw).rooms if r.name == room), None) if raw else None
            choices = [("Walkbox (0)", 0), ("Ohne Maske (nur Vorschau)", -1)]
            if selected:
                choices += [(f"ZP{p.index:02d}", p.index) for p in selected.zplanes if 1 <= p.index <= 4]
            return gr.update(choices=choices, value=0)

        for control in (native_state, native_room):
            control.change(scal_zclip_choices, [native_state, native_room], [native_scal_zclip])

        def scal_object_choices(raw, room):
            selected = next((r for r in parse_document(raw).rooms if r.name == room), None) if raw else None
            choices = [("Kein Objekt", "")]
            if selected:
                choices += [(h.id, h.id) for h in selected.hotspots if h.sprite_pixels is not None]
            stack = (room, selected.hotspots, ()) if selected else None
            return (gr.update(choices=choices, value=""),
                    gr.update(choices=[("1 – IM01", 1)], value=1), stack, "")

        for control in (native_state, native_room):
            control.change(scal_object_choices, [native_state, native_room],
                           [native_scal_object, native_scal_object_state, native_scal_stack, native_scal_stack_text])

        def scal_object_states(raw, room, object_id, stack):
            states = scale_object_state_choices(raw, room, object_id) if raw and object_id else (1,)
            choices = [("0 – verborgen" if i == 0 else f"{i} – IM{i:02d}", i) for i in states]
            saved = dict(stack[2]).get(object_id, 1) if stack and stack[0] == room else 1
            return gr.update(choices=choices, value=saved if saved in states else None)

        native_scal_object.change(scal_object_states, [native_state, native_room, native_scal_object, native_scal_stack],
                                  [native_scal_object_state])

        def scal_stack_edit(action, raw, room, stack, object_id, state):
            try:
                current = next((r for r in parse_document(raw).rooms if r.name == room), None) if raw else None
                if current is None or stack is None or stack[:2] != (room, current.hotspots):
                    raise ValueError("Bitte Raum für die Kompositionsprobe erneut wählen")
                layers = edit_scale_object_layers(raw, room, stack[2], action, object_id, state)
                text = "; ".join(f"{key}:{value}" for key, value in layers)
                return (room, current.hotspots, layers), text, "" if action == "clear" or not layers else gr.skip()
            except ValueError as error:
                raise gr.Error(str(error)) from error

        for button, action in ((native_scal_stack_set, "set"), (native_scal_stack_earlier, "earlier"),
                               (native_scal_stack_later, "later"), (native_scal_stack_remove, "remove"),
                               (native_scal_stack_clear, "clear")):
            button.click(lambda *args, op=action: scal_stack_edit(op, *args),
                [native_state, native_room, native_scal_stack, native_scal_object, native_scal_object_state],
                [native_scal_stack, native_scal_stack_text, native_scal_object])

        def scal_actor_stack_identity(raw, room):
            return (room, sha256(raw.encode("utf-8")).hexdigest()) if raw else None

        def scal_actor_stack_reset(raw, room):
            identity = scal_actor_stack_identity(raw, room)
            return (*identity, ()) if identity else None, ""

        for control in (native_state, native_room):
            control.change(scal_actor_stack_reset, [native_state, native_room],
                           [native_scal_actor_stack, native_scal_actor_stack_text])

        def scal_actor_stack_edit(action, raw, room, slot, s1, y1, s2, y2, boxes,
                                  loaded, point, actor_id, direction, zclip, stack, animation, frame_id):
            try:
                current = next((r for r in parse_document(raw).rooms if r.name == room), None) if raw else None
                identity = scal_actor_stack_identity(raw, room)
                if (current is None or stack is None or stack[:2] != identity
                        or loaded != (room, slot, current.walkboxes, current.scale_curves, current.scale_slots)):
                    raise ValueError("Bitte Raum und SCAL-Slot erneut auswählen")
                candidate = raw
                if action == "set":
                    values = (slot, s1, y1, s2, y2)
                    if any(type(v) not in (int, float) or not isfinite(v) or v != int(v) for v in values):
                        raise ValueError("SCAL-Werte müssen ganze Zahlen sein")
                    candidate = author_room_scale_curve(raw, room, *map(int, values), boxes)
                sample_point = point[2:] if point is not None and point[:2] == (room, slot) else None
                poses = edit_scale_actor_poses(candidate, room, stack[2], action,
                                               actor_id, sample_point, direction, zclip,
                                               animation=animation, frame_id=frame_id or None)
                text = "; ".join(f"{pose[0]}:" + ",".join(map(str, pose[1:])) for pose in poses)
                return (*identity, poses), text
            except ValueError as error:
                raise gr.Error(str(error)) from error

        for button, action in ((native_scal_actor_set, "set"), (native_scal_actor_remove, "remove"),
                               (native_scal_actor_clear, "clear")):
            button.click(lambda *args, op=action: scal_actor_stack_edit(op, *args),
                [native_state, native_room, native_scal_slot, native_scal_s1, native_scal_y1, native_scal_s2,
                 native_scal_y2, native_scal_boxes, native_scal_loaded, native_scal_sample,
                 native_scal_actor, native_scal_direction, native_scal_zclip, native_scal_actor_stack,
                 native_scal_animation, native_scal_frame],
                [native_scal_actor_stack, native_scal_actor_stack_text])

        def scal_preview_fields(raw, room, slot, s1, y1, s2, y2, boxes, loaded, point, actor_id, direction, zclip,
                                object_id, object_state, stack, actor_stack, animation, frame_id, show_geometry):
            try:
                current = next((r for r in parse_document(raw).rooms if r.name == room), None) if raw else None
                if current is None or loaded != (room, slot, current.walkboxes, current.scale_curves, current.scale_slots):
                    raise ValueError("Bitte Raum und SCAL-Slot auswählen")
                values = (slot, s1, y1, s2, y2)
                if any(type(v) not in (int, float) or not isfinite(v) or v != int(v) for v in values):
                    raise ValueError("SCAL-Werte müssen ganze Zahlen sein")
                # A sample belongs to the loaded room and slot, not the next one.
                sample_point = point[2:] if point is not None and point[:2] == (room, slot) else None
                # Retain geometry while the direction selector refreshes.
                frames = actor_pose_frame_choices(raw, actor_id, animation, direction) if actor_id else ()
                valid_pose = not actor_id or bool(frames) and (not frame_id or frame_id in frames)
                valid_plane = zclip in (-1, 0) or any(p.index == zclip and p.index <= 4 for p in current.zplanes)
                valid_object = not object_id or object_state in scale_object_state_choices(raw, room, object_id)
                layers = stack[2] if stack is not None and stack[:2] == (room, current.hotspots) else ()
                composed = layers or (((object_id, object_state),) if valid_object and object_id else ())
                poses = actor_stack[2] if actor_stack is not None and actor_stack[:2] == scal_actor_stack_identity(raw, room) else ()
                image, sample = render_room_scale_preview(raw, room, *map(int, values), boxes,
                    point=sample_point if valid_pose and valid_plane else None,
                    actor_id=actor_id or None, direction=direction, zclip=zclip,
                    object_layers=composed, actor_poses=poses, animation=animation, frame_id=frame_id or None,
                    show_geometry=show_geometry)
                note = "Gültiger Entwurf; per Bildklick Y-Anker setzen oder Figurengröße prüfen."
                if poses:
                    if sample_point is not None:
                        note = f"Probeziel X{sample_point[0]}/Y{sample_point[1]} (Übernehmen ändert nur die Vorschau)."
                    animations = {p[0]: p[5] if len(p) == 7 else "stand" for p in poses}
                    note += " Actor-Komposition (Y-Reihenfolge): " + "; ".join(
                        f"{key}, Box {index}, X{x}/Y{y}, {facing}, {scale}/255, {height} Pixel, "
                        + (f"ZP{plane:02d}" if plane else "ohne Maske") + f", {animations[key]}, {frame}"
                        for key, index, x, y, facing, scale, height, plane, frame in sample) + "."
                elif sample is not None:
                    index, x, y, scale, height = sample
                    if actor_id:
                        _, _, frame = render_scaled_actor_pose(raw, actor_id, direction, scale,
                                                                animation=animation, frame_id=frame_id or None)
                        plane = scale_preview_mask_index(raw, room, index, zclip)
                        mask_label = f"ZP{plane:02d}" if plane else "ohne Maske"
                        note = (f"Box {index}, X{x}/Y{y}: {scale}/255; Höhe {height} Pixel; "
                                f"{actor_id}, {direction}, {animation}, {frame}; {mask_label} "
                                "(Einzelbild, Editor-Skalierung).")
                    else:
                        note = f"Box {index}, X{x}/Y{y}: {scale}/255; Referenzhöhe {height} Pixel (schematisch)."
                elif not valid_pose:
                    note = "Bitte eine vorhandene Animation, Blickrichtung und einen Bildframe auswählen."
                elif not valid_plane:
                    note = "Bitte eine vorhandene Z-Ebene auswählen."
                elif sample_point is not None:
                    note = "Keine eindeutige Walkbox mit diesem SCAL-Slot am gewählten Punkt."
                if composed:
                    note += " Objektprobe (Zeichenfolge): " + "; ".join(
                        f"{key}, " + ("verborgen" if state == 0 else f"IM{state:02d}")
                        for key, state in composed) + "."
                elif not valid_object:
                    note += " Bitte einen vorhandenen Objektbildzustand auswählen."
                note += " Geometrie eingeblendet." if show_geometry else " Geometrie ausgeblendet."
                return gr.update(value=image, visible=True), loaded, note
            except ValueError as error:
                return gr.update(value=None, visible=False), None, str(error)

        scal_preview_inputs = [
            native_state, native_room, native_scal_slot, native_scal_s1, native_scal_y1, native_scal_s2,
            native_scal_y2, native_scal_boxes, native_scal_loaded, native_scal_sample, native_scal_actor,
            native_scal_direction, native_scal_zclip, native_scal_object, native_scal_object_state,
            native_scal_stack, native_scal_actor_stack, native_scal_animation, native_scal_frame,
            native_scal_show_geometry,
        ]
        scal_preview_outputs = [native_scal_preview, native_scal_view, native_scal_preview_note]
        gr.on(
            [c.input for c in (native_scal_s1, native_scal_y1, native_scal_s2, native_scal_y2, native_scal_boxes)]
            + [c.change for c in (native_scal_loaded, native_scal_actor, native_scal_direction,
                                  native_scal_zclip, native_scal_object, native_scal_object_state,
                                  native_scal_stack, native_scal_actor_stack, native_scal_animation,
                                  native_scal_frame, native_scal_show_geometry)],
            scal_preview_fields, scal_preview_inputs, scal_preview_outputs,
            concurrency_id="scal-preview", trigger_mode="always_last", show_progress="hidden",
        )

        def scal_pick(raw, room, slot, s1, y1, s2, y2, boxes, loaded, point,
                      actor_id, direction, zclip, object_id, object_state, stack, actor_stack,
                      animation, frame_id, show_geometry, view, mode, evt: gr.SelectData):
            try:
                current = next((r for r in parse_document(raw).rooms if r.name == room), None) if raw else None
                if current is None or loaded != view or loaded != (
                        room, slot, current.walkboxes, current.scale_curves, current.scale_slots):
                    raise ValueError("Bitte zuerst gültigen SCAL-Entwurf anzeigen")
                if mode == "sample":
                    x, y = ego_start_click_position(raw, room, evt.index)
                    point = (room, slot, x, y)
                    edited = (gr.skip(), gr.skip(), point)
                else:
                    if any(type(v) not in (int, float) or not isfinite(v) or v != int(v) for v in (y1, y2)):
                        raise ValueError("Y-Anker müssen ganze Zahlen sein")
                    y1, y2 = scale_curve_click(raw, room, evt.index, mode, int(y1), int(y2))
                    edited = (y1, y2, gr.skip())
                # Publish the clicked draft and its preview together, not via a second change event.
                return (*edited, *scal_preview_fields(raw, room, slot, s1, y1, s2, y2, boxes, loaded, point,
                    actor_id, direction, zclip, object_id, object_state, stack, actor_stack,
                    animation, frame_id, show_geometry))
            except ValueError as error:
                raise gr.Error(str(error)) from error

        scal_pick.__annotations__["evt"] = gr.SelectData
        native_scal_preview.select(scal_pick, [*scal_preview_inputs, native_scal_view, native_scal_pick_mode],
            [native_scal_y1, native_scal_y2, native_scal_sample, *scal_preview_outputs],
            concurrency_id="scal-preview", show_progress="hidden")

        def named_call_choices(raw, **selected):
            formulas = parse_document(raw).named_calculations if raw else ()
            return gr.update(choices=[(item.label, item.id) for item in formulas], **selected)

        def named_call_arguments(raw, identifier, operands=()):
            formula = formula_definition(raw, identifier)
            names = formula.inputs if formula else ()
            choices = live_value_choices(parse_document(raw)) if names else []
            return [gr.update(label=f"{names[i]}: Spielwert oder Zahl", visible=True, choices=choices,
                              value=str(operands[i]) if i < len(operands) else None)
                    if i < len(names) else gr.update(visible=False, value=None, choices=[])
                    for i in range(FORMULA_INPUT_COUNT)]

        native_kind.change(lambda kind: gr.update(visible=kind == NAMED_CALCULATION_KIND),
                           [native_kind], [named_call_panel], queue=False, show_progress="hidden")
        native_state.change(named_call_choices, [native_state], [named_call_formula],
                            trigger_mode="always_last", show_progress="hidden")
        named_call_formula.input(named_call_arguments, [native_state, named_call_formula], named_call_values,
                                 queue=False, show_progress="hidden")

        def native_actor_update(raw, actor, kind, animation):
            if kind in (NAMED_CALCULATION_KIND, CALCULATE_GAME_VALUE_KIND, GAME_VALUE_GAP_KIND, ROOM_POINT_DISTANCE_KIND):
                return gr.skip()
            return action_animation_choices(raw, actor, kind, animation)

        native_actor.change(native_actor_update, [native_state, native_actor, native_kind, native_animation],
                            [native_animation], preprocess=False,
                            trigger_mode="always_last", show_progress="hidden")
        def native_actor_zclip_update(raw, actor_id):
            actor = next((actor for actor in parse_document(raw).actors if actor.id == actor_id), None) if raw is not None else None
            return (actor.initial_zclip, actor.reset_zclip_on_room_entry) if actor else (0, False)

        # While rooms change, a queued read can see an earlier Actor after
        # the dropdown choices reset. Let read-only views handle the snapshot.
        gr.on([native_actor.change, native_state.change], native_actor_zclip_update,
              [native_state, native_actor], [native_actor_zclip, native_actor_zclip_reset],
              preprocess=False, trigger_mode="always_last", show_progress="hidden")
        def native_sequence_update(raw, identity):
            steps = sequence_steps(raw, identity) if raw is not None and identity else ()
            return (gr.update(choices=[(f"{i+1}. {text}", i) for i, text in enumerate(steps)],
                              value=0 if steps else None),
                    "\n".join(f"{i+1}. {text}" for i, text in enumerate(steps)) or "Noch keine Schritte",
                    sequence_skip_enabled(raw, identity) if raw is not None and identity else False)

        native_sequence.change(lambda raw, identity: sequence_skip_enabled(raw, identity)
                               if raw is not None and identity else False,
                               [native_state, native_sequence], [native_skippable],
                               trigger_mode="always_last", show_progress="hidden")
        from .scumm_proximity import DISTANCE_PREFIX
        from .scumm_room_membership import ROOM_OBJECT_MEMBERSHIP_KIND
        from .studio_proximity import (DISTANCE_POINT, distance_point_fields, distance_point_token,
                                       relative_distance_choices, relative_distance_selection)
        from .scumm_actor_movement_animation import movement_animation_choices
        from .scumm_native_predicates import (ACTOR_ANIMATION_COUNT_PREFIX, ACTOR_LAYER_PREFIX, ACTOR_ELEVATION_PREFIX, ACTOR_SCALE_X_PREFIX, ACTOR_COSTUME, ACTOR_CURRENT_ANIMATION, ACTOR_FACING, ACTOR_FACING_LABELS, ACTOR_MOVING, ACTOR_IN_ROOM, ACTIVE_PLAYER,
                                              ROOM_POSITION_PREFIXES, INVENTORY_COUNT_TARGET, INVENTORY_POSITION_PREFIX, EMPTY_INVENTORY_POSITION, INVENTORY_POSSESSED, OBJECT_CLASS,
                                              INVENTORY_OWNER_SUFFIX, INVENTORY_POSSESSED_PREFIX,
                                              inventory_condition_target, is_inventory_condition,
                                              ROOM_CUE_RUNNING, ROOM_OBJECT_SCRIPT_RUNNING)

        def is_motion_condition(target):
            return isinstance(target, str) and target.startswith(f"native:{ACTOR_MOVING}:")

        def is_running_condition(target):
            return isinstance(target, str) and target.startswith((f"native:{ROOM_CUE_RUNNING}:",
                                                                  f"native:{ROOM_OBJECT_SCRIPT_RUNNING}:"))

        def is_object_class_condition(target):
            return isinstance(target, str) and target.startswith(f"native:{OBJECT_CLASS}:")

        def has_named_condition_value(target):
            return ((isinstance(target, str) and target.startswith("mark:"))
                    or is_motion_condition(target) or is_running_condition(target)
                    or (isinstance(target, str) and target.startswith((
                        f"native:{ACTOR_FACING}:", f"native:{ROOM_OBJECT_MEMBERSHIP_KIND}:", f"native:{ACTIVE_PLAYER}:")))
                    or (is_object_class_condition(target) and (
                        target.endswith((":clickable", ":untouchable")) or "@" in target)))

        def is_actor_room_condition(target):
            return isinstance(target, str) and target.startswith(f"native:{ACTOR_IN_ROOM}:")

        def actor_room_choices(document):
            return [("Aktueller Raum", "@current"), *((room.name, room.name) for room in document.rooms)]

        def is_costume_condition(target):
            return isinstance(target, str) and target.startswith(f"native:{ACTOR_COSTUME}:")

        def is_animation_condition(target):
            return isinstance(target, str) and target.startswith(f"native:{ACTOR_CURRENT_ANIMATION}:")

        def animation_condition_choices(document):
            return [(f"{costume.name} / {animation.name}", f"{costume.name}:{animation.name}")
                    for costume in document.costumes for animation in movement_animation_choices(costume)]

        def is_distance_condition(target):
            return isinstance(target, str) and target.startswith(DISTANCE_PREFIX)

        def inventory_owner_choices(document):
            return [("Spielfigur", "player"),
                    *((actor.display_name or actor.id, f"actor:{actor.id}") for actor in document.actors)]

        def condition_value_label(target):
            if target == INVENTORY_COUNT_TARGET:
                return "Anzahl Gegenstände"
            if isinstance(target, str) and target.startswith(INVENTORY_POSITION_PREFIX):
                return "Position in der Inventarreihenfolge (ab 1)"
            if isinstance(target, str) and target.startswith(INVENTORY_POSSESSED_PREFIX):
                return "Gegenstand im Inventar (1 = Ja, 0 = Nein)"
            if is_actor_room_condition(target):
                return "Figur im gewählten Raum (1 = Ja, 0 = Nein)"
            if is_distance_condition(target):
                return "Abstand in der Szene"
            if is_animation_condition(target):
                return "Animation aktiv (1 = Ja, 0 = Nein)"
            if is_object_class_condition(target):
                return "Objektklasse (1–32)"
            if isinstance(target, str) and target.startswith(ACTOR_ANIMATION_COUNT_PREFIX):
                return "Animationsmarker (Anzahl)"
            if isinstance(target, str) and target.startswith(ACTOR_LAYER_PREFIX):
                return "Zeichenebene (0 = nach Bodenhöhe)"
            if isinstance(target, str) and target.startswith(ACTOR_ELEVATION_PREFIX):
                return "Höhe über dem Boden (Pixel, 0 = Bodenhöhe)"
            if isinstance(target, str) and target.startswith(ACTOR_SCALE_X_PREFIX):
                return "Aktuelle Figurengröße (255 = normal)"
            if isinstance(target, str) and target.startswith(ROOM_POSITION_PREFIXES):
                kind = target.split(":", 2)[1]
                axis = kind[-1].upper()
                return f"Anlaufkoordinate {axis}" if kind.startswith("object-") else f"Raumkoordinate {axis}"
            return "Wert (bei Ja/Nein-Bedingungen: 0 oder 1)"

        def condition_box_target(raw, target, box, room, x, y):
            if is_actor_room_condition(target):
                if box in (None, "@current"):
                    return target
                if box not in {value for _, value in actor_room_choices(parse_document(raw))}:
                    raise gr.Error("Bitte einen vorhandenen Raum für den Figurenaufenthalt wählen.")
                return f"{target}:{box}"
            if is_inventory_condition(target):
                if box in (None, "player"):
                    return target
                if box not in {value for _, value in inventory_owner_choices(parse_document(raw))}:
                    raise gr.Error("Bitte eine vorhandene Figur für das Inventar wählen.")
                return inventory_condition_target(target, box.removeprefix("actor:"))
            if is_distance_condition(target):
                if not box:
                    raise gr.Error("Bitte das Ziel für den Abstand wählen.")
                if box == DISTANCE_POINT:
                    area = next(item for item in parse_document(raw).rooms if item.name == room)
                    try:
                        box = distance_point_token(x, y, width=area.geometry.room_width,
                                                   height=area.geometry.room_height)
                    except ValueError as error:
                        raise gr.Error(str(error)) from error
                return f"{target}:{box}"
            if is_animation_condition(target):
                if box not in {value for _, value in animation_condition_choices(parse_document(raw))}:
                    raise gr.Error("Bitte eine Kostümanimation wählen.")
                return f"{target}:{box}"
            if is_costume_condition(target):
                if not box or not any(item.name == box for item in parse_document(raw).costumes):
                    raise gr.Error("Bitte das getragene Kostüm wählen.")
                return f"{target}:{box}"
            if not is_walkbox_condition_target(target):
                return target
            try:
                return walkbox_condition_target(parse_document(raw), target, box, room)
            except ValueError as error:
                raise gr.Error(str(error)) from error

        def stored_box_token(choices, room, target):
            if is_walkbox_condition_target(target):
                _, _, index = target.rpartition(":")
                prefix = f"{room}:{index}:"
                return next((token for _, token in choices if token.startswith(prefix)), None)
            return None

        def condition_resource_widget(document, boxes, target, value, room):
            if is_actor_room_condition(target):
                choices = actor_room_choices(document)
                return gr.update(label="Raum für den Figurenaufenthalt", choices=choices,
                                 value=value if value in {item for _, item in choices} else "@current")
            if is_inventory_condition(target):
                return gr.update(label="Inventar von", choices=inventory_owner_choices(document),
                                 value=value or "player")
            if is_distance_condition(target):
                area = next((item for item in document.rooms if item.name == room), document.rooms[0])
                choices = relative_distance_choices(area.hotspots, document.actors)
                value, _, _ = distance_point_fields(value)
                label = "Ziel für den Abstand"
            elif is_animation_condition(target):
                choices, label = animation_condition_choices(document), "Kostüm und Animation"
            elif is_costume_condition(target):
                choices = [(costume.name, costume.name) for costume in document.costumes]
                label = "Getragenes Kostüm"
            else:
                choices, label = boxes, "Laufbox (für Actor auf Laufbox)"
            return gr.update(label=label, choices=choices,
                             value=value if value in {item for _, item in choices} else None)

        def point_fields(target, box):
            selection, x, y = distance_point_fields(box) if is_distance_condition(target) else (None, None, None)
            return tuple(gr.update(visible=selection == DISTANCE_POINT, value=value) for value in (x, y))

        def variable_value(target):
            return isinstance(target, str) and target.startswith("var:")

        def has_membership(target, operator):
            return variable_value(target) and operator == "one_of"

        def operator_choices(target):
            if (isinstance(target, str) and target.startswith("mark:")) or is_animation_condition(target) or (isinstance(target, str) and target.startswith(INVENTORY_POSSESSED_PREFIX)):
                return ["=="]
            if isinstance(target, str) and target.startswith(INVENTORY_POSITION_PREFIX):
                return ["==", "!="]
            return [*numeric_comparisons, membership_label] if variable_value(target) else numeric_comparisons

        def operator_control(target, operator, **kwargs):
            kwargs.setdefault("visible", not has_named_condition_value(target)
                              and not is_object_class_condition(target) and not is_animation_condition(target))
            return gr.update(choices=operator_choices(target), value=operator, **kwargs)

        def parse_choice_editor(text, choices):
            try:
                return membership_text(text or "", choices)
            except ValueError as error:
                raise gr.Error(str(error)) from error

        def append_live_value(raw, reference, lines):
            if reference is None or raw is None:
                return gr.skip()
            choices = live_value_choices(parse_document(raw))
            label = dict((key, label) for label, key in choices).get(reference)
            if label is None:
                raise gr.Error("Bitte einen vorhandenen Spielwert hinzufügen.")
            updated = "\n".join(filter(None, ((lines or "").rstrip(), choice_label(label))))
            parse_choice_editor(updated, choices)
            return gr.update(value=updated)

        def rhs_value(target, number, reference, operator, members, choices):
            if has_membership(target, operator):
                return parse_choice_editor(members, choices)
            return reference if variable_value(target) and reference is not None else number

        def rhs_control(choices, target=None, value=None, operator="==", *, keep_value=False):
            update = dict(choices=[("Kein Spielwert", None),
                                   *((label, key) for label, key in choices if variable_value(key))])
            if not keep_value:
                update.update(value=value if variable_value(value) else None,
                              visible=variable_value(target),
                              label="Spielwert zur Liste hinzufügen" if has_membership(target, operator)
                              else "Vergleichen mit")
            return gr.update(**update)

        def numeric_condition(target, value, operator="=="):
            membership = has_membership(target, operator)
            return gr.update(value=0 if membership or variable_value(value) else value,
                             visible=not membership and not variable_value(value)
                             and not has_named_condition_value(target))

        def members_control(target=None, value=None, operator="==", choices=()):
            return gr.update(value=choices_text(value, choices) if isinstance(value, tuple) else "",
                             visible=has_membership(target, operator))

        def extra_row_view(rows, choices, index=-1):
            names = {value: label for label, value in choices}
            labels = [("Neue Zeile", -1)]
            for i, (join, target, op, value) in enumerate(rows):
                shown = puzzle_flag_form_target(target, value)
                display = (f"ist einer von: {', '.join(str(names.get(entry, entry)) for entry in value) or '(keine Werte)'}"
                           if op == "one_of" else f"{op} {names.get(value, value)}")
                detail = names.get(shown, shown) if shown != target else f"{names.get(target, target)} {display}"
                labels.append((f"{i + 3}. {'UND' if join == 'and' else 'ODER'} {detail}", i))
            join, target, op, value = rows[index] if index >= 0 else ("and", None, "==", 0)
            target = puzzle_flag_form_target(target, value)
            return (gr.update(choices=labels, value=index), join,
                    gr.update(choices=choices, value=target), operator_control(target, op),
                    numeric_condition(target, value, op), gr.update(interactive=index >= 0),
                    rhs_control(choices, target, value, op), members_control(target, value, op, choices))

        extra_fields = [native_extra_pick, native_extra_join, native_extra_target,
                        native_extra_operator, native_extra_value, native_extra_remove,
                        native_extra_rhs, native_extra_members]

        def action_subject(raw, identity):
            if not identity:
                return ""
            parts = identity.split("|")[:3]
            if len(parts) == 3 and parts[2] == OBJECT_FALLBACK_VERB:
                parts[2] = OBJECT_FALLBACK_LABEL
            elif raw and len(parts) == 3 and parts[2].startswith("ASCustomVerb"):
                parts[2] = next((verb.label for verb in parse_document(raw).custom_verbs
                                 if verb.id == parts[2]), parts[2])
            return " / ".join(parts)

        def native_condition_update(raw, identity, action_room, loaded, current_box):
            if raw is None:
                return (gr.update(choices=[("Immer ausführen", None)], value=None),
                        gr.update(value=0, visible=True), operator_control(None, "==", visible=True),
                        gr.update(choices=[("Keine", None)], value=None), 0, operator_control(None, "=="), "and",
                        gr.update(choices=[], value=None), None, "", *point_fields(None, None),
                        None, gr.update(visible=False), *extra_row_view((), ()), rhs_control(()), rhs_control(()),
                        members_control(), members_control())
            document = parse_document(raw)
            room_name = identity.split("|", 1)[0] if identity else action_room
            room_asset = next((area for area in document.rooms if area.name == room_name), document.rooms[0])
            room = room_asset.name
            form = sequence_condition_form(document, identity)
            target, state, operator, second, value, second_operator, join = form
            target = puzzle_flag_form_target(target, state)
            second = puzzle_flag_form_target(second, value)
            choices = [(hotspot.id, hotspot.id) for hotspot in room_asset.hotspots]
            choices += [(f"{other.name}: {h.id}", f"{other.name}::{h.id}")
                        for other in document.rooms if other.name != room for h in other.hotspots]
            choices += live_value_choices(document) + live_grid_choices(document) + puzzle_flag_form_choices(document)
            sounds = [(f"Nativer Soundstatus: {asset.id}", f"native:sound-active:{asset.id}")
                      for asset in (*document.sound_assets, *document.device_sound_assets) if asset.room == room]
            player_checks = [
                (f"Gesteuerte Figur ist {negative}{label}", f"native:{ACTIVE_PLAYER}:{actor}:{variant}")
                for label, actor in [("ursprüngliche Spielfigur", ORIGINAL_PLAYER),
                    *((item.display_name or item.id, item.id) for item in document.actors)]
                for negative, variant in (("", "is"), ("nicht ", "is-not"))
            ]
            actor_rooms = [(f"Nativer Actor-Aufenthalt: {actor.id}", f"native:{ACTOR_IN_ROOM}:{actor.id}")
                           for actor in document.actors]
            actor_walkboxes = [(f"Nativer Actor auf Laufbox: {actor.id}", f"native:actor-on-walkbox:{actor.id}")
                               for actor in document.actors]
            actor_regions = [(f"Nativer Actor geometrisch im Laufbereich: {actor.id}",
                              f"native:actor-geometrically-in-walkbox:{actor.id}")
                             for actor in document.actors]
            actor_costumes = [(f"Kostüm von {actor.display_name or actor.id}",
                                f"native:{ACTOR_COSTUME}:{actor.id}") for actor in document.actors]
            actor_animations = [(f"Aktive Animation von {actor.display_name or actor.id}",
                                  f"native:{ACTOR_CURRENT_ANIMATION}:{actor.id}") for actor in document.actors]
            actor_motion = [(f"{actor.display_name or actor.id}: {label}",
                             f"native:{ACTOR_MOVING}:{actor.id}:{state}")
                            for actor in document.actors
                            for state, label in (("moving", "in Bewegung"), ("standing", "steht"))]
            actor_positions = [(f"{actor.display_name or actor.id}: Position {label}",
                                f"native:actor-position-{axis}:{actor.id}")
                               for actor in document.actors
                               for axis, label in (("x", "horizontal (X)"), ("y", "vertikal (Y)"))]
            actor_depths = [(f"{actor.display_name or actor.id}: {label}", f"{prefix}{actor.id}")
                            for actor in document.actors
                            for prefix, label in ((ACTOR_LAYER_PREFIX, "Zeichenebene"),
                                                  (ACTOR_ELEVATION_PREFIX, "Höhe über dem Boden"),
                                                  (ACTOR_SCALE_X_PREFIX, "Aktuelle Größe"))]
            actor_markers = [(f"{actor.display_name or actor.id}: Animationsmarker",
                              f"{ACTOR_ANIMATION_COUNT_PREFIX}{actor.id}") for actor in document.actors]
            object_positions = [(f"{item.label} ({item.id}): Anlaufpunkt {label}",
                                 f"native:object-position-{axis}:{item.id}")
                                for item in room_asset.hotspots
                                for axis, label in (("x", "horizontal (X)"), ("y", "vertikal (Y)"))]
            object_classes = [(f"{item.label} ({item.id}): {label}", f"native:{OBJECT_CLASS}:{item.id}:{mode}")
                              for item in room_asset.hotspots
                              for mode, label in (("clickable", "ist anklickbar"),
                                                  ("untouchable", "ist unanklickbar"),
                                                  ("has", "hat Objektklasse"),
                                                  ("lacks", "hat nicht Objektklasse"))]
            object_classes += [
                (f"{item.label or item.id} ({item.id}): {wording} {entry.label}",
                 named_object_class_condition_target(f"native:{OBJECT_CLASS}:{item.id}:{mode}", entry.slot))
                for item in room_asset.hotspots for entry in document.object_classes
                for mode, wording in (("has", "hat"), ("lacks", "hat nicht"))]
            room_check_targets = [(item.label or item.id, item.id) for item in room_asset.hotspots]
            room_check_targets.extend((label, key) for label, key in object_movement_choices(document, room)
                                      if "::" in key)
            room_membership = [
                (f"{label}: {wording}", f"native:{ROOM_OBJECT_MEMBERSHIP_KIND}:{key}:{value}")
                for label, key in room_check_targets
                for value, wording in (("loaded", "im aktuellen Raum geladen"),
                                       ("absent", "im aktuellen Raum nicht geladen"))
            ]
            actor_facings = [(f"{actor.display_name or actor.id}: blickt nach {label}",
                              f"native:{ACTOR_FACING}:{actor.id}:{direction}")
                             for actor in document.actors for direction, label in ACTOR_FACING_LABELS.items()]
            distances = [(f"Abstand: {actor.display_name or actor.id} ({actor.id})",
                          relative_distance_selection(actor.id)) for actor in document.actors]
            distances.extend((f"Abstand: {item.label or item.id} (Raumobjekt: {item.id})",
                              relative_distance_selection(item.id, "object")) for item in room_asset.hotspots)
            boxes = walkbox_condition_choices(document, room, action_room)
            inventory = [(f"Im Inventar: {item.label} ({item.id})", f"native:{INVENTORY_POSSESSED}:{item.id}")
                         for origin in document.rooms for item in origin.hotspots if item.pickup]
            inventory_slots = [("Inventarplatz ist leer", INVENTORY_POSITION_PREFIX + EMPTY_INVENTORY_POSITION),
                               *((f"Inventarplatz: {item.label or item.id} ({origin.name})", INVENTORY_POSITION_PREFIX + item.id)
                                 for origin in document.rooms for item in origin.hotspots if item.pickup)]
            cue_states = [(f"{cue.label} {label}", f"native:{ROOM_CUE_RUNNING}:{cue.id}:{value}")
                          for cue in available_room_cues(document.room_cues, room)
                          for value, label in (("running", "läuft"), ("stopped", "läuft nicht"))]
            object_scripts = [
                (f"Objektablauf: {item.label or item.id} {label}",
                 f"native:{ROOM_OBJECT_SCRIPT_RUNNING}:{item.id}:{value}")
                for item in room_asset.hotspots
                for value, label in (("running", "läuft"), ("stopped", "läuft nicht"))
            ]
            primary_choices = [("Immer ausführen", None), *choices,
                               ("Anzahl im Inventar", INVENTORY_COUNT_TARGET), *inventory, *inventory_slots, *sounds,
                               *player_checks, *actor_rooms, *actor_walkboxes, *actor_regions, *actor_motion, *actor_markers, *actor_positions, *actor_depths, *distances, *object_positions, *object_classes, *room_membership, *actor_facings, *actor_costumes, *actor_animations, *cue_states, *object_scripts]
            secondary_choices = [("Keine", None), *choices]
            extras = sequence_additional_conditions(document, identity)
            groups = sequence_condition_groups(document, identity)
            context = (identity, form, extras, tuple(primary_choices), tuple(secondary_choices),
                       (tuple(boxes), tuple(costume.name for costume in document.costumes),
                        tuple(animation_condition_choices(document))), groups)
            if context == loaded:
                return (gr.skip(),) * len(condition_outputs)
            if loaded is not None and context[:3] == loaded[:3] and context[-1] == loaded[-1]:
                # Refresh available resources without replacing a pending condition edit.
                return (gr.update(choices=primary_choices), gr.skip(), gr.skip(),
                        gr.update(choices=secondary_choices), gr.skip(), gr.skip(), gr.skip(),
                        condition_resource_widget(document, boxes, target, current_box, room),
                        context, gr.skip(), gr.skip(), gr.skip(),
                        gr.skip(), gr.skip(), gr.skip(), gr.skip(),
                        gr.update(choices=choices), gr.skip(), gr.skip(), gr.skip(),
                        rhs_control(choices, keep_value=True), gr.skip(), rhs_control(choices, keep_value=True),
                        rhs_control(choices, keep_value=True), gr.skip(), gr.skip())
            named_value = has_named_condition_value(target)
            if is_motion_condition(target):
                target = f"{target}:{'moving' if state else 'standing'}"
            elif is_running_condition(target):
                target = f"{target}:{'running' if state else 'stopped'}"
            if is_inventory_condition(target.partition(INVENTORY_OWNER_SUFFIX)[0] if isinstance(target, str) else target):
                target, _, owner = target.partition(INVENTORY_OWNER_SUFFIX)
                box = f"actor:{owner}" if owner else "player"
            elif is_distance_condition(target):
                prefix, kind, subject, box = target.split(":", 3)
                target = f"{prefix}:{kind}:{subject}"
            elif is_animation_condition(target):
                target, costume, animation = target.rsplit(":", 2)
                box = f"{costume}:{animation}"
            elif is_actor_room_condition(target):
                _, _, resource = target.split(":", 2)
                actor, _, box = resource.partition(":")
                target = f"native:{ACTOR_IN_ROOM}:{actor}"
            elif is_costume_condition(target):
                target, _, box = target.rpartition(":")
            else:
                box = stored_box_token(boxes, room, target)
                if box is not None:
                    target = target.rpartition(":")[0]
            selection = action_subject(raw, identity)
            return (gr.update(choices=primary_choices, value=target),
                    {**numeric_condition(target, state, operator), "label": condition_value_label(target)},
                    operator_control(target, operator,
                                     visible=not named_value and not is_object_class_condition(target)
                                     and not is_animation_condition(target)),
                    gr.update(choices=secondary_choices, value=second),
                    numeric_condition(second, value, second_operator), operator_control(second, second_operator), join,
                    condition_resource_widget(document, boxes, target, box, room), context, selection,
                    *point_fields(target, box), (identity, extras, groups),
                    gr.update(visible=bool(second or extras)), *extra_row_view(extras, choices),
                    rhs_control(choices, target, state, operator),
                    rhs_control(choices, second, value, second_operator),
                    members_control(target, state, operator, choices),
                    members_control(second, value, second_operator, choices))

        condition_outputs = [
            native_condition_object, native_condition_state, native_condition_operator,
            native_second_target, native_second_value, native_second_operator, native_condition_join,
            native_condition_box, native_condition_loaded, native_condition_selection,
            native_point_x, native_point_y, native_extra_draft, native_extra_group, *extra_fields,
            native_condition_rhs, native_second_rhs, native_condition_members, native_second_members]
        gr.on([native_state.change, native_room.change], native_condition_update,
              [native_state, native_sequence, native_room, native_condition_loaded, native_condition_box],
              condition_outputs, trigger_mode="always_last",
              concurrency_id="native-step-editor", concurrency_limit=1, show_progress="hidden")

        def publish_condition(data, action_room):
            data.update(zip(condition_outputs, native_condition_update(
                data[native_state], data[native_sequence]["value"], action_room, None, None)))
            return data

        def refresh_condition_resource(raw, target, identity, action_room):
            if not raw:
                return (gr.skip(),) * 5
            document = parse_document(raw)
            room = identity.split("|", 1)[0] if identity else action_room
            fields_visible = not has_named_condition_value(target)
            return (condition_resource_widget(document, walkbox_condition_choices(document, room, action_room),
                                              target, None, room),
                    gr.update(label=condition_value_label(target), **({"value": 1} if isinstance(target, str)
                                                                        and target.startswith(INVENTORY_POSITION_PREFIX) else {})),
                    gr.update(visible=fields_visible and not is_object_class_condition(target)
                              and not is_animation_condition(target)),
                     *point_fields(None, None))

        native_condition_object.input(refresh_condition_resource,
            [native_state, native_condition_object, native_sequence, native_room],
            [native_condition_box, native_condition_state, native_condition_operator, native_point_x, native_point_y],
            show_progress="hidden")

        def operand_visibility(target, reference, operator):
            membership = has_membership(target, operator)
            reference_selected = variable_value(target) and reference is not None
            clear = membership or not variable_value(target)
            label = "Spielwert zur Liste hinzufügen" if membership else "Vergleichen mit"
            return (gr.update(visible=variable_value(target), label=label, **({"value": None} if clear else {})),
                    gr.update(visible=not membership and not reference_selected
                              and not has_named_condition_value(target)),
                    gr.update(visible=membership))

        def choose_condition_target(target, reference, operator):
            # Leave an in-progress list alone when moving between game values.
            if (operator_choices(target) == ["=="] or (operator == "one_of" and not variable_value(target))
                    or (isinstance(target, str) and target.startswith(INVENTORY_POSITION_PREFIX)
                        and operator not in ("==", "!="))):
                operator = "=="
            return (*operand_visibility(target, reference, operator), operator_control(target, operator))

        def choose_condition_rhs(raw, target, reference, operator, text):
            dropdown, number, members = operand_visibility(target, reference, operator)
            if has_membership(target, operator):
                members.update(append_live_value(raw, reference, text))
            return dropdown, number, members

        for lhs, rhs, number, operator, members in (
                (native_condition_object, native_condition_rhs, native_condition_state,
                 native_condition_operator, native_condition_members),
                (native_second_target, native_second_rhs, native_second_value,
                 native_second_operator, native_second_members),
                (native_extra_target, native_extra_rhs, native_extra_value,
                 native_extra_operator, native_extra_members)):
            lhs.input(choose_condition_target, [lhs, rhs, operator], [rhs, number, members, operator],
                      queue=False, trigger_mode="always_last", show_progress="hidden")
            operator.input(operand_visibility, [lhs, rhs, operator], [rhs, number, members],
                           queue=False, trigger_mode="always_last", show_progress="hidden")
            rhs.input(choose_condition_rhs, [native_state, lhs, rhs, operator, members], [rhs, number, members],
                      queue=False, trigger_mode="once", show_progress="hidden")

        def show_point_fields(target, box):
            visible = is_distance_condition(target) and box == DISTANCE_POINT
            return gr.update(visible=visible), gr.update(visible=visible)

        native_condition_box.input(show_point_fields, [native_condition_object, native_condition_box],
                                   [native_point_x, native_point_y], queue=False, show_progress="hidden")

        def native_exit_inventory_update(raw, identity):
            if not raw or not identity:
                return gr.update(choices=[], value=[], interactive=False)
            room = identity.split("|", 1)[0]
            choices = [(f"{other.name}: {h.id}", h.id if other.name == room else f"{other.name}::{h.id}")
                       for other in parse_document(raw).rooms for h in other.hotspots if h.pickup]
            return gr.update(choices=choices, value=list(sequence_inventory_requirements(raw, identity)),
                             interactive=identity.split("|")[2] == "WalkTo")

        native_sequence.change(native_exit_inventory_update, [native_state, native_sequence],
                               [native_exit_inventory])
        native_state.change(native_exit_inventory_update, [native_state, native_sequence],
                            [native_exit_inventory])
        native_exit_inventory_save.click(lambda *args: native_edit(set_sequence_inventory_requirements, *args),
                                         [native_state, native_sequence, native_exit_inventory],
                                         [native_state, *native_outputs, native_report])
        native_skip_save.click(lambda *args: native_edit(set_sequence_skippable, *args),
                               [native_state, native_sequence, native_skippable],
                               [native_state, *native_outputs, native_report],
                               concurrency_id="native-step-editor", concurrency_limit=1,
                               show_progress="hidden")
        fallback_outputs = [native_fallback_row, native_fallback, native_fallback_loaded]

        def fallback_token(raw, context):
            if context is None:
                return ""
            return sha256(json.dumps((parse_document(raw).id, context)).encode()).hexdigest()

        def fallback_view(raw, context):
            label = "Normale Ersatzreaktion"
            if context is not None:
                from .scumm_verb_presentation import FALLBACK_GAME_VERBS
                room, hotspot, verb = context[0]
                document = parse_document(raw)
                action = next((item.label for item in document.custom_verbs if item.id == verb),
                              FALLBACK_GAME_VERBS.get(verb, verb))
                label = f"Normale Ersatzreaktion für {action}: {hotspot} ({room})"
            return (gr.update(visible=context is not None),
                    gr.update(label=label, value=bool(context and context[-1])),
                    fallback_token(raw, context))

        def refresh_interaction_fallback(raw, identity, loaded):
            context = interaction_fallback_context(raw, identity)
            return (gr.skip(),) * len(fallback_outputs) if fallback_token(raw, context) == loaded else fallback_view(raw, context)

        def save_interaction_fallback(raw, identity, enabled, loaded):
            context = interaction_fallback_context(raw, identity)
            if context is None or fallback_token(raw, context) != loaded:
                raise gr.Error("Die Zustandsvarianten haben sich geändert. Bitte erneut auswählen.")
            result = native_edit(set_interaction_fallback, raw, identity, enabled, context)
            return (*result, *fallback_view(result[0], interaction_fallback_context(result[0], identity)))

        # The returned token travels with the browser form instead of a
        # server-side Gradio State update on a separate event queue.
        gr.on([native_state.change, native_sequence.change], refresh_interaction_fallback,
              [native_state, native_sequence, native_fallback_loaded], fallback_outputs,
              queue=False, trigger_mode="always_last", show_progress="hidden")
        native_fallback_save.click(save_interaction_fallback,
            [native_state, native_sequence, native_fallback, native_fallback_loaded],
            [native_state, *native_outputs, native_report, *fallback_outputs],
            concurrency_id="native-step-editor", concurrency_limit=1, show_progress="hidden")

        scene_input_outputs = [native_scene_block, native_scene_hide, native_scene_pause,
                               native_scene_input_save, native_scene_input_loaded]

        def scene_input_view(context):
            active = context is not None
            pause, block, hide = context[-3:] if active else (False, False, False)
            return (gr.update(value=block, interactive=active),
                    gr.update(value=hide, interactive=active),
                    gr.update(value=pause, interactive=active),
                    gr.update(interactive=active), context)

        def refresh_scene_input(raw, identity, loaded):
            context = sequence_scene_input_context(raw, identity)
            return (gr.skip(),) * len(scene_input_outputs) if context == loaded else scene_input_view(context)

        gr.on([native_state.change, native_sequence.change],
              refresh_scene_input, [native_state, native_sequence, native_scene_input_loaded],
              scene_input_outputs, queue=False, trigger_mode="always_last", show_progress="hidden")

        def save_scene_input(raw, identity, block, hide, pause, loaded):
            result = native_edit(set_sequence_scene_input, raw, identity, block, hide, loaded,
                                 pause_background=pause)
            feedback = ("Szenenbedienung gespeichert: "
                        + ("Eingaben gesperrt" if block or pause else "Eingaben möglich") + ", "
                        + ("Zeiger ausgeblendet" if hide else "Zeiger sichtbar")
                        + (", Hintergrundabläufe pausieren" if pause else ""))
            return (*result[:-1], feedback, *scene_input_view(sequence_scene_input_context(result[0], identity)))

        native_scene_input_save.click(
            save_scene_input, [native_state, native_sequence, native_scene_block,
                               native_scene_hide, native_scene_pause, native_scene_input_loaded],
            [native_state, *native_outputs, native_report, *scene_input_outputs],
            concurrency_id="native-step-editor", concurrency_limit=1, show_progress="hidden")

        playfield_outputs = [native_playfield_top, native_playfield_bottom,
                             native_playfield_save, native_playfield_variant, native_playfield_loaded]

        def playfield_view(context):
            active = context is not None
            top, bottom = (context[-1] or (None, None)) if active else (None, None)
            heading = "**Spielbild während der Szene**"
            if active:
                title = context[1].replace("|", " / ")
                heading += f" · {title}"
            return (gr.update(value=top, interactive=active),
                    gr.update(value=bottom, interactive=active),
                    gr.update(interactive=active), heading, context)

        def refresh_playfield(raw, identity, loaded):
            context = sequence_playfield_context(raw, identity)
            return (gr.skip(),) * len(playfield_outputs) if context == loaded else playfield_view(context)

        gr.on([native_state.change, native_sequence.change],
              refresh_playfield, [native_state, native_sequence, native_playfield_loaded],
              playfield_outputs, queue=False, trigger_mode="always_last", show_progress="hidden")

        def save_playfield(raw, identity, top, bottom, loaded):
            result = native_edit(set_sequence_playfield, raw, identity, top, bottom, loaded)
            return (*result[:-1], "Spielbild gespeichert.",
                    *playfield_view(sequence_playfield_context(result[0], identity)))

        native_playfield_save.click(
            save_playfield, [native_state, native_sequence, native_playfield_top,
                             native_playfield_bottom, native_playfield_loaded],
            [native_state, *native_outputs, native_report, *playfield_outputs],
            concurrency_id="native-step-editor", concurrency_limit=1, show_progress="hidden")

        def validate_condition_selection(raw, identity, loaded):
            if raw is not None and identity and loaded is not None:
                document = parse_document(raw)
                if (loaded[:3] == (identity, sequence_condition_form(document, identity),
                                   sequence_additional_conditions(document, identity))
                        and loaded[-1] == sequence_condition_groups(document, identity)):
                    return
            raise gr.Error("Bitte zuerst den Bedingungsentwurf der ausgewählten Interaktion laden.")

        def extra_rows(raw, identity, loaded, draft):
            validate_condition_selection(raw, identity, loaded)
            if draft is None or draft[0] != identity:
                raise gr.Error("Bitte die Interaktion erneut auswählen.")
            return draft[1]

        def extra_choices(loaded):
            return loaded[4][1:]

        def show_condition_groups(draft, first, second, join, loaded):
            if not (draft and first and second and loaded):
                return (gr.update(visible=False), "", gr.update(choices=[], value=None),
                        gr.update(choices=[], value=None), gr.update(choices=[], value=None, interactive=False),
                        gr.update(interactive=False))
            labels = dict((key, label) for label, key in (*loaded[3], *loaded[4]))
            rows = [(join, str(second)), *((row[0], row[1]) for row in draft[1])]
            choices = [(f"{i + 1}. {labels.get(key, key)}", i)
                       for i, key in enumerate([first, *(key for _, key in rows)])]
            preview = fold_condition_rows("1", [(op, str(i)) for i, (op, _) in enumerate(rows, 2)],
                                          draft[2], lambda op, a, b: f"({a} {'UND' if op == 'and' else 'ODER'} {b})")
            present = [(f"Zeilen {start + 1} bis {stop + 1}", f"{start}:{stop}") for start, stop in draft[2]]
            return (gr.update(visible=True), f"Auswertung: **{preview}**",
                    gr.update(choices=choices[:-1], value=None), gr.update(choices=choices[1:], value=None),
                    gr.update(choices=present, value=None, interactive=bool(present)),
                    gr.update(interactive=bool(present)))

        group_view = [native_groups, native_group_preview, native_group_first,
                      native_group_last, native_group_pick, native_group_remove]
        gr.on([native_extra_draft.change, native_condition_object.change, native_second_target.change,
               native_condition_join.change], show_condition_groups,
              [native_extra_draft, native_condition_object, native_second_target, native_condition_join,
               native_condition_loaded], group_view, trigger_mode="always_last",
              concurrency_id="native-step-editor", concurrency_limit=1, show_progress="hidden")

        def edit_condition_group(raw, identity, loaded, draft, first, second, start, stop, selected, *, remove=False):
            rows = extra_rows(raw, identity, loaded, draft)
            if not first or not second:
                raise gr.Error("Bitte zuerst die Voraussetzungen auswählen.")
            groups = draft[2]
            if remove:
                if selected not in {f"{a}:{b}" for a, b in groups}:
                    raise gr.Error("Bitte eine Gruppe zum Auflösen auswählen.")
                groups = tuple((a, b) for a, b in groups if f"{a}:{b}" != selected)
            else:
                try:
                    groups = condition_group_spans((*groups, (start, stop)), 2 + len(rows))
                except ValueError as error:
                    raise gr.Error(str(error)) from error
            return identity, rows, groups

        group_inputs = [native_state, native_sequence, native_condition_loaded, native_extra_draft,
                        native_condition_object, native_second_target, native_group_first, native_group_last,
                        native_group_pick]
        native_group_add.click(edit_condition_group, group_inputs, native_extra_draft,
                               concurrency_id="native-step-editor", concurrency_limit=1)
        native_group_remove.click(lambda *args: edit_condition_group(*args, remove=True), group_inputs,
                                  native_extra_draft, concurrency_id="native-step-editor", concurrency_limit=1)


        def select_extra_row(raw, identity, loaded, draft, index):
            rows = extra_rows(raw, identity, loaded, draft)
            if index is None or not -1 <= index < len(rows):
                raise gr.Error("Bitte eine vorhandene Zeile auswählen.")
            return extra_row_view(rows, extra_choices(loaded), index)[1:]

        def edit_extra_row(raw, identity, loaded, draft, index, second,
                           join=None, target=None, op=None, value=None, reference=None, members=None, *, remove=False):
            rows = list(extra_rows(raw, identity, loaded, draft))
            choices = extra_choices(loaded)
            groups = draft[2]
            if index is None or not -1 <= index < len(rows):
                raise gr.Error("Bitte eine vorhandene Zeile auswählen.")
            if remove:
                if index == -1:
                    raise gr.Error("Bitte zuerst die zu entfernende Zeile auswählen.")
                position = index + 2
                if any(start <= position <= stop for start, stop in groups):
                    raise gr.Error("Bitte zuerst die Gruppe dieser Zeile auflösen.")
                groups = tuple((start - int(start > position), stop - int(stop > position))
                               for start, stop in groups)
                del rows[index]
                index = -1
            else:
                if not second:
                    raise gr.Error("Bitte zuerst die zweite Bedingung wählen.")
                flag = puzzle_flag_form_value(target)
                if target not in {key for _, key in choices}:
                    raise gr.Error("Bitte eine vorhandene Bedingung wählen.")
                if flag:
                    target, value = flag
                    op = "=="
                else:
                    value = rhs_value(target, value, reference, op, members, choices)
                if value is None:
                    raise gr.Error("Bitte einen Wert wählen.")
                row = (join, target, op, value)
                if index == -1:
                    index = len(rows)
                    rows.append(row)
                else:
                    rows[index] = row
            return ((identity, tuple(rows), groups), *extra_row_view(rows, choices, index))

        native_second_target.change(
            lambda second, draft: gr.update(visible=bool(second or (draft and draft[1]))),
            [native_second_target, native_extra_draft], [native_extra_group],
            queue=False, show_progress="hidden")
        extra_inputs = [native_state, native_sequence, native_condition_loaded,
                        native_extra_draft, native_extra_pick]
        native_extra_pick.input(select_extra_row, extra_inputs, extra_fields[1:],
                                concurrency_id="native-step-editor", concurrency_limit=1,
                                show_progress="hidden")
        native_extra_apply.click(edit_extra_row,
            [*extra_inputs, native_second_target, native_extra_join, native_extra_target,
             native_extra_operator, native_extra_value, native_extra_rhs, native_extra_members],
            [native_extra_draft, *extra_fields],
            concurrency_id="native-step-editor", concurrency_limit=1, show_progress="hidden")
        native_extra_remove.click(lambda *args: edit_extra_row(*args, remove=True),
            [*extra_inputs, native_second_target], [native_extra_draft, *extra_fields],
            concurrency_id="native-step-editor", concurrency_limit=1, show_progress="hidden")

        def condition_form_arguments(raw, target, state, operator, second, value, second_operator, join,
                                     rhs, second_rhs, members, second_members):
            choices = (live_value_choices(parse_document(raw))
                       if "one_of" in (operator, second_operator) else ())
            a = puzzle_flag_form_value(target)
            b = puzzle_flag_form_value(second)
            return (a[0] if a else target,
                    a[1] if a else rhs_value(target, state, rhs, operator, members, choices), "==" if a else operator,
                    b[0] if b else second,
                    b[1] if b else rhs_value(second, value, second_rhs, second_operator, second_members, choices),
                    "==" if b else second_operator, join)

        def native_condition_save_form(raw, identity, target, box, x, y, loaded, action_room, draft, *args):
            rows = extra_rows(raw, identity, loaded, draft)
            if target is None and box:
                raise gr.Error("Bitte zuerst die Bedingung für die gewählte Laufbox auswählen.")
            target = condition_box_target(raw, target, box, identity.split("|", 1)[0], x, y)
            result = native_edit(set_sequence_condition, raw, identity, *condition_form_arguments(raw, target, *args),
                                 additional_conditions=rows, condition_groups=draft[2])
            return publish_condition(publish_action(result, 0), action_room)

        def action_choice_pickers(raw, kind):
            if kind == CALCULATE_GAME_VALUE_KIND:
                return (gr.update(visible=False),
                        gr.update(label="Rechenart", choices=CALCULATION_OPERATORS, visible=True))
            visible = raw is not None and kind == CHOICE_GAME_VALUE_KIND
            choices = live_value_choices(parse_document(raw)) if visible else ()
            return (gr.update(choices=choices, visible=visible),
                    gr.update(label="Spielwert als Ersatzwert", choices=[("Kein Spielwert", None), *choices], visible=visible))

        gr.on([native_state.change, native_kind.change], action_choice_pickers, [native_state, native_kind],
              [native_choice_picker, native_choice_fallback], queue=False,
              trigger_mode="always_last", show_progress="hidden")
        native_kind.input(lambda kind: "+" if kind == CALCULATE_GAME_VALUE_KIND else None,
                          [native_kind], [native_choice_fallback], queue=False, show_progress="hidden")
        native_choice_picker.input(
            lambda raw, ref, text: (append_live_value(raw, ref, text), None),
            [native_state, native_choice_picker, native_subtitle], [native_subtitle, native_choice_picker],
            queue=False, trigger_mode="once", show_progress="hidden")
        native_choice_fallback.input(lambda kind, ref: None if kind == CHOICE_GAME_VALUE_KIND and ref is not None else gr.skip(),
                                     [native_kind, native_choice_fallback], [native_amount], queue=False, show_progress="hidden")
        native_amount.input(lambda kind: None if kind == CHOICE_GAME_VALUE_KIND else gr.skip(),
                            [native_kind], [native_choice_fallback], queue=False, show_progress="hidden")

        def checkpoint_music_field(raw, kind, slot):
            visible = kind in CHECKPOINT_LABELS.values()
            modes = dict(parse_document(raw).checkpoint_music_modes) if visible and raw else {}
            return gr.update(visible=visible, value=modes.get(slot, "default"))

        gr.on([native_state.change, native_kind.change, native_amount.change],
              checkpoint_music_field, [native_state, native_kind, native_amount], [checkpoint_music],
              queue=False, trigger_mode="always_last", show_progress="hidden")

        native_kind.change(lambda kind: gr.update(visible=kind == CAPTURE_PLAYFIELD_CURSOR),
                           [native_kind], [native_cursor_hotspot], preprocess=False,
                           queue=False, trigger_mode="always_last", show_progress="hidden")
        native_kind.input(lambda kind: (255, 0, 0) if kind == CAPTURE_PLAYFIELD_CURSOR else (gr.skip(),) * 3,
                          [native_kind], [native_amount, native_cursor_hotspot_x, native_cursor_hotspot_y],
                          queue=False, show_progress="hidden")

        def cue_start_fields(form, name):
            inputs, bindings, variables = form
            current = dict(bindings).get(name, "default")
            choices = [("Standardwert der Eingabe", "default"), ("Feste Zahl", "number"),
                       *((f"Spielwert: {key}", f"var:{key}") for key in variables)]
            numeric = type(current) is int
            return (gr.update(choices=choices, value="number" if numeric else current),
                    gr.update(visible=numeric, value=current if numeric else None))

        def cue_start_view(form, name=None):
            inputs = form[0]
            current = name if name in inputs else next(iter(inputs), None)
            return (gr.update(visible=bool(inputs)), gr.update(choices=inputs, value=current),
                    *cue_start_fields(form, current))

        def native_step_context(raw, identity, number):
            fields = sequence_step_fields(raw, identity, number)
            cue_form = cue_start_form(raw, identity, number) if fields[0] == ROOM_CUE_START else ((), (), ())
            result_form = cue_result_form(raw, identity, number) if fields[0] == ROOM_CUE_START else None
            return identity, number, fields, cue_form, result_form

        def cue_result_view(form):
            if form is None:
                return gr.update(visible=False), gr.update(choices=[], value=None)
            label, current, variables, needs_wait = form
            caption = (f"Auf {label} warten und Ergebnis speichern in" if needs_wait
                       else f"Ergebnis von {label} speichern in")
            return (gr.update(visible=True),
                    gr.update(label=caption,
                              choices=[("Nicht speichern", ""), *((name, name) for name in variables)],
                              value=current or ""))

        def native_step_update(raw, identity, number, loaded=None):
            context = native_step_context(raw, identity, number)
            if context == loaded:
                # The variant action already supplied these fields. A queued
                # refresh of the same step must not overwrite an in-progress edit.
                return (gr.skip(),) * len(step_form)
            fields = context[2]
            if fields[0] in (BRANCH_CUE_KIND, CASES_CUE_KIND):
                fields = sequence_step_fields(raw, identity, None)
            selection = (action_subject(raw, identity) + f" / Schritt {int(number)+1}"
                         if identity and number is not None else "")
            sequence_room = identity.split("|", 1)[0] if identity else None
            sources = action_source_choices(raw, sequence_room, fields[0])
            if fields[0] in (CALCULATE_GAME_VALUE_KIND, GAME_VALUE_GAP_KIND, ROOM_POINT_DISTANCE_KIND, *SAVED_ACTOR_POSITION_KINDS):
                animation = action_animation_choices(raw, fields[1], fields[0], fields[2])
            else:
                animations = actor_animations(raw, fields[1]) if fields[1] and fields[0] not in (*value_source_actions, *MUSIC_GROUP_ACTIONS, QUEUE_MUSIC_KIND, ROOM_NOTICE_KIND, REMAP_SHARED_ROOM_ROUTE_KIND) else ()
                animation = gr.update(choices=animations, value=None if fields[0] == ROOM_NOTICE_KIND else fields[2])
            cue = native_cue_options(raw, sequence_room, fields[0])
            if fields[0] in ROOM_CUE_KINDS:
                # The selected stored step, unlike a label refresh, owns
                # the cue shown in the editor.
                cue["value"] = fields[3]
            notice = (fields[8], fields[5], fields[6]) if fields[0] in ROOM_NOTICE_KINDS else ("", None, None)
            # Text alignment belongs to its own radio, not the hidden compass
            # control. Gradio still validates that compass on the next action.
            face = "S" if fields[0] in ROOM_TEXT_LAYOUT_KINDS else fields[7]
            amount, availability = fields[4], None
            text = fields[8] if len(fields) > 8 and fields[0] != NAMED_CALCULATION_KIND else ""
            picker, fallback = action_choice_pickers(raw, fields[0])
            if fields[0] == CALCULATE_GAME_VALUE_KIND:
                fallback["value"] = text
            if fields[0] == CHOICE_GAME_VALUE_KIND:
                text = choices_text(text.splitlines(), sources)
                if variable_value(amount):
                    fallback["value"], amount = amount, None
                else:
                    fallback["value"] = None
            if fields[0] == VERB_PRESENTATION_KIND:
                amount, availability = None, fields[4]
                notice = (fields[7] or "", None, None)
                face = gr.skip()
            elif fields[0] == RASTER_TEXT_KIND:
                amount, face = None, gr.skip()

            live_notice = fields[0] == ROOM_NOTICE_KIND
            fixed_speech = fields[0] in speech_actions and fields[7] in ("left", "center")
            selected_actor = (current_speaker if fields[0] in speech_actions and fields[1] is None
                              else None if live_notice else fields[1])
            named = fields[0] == NAMED_CALCULATION_KIND
            group_track = (group_track_field(raw, fields[0]) | {"value": fields[1]}
                           if fields[0] == ASSIGN_MUSIC_GROUP else gr.skip())
            selected_actor = None if named or fields[0] in MUSIC_GROUP_ACTIONS else selected_actor
            formula_form = (named_call_choices(raw, value=fields[1]), *named_call_arguments(raw, fields[1], fields[8])
                            ) if named else (gr.skip(),) * (1 + FORMULA_INPUT_COUNT)
            return (fields[0], gr.update(choices=sources, value=selected_actor),
                    animation,
                    gr.skip() if fields[0] in ROOM_CUE_KINDS else
                    gr.update(choices=action_target_choices(raw, sequence_room, fields[0]),
                              value=(fields[3] or "text-default") if fields[0] in ROOM_TEXT_LAYOUT_KINDS else fields[3]),
                    cue,
                    gr.update(value=amount, precision=2 if fields[0] == ROOM_PALETTE_TRANSITION_KIND else 0,
                              **({"visible": not class_action_named(fields[0], fields[3])}
                                 if fields[0] in OBJECT_CLASS_ACTIONS else {})),
                    gr.update(value=None if fields[0] == VERB_PRESENTATION_KIND else fields[5],
                              precision=2 if fields[0] == MUSIC_LEVEL_KIND else 0),
                    fields[6], "S" if fixed_speech else face, text, None,
                    *notice, availability or "unchanged",
                    str(fields[5]) if fields[0] == VERB_PRESENTATION_KIND and fields[5] is not None else "",
                    picker, fallback,
                    (fields[7] if fields[0] in ROOM_TEXT_LAYOUT_KINDS and fields[7] != "S" else "default"),
                    str(fields[4]) if fields[0] in ROOM_TEXT_LAYOUT_KINDS and fields[4] is not None else "",
                    *(fields[9:11] if fields[0] in (DRAW_SCREEN_RECTANGLE_KIND, RESTORE_SCREEN_RECTANGLE_KIND, CAPTURE_PLAYFIELD_CURSOR) else (None, None)),
                    list(fields[9]) if fields[0] in VERB_SNAPSHOT_LABELS.values() else [],
                    gr.update(choices=notice_value_choices(raw), value=fields[1] if live_notice else None),
                    (fields[2] or "") if live_notice else "",
                    context, selection, None, text if fields[0] == SCREEN_OVERLAY_KIND else "",
                    *(fields[11:13] if fields[0] == CAPTURE_PLAYFIELD_CURSOR else (0, 0)),
                    gr.update(value=text, visible=True) if fields[0] == PALETTE_LOOKUP_KIND
                    else gr.update(visible=False),
                    fields[9] if fields[0] == RASTER_TEXT_KIND and len(fields) > 9 else True,
                    fields[7] if fixed_speech else "default",
                    *(fields[5:7] if fixed_speech else (None, None)),
                    str(fields[9]) if fixed_speech and len(fields) > 9 else "", *cue_start_view(context[3]),
                    *(fields[9:11] if fields[0] == ROOM_SHADOW_KIND else ("", "")), *formula_form,
                    *render_notice_parts(fields[9] if live_notice and len(fields) > 9 else (),
                                         choices=notice_composer_choices(raw, sequence_room) if live_notice else None),
                    group_track, *cue_result_view(context[4]))

        step_form = [native_kind, native_actor, native_animation, native_target, native_cue_target,
                     native_amount, native_move_x, native_move_y, native_face_direction,
                     native_subtitle, native_movement_draft, native_notice_text, native_notice_x, native_notice_y,
                     native_verb_availability, native_verb_background, native_choice_picker, native_choice_fallback,
                     native_raster_alignment, native_raster_clip, native_rectangle_x, native_rectangle_y,
                     native_snapshot_verbs, native_notice_value, native_notice_suffix,
                     native_step_loaded, native_step_selection,
                     native_overlay_file, native_overlay_name, native_cursor_hotspot_x, native_cursor_hotspot_y,
                     native_palette_query_color, native_raster_imprint, speech_alignment, speech_x, speech_y, speech_right,
                     cue_start_panel, cue_start_input, cue_start_source, cue_start_number,
                     native_shadow_first, native_shadow_last, named_call_formula, *named_call_values,
                     *notice_composer_outputs, native_group_track, cue_result_panel, cue_result_target]
        def native_choose_sequence(raw, identity, room=None, loaded=None):
            if raw and identity and identity not in {value for _, value in sequence_choices(raw)}:
                # A guard edit can replace the selected identity while this
                # read is in flight. Its writer already published the new form.
                return (gr.skip(),) * (3 + len(condition_outputs) + len(step_form))
            view = native_sequence_update(raw, identity)
            condition = native_condition_update(raw, identity, room, None, None)
            # Selecting the already loaded step must not replace the author's draft.
            return (*view, *condition, *native_step_update(raw, identity, view[0]["value"], loaded))

        # Selecting an existing interaction only reads the document. Return
        # both drafts together without waiting behind room preview refreshes.
        # Edits still validate their loaded identity against the project.
        native_sequence.input(native_choose_sequence, [native_state, native_sequence, native_room, native_step_loaded],
                              [native_step, native_steps, native_skippable, *condition_outputs, *step_form],
                              preprocess=False, queue=False, trigger_mode="always_last", show_progress="hidden")
        native_step.input(native_step_update,
                          [native_state, native_sequence, native_step, native_step_loaded], step_form,
                          trigger_mode="always_last", concurrency_id="native-step-editor",
                          concurrency_limit=1, show_progress="hidden")
        variant_outputs = [native_state, *native_outputs, native_report]
        action_outputs = list(dict.fromkeys([*variant_outputs, *step_form]))

        def publish_action(result, number=None):
            data = dict(zip(variant_outputs, result))
            identity = data[native_sequence]["value"]
            choices = data[native_step]["choices"]
            if number is None and choices:
                sequence=next((seq for seq in parse_document(data[native_state]).interaction_sequences
                               if seq.story_finale and identity==f"{seq.room}|{seq.hotspot_id}|{seq.verb}"),None)
                number=choices[-2][1] if sequence and len(choices)>1 else choices[-1][1]
            number = None if not choices else number
            data[native_step] = gr.update(choices=choices, value=number)
            data.update(zip(step_form, native_step_update(data[native_state], identity, number)))
            return data

        bind_interaction_decisions(native_state, native_sequence, native_edit, publish_action, action_outputs)
        def grid_condition_view(raw, target, identity, room, previous_rhs, current_operator):
            box, state, _, x, y = refresh_condition_resource(raw, target, identity, room)
            rhs, number, members, operator = choose_condition_target(target, previous_rhs, current_operator)
            return box, {**state, **number}, operator, x, y, rhs, members

        bind_grid_address(native_state, native_room, native_kind, native_sequence, native_condition_loaded,
                          native_condition_object, native_actor, native_target,
                          action_source_choices, action_target_choices, grid_write_kinds, COPY_GAME_VALUE_KIND,
                          grid_condition_view,
                          ([native_condition_rhs, native_condition_operator],
                           [native_condition_box, native_condition_state, native_condition_operator,
                            native_point_x, native_point_y, native_condition_rhs, native_condition_members]))


        cue_start_input.input(
            lambda loaded, name: cue_start_fields(loaded[3] if loaded else ((), (), ()), name),
            [native_step_loaded, cue_start_input], [cue_start_source, cue_start_number],
            queue=False, trigger_mode="always_last", show_progress="hidden")
        cue_start_source.input(lambda source: gr.update(visible=source == "number"),
                               [cue_start_source], [cue_start_number], queue=False, show_progress="hidden")

        def save_cue_start_value(raw, identity, number, loaded, name, source, amount):
            if not loaded or native_step_context(raw, identity, number) != loaded:
                raise gr.Error("Bitte den ausgewählten Startschritt abwarten.")
            result = publish_action(native_edit(set_cue_start_input, raw, identity, number, name, source, amount),
                                    int(number))
            panel_fields = (cue_start_panel, cue_start_input, cue_start_source, cue_start_number)
            saved = result[native_step_loaded][3]
            result.update(zip(panel_fields, cue_start_view(saved, name)))
            value = dict(saved[1]).get(name)
            display = "Standardwert" if value is None else value[4:] if isinstance(value, str) else value
            result[native_report] = f"Startwert gespeichert: {name} ← {display}"
            return result

        cue_start_save.click(save_cue_start_value,
                             [native_state, native_sequence, native_step, native_step_loaded,
                              cue_start_input, cue_start_source, cue_start_number],
                             action_outputs, concurrency_id="native-step-editor", concurrency_limit=1)

        def save_cue_result_destination(raw, identity, number, loaded, destination):
            if not loaded or native_step_context(raw, identity, number) != loaded or loaded[4] is None:
                raise gr.Error("Bitte den ausgewählten Startschritt abwarten.")
            result = publish_action(native_edit(set_cue_result_target, raw, identity, number, destination or None),
                                    int(number))
            result[native_report] = "Ergebnisziel gespeichert."
            return result

        cue_result_save.click(save_cue_result_destination,
                              [native_state, native_sequence, native_step, native_step_loaded, cue_result_target],
                              action_outputs, concurrency_id="native-step-editor", concurrency_limit=1)

        native_condition_save.click(native_condition_save_form,
                                    [native_state, native_sequence, native_condition_object, native_condition_box, native_point_x, native_point_y,
                                     native_condition_loaded, native_room, native_extra_draft, native_condition_state, native_condition_operator,
                                     native_second_target, native_second_value, native_second_operator, native_condition_join,
                                     native_condition_rhs, native_second_rhs, native_condition_members, native_second_members],
                                    list(dict.fromkeys([*action_outputs, *condition_outputs])),
                                    concurrency_id="native-step-editor", concurrency_limit=1)

        def publish_cutscene_move(raw, identity, number):
            room, hotspot, _ = identity.split("|", 2)
            result = (raw, *native_selectors(raw, room, identity, selected_hotspot=hotspot),
                      "Reihenfolge der Szene gespeichert")
            return publish_action(result, number)

        bind_cutscene_reorder(native_state, native_sequence, native_step, action_outputs, publish_cutscene_move)
        bind_scene_block(native_state, native_sequence, action_outputs, publish_cutscene_move)

        def native_duplicate_variant(raw, identity, target, box, x, y, loaded, action_room, draft, *args):
            rows = extra_rows(raw, identity, loaded, draft)
            if target is None and box:
                raise gr.Error("Bitte zuerst die Bedingung für die gewählte Laufbox auswählen.")
            target = condition_box_target(raw, target, box, identity.split("|", 1)[0], x, y)
            result = publish_action(native_edit(duplicate_sequence_variant, raw, identity,
                                                *condition_form_arguments(raw, target, *args), additional_conditions=rows, condition_groups=draft[2]), 0)
            return publish_condition(result, action_room)

        native_variant_add.click(native_duplicate_variant,
                                 [native_state, native_sequence, native_condition_object, native_condition_box, native_point_x, native_point_y,
                                  native_condition_loaded, native_room, native_extra_draft, native_condition_state, native_condition_operator,
                                  native_second_target, native_second_value, native_second_operator, native_condition_join,
                                     native_condition_rhs, native_second_rhs, native_condition_members, native_second_members],
                                 list(dict.fromkeys([*action_outputs, *condition_outputs])),
                                 concurrency_id="native-step-editor", concurrency_limit=1)
        native_room.change(
            lambda raw, room: gr.update(choices=room_sound_ids(raw, room) if raw else (),
                                        value=None),
            [native_state, native_room], [native_voice_sound])
        native_sequence.change(
            lambda raw, identity: gr.update(choices=room_sound_ids(raw, identity.split("|", 1)[0])
                                           if raw and identity else (), value=None),
            [native_state, native_sequence], [native_voice_sound])
        native_state.change(
            lambda raw, room: gr.update(choices=room_sound_ids(raw, room) if raw and room else (),
                                        value=None),
            [native_state, native_room], [native_voice_sound])
        native_state.change(lambda raw: parse_document(raw).default_voice_language
                            if raw else "en", [native_state], [native_default_voice])
        native_default_voice_save.click(
            lambda *args: native_edit(set_default_voice_language, *args),
            [native_state, native_default_voice],
            [native_state, *native_outputs, native_report])
        bind_classic_voice(native_state, native_sequence, native_step, native_edit, native_outputs, native_report)
        bind_role_voices(native_state)
        native_voice_add.click(
            lambda raw, identity, number, language, sound, subtitle:
            native_edit(edit_voice_variant, raw, identity, number, language, sound, subtitle),
            [native_state, native_sequence, native_step, native_voice_language,
             native_voice_sound, native_voice_text],
            [native_state, *native_outputs, native_report])
        native_voice_remove.click(
            lambda raw, identity, number, language:
            native_edit(edit_voice_variant, raw, identity, number, language, None, None, True),
            [native_state, native_sequence, native_step, native_voice_language],
            [native_state, *native_outputs, native_report])
        native_state.change(
            lambda raw: gr.update(choices=dialogue_voice_lines(raw) if raw else (), value=None),
            [native_state], [native_dialogue_line])
        native_dialogue_line.change(
            lambda raw, line: gr.update(
                choices=room_sound_ids(raw, next((room.name for room in parse_document(raw).rooms
                                                 if line and line.startswith(f"room.{room.name.lower()}.")), ""))
                if raw else (), value=None),
            [native_state, native_dialogue_line], [native_dialogue_sound])
        native_dialogue_voice_save.click(
            lambda *args: native_edit(edit_dialogue_voice, *args),
            [native_state, native_dialogue_line, native_dialogue_language, native_dialogue_sound],
            [native_state, *native_outputs, native_report])
        native_dialogue_voice_remove.click(
            lambda raw, line, language: native_edit(edit_dialogue_voice, raw, line, language, None, True),
            [native_state, native_dialogue_line, native_dialogue_language],
            [native_state, *native_outputs, native_report])
        def dialogue_animation_update(raw, line, direction):
            if not raw:
                return (gr.update(choices=[], value=None), True,
                        gr.update(choices=[], value=None), None, None,
                        "",
                        "Bitte zuerst eine Sprecher-Dialogzeile wählen")
            choices, selected, reset = dialogue_animation_choices(raw, line)
            frames, selected_frame = dialogue_speaking_frame_selection(raw, line)
            direction_image, direction_status = dialogue_direction_animation_preview(
                raw, line, selected, direction)
            return (gr.update(choices=choices, value=selected), reset,
                    gr.update(choices=frames, value=selected_frame),
                    dialogue_speaking_frame_preview(raw, line, selected_frame),
                    direction_image, dialogue_speaking_sequence_selection(raw, line, direction), direction_status)

        def switch_with_session(raw, line, direction, sequence, session, file):
            restored, updated = switch_dialogue_speaking_draft(
                raw, line, direction, sequence, session)
            return restored, updated

        def animation_with_session(raw, line, direction, sequence, session, file):
            view = dialogue_animation_update(raw, line, direction)
            restored, updated = switch_with_session(
                raw, line, direction, sequence, session, file)
            return (*view[:-2], restored, view[-1], updated, view[-2])

        def dialogue_animation_refresh(raw, line, direction, session):
            lines = dialogue_animation_lines(raw) if raw else ()
            current = line if line in {identity for _label, identity in lines} else None
            view = dialogue_animation_update(raw, current, direction)
            target = (parse_document(raw).id, current, direction) if raw and current else None
            drafts = (session or {}).get("drafts", {})
            # Project refresh is not a user target switch. Never replace an
            # existing draft for this facing with the persisted sequence.
            restored = drafts.get(target, view[-2])
            # The save/state refresh may arrive after the author has chosen
            # another line. Update available rows, not a still-valid selection.
            # Only a line removed from the project needs to be cleared here.
            picker = gr.update(choices=lines) if current is not None else gr.update(choices=lines, value=None)
            return (picker, *view[:-2], restored, view[-1])

        def refresh_dialogue_after_state(raw, line, direction, session, displayed_saved):
            lines = dialogue_animation_lines(raw) if raw else ()
            current = line if line in {identity for _label, identity in lines} else None
            target = (parse_document(raw).id, current, direction) if raw and current else None
            saved = dialogue_speaking_sequence_selection(raw, current, direction) if target else ""
            fields = dialogue_animation_refresh(raw, current, direction, session)
            if not speaking_refresh_needed(target, saved, displayed_saved, session):
                # The actual saved sequence has not changed. The user may
                # already be typing a new draft after an atomic save response.
                return (*fields[:-2], gr.skip(), fields[-1], gr.skip())
            return (*fields, saved)

        # Refresh the saved baseline and selected line together, but never
        # rewrite the live textbox merely because another project field changed.
        native_state.change(
            refresh_dialogue_after_state,
            [native_state, native_dialogue_animation_line, native_dialogue_direction,
             native_dialogue_draft_session, native_dialogue_saved_sequence],
            [native_dialogue_animation_line, native_dialogue_animation,
             native_dialogue_reset, native_dialogue_speaking_frame,
             native_dialogue_speaking_preview, native_dialogue_direction_preview,
             native_dialogue_speaking_sequence,
             native_dialogue_direction_status, native_dialogue_saved_sequence],
            concurrency_id="dialogue-animation-editor", concurrency_limit=1,
            trigger_mode="always_last", show_progress="hidden")

        def cached_speaking_drafts(raw, session):
            return ("1" if unsaved_dialogue_speaking_draft_entries(
                raw, None, "S", None, session) else "0")

        for source in (native_state, native_dialogue_draft_session):
            source.change(cached_speaking_drafts,
                          [native_state, native_dialogue_draft_session],
                          [native_dialogue_session_unsaved],
                          show_progress="hidden")
        # Programmatic dropdown refreshes from native_state already render
        # the previews. Only real user selection should request them again;
        # overlapping identical Gradio image writes can truncate HTTP PNGs.
        native_dialogue_animation_line.input(
            animation_with_session,
            [native_state, native_dialogue_animation_line, native_dialogue_direction,
             native_dialogue_speaking_sequence, native_dialogue_draft_session, native_file],
            [native_dialogue_animation, native_dialogue_reset, native_dialogue_speaking_frame,
             native_dialogue_speaking_preview, native_dialogue_direction_preview,
             native_dialogue_speaking_sequence,
             native_dialogue_direction_status, native_dialogue_draft_session,
             native_dialogue_saved_sequence],
            concurrency_id="dialogue-animation-editor", concurrency_limit=1)
        native_dialogue_animation.input(
            dialogue_direction_animation_preview,
            [native_state, native_dialogue_animation_line,
             native_dialogue_animation, native_dialogue_direction],
            [native_dialogue_direction_preview, native_dialogue_direction_status])

        def direction_with_session(raw, line, animation, direction, sequence,
                                   session, file):
            image, status = dialogue_direction_animation_preview(
                raw, line, animation, direction)
            restored, updated = switch_with_session(
                raw, line, direction, sequence, session, file)
            saved = dialogue_speaking_sequence_selection(raw, line, direction) if raw and line else ""
            return image, status, restored, updated, saved

        native_dialogue_direction.input(
            direction_with_session,
            [native_state, native_dialogue_animation_line, native_dialogue_animation,
             native_dialogue_direction,
             native_dialogue_speaking_sequence, native_dialogue_draft_session, native_file],
            [native_dialogue_direction_preview, native_dialogue_direction_status,
             native_dialogue_speaking_sequence, native_dialogue_draft_session,
             native_dialogue_saved_sequence],
            concurrency_id="dialogue-animation-editor", concurrency_limit=1)
        native_dialogue_speaking_frame.input(
            dialogue_speaking_frame_preview,
            [native_state, native_dialogue_animation_line, native_dialogue_speaking_frame],
            [native_dialogue_speaking_preview])
        def save_dialogue_pose(raw, line, frame, reset, direction, session):
            outcome = native_edit(assign_dialogue_speaking_frame, raw, line, frame, reset)
            updated = outcome[0]
            _choices, animation, _reset = dialogue_animation_choices(updated, line)
            return (*outcome[:-1],
                    f"Sprechpose {frame} · {animation} gespeichert",
                    *dialogue_animation_refresh(updated, line, direction, session),
                    dialogue_speaking_sequence_selection(updated, line, direction))

        native_dialogue_speaking_apply.click(
            save_dialogue_pose,
            [native_state, native_dialogue_animation_line, native_dialogue_speaking_frame,
             native_dialogue_reset, native_dialogue_direction, native_dialogue_draft_session],
            [native_state, *native_outputs, native_report,
             native_dialogue_animation_line, native_dialogue_animation,
             native_dialogue_reset, native_dialogue_speaking_frame,
             native_dialogue_speaking_preview, native_dialogue_direction_preview,
             native_dialogue_speaking_sequence, native_dialogue_direction_status,
             native_dialogue_saved_sequence],
            concurrency_id="dialogue-animation-editor", concurrency_limit=1)
        def save_uniform_dialogue_sequence(action, raw, line, value, reset, direction, session):
            outcome = native_edit(action, raw, line, value, reset)
            updated = outcome[0]
            saved = dialogue_speaking_sequence_selection(updated, line, direction)
            # A uniform edit replaces every facing of this line. Remove only
            # drafts for this line; preserve every unrelated line's draft.
            project_id = parse_document(updated).id
            session = dict(session or {})
            session["drafts"] = {key: draft for key, draft in session.get("drafts", {}).items()
                                 if key[:2] != (project_id, line)}
            session = record_dialogue_speaking_draft(updated, line, direction, saved, session)
            return (*outcome, *dialogue_animation_refresh(updated, line, direction, session),
                    saved, session)

        uniform_dialogue_outputs = [
            native_state, *native_outputs, native_report, native_dialogue_animation_line,
            native_dialogue_animation, native_dialogue_reset, native_dialogue_speaking_frame,
            native_dialogue_speaking_preview, native_dialogue_direction_preview,
            native_dialogue_speaking_sequence, native_dialogue_direction_status,
            native_dialogue_saved_sequence, native_dialogue_draft_session]

        native_dialogue_sequence_apply.click(
            lambda *args: save_uniform_dialogue_sequence(assign_dialogue_speaking_sequence, *args),
            [native_state, native_dialogue_animation_line, native_dialogue_speaking_sequence,
             native_dialogue_reset, native_dialogue_direction, native_dialogue_draft_session],
            uniform_dialogue_outputs,
            concurrency_id="dialogue-animation-editor", concurrency_limit=1).then(
                 refresh_pending_speaking_drafts,
                 pending_draft_refresh_inputs, pending_draft_refresh_outputs)
        def remember_dialogue_template(raw, line, name, sequence):
            outcome = native_edit(
                save_dialogue_speaking_template, raw, line, name, sequence)
            updated = outcome[0]
            return (*outcome,
                    gr.update(choices=dialogue_speaking_template_choices(updated),
                              value=name.strip()),
                    f"Sprechfolgenvorlage **{name.strip()}** im Projekt gespeichert")

        native_dialogue_template_save.click(
            remember_dialogue_template,
            [native_state, native_dialogue_animation_line,
             native_dialogue_template_name, native_dialogue_speaking_sequence],
            [native_state, *native_outputs, native_report,
             native_dialogue_template_select, native_dialogue_template_status])

        def load_dialogue_template_for_editing(raw, line, direction, selected, session):
            if raw is None:
                raise gr.Error("Bitte zuerst ein natives Projekt laden")
            try:
                sequence = load_dialogue_speaking_template_for_editing(
                    raw, line, selected)
            except ValueError as error:
                raise gr.Error(str(error)) from error
            return (sequence,
                    f"Vorlage **{selected}** ins Sprechframes-Feld geladen; "
                    "noch nicht gespeichert",
                    record_dialogue_speaking_draft(raw, line, direction, sequence, session))

        native_dialogue_template_load.click(
            load_dialogue_template_for_editing,
            [native_state, native_dialogue_animation_line, native_dialogue_direction,
             native_dialogue_template_select, native_dialogue_draft_session],
            [native_dialogue_speaking_sequence, native_dialogue_template_status,
             native_dialogue_draft_session])

        def refresh_dialogue_template_frames(raw, line, selected, sequence):
            outcome = native_edit(
                update_dialogue_speaking_template,
                raw, line, selected, sequence)
            return (*outcome,
                    f"Vorlage **{selected}** mit neuen Frames aktualisiert; "
                    "gespeicherte Dialoganimationen unverändert")

        native_dialogue_template_update.click(
            refresh_dialogue_template_frames,
            [native_state, native_dialogue_animation_line,
             native_dialogue_template_select, native_dialogue_speaking_sequence],
            [native_state, *native_outputs, native_report,
             native_dialogue_template_status])

        def rename_dialogue_template(raw, line, selected, name):
            outcome = native_edit(
                rename_dialogue_speaking_template, raw, line, selected, name)
            updated = outcome[0]
            return (*outcome,
                    gr.update(choices=dialogue_speaking_template_choices(updated),
                              value=name.strip()),
                    f"Vorlage **{selected}** in **{name.strip()}** umbenannt")

        native_dialogue_template_rename.click(
            rename_dialogue_template,
            [native_state, native_dialogue_animation_line,
             native_dialogue_template_select, native_dialogue_template_name],
            [native_state, *native_outputs, native_report,
             native_dialogue_template_select, native_dialogue_template_status])

        def remove_dialogue_template(raw, line, selected):
            outcome = native_edit(
                delete_dialogue_speaking_template, raw, line, selected)
            updated = outcome[0]
            return (*outcome,
                    gr.update(choices=dialogue_speaking_template_choices(updated),
                              value=None),
                    f"Vorlage **{selected}** gelöscht; Dialoganimationen unverändert")

        native_dialogue_template_delete.click(
            remove_dialogue_template,
            [native_state, native_dialogue_animation_line,
             native_dialogue_template_select],
            [native_state, *native_outputs, native_report,
             native_dialogue_template_select, native_dialogue_template_status])

        # Template save/rename/delete and project replacement own this dropdown.
        # A second state.change writer can replay a stale selection after deletion.

        def preview_dialogue_template(raw, line, selected):
            try:
                description, compatible = dialogue_speaking_template_preview(
                    raw, line, selected)
            except ValueError as error:
                return str(error), gr.update(interactive=False)
            return description, gr.update(interactive=compatible)

        for source in (native_state, native_dialogue_animation_line,
                       native_dialogue_template_select):
            source.change(
                preview_dialogue_template,
                [native_state, native_dialogue_animation_line,
                 native_dialogue_template_select],
                [native_dialogue_template_preview,
                 native_dialogue_template_apply])

        def play_dialogue_template(raw, line, name, duration):
            if not raw:
                raise gr.Error("Bitte zuerst ein natives Projekt laden")
            path = Path(tempfile.mkdtemp(
                prefix="adventure-studio-template-preview-")) / "template.gif"
            try:
                rendered = dialogue_speaking_template_animation_preview(
                    raw, line, name, duration, path)
                return str(rendered), (f"Zuletzt abgespielt: {name} · {int(duration)} ms pro Bild nur im Editor; "
                                       "ScummVM bestimmt die tatsächliche COST-Abspielrate.")
            except (ValueError, OSError) as error:
                raise gr.Error(f"Vorlagenanimation nicht möglich: {error}") from error

        # The GIF displays the last explicit playback, identified in its
        # caption. A queued input-change clear can erase a just-rendered GIF.
        native_dialogue_template_play.click(
            play_dialogue_template,
            [native_state, native_dialogue_animation_line,
             native_dialogue_template_select, native_dialogue_template_duration],
            [native_dialogue_template_animation, native_dialogue_template_animation_status])

        def speaking_draft_frame_choices(raw, line):
            if not raw or not line:
                return gr.update(choices=[], value=None), None
            choices, _selected = dialogue_speaking_frame_selection(raw, line)
            selected = choices[0] if choices else None
            return (gr.update(choices=list(choices), value=selected),
                    dialogue_speaking_frame_preview(raw, line, selected))

        for source in (native_state, native_dialogue_animation_line):
            source.change(
                speaking_draft_frame_choices,
                [native_state, native_dialogue_animation_line],
                [native_dialogue_draft_frame,
                 native_dialogue_draft_frame_preview])
        native_dialogue_draft_frame.input(
            dialogue_speaking_frame_preview,
            [native_state, native_dialogue_animation_line,
             native_dialogue_draft_frame],
            [native_dialogue_draft_frame_preview])

        def speaking_draft_steps(sequence):
            parts = [item.strip() for item in sequence.split(",")] if sequence and sequence.strip() else []
            return [(f"{index + 1}. {frame}", index)
                    for index, frame in enumerate(parts)]

        native_dialogue_speaking_sequence.change(
            lambda sequence, selected: gr.update(
                choices=speaking_draft_steps(sequence),
                value=selected if type(selected) is int
                and 0 <= selected < len(speaking_draft_steps(sequence)) else None),
            [native_dialogue_speaking_sequence, native_dialogue_draft_step],
            [native_dialogue_draft_step])
        native_dialogue_speaking_sequence.input(
            lambda: None, outputs=[native_dialogue_draft_step_preview])
        # The line/direction switch records the outgoing textbox atomically.
        # A separate textbox.input writer races with that switch and can
        # overwrite the session's new target with a stale event result.
        # The status is a pure comparison of two browser fields. Server-side
        # queued callbacks can publish a stale status after a newer text edit.
        # Use the same persisted sequence as the beforeunload guard, and
        # recompute immediately when either field or the selected line changes.
        draft_status_js = """(line, sequence, saved) => {
            if (!line) return "Bitte eine Sprecher-Dialogzeile auswählen";
            const frames = value => (value || "").trim()
                ? value.split(",").map(part => part.trim()).join(",") : "";
            return frames(sequence) === frames(saved)
                ? "Sprechfolge entspricht dem gespeicherten Stand"
                : "Ungespeicherte Änderungen an der Sprechfolge · Entwurf bleibt bei Zeilen- und Richtungswechsel in dieser Sitzung erhalten.";
        }"""
        for source in (native_dialogue_speaking_sequence,
                       native_dialogue_saved_sequence,
                       native_dialogue_animation_line):
            source.change(
                fn=None,
                inputs=[native_dialogue_animation_line,
                        native_dialogue_speaking_sequence,
                        native_dialogue_saved_sequence],
                outputs=[native_dialogue_draft_save_status],
                js=draft_status_js, queue=False, show_progress="hidden")

        native_dialogue_draft_step.change(
            dialogue_speaking_draft_step_preview,
            [native_state, native_dialogue_animation_line,
             native_dialogue_speaking_sequence, native_dialogue_draft_step],
            [native_dialogue_draft_step_preview])
        for source in (native_state, native_dialogue_animation_line):
            source.change(lambda: None, outputs=[native_dialogue_draft_step_preview])

        def change_speaking_draft(raw, line, direction, sequence, frame, step,
                                  session, operation):
            try:
                updated, selected = edit_dialogue_speaking_draft(
                    raw, line, sequence, operation, frame, step)
                return (updated,
                        gr.update(choices=speaking_draft_steps(updated), value=selected),
                        dialogue_speaking_draft_step_preview(raw, line, updated, selected), "",
                        record_dialogue_speaking_draft(raw, line, direction, updated, session))
            except ValueError as error:
                raise gr.Error(f"Sprechfolge nicht bearbeitbar: {error}") from error

        for button, operation in ((native_dialogue_draft_add, "Hinzufügen"),
                                  (native_dialogue_draft_up, "Nach oben"),
                                  (native_dialogue_draft_down, "Nach unten"),
                                  (native_dialogue_draft_remove, "Entfernen"),
                                  (native_dialogue_draft_replace, "Ersetzen"),
                                  (native_dialogue_draft_insert_before, "Davor einfügen"),
                                  (native_dialogue_draft_insert_after, "Danach einfügen"),
                                  (native_dialogue_draft_duplicate, "Duplizieren")):
            button.click(
                lambda raw, line, direction, sequence, frame, step, session, op=operation:
                    change_speaking_draft(raw, line, direction, sequence, frame, step,
                                          session, op),
                [native_state, native_dialogue_animation_line, native_dialogue_direction,
                 native_dialogue_speaking_sequence, native_dialogue_draft_frame,
                 native_dialogue_draft_step, native_dialogue_draft_session],
                [native_dialogue_speaking_sequence, native_dialogue_draft_step,
                 native_dialogue_draft_step_preview,
                 native_dialogue_draft_animation_status,
                 native_dialogue_draft_session])

        def discard_speaking_draft(raw, line, direction, session):
            if not raw:
                raise gr.Error("Bitte zuerst ein natives Projekt laden")
            try:
                saved = discard_dialogue_speaking_draft(raw, line, direction)
                return (saved, gr.update(choices=speaking_draft_steps(saved), value=None),
                        None, None, "",
                        record_dialogue_speaking_draft(raw, line, direction, saved, session))
            except ValueError as error:
                raise gr.Error(f"Entwurf nicht wiederherstellbar: {error}") from error

        native_dialogue_draft_discard.click(
            discard_speaking_draft,
            [native_state, native_dialogue_animation_line, native_dialogue_direction,
             native_dialogue_draft_session],
            [native_dialogue_speaking_sequence, native_dialogue_draft_step,
             native_dialogue_draft_step_preview, native_dialogue_draft_animation,
             native_dialogue_draft_animation_status, native_dialogue_draft_session])

        def play_dialogue_draft(raw, line, frames, duration):
            if not raw:
                raise gr.Error("Bitte zuerst ein natives Projekt laden")
            path = Path(tempfile.mkdtemp(
                prefix="adventure-studio-draft-preview-")) / "draft.gif"
            try:
                rendered = dialogue_speaking_draft_animation_preview(
                    raw, line, frames, duration, path)
                return str(rendered), (f"{int(duration)} ms pro Bild · nur Entwurf im Editor; "
                                       "noch nicht gespeichert. ScummVM bestimmt das native Timing.")
            except (ValueError, OSError) as error:
                raise gr.Error(f"Sprechentwurf nicht abspielbar: {error}") from error

        native_dialogue_draft_play.click(
            play_dialogue_draft,
            [native_state, native_dialogue_animation_line,
             native_dialogue_speaking_sequence, native_dialogue_draft_duration],
            [native_dialogue_draft_animation,
             native_dialogue_draft_animation_status])
        for source in (native_state, native_dialogue_animation_line,
                       native_dialogue_draft_duration):
            source.change(lambda: (None, ""),
                          outputs=[native_dialogue_draft_animation,
                                   native_dialogue_draft_animation_status])
        # Programmatic updates (notably discard) already set their own status.
        # Clearing it again on the sequence's change event races that feedback.
        native_dialogue_speaking_sequence.change(
            lambda: None, outputs=[native_dialogue_draft_animation])
        native_dialogue_speaking_sequence.input(
            lambda: "", outputs=[native_dialogue_draft_animation_status])

        native_dialogue_template_apply.click(
            lambda *args: save_uniform_dialogue_sequence(apply_dialogue_speaking_template, *args),
            [native_state, native_dialogue_animation_line,
             native_dialogue_template_select, native_dialogue_reset,
             native_dialogue_direction, native_dialogue_draft_session],
            uniform_dialogue_outputs,
            concurrency_id="dialogue-animation-editor", concurrency_limit=1).then(
                refresh_pending_speaking_drafts,
                pending_draft_refresh_inputs, pending_draft_refresh_outputs)

        def save_direction_and_pending(raw, line, direction, sequence, reset, session, pending, selected):
            outcome = native_edit(assign_dialogue_direction_speaking_sequence,
                                  raw, line, direction, sequence, reset)
            updated = outcome[0]
            if not pending:
                session = record_dialogue_speaking_draft(updated, line, direction, sequence, session)
                return (*outcome, session, *((gr.skip(),) * 6))
            return (*outcome, *refresh_pending_speaking_drafts(
                updated, line, direction, sequence, session, pending, selected))

        native_dialogue_direction_sequence_apply.click(
            save_direction_and_pending,
            [native_state, native_dialogue_animation_line, native_dialogue_direction,
             native_dialogue_speaking_sequence, native_dialogue_reset,
             native_dialogue_draft_session, native_pending_file, native_file_switch_target],
            [native_state, *native_outputs, native_report, *pending_draft_refresh_outputs],
            concurrency_id="dialogue-animation-editor", concurrency_limit=1)
        def dialogue_timeline_view(raw, line, direction, selected_frame):
            if not raw or not line:
                return [], gr.update(choices=[], value=None), gr.update(choices=[], value=None)
            images, steps, frames = dialogue_speaking_timeline(raw, line, direction)
            return (images, gr.update(choices=steps, value=0 if steps else None),
                    gr.update(choices=frames, value=(selected_frame if selected_frame in frames
                                                    else frames[0] if frames else None)))

        for source in (native_state, native_dialogue_animation_line, native_dialogue_direction):
            source.change(dialogue_timeline_view,
                          [native_state, native_dialogue_animation_line, native_dialogue_direction,
                           native_dialogue_timeline_add_frame],
                          [native_dialogue_timeline_gallery, native_dialogue_timeline_step,
                           native_dialogue_timeline_add_frame])
        native_dialogue_timeline_gallery.select(select_timeline_step,
                                                outputs=[native_dialogue_timeline_step])

        def save_dialogue_timeline(raw, line, direction, step, frame, reset, session, operation):
            outcome = native_edit(edit_dialogue_speaking_timeline, raw, line, direction,
                                  step, operation, frame, reset)
            updated = outcome[0]
            saved = dialogue_speaking_sequence_selection(updated, line, direction)
            # A saved graphical edit affects this facing only. Discard its
            # old session draft, not a draft for another facing or line.
            session = record_dialogue_speaking_draft(updated, line, direction, saved, session)
            return (*outcome, *dialogue_animation_refresh(updated, line, direction, session),
                    saved, session)

        for button, operation in ((native_dialogue_timeline_append, "Anhängen"),
                                  (native_dialogue_timeline_left, "Nach links"),
                                  (native_dialogue_timeline_right, "Nach rechts"),
                                  (native_dialogue_timeline_remove, "Entfernen")):
            button.click(lambda *args, op=operation: save_dialogue_timeline(*args, op),
                         [native_state, native_dialogue_animation_line, native_dialogue_direction,
                          native_dialogue_timeline_step, native_dialogue_timeline_add_frame,
                          native_dialogue_reset, native_dialogue_draft_session],
                         uniform_dialogue_outputs,
                         concurrency_id="dialogue-animation-editor", concurrency_limit=1)

        def dialogue_timeline_play(raw, line, direction, duration):
            if not raw:
                raise gr.Error("Bitte zuerst ein natives Projekt laden")
            path = Path(tempfile.mkdtemp(prefix="adventure-studio-dialogue-preview-")) / "speaking.gif"
            try:
                rendered = dialogue_speaking_timeline_preview(raw, line, direction, duration, path)
                return str(rendered), (f"{int(duration)} ms pro Bild nur im Editor; "
                                       "ScummVM bestimmt die tatsächliche COST-Abspielrate.")
            except (ValueError, OSError) as error:
                raise gr.Error(f"Sprechvorschau nicht möglich: {error}") from error

        native_dialogue_timeline_play.click(
            dialogue_timeline_play,
            [native_state, native_dialogue_animation_line, native_dialogue_direction,
             native_dialogue_timeline_duration],
            [native_dialogue_timeline_preview_image, native_dialogue_timeline_preview_status])
        def dialogue_cue_context(raw, line):
            target = (parse_document(raw).id, line) if raw and line else None
            phases = dialogue_animation_phase_selection(raw, line)
            ending = dialogue_ending_animation_selection(raw, line)
            return (target, phases), (target, ending)

        def refresh_dialogue_cues(raw, line, previous):
            phase, ending = dialogue_cue_context(raw, line)
            old_phase, old_ending = previous or (None, None)
            start, minimum = phase[1]
            options, selected, ticks = ending[1]
            # An unrelated native-state update must not overwrite live input.
            phase_fields = (start, minimum, f"{line}: {start} / {minimum}") if phase != old_phase else (gr.skip(),) * 3
            ending_fields = (gr.update(choices=options, value=selected), ticks,
                             f"{line}: {selected or 'keine'} / {ticks}") if ending != old_ending else (gr.skip(),) * 3
            return (*phase_fields, *ending_fields, (phase, ending))

        cue_outputs = [native_dialogue_phase_start, native_dialogue_phase_minimum,
                       native_dialogue_phase_status, native_dialogue_ending_animation,
                       native_dialogue_ending_ticks, native_dialogue_ending_status,
                       native_dialogue_cue_context]
        gr.on([native_state.change, native_dialogue_animation_line.change],
              refresh_dialogue_cues,
              [native_state, native_dialogue_animation_line, native_dialogue_cue_context],
              cue_outputs, concurrency_id="dialogue-animation-editor", concurrency_limit=1,
              trigger_mode="always_last", show_progress="hidden")

        def save_dialogue_cue(action, raw, line, previous, *values):
            if previous != dialogue_cue_context(raw, line):
                raise gr.Error("Bitte die geladenen Dialogwerte abwarten und prüfen")
            outcome = native_edit(action, raw, line, *values)
            return (*outcome, *refresh_dialogue_cues(outcome[0], line, previous))

        native_dialogue_phase_save.click(
            lambda raw, line, previous, start, minimum:
                save_dialogue_cue(edit_dialogue_animation_phases, raw, line, previous, start, minimum),
            [native_state, native_dialogue_animation_line, native_dialogue_cue_context,
             native_dialogue_phase_start, native_dialogue_phase_minimum],
            [native_state, *native_outputs, native_report, *cue_outputs],
            concurrency_id="dialogue-animation-editor", concurrency_limit=1)
        native_dialogue_ending_save.click(
            lambda raw, line, previous, animation, ticks:
                save_dialogue_cue(edit_dialogue_ending_animation, raw, line, previous, animation, ticks),
            [native_state, native_dialogue_animation_line, native_dialogue_cue_context,
             native_dialogue_ending_animation, native_dialogue_ending_ticks],
            [native_state, *native_outputs, native_report, *cue_outputs],
            concurrency_id="dialogue-animation-editor", concurrency_limit=1)
        native_dialogue_ending_remove.click(
            lambda raw, line, previous:
                save_dialogue_cue(edit_dialogue_ending_animation, raw, line, previous, None, 0),
            [native_state, native_dialogue_animation_line, native_dialogue_cue_context],
            [native_state, *native_outputs, native_report, *cue_outputs],
            concurrency_id="dialogue-animation-editor", concurrency_limit=1)
        def finish_dialogue_png_import(outcome, line, direction, target, session,
                                       selected_ending_frame, report):
            updated = outcome[0]
            if target == "Sprechfolge":
                # Commit the saved sequence and its session baseline together,
                # just as graphical timeline edits do. A stale cached draft
                # must not hide a newly imported frame.
                saved = dialogue_speaking_sequence_selection(updated, line, direction)
                session = record_dialogue_speaking_draft(updated, line, direction, saved, session)
                return (*outcome[:-1], report,
                        *dialogue_animation_refresh(updated, line, direction, session),
                        saved, session, gr.skip(), gr.skip(), gr.skip())
            gallery, step, frames = dialogue_ending_timeline_view(
                updated, line, direction, selected_ending_frame)
            return (*outcome[:-1], report,
                    *((gr.skip(),) * (len(uniform_dialogue_outputs) - len(outcome))),
                    gallery, step, frames)

        png_import_outputs = [*uniform_dialogue_outputs, native_dialogue_ending_gallery,
                              native_dialogue_ending_step, native_dialogue_ending_frame]

        def save_dialogue_png(raw, line, direction, path, frame, target, ticks, reset,
                              session, selected_ending_frame):
            outcome = native_edit(import_dialogue_png_frame, raw, line, direction,
                                  path, frame, target, ticks, reset)
            return finish_dialogue_png_import(
                outcome, line, direction, target, session, selected_ending_frame,
                f"PNG-Import gespeichert: {frame} · {target} · {direction}")

        native_dialogue_png_import.click(
            save_dialogue_png,
            [native_state, native_dialogue_animation_line, native_dialogue_direction,
             native_dialogue_png_file, native_dialogue_png_id, native_dialogue_png_target,
             native_dialogue_ending_ticks, native_dialogue_reset,
             native_dialogue_draft_session, native_dialogue_ending_frame],
            png_import_outputs,
            concurrency_id="dialogue-animation-editor", concurrency_limit=1)
        def png_batch_selection(paths, order, selected=None):
            if not paths:
                return gr.update(choices=[], value=None)
            ordered = dialogue_png_batch_order(paths, order)
            choices = [(f"{i}. {Path(path).name}", i - 1)
                       for i, path in enumerate(ordered, 1)]
            return gr.update(choices=choices, value=(selected if selected is not None else 0)
                             if choices else None)

        def png_batch_excluded_selection(paths, order):
            choices = dialogue_png_batch_excluded(paths, order)
            return gr.update(choices=choices, value=choices[0][1] if choices else None)

        def png_batch_new_files(raw, line, paths):
            order = None
            return (list(paths) if paths else None, {}, order, png_batch_selection(paths, order),
                    png_batch_excluded_selection(paths, order),
                    dialogue_png_batch_preview(raw, line, paths, order))

        native_dialogue_png_batch_files.change(
            png_batch_new_files,
            [native_state, native_dialogue_animation_line, native_dialogue_png_batch_files],
            [native_dialogue_png_batch_paths, native_dialogue_png_batch_frame_ids,
             native_dialogue_png_batch_order,
             native_dialogue_png_batch_selected,
             native_dialogue_png_batch_excluded,
             native_dialogue_png_batch_plan])

        def png_sheet_preview(sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                              skipped, cell_order, repeats, timeline):
            if not sheet:
                return (None, [], "Bitte ein PNG-Sprite-Sheet auswählen",
                        gr.update(choices=[], value=None), [],
                        gr.update(choices=[], value=None),
                        gr.update(choices=[], value=None))
            try:
                overlay, tiles, description = dialogue_png_sprite_sheet_preview(
                    sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                    skipped, cell_order, repeats, timeline)
                sequence = dialogue_png_sprite_sheet_sequence(
                    len(tiles), skipped, cell_order, repeats, timeline)
                playback = dialogue_png_sprite_sheet_playback_frames(
                    sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                    skipped, cell_order, repeats, timeline)
            except (ValueError, OSError) as error:
                return (None, [], f"⚠️ Sprite-Sheet-Raster: {error}",
                        gr.update(choices=[], value=None), [],
                        gr.update(choices=[], value=None),
                        gr.update(choices=[], value=None))
            positions = [("0 · vor dem ersten Bild", "0")]
            positions.extend((f"{index} · nach Bild {index} (Zelle {source + 1})", str(index))
                             for index, source in enumerate(sequence, 1))
            return (overlay, tiles, f"✅ {description}",
                    gr.update(choices=positions, value=str(len(sequence))), playback,
                    gr.update(choices=positions[1:], value=None),
                    gr.update(choices=positions, value=str(len(sequence))))

        def png_sheet_new_grid(sheet, columns, rows, margin_x, margin_y, gap_x, gap_y):
            overlay, tiles, status, positions, playback, block_end, copy_destination = png_sheet_preview(
                sheet, columns, rows, margin_x, margin_y, gap_x, gap_y, [], [], {}, "")
            choices = [(f"Position {index + 1}: Zelle {index + 1}", str(index))
                       for index in range(len(tiles))]
            return (overlay, tiles, status, positions, playback, block_end,
                    copy_destination, [], [], {}, "",
                    gr.update(choices=choices, value="0" if choices else None))

        for source in (native_dialogue_sprite_sheet, native_dialogue_sprite_columns,
                       native_dialogue_sprite_rows, native_dialogue_sprite_margin_x,
                       native_dialogue_sprite_margin_y, native_dialogue_sprite_gap_x,
                       native_dialogue_sprite_gap_y):
            source.change(
                png_sheet_new_grid,
                [native_dialogue_sprite_sheet, native_dialogue_sprite_columns,
                 native_dialogue_sprite_rows, native_dialogue_sprite_margin_x,
                 native_dialogue_sprite_margin_y, native_dialogue_sprite_gap_x,
                 native_dialogue_sprite_gap_y],
                [native_dialogue_sprite_preview_overlay,
                 native_dialogue_sprite_preview_tiles,
                 native_dialogue_sprite_preview_status,
                 native_dialogue_sprite_position,
                 native_dialogue_sprite_playback_frames,
                 native_dialogue_sprite_block_end,
                 native_dialogue_sprite_copy_destination,
                 native_dialogue_sprite_skipped, native_dialogue_sprite_order,
                 native_dialogue_sprite_repeats, native_dialogue_sprite_timeline,
                 native_dialogue_sprite_selected])

        def png_sheet_cell_choices(sheet, columns, rows, margin_x, margin_y, gap_x,
                                   gap_y, skipped, cell_order, selected):
            if not sheet:
                return gr.update(choices=[], value=None)
            try:
                _overlay, tiles, _description = dialogue_png_sprite_sheet_preview(
                    sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                    skipped, cell_order)
                sequence = dialogue_png_sprite_sheet_order(len(tiles), cell_order)
                included = [index for index in sequence if index not in (skipped or [])]
            except (ValueError, OSError):
                return gr.update(choices=[], value=None)
            options = [(f"Position {number}: Zelle {index + 1}", str(index))
                       for number, index in enumerate(included, 1)]
            value = selected if selected in [option[1] for option in options] else (
                options[0][1] if options else None)
            return gr.update(choices=options, value=value)

        def png_sheet_toggle_cell(skipped, sheet, columns, rows, margin_x, margin_y,
                                  gap_x, gap_y, evt: gr.SelectData):
            if evt is None or type(evt.index) is not int:
                raise gr.Error("Bitte eine Sprite-Sheet-Miniatur auswählen")
            try:
                _image, tiles, _description = dialogue_png_sprite_sheet_preview(
                    sheet, columns, rows, margin_x, margin_y, gap_x, gap_y, skipped)
            except (ValueError, OSError) as error:
                raise gr.Error(str(error)) from error
            if evt.index not in range(len(tiles)):
                raise gr.Error("Die ausgewählte Zelle gehört nicht mehr zum aktuellen Raster")
            updated = set(skipped or [])
            if evt.index in updated:
                updated.remove(evt.index)
            else:
                updated.add(evt.index)
            return sorted(updated)

        png_sheet_toggle_cell.__annotations__["evt"] = gr.SelectData
        native_dialogue_sprite_preview_tiles.select(
            png_sheet_toggle_cell,
            [native_dialogue_sprite_skipped, native_dialogue_sprite_sheet,
             native_dialogue_sprite_columns, native_dialogue_sprite_rows,
             native_dialogue_sprite_margin_x, native_dialogue_sprite_margin_y,
             native_dialogue_sprite_gap_x, native_dialogue_sprite_gap_y],
            [native_dialogue_sprite_skipped])
        native_dialogue_sprite_skipped.change(
            png_sheet_preview,
            [native_dialogue_sprite_sheet, native_dialogue_sprite_columns,
             native_dialogue_sprite_rows, native_dialogue_sprite_margin_x,
             native_dialogue_sprite_margin_y, native_dialogue_sprite_gap_x,
             native_dialogue_sprite_gap_y, native_dialogue_sprite_skipped,
             native_dialogue_sprite_order, native_dialogue_sprite_repeats,
             native_dialogue_sprite_timeline],
            [native_dialogue_sprite_preview_overlay,
             native_dialogue_sprite_preview_tiles,
             native_dialogue_sprite_preview_status,
             native_dialogue_sprite_position,
             native_dialogue_sprite_playback_frames,
             native_dialogue_sprite_block_end,
             native_dialogue_sprite_copy_destination])

        native_dialogue_sprite_order.change(
            png_sheet_preview,
            [native_dialogue_sprite_sheet, native_dialogue_sprite_columns,
             native_dialogue_sprite_rows, native_dialogue_sprite_margin_x,
             native_dialogue_sprite_margin_y, native_dialogue_sprite_gap_x,
             native_dialogue_sprite_gap_y, native_dialogue_sprite_skipped,
             native_dialogue_sprite_order, native_dialogue_sprite_repeats,
             native_dialogue_sprite_timeline],
            [native_dialogue_sprite_preview_overlay,
             native_dialogue_sprite_preview_tiles,
             native_dialogue_sprite_preview_status,
             native_dialogue_sprite_position,
             native_dialogue_sprite_playback_frames,
             native_dialogue_sprite_block_end,
             native_dialogue_sprite_copy_destination])

        native_dialogue_sprite_repeats.change(
            png_sheet_preview,
            [native_dialogue_sprite_sheet, native_dialogue_sprite_columns,
             native_dialogue_sprite_rows, native_dialogue_sprite_margin_x,
             native_dialogue_sprite_margin_y, native_dialogue_sprite_gap_x,
             native_dialogue_sprite_gap_y, native_dialogue_sprite_skipped,
             native_dialogue_sprite_order, native_dialogue_sprite_repeats,
             native_dialogue_sprite_timeline],
            [native_dialogue_sprite_preview_overlay,
             native_dialogue_sprite_preview_tiles,
             native_dialogue_sprite_preview_status,
             native_dialogue_sprite_position,
             native_dialogue_sprite_playback_frames,
             native_dialogue_sprite_block_end,
             native_dialogue_sprite_copy_destination])

        native_dialogue_sprite_timeline.change(
            png_sheet_preview,
            [native_dialogue_sprite_sheet, native_dialogue_sprite_columns,
             native_dialogue_sprite_rows, native_dialogue_sprite_margin_x,
             native_dialogue_sprite_margin_y, native_dialogue_sprite_gap_x,
             native_dialogue_sprite_gap_y, native_dialogue_sprite_skipped,
             native_dialogue_sprite_order, native_dialogue_sprite_repeats,
             native_dialogue_sprite_timeline],
            [native_dialogue_sprite_preview_overlay,
             native_dialogue_sprite_preview_tiles,
             native_dialogue_sprite_preview_status,
             native_dialogue_sprite_position,
             native_dialogue_sprite_playback_frames,
             native_dialogue_sprite_block_end,
             native_dialogue_sprite_copy_destination])

        def png_sheet_undo_context(sheet, columns, rows, margin_x, margin_y,
                                   gap_x, gap_y, skipped, cell_order, repeats):
            return (sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                    tuple(skipped or ()), tuple(cell_order or ()),
                    tuple(sorted((repeats or {}).items())))

        def png_sheet_history_controls(history):
            _context, states, index = history
            return (gr.update(interactive=index > 0),
                    gr.update(interactive=index < len(states) - 1),
                    f"Bildfolgenverlauf: Schritt {index} von {len(states) - 1} "
                    "· maximal 20 Bearbeitungsschritte",
                    gr.update(
                        choices=[(label, str(position)) for label, position in
                                 dialogue_png_sprite_sheet_history_choices(history)],
                        value=None, interactive=len(states) > 1))

        def png_sheet_track_undo(sheet, columns, rows, margin_x, margin_y,
                                 gap_x, gap_y, skipped, cell_order, repeats,
                                 timeline, history):
            context = png_sheet_undo_context(
                sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                skipped, cell_order, repeats)
            updated = track_dialogue_png_sprite_sheet_undo(history, timeline, context)
            return (updated, *png_sheet_history_controls(updated))

        native_dialogue_sprite_timeline.input(
            png_sheet_track_undo,
            [native_dialogue_sprite_sheet, native_dialogue_sprite_columns,
             native_dialogue_sprite_rows, native_dialogue_sprite_margin_x,
             native_dialogue_sprite_margin_y, native_dialogue_sprite_gap_x,
             native_dialogue_sprite_gap_y, native_dialogue_sprite_skipped,
             native_dialogue_sprite_order, native_dialogue_sprite_repeats,
             native_dialogue_sprite_timeline, native_dialogue_sprite_undo_history],
            [native_dialogue_sprite_undo_history, native_dialogue_sprite_undo,
             native_dialogue_sprite_redo, native_dialogue_sprite_history_status,
             native_dialogue_sprite_history_position], concurrency_id="sprite-history")

        def png_sheet_undo(sheet, columns, rows, margin_x, margin_y, gap_x,
                           gap_y, skipped, cell_order, repeats, timeline, history):
            context = png_sheet_undo_context(
                sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                skipped, cell_order, repeats)
            try:
                previous, updated = undo_dialogue_png_sprite_sheet_edit(
                    history, timeline, context)
                return (previous, updated, *png_sheet_history_controls(updated))
            except ValueError as error:
                raise gr.Error(str(error)) from error

        native_dialogue_sprite_undo.click(
            png_sheet_undo,
            [native_dialogue_sprite_sheet, native_dialogue_sprite_columns,
             native_dialogue_sprite_rows, native_dialogue_sprite_margin_x,
             native_dialogue_sprite_margin_y, native_dialogue_sprite_gap_x,
             native_dialogue_sprite_gap_y, native_dialogue_sprite_skipped,
             native_dialogue_sprite_order, native_dialogue_sprite_repeats,
             native_dialogue_sprite_timeline, native_dialogue_sprite_undo_history],
            [native_dialogue_sprite_timeline, native_dialogue_sprite_undo_history,
             native_dialogue_sprite_undo, native_dialogue_sprite_redo,
             native_dialogue_sprite_history_status,
             native_dialogue_sprite_history_position], concurrency_id="sprite-history")

        def png_sheet_redo(sheet, columns, rows, margin_x, margin_y, gap_x,
                           gap_y, skipped, cell_order, repeats, timeline, history):
            context = png_sheet_undo_context(
                sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                skipped, cell_order, repeats)
            try:
                restored, updated = redo_dialogue_png_sprite_sheet_edit(
                    history, timeline, context)
                return (restored, updated, *png_sheet_history_controls(updated))
            except ValueError as error:
                raise gr.Error(str(error)) from error

        native_dialogue_sprite_redo.click(
            png_sheet_redo,
            [native_dialogue_sprite_sheet, native_dialogue_sprite_columns,
             native_dialogue_sprite_rows, native_dialogue_sprite_margin_x,
             native_dialogue_sprite_margin_y, native_dialogue_sprite_gap_x,
             native_dialogue_sprite_gap_y, native_dialogue_sprite_skipped,
             native_dialogue_sprite_order, native_dialogue_sprite_repeats,
             native_dialogue_sprite_timeline, native_dialogue_sprite_undo_history],
            [native_dialogue_sprite_timeline, native_dialogue_sprite_undo_history,
             native_dialogue_sprite_undo, native_dialogue_sprite_redo,
             native_dialogue_sprite_history_status,
             native_dialogue_sprite_history_position], concurrency_id="sprite-history")

        def png_sheet_jump_history(sheet, columns, rows, margin_x, margin_y,
                                   gap_x, gap_y, skipped, cell_order, repeats,
                                   timeline, history, evt: gr.SelectData):
            # Only a deliberate option selection is a navigation command.
            # Updating choices or clearing the search field is not a jump.
            if evt is None or not evt.selected:
                return (gr.skip(),) * 6
            choices = dialogue_png_sprite_sheet_history_choices(history)
            position = next((index for label, index in choices
                             if evt.value in (label, str(index), index)), None)
            if position is None:
                return (gr.skip(),) * 6
            context = png_sheet_undo_context(
                sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                skipped, cell_order, repeats)
            try:
                restored, updated = jump_dialogue_png_sprite_sheet_history(
                    history, timeline, context, position)
                return (restored, updated, *png_sheet_history_controls(updated))
            except ValueError as error:
                raise gr.Error(str(error)) from error

        png_sheet_jump_history.__annotations__["evt"] = gr.SelectData
        native_dialogue_sprite_history_position.select(
            png_sheet_jump_history,
            [native_dialogue_sprite_sheet, native_dialogue_sprite_columns,
             native_dialogue_sprite_rows, native_dialogue_sprite_margin_x,
             native_dialogue_sprite_margin_y, native_dialogue_sprite_gap_x,
             native_dialogue_sprite_gap_y, native_dialogue_sprite_skipped,
             native_dialogue_sprite_order, native_dialogue_sprite_repeats,
             native_dialogue_sprite_timeline, native_dialogue_sprite_undo_history],
            [native_dialogue_sprite_timeline, native_dialogue_sprite_undo_history,
             native_dialogue_sprite_undo, native_dialogue_sprite_redo,
             native_dialogue_sprite_history_status,
             native_dialogue_sprite_history_position], concurrency_id="sprite-history")

        def png_sheet_select_playback(evt: gr.SelectData):
            if evt is None or type(evt.index) is not int:
                raise gr.Error("Bitte ein Abspielbild in der Bildfolge auswählen")
            return str(evt.index + 1), str(evt.index + 1)

        png_sheet_select_playback.__annotations__["evt"] = gr.SelectData
        native_dialogue_sprite_playback_frames.select(
            png_sheet_select_playback,
            outputs=[native_dialogue_sprite_position, native_dialogue_sprite_block_end])

        for source in (native_dialogue_sprite_skipped, native_dialogue_sprite_order):
            source.change(
                png_sheet_cell_choices,
                [native_dialogue_sprite_sheet, native_dialogue_sprite_columns,
                 native_dialogue_sprite_rows, native_dialogue_sprite_margin_x,
                 native_dialogue_sprite_margin_y, native_dialogue_sprite_gap_x,
                 native_dialogue_sprite_gap_y, native_dialogue_sprite_skipped,
                 native_dialogue_sprite_order, native_dialogue_sprite_selected],
                [native_dialogue_sprite_selected])

        def png_sheet_move_cell(sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                                skipped, cell_order, selected, step):
            try:
                _overlay, tiles, _description = dialogue_png_sprite_sheet_preview(
                    sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                    skipped, cell_order)
                return list(move_dialogue_png_sprite_sheet_cell(
                    len(tiles), cell_order, skipped,
                    int(selected) if selected is not None and selected.isdecimal() else None,
                    step))
            except (ValueError, OSError) as error:
                raise gr.Error(str(error)) from error

        for button, direction in ((native_dialogue_sprite_move_up, -1),
                                  (native_dialogue_sprite_move_down, 1)):
            button.click(
                lambda sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                       skipped, cell_order, selected, step=direction: png_sheet_move_cell(
                           sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                           skipped, cell_order, selected, step),
                [native_dialogue_sprite_sheet, native_dialogue_sprite_columns,
                 native_dialogue_sprite_rows, native_dialogue_sprite_margin_x,
                 native_dialogue_sprite_margin_y, native_dialogue_sprite_gap_x,
                 native_dialogue_sprite_gap_y, native_dialogue_sprite_skipped,
                 native_dialogue_sprite_order, native_dialogue_sprite_selected],
                [native_dialogue_sprite_order])

        def png_sheet_change_repeat(sheet, columns, rows, margin_x, margin_y,
                                    gap_x, gap_y, skipped, repeats, selected, step):
            try:
                _overlay, tiles, _description = dialogue_png_sprite_sheet_preview(
                    sheet, columns, rows, margin_x, margin_y, gap_x, gap_y, skipped)
                return change_dialogue_png_sprite_sheet_repetition(
                    len(tiles), skipped, repeats,
                    int(selected) if isinstance(selected, str) and selected.isdecimal() else None,
                    step)
            except (ValueError, OSError) as error:
                raise gr.Error(str(error)) from error

        for button, step in ((native_dialogue_sprite_repeat_add, 1),
                             (native_dialogue_sprite_repeat_remove, -1)):
            button.click(
                lambda sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                       skipped, repeats, selected, step=step: png_sheet_change_repeat(
                           sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                           skipped, repeats, selected, step),
                [native_dialogue_sprite_sheet, native_dialogue_sprite_columns,
                 native_dialogue_sprite_rows, native_dialogue_sprite_margin_x,
                 native_dialogue_sprite_margin_y, native_dialogue_sprite_gap_x,
                 native_dialogue_sprite_gap_y, native_dialogue_sprite_skipped,
                 native_dialogue_sprite_repeats, native_dialogue_sprite_selected],
                [native_dialogue_sprite_repeats])

        def png_sheet_compose(sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                              skipped, cell_order, repeats, timeline, selected,
                              position, action):
            try:
                _overlay, tiles, _description = dialogue_png_sprite_sheet_preview(
                    sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                    skipped, cell_order, repeats, timeline)
                return edit_dialogue_png_sprite_sheet_sequence(
                    len(tiles), skipped, cell_order, repeats, timeline, action,
                    int(position) if isinstance(position, str) and position.isdecimal() else None,
                    int(selected) if isinstance(selected, str) and selected.isdecimal() else None)
            except (ValueError, OSError) as error:
                raise gr.Error(str(error)) from error

        # Record button edits in the same callback as the new timeline.
        # Undo/redo/history jumps must never trigger another history write.
        def png_sheet_edit_transaction(edit):
            def apply(*args):
                history = args[-1]
                values = args[:-1]
                context = png_sheet_undo_context(*values[:10])
                current = values[10]
                updated = track_dialogue_png_sprite_sheet_undo(history, current, context)
                timeline = edit(*values)
                updated = track_dialogue_png_sprite_sheet_undo(updated, timeline, context)
                return (timeline, updated, *png_sheet_history_controls(updated))
            return apply

        sprite_history_outputs = [native_dialogue_sprite_timeline,
                                  native_dialogue_sprite_undo_history,
                                  native_dialogue_sprite_undo, native_dialogue_sprite_redo,
                                  native_dialogue_sprite_history_status,
                                  native_dialogue_sprite_history_position]

        for button, action in ((native_dialogue_sprite_insert, "insert"),
                               (native_dialogue_sprite_remove_position, "remove")):
            button.click(
                png_sheet_edit_transaction(lambda sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                       skipped, cell_order, repeats, timeline, selected, position,
                       action=action: png_sheet_compose(
                           sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                           skipped, cell_order, repeats, timeline, selected,
                           position, action)),
                [native_dialogue_sprite_sheet, native_dialogue_sprite_columns,
                 native_dialogue_sprite_rows, native_dialogue_sprite_margin_x,
                 native_dialogue_sprite_margin_y, native_dialogue_sprite_gap_x,
                 native_dialogue_sprite_gap_y, native_dialogue_sprite_skipped,
                 native_dialogue_sprite_order, native_dialogue_sprite_repeats,
                 native_dialogue_sprite_timeline, native_dialogue_sprite_selected,
                 native_dialogue_sprite_position, native_dialogue_sprite_undo_history],
                sprite_history_outputs, concurrency_id="sprite-history")

        native_dialogue_sprite_reset_timeline.click(
            png_sheet_edit_transaction(lambda *values: ""),
            [native_dialogue_sprite_sheet, native_dialogue_sprite_columns,
             native_dialogue_sprite_rows, native_dialogue_sprite_margin_x,
             native_dialogue_sprite_margin_y, native_dialogue_sprite_gap_x,
             native_dialogue_sprite_gap_y, native_dialogue_sprite_skipped,
             native_dialogue_sprite_order, native_dialogue_sprite_repeats,
             native_dialogue_sprite_timeline, native_dialogue_sprite_undo_history],
            sprite_history_outputs, concurrency_id="sprite-history")

        def png_sheet_move_playback(sheet, columns, rows, margin_x, margin_y,
                                    gap_x, gap_y, skipped, cell_order, repeats,
                                    timeline, position, step):
            try:
                _overlay, tiles, _description = dialogue_png_sprite_sheet_preview(
                    sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                    skipped, cell_order, repeats, timeline)
                return edit_dialogue_png_sprite_sheet_sequence(
                    len(tiles), skipped, cell_order, repeats, timeline, "move",
                    int(position) if isinstance(position, str) and position.isdecimal() else None,
                    step=step)
            except (ValueError, OSError) as error:
                raise gr.Error(str(error)) from error

        for button, step in ((native_dialogue_sprite_move_position_up, -1),
                             (native_dialogue_sprite_move_position_down, 1)):
            button.click(
                png_sheet_edit_transaction(lambda sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                       skipped, cell_order, repeats, timeline, position,
                       step=step: png_sheet_move_playback(
                           sheet, columns, rows, margin_x, margin_y, gap_x,
                           gap_y, skipped, cell_order, repeats, timeline,
                           position, step)),
                [native_dialogue_sprite_sheet, native_dialogue_sprite_columns,
                 native_dialogue_sprite_rows, native_dialogue_sprite_margin_x,
                 native_dialogue_sprite_margin_y, native_dialogue_sprite_gap_x,
                 native_dialogue_sprite_gap_y, native_dialogue_sprite_skipped,
                 native_dialogue_sprite_order, native_dialogue_sprite_repeats,
                 native_dialogue_sprite_timeline, native_dialogue_sprite_position, native_dialogue_sprite_undo_history],
                sprite_history_outputs, concurrency_id="sprite-history")

        def png_sheet_move_block(sheet, columns, rows, margin_x, margin_y,
                                 gap_x, gap_y, skipped, cell_order, repeats,
                                 timeline, position, block_end, step):
            try:
                _overlay, tiles, _description = dialogue_png_sprite_sheet_preview(
                    sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                    skipped, cell_order, repeats, timeline)
                return edit_dialogue_png_sprite_sheet_sequence(
                    len(tiles), skipped, cell_order, repeats, timeline,
                    "move_block",
                    int(position) if isinstance(position, str) and position.isdecimal() else None,
                    step=step,
                    end_position=(int(block_end) if isinstance(block_end, str)
                                  and block_end.isdecimal() else None))
            except (ValueError, OSError) as error:
                raise gr.Error(str(error)) from error

        for button, step in ((native_dialogue_sprite_move_block_up, -1),
                             (native_dialogue_sprite_move_block_down, 1)):
            button.click(
                png_sheet_edit_transaction(lambda sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                       skipped, cell_order, repeats, timeline, position,
                       block_end, step=step: png_sheet_move_block(
                           sheet, columns, rows, margin_x, margin_y, gap_x,
                           gap_y, skipped, cell_order, repeats, timeline,
                           position, block_end, step)),
                [native_dialogue_sprite_sheet, native_dialogue_sprite_columns,
                 native_dialogue_sprite_rows, native_dialogue_sprite_margin_x,
                 native_dialogue_sprite_margin_y, native_dialogue_sprite_gap_x,
                 native_dialogue_sprite_gap_y, native_dialogue_sprite_skipped,
                 native_dialogue_sprite_order, native_dialogue_sprite_repeats,
                 native_dialogue_sprite_timeline, native_dialogue_sprite_position,
                 native_dialogue_sprite_block_end, native_dialogue_sprite_undo_history],
                sprite_history_outputs, concurrency_id="sprite-history")

        def png_sheet_remove_block(sheet, columns, rows, margin_x, margin_y,
                                   gap_x, gap_y, skipped, cell_order, repeats,
                                   timeline, position, block_end):
            try:
                _overlay, tiles, _description = dialogue_png_sprite_sheet_preview(
                    sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                    skipped, cell_order, repeats, timeline)
                return edit_dialogue_png_sprite_sheet_sequence(
                    len(tiles), skipped, cell_order, repeats, timeline,
                    "remove_block",
                    int(position) if isinstance(position, str) and position.isdecimal() else None,
                    end_position=(int(block_end) if isinstance(block_end, str)
                                  and block_end.isdecimal() else None))
            except (ValueError, OSError) as error:
                raise gr.Error(str(error)) from error

        native_dialogue_sprite_remove_block.click(
            png_sheet_edit_transaction(png_sheet_remove_block),
            [native_dialogue_sprite_sheet, native_dialogue_sprite_columns,
             native_dialogue_sprite_rows, native_dialogue_sprite_margin_x,
             native_dialogue_sprite_margin_y, native_dialogue_sprite_gap_x,
             native_dialogue_sprite_gap_y, native_dialogue_sprite_skipped,
             native_dialogue_sprite_order, native_dialogue_sprite_repeats,
             native_dialogue_sprite_timeline, native_dialogue_sprite_position,
             native_dialogue_sprite_block_end, native_dialogue_sprite_undo_history],
            sprite_history_outputs, concurrency_id="sprite-history")

        def png_sheet_relocate_block(sheet, columns, rows, margin_x, margin_y,
                                     gap_x, gap_y, skipped, cell_order, repeats,
                                     timeline, position, block_end, destination):
            try:
                _overlay, tiles, _description = dialogue_png_sprite_sheet_preview(
                    sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                    skipped, cell_order, repeats, timeline)
                return edit_dialogue_png_sprite_sheet_sequence(
                    len(tiles), skipped, cell_order, repeats, timeline,
                    "relocate_block",
                    int(position) if isinstance(position, str) and position.isdecimal() else None,
                    end_position=(int(block_end) if isinstance(block_end, str)
                                  and block_end.isdecimal() else None),
                    destination_position=(int(destination) if isinstance(destination, str)
                                          and destination.isdecimal() else None))
            except (ValueError, OSError) as error:
                raise gr.Error(str(error)) from error

        native_dialogue_sprite_relocate_block.click(
            png_sheet_edit_transaction(png_sheet_relocate_block),
            [native_dialogue_sprite_sheet, native_dialogue_sprite_columns,
             native_dialogue_sprite_rows, native_dialogue_sprite_margin_x,
             native_dialogue_sprite_margin_y, native_dialogue_sprite_gap_x,
             native_dialogue_sprite_gap_y, native_dialogue_sprite_skipped,
             native_dialogue_sprite_order, native_dialogue_sprite_repeats,
             native_dialogue_sprite_timeline, native_dialogue_sprite_position,
             native_dialogue_sprite_block_end, native_dialogue_sprite_copy_destination, native_dialogue_sprite_undo_history],
            sprite_history_outputs, concurrency_id="sprite-history")

        def png_sheet_repeat_block(sheet, columns, rows, margin_x, margin_y,
                                   gap_x, gap_y, skipped, cell_order, repeats,
                                   timeline, position, block_end, destination, copies):
            try:
                _overlay, tiles, _description = dialogue_png_sprite_sheet_preview(
                    sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                    skipped, cell_order, repeats, timeline)
                valid_copies = (int(copies) if type(copies) in (int, float)
                                and isfinite(copies) and int(copies) == copies else None)
                return edit_dialogue_png_sprite_sheet_sequence(
                    len(tiles), skipped, cell_order, repeats, timeline,
                    "repeat_block",
                    int(position) if isinstance(position, str) and position.isdecimal() else None,
                    end_position=(int(block_end) if isinstance(block_end, str)
                                  and block_end.isdecimal() else None),
                    destination_position=(int(destination) if isinstance(destination, str)
                                          and destination.isdecimal() else None),
                    repetitions=valid_copies)
            except (ValueError, OSError) as error:
                raise gr.Error(str(error)) from error

        native_dialogue_sprite_repeat_block.click(
            png_sheet_edit_transaction(png_sheet_repeat_block),
            [native_dialogue_sprite_sheet, native_dialogue_sprite_columns,
             native_dialogue_sprite_rows, native_dialogue_sprite_margin_x,
             native_dialogue_sprite_margin_y, native_dialogue_sprite_gap_x,
             native_dialogue_sprite_gap_y, native_dialogue_sprite_skipped,
             native_dialogue_sprite_order, native_dialogue_sprite_repeats,
             native_dialogue_sprite_timeline, native_dialogue_sprite_position,
             native_dialogue_sprite_block_end, native_dialogue_sprite_copy_destination,
             native_dialogue_sprite_block_repetitions, native_dialogue_sprite_undo_history],
            sprite_history_outputs, concurrency_id="sprite-history")

        def png_sheet_copy_block(sheet, columns, rows, margin_x, margin_y,
                                 gap_x, gap_y, skipped, cell_order, repeats,
                                 timeline, position, block_end, destination):
            try:
                _overlay, tiles, _description = dialogue_png_sprite_sheet_preview(
                    sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                    skipped, cell_order, repeats, timeline)
                return edit_dialogue_png_sprite_sheet_sequence(
                    len(tiles), skipped, cell_order, repeats, timeline,
                    "copy_block",
                    int(position) if isinstance(position, str) and position.isdecimal() else None,
                    end_position=(int(block_end) if isinstance(block_end, str)
                                  and block_end.isdecimal() else None),
                    destination_position=(int(destination) if isinstance(destination, str)
                                          and destination.isdecimal() else None))
            except (ValueError, OSError) as error:
                raise gr.Error(str(error)) from error

        native_dialogue_sprite_copy_block.click(
            png_sheet_edit_transaction(png_sheet_copy_block),
            [native_dialogue_sprite_sheet, native_dialogue_sprite_columns,
             native_dialogue_sprite_rows, native_dialogue_sprite_margin_x,
             native_dialogue_sprite_margin_y, native_dialogue_sprite_gap_x,
             native_dialogue_sprite_gap_y, native_dialogue_sprite_skipped,
             native_dialogue_sprite_order, native_dialogue_sprite_repeats,
             native_dialogue_sprite_timeline, native_dialogue_sprite_position,
             native_dialogue_sprite_block_end, native_dialogue_sprite_copy_destination, native_dialogue_sprite_undo_history],
            sprite_history_outputs, concurrency_id="sprite-history")

        def png_sheet_play(sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                           skipped, cell_order, repeats, timeline, duration):
            destination = (Path(tempfile.mkdtemp(prefix="adventure-studio-sprite-preview-"))
                           / "sheet.gif")
            try:
                result = dialogue_png_sprite_sheet_animation_preview(
                    sheet, columns, rows, duration, destination, margin_x, margin_y,
                    gap_x, gap_y, skipped, cell_order, repeats, timeline)
                count = len(dialogue_png_sprite_sheet_sequence(
                    int(columns) * int(rows), skipped, cell_order, repeats, timeline))
                return str(result), (f"{count} Sheet-Abspielbilder · "
                                     f"{int(duration)} ms pro Bild · nur Editor-Vorschau; "
                                     "das native Timing bestimmt ScummVM.")
            except (ValueError, OSError) as error:
                raise gr.Error(f"Sprite-Sheet-Vorschau nicht möglich: {error}") from error

        native_dialogue_sprite_play.click(
            png_sheet_play,
            [native_dialogue_sprite_sheet, native_dialogue_sprite_columns,
             native_dialogue_sprite_rows, native_dialogue_sprite_margin_x,
             native_dialogue_sprite_margin_y, native_dialogue_sprite_gap_x,
             native_dialogue_sprite_gap_y, native_dialogue_sprite_skipped,
             native_dialogue_sprite_order, native_dialogue_sprite_repeats,
             native_dialogue_sprite_timeline, native_dialogue_sprite_duration],
            [native_dialogue_sprite_animation, native_dialogue_sprite_animation_status])
        # Never show an older GIF as if it reflected the current grid or selection.
        for source in (native_dialogue_sprite_sheet, native_dialogue_sprite_columns,
                       native_dialogue_sprite_rows, native_dialogue_sprite_margin_x,
                       native_dialogue_sprite_margin_y, native_dialogue_sprite_gap_x,
                       native_dialogue_sprite_gap_y, native_dialogue_sprite_skipped,
                       native_dialogue_sprite_order, native_dialogue_sprite_repeats,
                       native_dialogue_sprite_timeline, native_dialogue_sprite_duration):
            source.change(lambda: (None, ""),
                          outputs=[native_dialogue_sprite_animation,
                                   native_dialogue_sprite_animation_status])

        def png_batch_add_sprite_sheet(raw, line, paths, order, frame_ids,
                                       sheet, columns, rows, margin_x, margin_y, gap_x, gap_y,
                                       skipped, cell_order, repeats, timeline):
            try:
                selected = len(dialogue_png_batch_order(paths, order)) if paths else 0
                updated, new_order = stage_dialogue_png_sprite_sheet(
                    paths, order, sheet, columns, rows,
                    margin_x, margin_y, gap_x, gap_y, skipped, cell_order, repeats, timeline)
            except (ValueError, OSError) as error:
                raise gr.Error(f"Sprite-Sheet kann nicht hinzugefügt werden: {error}") from error
            return (updated, new_order, png_batch_selection(updated, new_order, selected),
                    png_batch_excluded_selection(updated, new_order),
                    dialogue_png_batch_preview(raw, line, updated, new_order, frame_ids))

        native_dialogue_sprite_add.click(
            png_batch_add_sprite_sheet,
            [native_state, native_dialogue_animation_line,
             native_dialogue_png_batch_paths, native_dialogue_png_batch_order,
             native_dialogue_png_batch_frame_ids, native_dialogue_sprite_sheet,
             native_dialogue_sprite_columns, native_dialogue_sprite_rows,
             native_dialogue_sprite_margin_x, native_dialogue_sprite_margin_y,
             native_dialogue_sprite_gap_x, native_dialogue_sprite_gap_y,
             native_dialogue_sprite_skipped, native_dialogue_sprite_order,
             native_dialogue_sprite_repeats, native_dialogue_sprite_timeline],
            [native_dialogue_png_batch_paths, native_dialogue_png_batch_order,
             native_dialogue_png_batch_selected, native_dialogue_png_batch_excluded,
             native_dialogue_png_batch_plan])

        def png_batch_replace(raw, line, paths, order, selected, replacement, frame_ids):
            try:
                updated = replace_dialogue_png_batch_frame(paths, order, selected, replacement)
            except ValueError as error:
                raise gr.Error(str(error)) from error
            source_index = selected if order is None else order[selected]
            updated_ids = dict(frame_ids or {})
            updated_ids.pop(source_index, None)
            return (updated, updated_ids, png_batch_selection(updated, order, selected),
                    png_batch_excluded_selection(updated, order),
                    dialogue_png_batch_preview(raw, line, updated, order, updated_ids))

        native_dialogue_png_batch_replace.click(
            png_batch_replace,
            [native_state, native_dialogue_animation_line, native_dialogue_png_batch_paths,
             native_dialogue_png_batch_order, native_dialogue_png_batch_selected,
             native_dialogue_png_batch_replacement, native_dialogue_png_batch_frame_ids],
            [native_dialogue_png_batch_paths, native_dialogue_png_batch_frame_ids,
             native_dialogue_png_batch_selected,
             native_dialogue_png_batch_excluded, native_dialogue_png_batch_plan])

        def png_batch_save_id(paths, order, selected, proposed, frame_ids):
            try:
                return set_dialogue_png_batch_frame_id(
                    paths, order, selected, proposed, frame_ids)
            except ValueError as error:
                raise gr.Error(str(error)) from error

        native_dialogue_png_batch_set_id.click(
            png_batch_save_id,
            [native_dialogue_png_batch_paths, native_dialogue_png_batch_order,
             native_dialogue_png_batch_selected, native_dialogue_png_batch_id,
             native_dialogue_png_batch_frame_ids],
            [native_dialogue_png_batch_frame_ids])

        def png_batch_suggest_id(raw, line, paths, order, selected, frame_ids):
            try:
                return suggest_dialogue_png_batch_frame_id(
                    raw, line, paths, order, selected, frame_ids)
            except ValueError as error:
                raise gr.Error(str(error)) from error

        native_dialogue_png_batch_suggest_id.click(
            png_batch_suggest_id,
            [native_state, native_dialogue_animation_line,
             native_dialogue_png_batch_paths, native_dialogue_png_batch_order,
             native_dialogue_png_batch_selected, native_dialogue_png_batch_frame_ids],
            [native_dialogue_png_batch_frame_ids])

        def png_batch_resolve_ids(raw, line, paths, order, frame_ids):
            try:
                return resolve_dialogue_png_batch_frame_ids(
                    raw, line, paths, order, frame_ids)
            except ValueError as error:
                raise gr.Error(str(error)) from error

        native_dialogue_png_batch_resolve_ids.click(
            png_batch_resolve_ids,
            [native_state, native_dialogue_animation_line,
             native_dialogue_png_batch_paths, native_dialogue_png_batch_order,
             native_dialogue_png_batch_frame_ids],
            [native_dialogue_png_batch_frame_ids])
        for source in (native_dialogue_png_batch_paths, native_dialogue_png_batch_order,
                       native_dialogue_png_batch_selected, native_dialogue_png_batch_frame_ids):
            source.change(
                dialogue_png_batch_selected_frame_id,
                [native_dialogue_png_batch_paths, native_dialogue_png_batch_order,
                 native_dialogue_png_batch_selected, native_dialogue_png_batch_frame_ids],
                [native_dialogue_png_batch_id])

        def png_batch_readiness(raw, line, direction, paths, target, ticks, reset, order, frame_ids):
            ready, description = dialogue_png_batch_preflight(
                raw, line, direction, paths, target, ticks, reset, order, frame_ids)
            gallery, issues = dialogue_png_batch_image_diagnostics(
                raw, line, direction, paths, target, ticks, reset, order, frame_ids)
            return (("✅ " if ready else "⚠️ ") + description,
                    gr.update(interactive=ready), gallery, issues)

        batch_readiness_outputs = [
            native_dialogue_png_batch_readiness, native_dialogue_png_batch_import,
            native_dialogue_png_batch_gallery, native_dialogue_png_batch_image_issues,
        ]
        gr.on(
            [native_state.change, native_dialogue_animation_line.change,
             native_dialogue_direction.change, native_dialogue_png_batch_paths.change,
             native_dialogue_png_target.change, native_dialogue_ending_ticks.change,
             native_dialogue_reset.change, native_dialogue_png_batch_order.change,
             native_dialogue_png_batch_frame_ids.change],
            png_batch_readiness,
            [native_state, native_dialogue_animation_line, native_dialogue_direction,
             native_dialogue_png_batch_paths, native_dialogue_png_target, native_dialogue_ending_ticks,
             native_dialogue_reset, native_dialogue_png_batch_order, native_dialogue_png_batch_frame_ids],
            batch_readiness_outputs,
            concurrency_id="dialogue-animation-editor", concurrency_limit=1,
            trigger_mode="always_last", show_progress="hidden",
        )

        for source in (native_dialogue_png_batch_paths, native_dialogue_png_batch_order,
                       native_dialogue_png_batch_selected, native_dialogue_png_batch_frame_ids):
            source.change(
                dialogue_png_batch_frame_preview,
                [native_dialogue_png_batch_paths, native_dialogue_png_batch_order,
                 native_dialogue_png_batch_selected, native_dialogue_png_batch_frame_ids],
                [native_dialogue_png_batch_frame_image,
                 native_dialogue_png_batch_frame_status])

        def png_batch_choose_tile(evt: gr.SelectData):
            if evt is None or type(evt.index) is not int:
                raise gr.Error("Bitte ein Bild in der aktuellen Importgalerie auswählen")
            return evt.index

        # With postponed annotations, Gradio's event injection needs the
        # actual SelectData class rather than the string "gr.SelectData".
        png_batch_choose_tile.__annotations__["evt"] = gr.SelectData
        native_dialogue_png_batch_gallery.select(
            png_batch_choose_tile, outputs=[native_dialogue_png_batch_selected])

        for button, step in ((native_dialogue_png_batch_previous, -1),
                             (native_dialogue_png_batch_next, 1)):
            button.click(
                lambda paths, order, selected, step=step: gr.update(
                    value=step_dialogue_png_batch_frame(paths, order, selected, step)),
                [native_dialogue_png_batch_paths, native_dialogue_png_batch_order,
                 native_dialogue_png_batch_selected],
                [native_dialogue_png_batch_selected])

        def png_batch_play(paths, order, duration, frame_ids):
            destination = (Path(tempfile.mkdtemp(prefix="adventure-studio-png-batch-preview-"))
                           / "staged.gif")
            try:
                rendered = dialogue_png_batch_animation_preview(
                    paths, order, duration, destination, frame_ids)
                return str(rendered), (f"{int(duration)} ms pro Bild nur in der Editor-Vorschau; "
                                       "die native COST-Abspielrate bestimmt ScummVM.")
            except (ValueError, OSError) as error:
                raise gr.Error(f"PNG-Importvorschau nicht möglich: {error}") from error

        native_dialogue_png_batch_play.click(
            png_batch_play,
            [native_dialogue_png_batch_paths, native_dialogue_png_batch_order,
             native_dialogue_png_batch_duration, native_dialogue_png_batch_frame_ids],
            [native_dialogue_png_batch_animation, native_dialogue_png_batch_animation_status])
        # A previously rendered GIF must never masquerade as the current staged order.
        for source in (native_dialogue_png_batch_paths, native_dialogue_png_batch_order):
            source.change(lambda: (None, ""),
                          outputs=[native_dialogue_png_batch_animation,
                                   native_dialogue_png_batch_animation_status])

        def png_batch_move(raw, line, paths, order, selected, frame_ids, step):
            moved, new_selected = move_dialogue_png_batch_frame(paths, order, selected, step)
            return (moved, png_batch_selection(paths, moved, new_selected),
                    png_batch_excluded_selection(paths, moved),
                    dialogue_png_batch_preview(raw, line, paths, moved, frame_ids))

        for button, step in ((native_dialogue_png_batch_up, -1),
                             (native_dialogue_png_batch_down, 1)):
            button.click(
                lambda raw, line, paths, order, selected, frame_ids, step=step: png_batch_move(
                    raw, line, paths, order, selected, frame_ids, step),
                [native_state, native_dialogue_animation_line, native_dialogue_png_batch_paths,
                 native_dialogue_png_batch_order, native_dialogue_png_batch_selected,
                 native_dialogue_png_batch_frame_ids],
                [native_dialogue_png_batch_order, native_dialogue_png_batch_selected,
                 native_dialogue_png_batch_excluded,
                 native_dialogue_png_batch_plan])
        def png_batch_remove(raw, line, paths, order, selected, frame_ids):
            remaining, new_selected = remove_dialogue_png_batch_frame(
                paths, order, selected)
            return (remaining, png_batch_selection(paths, remaining, new_selected),
                    png_batch_excluded_selection(paths, remaining),
                    dialogue_png_batch_preview(raw, line, paths, remaining, frame_ids))

        native_dialogue_png_batch_remove.click(
            png_batch_remove,
            [native_state, native_dialogue_animation_line, native_dialogue_png_batch_paths,
             native_dialogue_png_batch_order, native_dialogue_png_batch_selected,
             native_dialogue_png_batch_frame_ids],
            [native_dialogue_png_batch_order, native_dialogue_png_batch_selected,
             native_dialogue_png_batch_excluded,
             native_dialogue_png_batch_plan])
        def png_batch_restore(raw, line, paths, order, excluded, frame_ids):
            restored, selected = restore_dialogue_png_batch_frame(
                paths, order, excluded)
            return (restored, png_batch_selection(paths, restored, selected),
                    png_batch_excluded_selection(paths, restored),
                    dialogue_png_batch_preview(raw, line, paths, restored, frame_ids))

        native_dialogue_png_batch_restore.click(
            png_batch_restore,
            [native_state, native_dialogue_animation_line, native_dialogue_png_batch_paths,
             native_dialogue_png_batch_order, native_dialogue_png_batch_excluded,
             native_dialogue_png_batch_frame_ids],
            [native_dialogue_png_batch_order, native_dialogue_png_batch_selected,
             native_dialogue_png_batch_excluded, native_dialogue_png_batch_plan])
        for source in (native_state, native_dialogue_animation_line,
                       native_dialogue_png_batch_frame_ids):
            source.change(dialogue_png_batch_preview,
                          [native_state, native_dialogue_animation_line,
                           native_dialogue_png_batch_paths, native_dialogue_png_batch_order,
                           native_dialogue_png_batch_frame_ids],
                          [native_dialogue_png_batch_plan])
        def save_dialogue_png_batch(raw, line, direction, paths, target, ticks, reset,
                                    order, frame_ids, session, selected_ending_frame):
            outcome = native_edit(import_dialogue_png_batch, raw, line, direction, paths,
                                  target, ticks, reset, order, frame_ids)
            report = outcome[-1]
            if target == "Abschlussfolge":
                count = len(dialogue_ending_timeline(outcome[0], line, direction)[0])
                report = f"PNG-Stapel gespeichert: {count} Abschlussframes · {direction}"
            saved = finish_dialogue_png_import(
                outcome, line, direction, target, session, selected_ending_frame, report)
            # Publish the duplicate guard with the saved revision. A queued
            # preflight on old data must not leave the just-imported batch ready.
            return (*saved, *png_batch_readiness(
                outcome[0], line, direction, paths, target, ticks, reset, order, frame_ids))

        native_dialogue_png_batch_import.click(
            save_dialogue_png_batch,
            [native_state, native_dialogue_animation_line, native_dialogue_direction,
             native_dialogue_png_batch_paths, native_dialogue_png_target,
             native_dialogue_ending_ticks, native_dialogue_reset,
             native_dialogue_png_batch_order, native_dialogue_png_batch_frame_ids,
             native_dialogue_draft_session, native_dialogue_ending_frame],
            [*png_import_outputs, *batch_readiness_outputs],
            concurrency_id="dialogue-animation-editor", concurrency_limit=1)
        gr.on([native_state.change, native_dialogue_animation_line.change],
              dialogue_costume_isolation_preview, [native_state, native_dialogue_animation_line],
              [native_dialogue_costume_isolation], preprocess=False,
              concurrency_id="dialogue-animation-editor", concurrency_limit=1,
              trigger_mode="always_last", show_progress="hidden")

        def save_dialogue_costume_isolation(raw, line):
            outcome = native_edit(isolate_dialogue_speaker_costume, raw, line)
            return (*outcome[:-1], "Kostümkopie für diese Figur gespeichert",
                    dialogue_costume_isolation_preview(outcome[0], line))

        native_dialogue_costume_isolate.click(
            save_dialogue_costume_isolation, [native_state, native_dialogue_animation_line],
            [native_state, *native_outputs, native_report, native_dialogue_costume_isolation],
            concurrency_id="dialogue-animation-editor", concurrency_limit=1)
        def dialogue_ending_timeline_view(raw, line, direction, selected_frame):
            images, steps, frames = dialogue_ending_timeline(raw, line, direction)
            return (images, gr.update(choices=steps, value=0 if steps else None),
                    gr.update(choices=frames, value=(selected_frame if selected_frame in frames
                                                     else frames[0] if frames else None)))

        gr.on([native_state.change, native_dialogue_animation_line.change, native_dialogue_direction.change],
              dialogue_ending_timeline_view,
              [native_state, native_dialogue_animation_line, native_dialogue_direction,
               native_dialogue_ending_frame],
              [native_dialogue_ending_gallery, native_dialogue_ending_step,
               native_dialogue_ending_frame],
              concurrency_id="dialogue-ending-editor", concurrency_limit=1,
              trigger_mode="always_last", show_progress="hidden")
        native_dialogue_ending_gallery.select(select_timeline_step,
                                              outputs=[native_dialogue_ending_step])
        def save_dialogue_ending_timeline(raw, line, direction, step, frame, ticks, operation):
            outcome = native_edit(edit_dialogue_ending_timeline, raw, line, direction,
                                  step, operation, frame, ticks)
            gallery, selection, frames = dialogue_ending_timeline_view(
                outcome[0], line, direction, frame)
            return (*outcome[:-1],
                    f"Abschlussfolge gespeichert: {len(gallery)} Frames · {direction} · {operation}",
                    gallery, selection, frames)

        for button, operation in (
                (native_dialogue_ending_append, "Anhängen"),
                (native_dialogue_ending_left, "Nach links"),
                (native_dialogue_ending_right, "Nach rechts"),
                (native_dialogue_ending_delete_frame, "Entfernen")):
            button.click(lambda raw, line, direction, step, frame, ticks, op=operation:
                         save_dialogue_ending_timeline(raw, line, direction, step, frame, ticks, op),
                         [native_state, native_dialogue_animation_line, native_dialogue_direction,
                          native_dialogue_ending_step, native_dialogue_ending_frame,
                          native_dialogue_ending_ticks],
                         [native_state, *native_outputs, native_report, native_dialogue_ending_gallery,
                          native_dialogue_ending_step, native_dialogue_ending_frame],
                         concurrency_id="dialogue-ending-editor", concurrency_limit=1)

        def dialogue_ending_play(raw, line, direction, duration):
            path = Path(tempfile.mkdtemp(prefix="adventure-studio-ending-preview-")) / "ending.gif"
            try:
                rendered = dialogue_ending_timeline_preview(raw, line, direction, duration, path)
                return str(rendered)
            except (ValueError, OSError) as error:
                raise gr.Error(f"Abschlussvorschau nicht möglich: {error}") from error

        native_dialogue_ending_play.click(
            dialogue_ending_play,
            [native_state, native_dialogue_animation_line, native_dialogue_direction,
             native_dialogue_ending_preview_duration],
            [native_dialogue_ending_preview])
        native_dialogue_animation_save.click(
            lambda *args: native_edit(edit_dialogue_animation, *args),
            [native_state, native_dialogue_animation_line, native_dialogue_animation,
             native_dialogue_reset],
            [native_state, *native_outputs, native_report])
        native_dialogue_animation_remove.click(
            lambda raw, line: native_edit(edit_dialogue_animation, raw, line, None),
            [native_state, native_dialogue_animation_line],
            [native_state, *native_outputs, native_report])
        def movement_preview_fields(raw, room, kind, target, actor, amount, x, y, picked):
            destination = action_movement_room(room, kind, target)
            hidden_info = gr.update(value="", visible=False)
            if not raw or not destination:
                return gr.update(value=None, visible=False), None, hidden_info, ""
            selection = f"{destination}: {kind}"
            if kind in CAMERA_POSITION_KINDS:
                world_x = None
                info = "Kameramitte per Bildklick oder Welt-X wählen (Y wird nicht verwendet)."
                if ((picked is None or picked == (destination, x))
                        and type(x) in (int, float) and isfinite(x) and x == int(x)):
                    try:
                        left, top, right, bottom = camera_pan_viewport(raw, destination, int(x))
                        world_x = int(x)
                        center = (left + right) // 2
                        info = (f"Wunsch-X {world_x}; begrenzte Mitte X{center}; "
                                f"Ausschnitt X{left}–{right - 1}, Y{top}–{bottom - 1} "
                                f"({right-left} × {bottom-top} Pixel). "
                                "Geometrische Vorschau, keine native Kamerasimulation.")
                    except ValueError:
                        pass
                image = render_camera_pan_preview(raw, destination, world_x)
                return (gr.update(value=image, visible=image is not None),
                        (destination, kind) if image is not None else None,
                        gr.update(value=info, visible=image is not None),
                        selection if image is not None else "")
            draft = None
            expected = (destination, x, y, target) if kind in (OBJECT_MOVEMENT_KIND, STAMP_ROOM_OBJECT) else (destination, x, y)
            if ((picked is None or picked == expected)
                    and all(type(v) in (int, float) and isfinite(v) and v == int(v) for v in (x, y))):
                try:
                    point = (int(x), int(y))
                    if kind in (OBJECT_MOVEMENT_KIND, STAMP_ROOM_OBJECT):
                        snapped = object_movement_click_position(raw, destination, target, point)
                        draft = point if snapped == point else None
                    else:
                        draft = action_movement_click_position(raw, destination, kind, point)
                except ValueError:
                    pass
            if kind in (OBJECT_MOVEMENT_KIND, STAMP_ROOM_OBJECT):
                image = render_object_movement_preview(raw, destination, target, draft)
                return (gr.update(value=image, visible=image is not None),
                        (destination, kind, target) if image is not None else None,
                        hidden_info, f"{selection}: {target}" if image is not None else "")
            plane = None
            if kind == ACTOR_TRANSFER_KIND and type(amount) in (int, float) and isfinite(amount) and amount == int(amount):
                plane = transfer_preview_plane(raw, destination, actor, int(amount))
            image = render_action_movement_preview(raw, destination, kind, draft, plane=plane)
            return (gr.update(value=image, visible=image is not None),
                    (destination, kind) if image is not None else None, hidden_info,
                    selection if image is not None else "")

        gr.on([control.change for control in (native_state, native_room, native_kind,
                    native_target, native_actor, native_amount, native_move_x,
                    native_move_y, native_movement_draft)],
              movement_preview_fields,
              [native_state, native_room, native_kind, native_target, native_actor, native_amount,
               native_move_x, native_move_y, native_movement_draft],
              [native_movement_preview, native_movement_view, native_camera_pan_info,
               native_movement_selection],
              concurrency_id="movement-editor", concurrency_limit=1, preprocess=False,
              trigger_mode="always_last", show_progress="hidden")

        def transfer_plane_fields(raw, room, kind, target, actor, amount):
            if not raw or kind != ACTOR_TRANSFER_KIND:
                return gr.update(choices=[], value=None, visible=False)
            choices = transfer_plane_choices(raw, room, target, actor)
            return gr.update(choices=choices, value=amount if amount in {value for _, value in choices} else None,
                             visible=True)

        transfer_inputs = [native_state, native_room, native_kind, native_target, native_actor, native_amount]
        gr.on([control.change for control in transfer_inputs], transfer_plane_fields,
              transfer_inputs, [native_transfer_plane], preprocess=False,
              trigger_mode="always_last", show_progress="hidden")

        def transfer_plane_pick(raw, room, kind, target, actor, plane):
            if not raw or kind != ACTOR_TRANSFER_KIND or plane not in {
                    value for _, value in transfer_plane_choices(raw, room, target, actor)}:
                raise gr.Error("Bitte gültige Z-Verdeckung im Zielraum wählen")
            return plane

        native_transfer_plane.input(transfer_plane_pick,
            [native_state, native_room, native_kind, native_target, native_actor, native_transfer_plane],
            [native_amount])

        def movement_pick(raw, room, kind, target, view, evt: gr.SelectData):
            destination = action_movement_room(room, kind, target)
            expected = (destination, kind, target) if kind in (OBJECT_MOVEMENT_KIND, STAMP_ROOM_OBJECT) else (destination, kind)
            if not raw or not destination or view != expected:
                raise gr.Error("Bitte zuerst Raum, Bewegungsaktion und gegebenenfalls Zielobjekt auswählen")
            try:
                if kind in CAMERA_POSITION_KINDS:
                    x = camera_pan_click_x(raw, destination, evt.index)
                    return x, gr.skip(), (destination, x)
                if kind in (OBJECT_MOVEMENT_KIND, STAMP_ROOM_OBJECT):
                    x, y = object_movement_click_position(raw, destination, target, evt.index)
                    return x, y, (destination, x, y, target)
                x, y = action_movement_click_position(raw, destination, kind, evt.index)
                return x, y, (destination, x, y)
            except ValueError as error:
                raise gr.Error(str(error)) from error

        movement_pick.__annotations__["evt"] = gr.SelectData
        native_movement_preview.select(movement_pick,
            [native_state, native_room, native_kind, native_target, native_movement_view],
            [native_move_x, native_move_y, native_movement_draft],
            concurrency_id="movement-editor", concurrency_limit=1)
        for control in (native_move_x, native_move_y):
            control.input(lambda: None, [], [native_movement_draft])

        def optional_text_right(raw):
            edge = (raw or "").strip()
            try:
                return int(edge) if edge else None
            except ValueError as error:
                raise gr.Error("Bitte eine ganze Zahl als rechten Textrand eingeben.") from error

        def movement_guarded_edit(action, draft, raw, *form, **options):
            form, music_mode, extra_notice_parts, music_track = form[:-3], *form[-3:]
            form, named_fields = form[:-1 - FORMULA_INPUT_COUNT], form[-1 - FORMULA_INPUT_COUNT:]
            *args, cue, notice_text, notice_x, notice_y, verb_availability, verb_background, choice_fallback, raster_align, raster_clip, rect_x, rect_y, snapshot_verbs, overlay_path, notice_value, notice_suffix, cursor_x, cursor_y, palette_color, raster_imprint, speech_align, speech_left, speech_top, speech_edge, shadow_first, shadow_last = form
            if action is append_sequence_step:
                room, kind, index = args[0], args[3], 6
            else:
                room = (args[0] or "").split("|", 1)[0]
                index = 4 if action is append_selected_sequence_step else 5
                kind = args[index - 3]
            if kind == ASSIGN_MUSIC_GROUP:
                args = (*args[:index - 2], music_track, *args[index - 1:])
            if kind == ROOM_SHADOW_KIND:
                try:
                    options["shadow_source"] = shadow_source_from_fields(shadow_first, shadow_last)
                except ValueError as error:
                    raise gr.Error(str(error)) from error
            if kind == PALETTE_LOOKUP_KIND:
                args = (*args[:index + 5], palette_color, *args[index + 6:])
            if kind == CALCULATE_GAME_VALUE_KIND:
                args = (*args[:index + 5], choice_fallback, *args[index + 6:])
            if kind == NAMED_CALCULATION_KIND:
                formula = formula_definition(raw, named_fields[0])
                if formula is None:
                    raise gr.Error("Bitte eine Berechnung auswählen.")
                live = {key for _, key in live_value_choices(parse_document(raw))}
                operands = []
                for value in named_fields[1:1 + len(formula.inputs)]:
                    if value not in live:
                        try:
                            value = int(value)
                        except (TypeError, ValueError) as error:
                            raise gr.Error("Bitte für jede Eingabe einen Spielwert oder eine ganze Zahl wählen.") from error
                    operands.append(value)
                args = (*args[:index - 2], formula.id, None, *args[index:index + 5],
                        tuple(operands), *args[index + 6:])
            if kind == CHOICE_GAME_VALUE_KIND and raw:
                choices = live_value_choices(parse_document(raw))
                entries = parse_choice_editor(args[index + 5], choices)
                fallback = args[index + 1]
                if choice_fallback is not None:
                    if choice_fallback not in {key for _, key in choices}:
                        raise gr.Error("Bitte einen vorhandenen Ersatzwert wählen.")
                    fallback = choice_fallback
                args = (*args[:index + 1], fallback, *args[index + 2:index + 5], entries, *args[index + 6:])
            if kind in ROOM_CUE_KINDS:
                args = (*args[:index], cue, *args[index + 1:])
            if kind in ROOM_NOTICE_KINDS:
                if kind in POSITIONLESS_NOTICE_KINDS:
                    notice_x = notice_y = None
                if kind == RASTER_TEXT_KIND:
                    options["raster_imprint"] = raster_imprint
                    alignment = None if raster_align == "default" else raster_align
                    clip_right = optional_text_right(raster_clip)
                    args = (*args[:index + 1], clip_right, notice_x, notice_y, alignment,
                            notice_text, *args[index + 6:])
                else:
                    align = (raster_align if kind in (ROOM_NOTICE_KIND, *TEXT_DEFAULT_KINDS)
                             and raster_align != "default" else args[index + 4])
                    args = (*args[:index + 2], notice_x, notice_y, align,
                            "" if kind in TEXT_DEFAULT_KINDS else notice_text, *args[index + 6:])
                if kind in TEXT_DEFAULT_KINDS:
                    options["text_right"] = optional_text_right(raster_clip)
                if kind == ROOM_NOTICE_KIND:
                    options["text_right"] = optional_text_right(raster_clip)
                    if notice_value is not None and notice_value not in {value for _, value in notice_value_choices(raw)}:
                        raise gr.Error("Wähle einen vorhandenen Spiel- oder Textwert.")
                    try:
                        allowed = {value for _, value in notice_composer_choices(raw, room)}
                        if any(notice_part_reference(part) not in allowed
                               for part in (extra_notice_parts or ()) if part.kind != "text"):
                            raise ValueError("Bitte die Werte oder Namen der Meldung erneut auswählen.")
                        composed = complete_notice_parts(notice_text, notice_value, notice_suffix, extra_notice_parts)
                    except ValueError as error:
                        raise gr.Error(str(error)) from error
                    if composed:
                        args = (*args[:index - 2], None, None, *args[index:index + 5], composed, *args[index + 6:])
                    else:
                        args = (*args[:index - 2], notice_value, notice_suffix, *args[index:])
            elif kind in speech_actions:
                if args[index - 2] == current_speaker:
                    args = (*args[:index - 2], None, *args[index - 1:])
                if speech_align in ("left", "center"):
                    options["text_right"] = optional_text_right(speech_edge)
                args = (*args[:index + 2], speech_left, speech_top, speech_align, *args[index + 5:])
            elif kind == VERB_PRESENTATION_KIND:
                availability = None if verb_availability == "unchanged" else verb_availability
                background = (verb_background or "").strip()
                try:
                    background_index = int(background) if background else None
                except ValueError as error:
                    raise gr.Error("Bitte einen ganzen Palettenplatz von 0 bis 255 eingeben.") from error
                args = (*args[:index + 1], availability, background_index, None,
                        notice_text, *args[index + 5:])
            if kind in (DRAW_SCREEN_RECTANGLE_KIND, RESTORE_SCREEN_RECTANGLE_KIND, CAPTURE_PLAYFIELD_CURSOR):
                options["rectangle_corner"] = (rect_x, rect_y)
            if kind == CAPTURE_PLAYFIELD_CURSOR:
                options["capture_hotspot"] = (cursor_x, cursor_y)
            if kind == SCREEN_OVERLAY_KIND:
                options["overlay_path"] = overlay_path
            if kind in VERB_SNAPSHOT_LABELS.values():
                options["snapshot_verbs"] = snapshot_verbs
            target, x, y = args[index], args[index + 2], args[index + 3]
            if kind in CHECKPOINT_LABELS.values():
                options["checkpoint_music_change"] = (args[index + 1], music_mode or "default")
            try:
                validate_action_movement_draft(action_movement_room(room, kind, target), kind, x, y, draft, target=target)
            except ValueError as error:
                raise gr.Error(str(error)) from error
            return native_edit(action, raw, *args, **options)

        def add_with_use_source(draft, raw, *args):
            tail = 10 + len(notice_inputs)
            target, box, x, y, condition_state, reference, operator, members, source, cue, *notice = args[-tail:]
            # WalkTo and TalkTo create their first guard atomically. Other
            # interactions keep the existing separate "Bedingung speichern" edit.
            atomic_operator = operator if args[2] in ("WalkTo", "TalkTo") and variable_value(target) else "=="
            choices = live_value_choices(parse_document(raw)) if raw and atomic_operator == "one_of" else ()
            args = (*args[:-tail], condition_box_target(raw, target, box, args[0], x, y),
                    rhs_value(target, condition_state, reference, atomic_operator, members, choices))
            if raw and args[2] == "Use":
                room = next(r for r in parse_document(raw).rooms if r.name == args[0])
                rules = [r for r in room.use_rules if r.target_id == args[1]]
                # Keep the existing unique-target authoring path compatible.
                # Explicit bindings and multi-source targets use the chosen operand.
                if len(rules) > 1 or any(seq.room == args[0] and seq.hotspot_id == args[1]
                        and seq.verb == "Use" and seq.use_item_id is not None
                        for seq in parse_document(raw).interaction_sequences):
                    if source not in {r.item_id for r in rules}:
                        raise gr.Error("Bitte eine vorhandene Use-Quelle wählen")
                    args = (*args, source)
            action = publish_action(movement_guarded_edit(append_sequence_step, draft, raw, *args, cue, *notice,
                                                         condition_operator=atomic_operator))
            return publish_condition(action, args[0])

        # The button binds the existing sequence to its own uniquely resolved
        # source, not a possibly unrelated draft in the Use-rule editor.
        def bind_existing_use(raw, identity):
            result = publish_action(native_edit(bind_use_sequence, raw, identity), 0)
            return publish_condition(result, identity.split("|", 1)[0])

        native_bind_use.click(bind_existing_use, [native_state, native_sequence],
                              list(dict.fromkeys([*action_outputs, *condition_outputs])),
                              concurrency_id="native-step-editor", concurrency_limit=1)
        notice_inputs = [native_notice_text, native_notice_x, native_notice_y, native_verb_availability,
                         native_verb_background, native_choice_fallback, native_raster_alignment, native_raster_clip,
                         native_rectangle_x, native_rectangle_y, native_snapshot_verbs, native_overlay_file,
                         native_notice_value, native_notice_suffix, native_cursor_hotspot_x, native_cursor_hotspot_y,
                         native_palette_query_color, native_raster_imprint, speech_alignment, speech_x, speech_y, speech_right,
                         native_shadow_first, native_shadow_last, named_call_formula, *named_call_values,
                         checkpoint_music, notice_parts, native_group_track]
        from .studio_sequences import promote_story_finale,reset_story_finale
        def promote_finale(raw):
            if not raw: raise gr.Error("Bitte zuerst ein Story-Projekt übernehmen.")
            try:
                updated=promote_story_finale(raw)
                finale=next(item for item in parse_document(updated).interaction_sequences if item.story_finale)
                identity=f"{finale.room}|{finale.hotspot_id}|{finale.verb}"
                result=(updated,*native_selectors(updated,selected_room=finale.room,selected_sequence=identity,selected_hotspot=finale.hotspot_id),
                        "Story-Spielende als Schlussregie übernommen. Spielende bleibt letzter Schritt.")
                return publish_condition(publish_action(result,0),finale.room)
            except ValueError as error:
                raise gr.Error(str(error)) from error
        def reset_finale(story,raw):
            if not raw: raise gr.Error("Bitte zuerst ein Story-Projekt übernehmen.")
            try:
                updated=reset_story_finale(story,raw)
                result=(updated,*native_selectors(updated),"Ursprüngliches Story-Spielende wiederhergestellt.")
                return publish_condition(publish_action(result),result[1]["value"])
            except ValueError as error:
                raise gr.Error(str(error)) from error
        native_finale_outputs=list(dict.fromkeys([*action_outputs,*condition_outputs]))
        from .studio_sequences import story_reward_staging_choices, stage_story_reward
        def reward_staging_context(raw, selected):
            choices = story_reward_staging_choices(raw)
            if selected not in dict((value, label) for label, value in choices):
                selected = choices[0][1] if choices else None
            return gr.update(choices=[(label.split(" – ", 1)[0], value) for label, value in choices], value=selected), \
                dict((value, label) for label, value in choices).get(selected, "Kein Story-Rätsel mit Belohnung vorhanden.")
        def open_reward_staging(raw, selected, text):
            try:
                updated, identity = stage_story_reward(raw, selected, text)
                room, hotspot, _ = identity.split("|", 2)
                result = (updated, *native_selectors(updated, selected_room=room, selected_sequence=identity,
                                                      selected_hotspot=hotspot),
                          "Belohnungsregie geladen. Inventarbedingung und Übergabe bleiben erhalten.")
                return publish_condition(publish_action(result, 0), room)
            except ValueError as error:
                raise gr.Error(str(error)) from error
        native_state.change(reward_staging_context, [native_state, native_reward_stage],
                            [native_reward_stage, native_reward_stage_info], show_progress="hidden",
                            trigger_mode="always_last", concurrency_id="native-step-editor")
        native_reward_stage.input(lambda raw, selected: reward_staging_context(raw, selected)[1],
                                  [native_state, native_reward_stage], native_reward_stage_info,
                                  show_progress="hidden", concurrency_id="native-step-editor")
        native_reward_stage_start.click(open_reward_staging, [native_state, native_reward_stage, native_reward_stage_line],
                                        native_finale_outputs, concurrency_id="native-step-editor", concurrency_limit=1)
        native_finale_promote.click(promote_finale,[native_state],native_finale_outputs,
                                    concurrency_id="native-step-editor",concurrency_limit=1)
        native_finale_reset.click(reset_finale,[state,native_state],native_finale_outputs,
                                  concurrency_id="native-step-editor",concurrency_limit=1)
        native_add.click(add_with_use_source,
                         [native_movement_draft, native_state, native_room, native_hotspot, native_verb,
                          native_kind, native_actor, native_animation, native_target, native_amount,
                          native_move_x, native_move_y, native_face_direction, native_subtitle,
                          native_condition_object, native_condition_box, native_point_x, native_point_y,
                           native_condition_state, native_condition_rhs, native_condition_operator, native_condition_members,
                           native_use_source, native_cue_target, *notice_inputs],
                         list(dict.fromkeys([*action_outputs, *condition_outputs])),
                         concurrency_id="native-step-editor", concurrency_limit=1)
        native_add_selected.click(lambda *args: publish_action(
            movement_guarded_edit(append_selected_sequence_step, *args)),
                                  [native_movement_draft, native_state, native_sequence, native_kind, native_actor,
                                   native_animation, native_target, native_amount, native_move_x,
                                   native_move_y, native_face_direction, native_subtitle, native_cue_target, *notice_inputs],
                                  action_outputs, concurrency_id="native-step-editor", concurrency_limit=1)
        def native_replace_step(draft, raw, identity, number, loaded, *args):
            if (not raw or not identity or number is None
                    or native_step_context(raw, identity, number) != loaded):
                raise gr.Error("Bitte den ausgewählten Aktionsschritt abwarten.")
            return publish_action(movement_guarded_edit(
                replace_sequence_step, draft, raw, identity, number, *args), int(number))

        native_replace.click(native_replace_step,
                             [native_movement_draft, native_state, native_sequence, native_step, native_step_loaded,
                              native_kind, native_actor, native_animation, native_target,
                              native_amount, native_move_x, native_move_y, native_face_direction,
                              native_subtitle, native_cue_target, *notice_inputs],
                             action_outputs, concurrency_id="native-step-editor", concurrency_limit=1)
        for button, operation in ((native_up, "Nach oben"), (native_down, "Nach unten"),
                                  (native_remove, "Entfernen")):
            button.click(lambda raw, identity, step, op=operation: publish_action(
                native_edit(modify_sequence_step, raw, identity, step, op), 0),
                [native_state, native_sequence, native_step], action_outputs,
                concurrency_id="native-step-editor", concurrency_limit=1)
        native_json_button.click(native_download, [native_state, native_linked, state], [native_json_download])
        native_game_button.click(native_game, [native_state, scummc_path, native_linked, state,
                                               native_translation_file, native_write_room_names, native_export_dependencies,
                                               native_export_linker_bundle, language_expansion], [native_game_download])
        from .scumm_native_inspection import inspection_value_choices

        def native_inspection_values(raw, identity, primary):
            from .scumm_project import game_variable_names
            document = parse_document(raw) if raw else None
            choices = inspection_value_choices(document, identity) if document else ()
            # Late updates from room/sequence refreshes must not overwrite
            # the author's selection. The build revalidates it against the
            # current interaction and project before compiling.
            return (gr.update(choices=list(choices)),
                    gr.update(choices=[pair for pair in choices if pair[1] != primary]),
                    gr.update(choices=list(game_variable_names(document)) if document else []))

        gr.on([native_state.change, native_sequence.change, native_inspection_value.input], native_inspection_values,
              [native_state, native_sequence, native_inspection_value],
              [native_inspection_value, native_inspection_extra, native_boot_variable],
              queue=False, show_progress="hidden")
        native_boot_variable.change(lambda name: gr.update(visible=bool(name)),
                                    [native_boot_variable], [native_boot_number],
                                    queue=False, show_progress="hidden")
        from .scumm_recipe_inspection import recipe_choices
        native_state.change(
            lambda raw: gr.update(choices=recipe_choices(parse_document(raw)) if raw else []),
            [native_state], [native_inspection_recipe], queue=False, show_progress="hidden")
        native_inspection_recipe.change(
            lambda recipe: (gr.update(visible=not recipe), gr.update(visible=not recipe)),
            [native_inspection_recipe], [native_inspection_value, native_inspection_extra],
            queue=False, show_progress="hidden")
        native_inspection_build.click(native_inspection_game,
                                      [native_state, scummc_path, native_linked, state,
                                       native_translation_file, native_sequence, native_inspection_value,
                                       native_inspection_extra, native_boot_variable, native_boot_number,
                                       native_inspection_pause, native_inspection_recipe, language_expansion],
                                      [native_inspection_download, native_inspection_point, native_inspection_result])
        native_inspection_log.change(native_inspection_read, [native_inspection_log, native_inspection_point],
                                    [native_inspection_result])
        studio_file_outputs = [state, pending, *refreshed, report,
                               native_state, native_linked, *native_outputs, native_report,
                               native_dialogue_template_select, *scal_form_outputs, native_translation_file, language_expansion,
                               language_expansion_owner,
                               *native_use_form, native_use_consumptions, *condition_outputs, *pointer_outputs,
                               *camera_fields, *language_editor_outputs, *shared_artwork_outputs]

        def studio_load_with_room_forms(path, slot):
            result = studio_load(path)
            raw = result[studio_file_outputs.index(native_state)]
            room = result[studio_file_outputs.index(native_room)]["value"]
            index = studio_file_outputs.index(native_scal_s1)
            scal = native_scal_fields(raw, room, slot, None)
            identity = result[studio_file_outputs.index(native_sequence)]["value"]
            # The selected variant and its condition should arrive in one
            # response. Do not rely on an asynchronous room refresh on open.
            condition = native_condition_update(raw, identity, room, None, None)
            opened = (*result[:index], *scal, *result[index + 1:])
            catalog_path = opened[studio_file_outputs.index(native_translation_file)]["value"]
            draft = opened[studio_file_outputs.index(language_expansion)]
            origin = opened[studio_file_outputs.index(language_expansion_owner)]
            return (*opened, *condition, *pointer_fields(raw), *native_camera_fields(raw, room),
                    *load_language_editor(opened[0], raw, catalog_path, draft, origin), *reset_shared_artwork())

        walkbox_history.reset_on_load(studio_file.change, studio_load_with_room_forms,
                                      [studio_file, native_scal_slot], studio_file_outputs, native_state)
        studio_save_button.click(studio_download,
                                 [state, native_state, native_translation_file, language_expansion, language_expansion_owner],
                                 [studio_download_file], concurrency_id="language-editor", concurrency_limit=1)
    return app


def main() -> None:
    from starlette.middleware import Middleware
    from .studio_gradio_status_compat import GradioLoadingStateCompatibility

    codespaces = os.environ.get("CODESPACES", "").lower() == "true"
    make_app().launch(server_name="0.0.0.0" if codespaces else "127.0.0.1",
                      server_port=7860, share=False, inbrowser=not codespaces,
                      app_kwargs={"middleware": [Middleware(GradioLoadingStateCompatibility)]},
                      head=_SPEAKING_DRAFT_UNLOAD_GUARD,
                      css=("#native-dialogue-session-unsaved, "
                           "#native-dialogue-saved-sequence {display:none !important;}"
                           "#object-visibility-save, #native-layer-add {min-height:44px;}"
                           "#native-condition-box input[role=combobox], #native-inspection-value input[role=combobox] {min-height:24px;}"))


if __name__ == "__main__":
    main()
