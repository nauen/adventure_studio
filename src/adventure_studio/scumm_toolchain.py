"""External ScummC adapter for a validated, story-derived GameDocument.

Only resource names from the validated project are used; no project-defined
shell commands, arbitrary scripts or user-supplied compiler flags are accepted.
The upstream GPL demo bootstrap remains external and research-only.
"""

from __future__ import annotations

import os
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable

from .scumm_bootstrap import (inject_inventory_declarations, inject_inventory_objects, inject_direct_dialogue_input,
                             install_named_music_resources, named_music_bootstrap_assets,
                              inject_actor_bindings, inject_actor_room_animations, inject_actor_room_zclip,
                              inject_actor_initial_flags, inject_actor_count_rules, inject_actor_input_rules,
                              inject_actor_animation_triggers, inject_actor_talk_bindings,
                              inject_interaction_sequences, inject_authored_scene_control_hooks,
                              inject_language_keys, inject_language_room_probe, inject_multilingual_charset,
                              inject_screen_language_verbs, retarget_upstream_bootstrap)
from .scumm_font_probe import verify_char_resource
from .scumm_array_capacity import array_link_options
from .scumm_inventory_capacity import inventory_link_options
from .scumm_room_notice import RoomNoticeStep
from .scumm_verb_presentation import VerbPresentationStep, inject_classic_verb_availability, inject_cursor_action_cycle
from .scumm_action_room_image import RoomActionImageStep
from .scumm_project import (VoiceLineStep, actor_palette_export_sequences, parse_document,
                            game_variable_names, game_variable_symbol, puzzle_flag_label, puzzle_flag_names, puzzle_flag_symbol)


def _voice_charset(document, resources: Path, upstream: Path,
                   story_catalog=None):
    """Build a native CHAR only when authored subtitles need extended glyphs."""
    from .localization import (LanguageCatalog, LocalizedLine, canonical_catalog_json,
                               charset_plan)

    lines = [step for sequence in document.interaction_sequences
             for step in sequence.steps if isinstance(step, VoiceLineStep)]
    dialogue_cues = document.dialogue_voice_cues
    has_variants = any(step.variants for step in lines) or any(cue.variants for cue in dialogue_cues)
    texts = [value for step in lines
             for value in (step.text, *(item.text for item in step.variants))]
    texts += [cue.source_text for cue in dialogue_cues]
    from .scumm_project import RenameActorStep
    from .scumm_cue_condition import walk_cue_actions
    from .scumm_live_caption import SetCaptionValueStep

    screen_text = []
    action_groups = [*(sequence.steps for sequence in document.interaction_sequences),
                     *(cue.steps for cue in document.room_cues)]
    for steps in action_groups:
        for step in walk_cue_actions(steps):
            if isinstance(step, RoomNoticeStep):
                screen_text.extend(step.text_literals())
            elif isinstance(step, SetCaptionValueStep):
                screen_text.append(step.text)
            elif isinstance(step, RenameActorStep):
                screen_text.append(step.name)
            elif isinstance(step, VerbPresentationStep) and step.label:
                screen_text.append(step.label)
    notice_glyphs = sorted({char for value in screen_text for char in value if ord(char) > 126})
    texts.extend(notice_glyphs)
    if not has_variants and not any(ord(char) > 126 for text in texts for char in text):
        return None
    languages = (story_catalog.languages if story_catalog is not None else
                 tuple(sorted({document.default_voice_language,
                               *(variant.language for line in lines for variant in line.variants),
                               *(language for cue in dialogue_cues for language, _sound in cue.variants)})))
    if story_catalog is not None:
        if (lines or dialogue_cues) and story_catalog.source_language != document.default_voice_language:
            raise ValueError("Story source language differs from default voice language")
        unknown = sorted(({variant.language for line in lines for variant in line.variants}
                          | {language for cue in dialogue_cues for language, _sound in cue.variants})
                         - set(languages))
        if unknown:
            raise ValueError(f"Voice languages absent from story translation package: {unknown}")
    catalog_lines = []
    for index, step in enumerate(lines):
        variants = {item.language: item.text for item in step.variants}
        catalog_lines.append(LocalizedLine(f"voice_{index:04d}",
                          tuple((language, variants.get(language, step.text))
                                for language in languages)))
    for index, cue in enumerate(dialogue_cues):
        catalog_lines.append(LocalizedLine(f"dialogue_voice_{index:04d}",
                          tuple((language, cue.source_text) for language in languages)))
    if notice_glyphs:
        catalog_lines.append(LocalizedLine("room_notice_glyphs",
                                           tuple((language, "".join(notice_glyphs)) for language in languages)))
    source_language = story_catalog.source_language if story_catalog else document.default_voice_language
    catalog = LanguageCatalog(source_language, languages,
                              (*story_catalog.lines, *catalog_lines) if story_catalog is not None
                              else tuple(catalog_lines))
    plan = charset_plan(catalog)
    if story_catalog is None and (resources / "multilingual-font.char").exists():
        raise ValueError("Voice subtitle charset conflicts with existing language package")
    from .scumm_language_package import build_language_package

    font_name = os.environ.get("ADVENTURE_STUDIO_LATIN_FONT")
    fonts = ([Path(font_name)] if font_name else [
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/dejavu/DejaVuSans.ttf")])
    latin = next((path for path in fonts if path.is_file()), None)
    if latin is None:
        raise ValueError("Extended voice subtitles need DejaVuSans.ttf or ADVENTURE_STUDIO_LATIN_FONT")
    build_language_package(canonical_catalog_json(catalog), latin, latin,
                           _tool(upstream, "char"), resources)
    return plan


def _tool(upstream: Path, name: str) -> Path:
    preferred = upstream / name
    if preferred.is_file() and os.access(preferred, os.X_OK):
        return preferred.resolve()
    candidates = sorted(p for p in upstream.rglob(name) if p.is_file() and os.access(p, os.X_OK))
    if not candidates:
        raise ValueError(f"Missing ScummC executable: {name}")
    return candidates[0].resolve()


def dialogue_animation_bindings(document, room) -> tuple[tuple[str, str, int, int | None, int, int, int | None, int], ...]:
    """Resolve validated line cues to native actor symbols and costume indices."""
    actors_by_id = {actor.id: actor for actor in document.actors}
    costumes_by_name = {costume.name: costume for costume in document.costumes}
    bindings = {line: actor for rule in room.talk_rules for line, actor in rule.actor_lines}
    for hotspot in room.hotspots:
        bindings.update((f"room.{room.name.lower()}.object.{hotspot.id.lower()}.talk.{index}", actor)
                        for index, actor in enumerate(hotspot.talk_actor_lines))
    result = []
    for cue in document.dialogue_animation_cues:
        if cue.line_id not in bindings:
            continue
        actor_id = bindings[cue.line_id]
        costume = costumes_by_name[actors_by_id[actor_id].costume]
        animation = next(item for item in costume.animations if item.name == cue.animation)
        stand = next((item for item in costume.animations if item.name == "stand"), None)
        ending = next((item for item in costume.animations
                       if item.name == cue.ending_animation), None)
        result.append((cue.line_id, actor_id, animation.index,
                       stand.index if cue.reset_to_stand else None,
                       cue.start_delay_ticks, cue.minimum_animation_ticks,
                       ending.index if ending else None, cue.ending_animation_ticks))
    return tuple(result)


def _stage_assigned_charset(assignment, resources: Path, road: Path, catalog) -> None:
    from .localization import CharsetPlan, charset_plan
    from .studio_native_charset_assignment import verify_custom_charset_for_export

    plan = charset_plan(catalog) if catalog is not None else CharsetPlan(())
    native = verify_custom_charset_for_export(assignment, plan)
    manifest_path = resources / "language-package.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else None
    (resources / "multilingual-font.char").write_bytes(native)
    (road / "multilingual-font.char").write_bytes(native)
    if manifest is not None:
        manifest["char_sha256"] = hashlib.sha256(native).hexdigest()
        manifest_path.write_text(json.dumps(manifest, sort_keys=True, ensure_ascii=True) + "\n",
                                 encoding="utf-8")


def _runtime_costumes(document):
    """Costume resources whose IDs are referenced outside the bootstrap room."""
    from .scumm_actor_movement_animation import ActorMovementAnimationStep
    from .scumm_project import ActorCostumeStep, CostumePreloadStep, CostumeProtectionStep, CostumeEvictionHintStep
    from .scumm_native_predicates import ActorCostumePredicate, ActorCurrentAnimationPredicate
    runtime_costumes = {step.costume for sequence in document.interaction_sequences
                        for step in sequence.steps
                        if isinstance(step, (ActorCostumeStep, CostumePreloadStep, CostumeProtectionStep,
                                             CostumeEvictionHintStep))}
    runtime_costumes.update(sequence.condition_native.costume
                            for sequence in document.interaction_sequences
                            if isinstance(sequence.condition_native, (ActorCostumePredicate, ActorCurrentAnimationPredicate)))
    actors = {actor.id: actor.costume for actor in document.actors}
    runtime_costumes.update(actors[step.actor_id] for sequence in document.interaction_sequences
                            for step in sequence.steps if isinstance(step, ActorMovementAnimationStep))
    return runtime_costumes


def floating_prop_link_options(document):
    """Allocate local slots for authored first loads, including the native cursor."""
    from .scumm_project import MoveObjectStep
    from .scumm_cursor import cursor_for_export

    in_room = {}
    for sequence in document.interaction_sequences:
        for step in sequence.steps:
            if isinstance(step, MoveObjectStep) and "::" in step.hotspot_id:
                in_room.setdefault(sequence.room, set()).add(step.hotspot_id)
    if not in_room:
        return []
    # Slot 0 is reserved; a loaded cursor can occupy another slot.
    reserved = 1 + (cursor_for_export(document) is not None)
    floating = max(map(len, in_room.values())) + reserved
    # limit: native: ScummVM 2.8.1 saveload.cpp:1113 saves fl_object_index as one byte.
    if floating > 256:
        raise ValueError("Zu viele verschiedene gleichzeitig ladbare Requisiten in einem Raum: "
                         "der native Spielstand kann höchstens 255 Ressourcenplätze adressieren.")
    local = max(len(room.hotspots) + len(in_room.get(room.name, ())) + reserved
                for room in document.rooms)
    # Keep pinned ScummC defaults unless the project's resource table must grow.
    return (["-max-local", str(local)] if local > 200 else []) + (
            ["-max-flobj", str(floating)] if floating > 20 else [])


def compile_story_game(build_directory: Path, upstream: Path, output: Path,
                       runner: Callable = subprocess.run,
                       language_room_probe: bool = False,
                       localize_story: bool = False,
                       graphical_language_buttons: bool = False,
                       screen_language_gui: bool = False,
                       stock_fonts_probe: bool = False, *, native_inspection=None, native_boot_value=None,
                       write_room_names: bool = False, write_dependency_report: bool = False,
                       write_linker_bundle: bool = False) -> Path:
    """Compile and link all validated rooms; return a loadable research fixture."""
    document = parse_document((build_directory / "project.json").read_text(encoding="utf-8"))
    from .scumm_native_predicates import GEOMETRIC_WALKBOX
    compiler = _tool(upstream, "scc")
    if any((predicate := seq.condition_native) is not None
           and predicate.kind == GEOMETRIC_WALKBOX for seq in document.interaction_sequences):
        from .scumm_walkbox_compiler_profile import verify_geometric_walkbox_compiler
        verify_geometric_walkbox_compiler(compiler, runner)
    from .scumm_classic_voice_link import project_classic_voice_plan, validate_classic_sou
    classic_voices = project_classic_voice_plan(document)
    resources = build_directory / "resources"
    icon_ids = tuple(sorted(h.id for room in document.rooms for h in room.hotspots if h.pickup))
    manifest = (resources / "inventory-ids.txt").read_text(encoding="ascii").strip()
    if manifest != ",".join(icon_ids):
        raise ValueError("Inventory manifest does not match validated project")
    if document.music_assets or document.sound_assets:
        soun_compiler = _tool(upstream, "soun")
        for asset in document.music_assets:
            target = resources / f"{asset.id}.soun"
            target.unlink(missing_ok=True)
            runner([str(soun_compiler), "-gmd", str(resources / f"{asset.id}.mid"),
                    "-o", str(target)], check=True)
            if not target.is_file() or target.stat().st_size == 0:
                raise RuntimeError(f"ScummC did not produce native sound: {asset.id}")
        for asset in document.sound_assets:
            target = resources / f"{asset.id}.soun"
            target.unlink(missing_ok=True)
            runner([str(soun_compiler), "-voc", str(resources / f"{asset.id}.voc"),
                    "-o", str(target)], check=True)
            if not target.is_file() or target.stat().st_size == 0:
                raise RuntimeError(f"ScummC did not produce native VOC sound: {asset.id}")
    if document.device_sound_assets:
        from .scumm_native_soun import scummvm_sound_resource
        for asset in document.device_sound_assets:
            (resources / f"{asset.id}.soun").write_bytes(scummvm_sound_resource(asset.soun))
    voice_variants = (any(isinstance(step, VoiceLineStep) and step.variants
                          for sequence in document.interaction_sequences for step in sequence.steps)
                      or any(cue.variants for cue in document.dialogue_voice_cues))
    for room in document.rooms:
        for suffix in (".scc", ".bmp"):
            if not (resources / f"{room.name}{suffix}").is_file():
                raise ValueError(f"Missing room resource: {room.name}{suffix}")
        if room.music_id is not None and not (resources / f"{room.music_id}.soun").is_file():
            raise ValueError(f"Missing music resource: {room.music_id}.soun")
    road = upstream / "examples" / "road"
    original = (road / "common.scc").read_text(encoding="utf-8")
    header = (road / "common.sch").read_text(encoding="utf-8")
    start = document.rooms[0].name
    from .scumm_bootstrap import (inject_game_start_cues, inject_gameplay_controls, inject_inventory_cues,
                                  inject_playfield_verb_redraw, inject_save_load_cues, inject_scene_boundary_cues,
                                  inject_starting_inventory)
    from .scumm_project import GameplayControlStep, RemovePlacedPropStep, RenameObjectStep, RoomCueStep, global_cue_symbol, room_cue_inputs, room_cue_temporaries
    bootstrap = retarget_upstream_bootstrap(original, start)
    from .scumm_room_routes import install_room_routes, retain_room_route_actors, room_route_aliases
    shared_aliases = room_route_aliases(document.shared_room_routes)
    bootstrap, header = install_room_routes(bootstrap, header, start, document.shared_room_routes, shared_aliases)
    from .scumm_room_membership import ROOM_OBJECT_MEMBERSHIP_KIND, install_room_object_membership
    if any(getattr(sequence.condition_native, "kind", None) == ROOM_OBJECT_MEMBERSHIP_KIND
           or any(isinstance(step, RemovePlacedPropStep) for step in sequence.steps)
           for sequence in document.interaction_sequences):
        bootstrap, header = install_room_object_membership(bootstrap, header)
    from .studio_screen_overlay import ScreenOverlayStep
    def has_fullscreen_shot(scene):
        return any(isinstance(step, ScreenOverlayStep) and step.is_fullscreen
                   for step in scene.steps)

    if any(scene.skippable and (scene.block_input or scene.hide_cursor or scene.pause_background
                                or scene.playfield_bounds is not None or has_fullscreen_shot(scene))
           for scene in document.interaction_sequences):
        bootstrap = inject_authored_scene_control_hooks(bootstrap)
    if any(scene.playfield_bounds is not None or has_fullscreen_shot(scene)
           for scene in document.interaction_sequences):
        bootstrap, header = inject_playfield_verb_redraw(bootstrap, header)
    from .scumm_state_lists import inject_state_lists
    bootstrap, header = inject_state_lists(bootstrap, header, start, document.state_lists)
    from .scumm_state_grid import inject_state_grids
    bootstrap, header = inject_state_grids(bootstrap, header, start, document.state_grids)
    runtime_costumes = _runtime_costumes(document)
    bootstrap, header = inject_actor_bindings(
        bootstrap, header, document.actors, document.costumes,
        tuple(room.name for room in document.rooms), document.ego_costume,
        tuple(room.name for room in document.rooms if not room.walkboxes),
        runtime_costumes=runtime_costumes, room_cues=document.room_cues)
    header = inject_actor_initial_flags(header, document.actors)
    arrival_rooms = {h.exit_destination for room in document.rooms for h in room.hotspots
                     if h.arrival_position is not None}
    if arrival_rooms:
        if any(name in header or name in bootstrap for name in ("ASArrivalX", "ASArrivalY")):
            raise ValueError("Native arrival variable conflicts with bootstrap")
        header += "\nint ASArrivalX;\nint ASArrivalY;\n"
    from .scumm_assets import passage_symbol, tracked_passages
    traversed_passages = tracked_passages(document.rooms)
    for reference in sorted(traversed_passages):
        symbol = passage_symbol(reference)
        if symbol in header or symbol in bootstrap:
            raise ValueError(f"Native passage symbol conflicts with bootstrap: {symbol}")
        header += f"\nint {symbol};\n"
    from .scumm_live_caption import caption_value_names, caption_variable_symbol
    for name in caption_value_names(document):
        symbol = caption_variable_symbol(name)
        if symbol in header or symbol in bootstrap:
            raise ValueError(f"Nativer Textwert kollidiert mit einem bestehenden Symbol: {name}")
        header += f"\nchar* {symbol};\n"
    from .scumm_notice_name_bindings import NoticeNameBindings, notice_name_slots
    name_slots = notice_name_slots(document)
    for symbol in name_slots:
        if symbol in header or symbol in bootstrap:
            raise ValueError(f"Nativer Meldungsoperand kollidiert: {symbol}")
        header += f"\nint {symbol};\n"
    for name in game_variable_names(document):
        symbol = game_variable_symbol(name)
        if symbol in header or symbol in bootstrap:
            raise ValueError(f"Native game variable symbol conflicts with bootstrap: {symbol}")
        header += f"\nint {symbol};\n"
    for name in puzzle_flag_names(document):
        symbol = puzzle_flag_symbol(name)
        if symbol in header or symbol in bootstrap:
            raise ValueError(f"Native Spielmarke kollidiert mit einem bestehenden Symbol: {puzzle_flag_label(name)}")
        header += f"\nbit {symbol};\n"
    from .scumm_glyph_code_copy import CopyGlyphCodeStep, GLYPH_CODE_SCRATCH
    if any(isinstance(step, CopyGlyphCodeStep)
           for sequence in document.interaction_sequences for step in sequence.steps):
        for symbol in GLYPH_CODE_SCRATCH:
            if symbol in header or symbol in bootstrap:
                raise ValueError(f"Native Zeichencode-Variable kollidiert: {symbol}")
            header += f"\nint {symbol};\n"
    bootstrap, header = inject_starting_inventory(
        bootstrap, header, start, document.starting_inventory, document.starting_inventory_owners)
    if native_boot_value is not None:
        from .scumm_native_inspection import diagnostic_boot_value, inject_diagnostic_boot_value
        variable, _ = diagnostic_boot_value(document, native_boot_value, native_inspection)
        bootstrap = inject_diagnostic_boot_value(bootstrap, start, variable)
    bootstrap = inject_game_start_cues(bootstrap, start, tuple(
        (global_cue_symbol(cue), tuple(game_variable_symbol(value) for value in room_cue_inputs(cue)),
         cue.native_start_flags)
        for cue in document.room_cues if cue.start_on_game))
    bootstrap, header = inject_inventory_cues(bootstrap, header, start, tuple(
        (global_cue_symbol(cue), tuple(game_variable_symbol(value) for value in room_cue_inputs(cue)),
         cue.native_start_flags)
        for cue in document.room_cues if cue.start_on_inventory_update), item_filters={
            global_cue_symbol(cue): (cue.inventory_update_item if "::" in cue.inventory_update_item
                                    else f"{cue.room}::{cue.inventory_update_item}")
            for cue in document.room_cues if cue.inventory_update_item is not None
        })
    from .scumm_assets import runtime_object_name_symbol
    bootstrap = inject_save_load_cues(bootstrap, *(
        tuple((global_cue_symbol(cue), tuple(game_variable_symbol(value) for value in room_cue_inputs(cue)),
               cue.native_start_flags)
              for cue in document.room_cues if cue.save_load_trigger == phase)
        for phase in ("before", "after")
    ))
    bootstrap = inject_scene_boundary_cues(bootstrap, *(
        tuple((global_cue_symbol(cue), tuple(game_variable_symbol(value) for value in room_cue_inputs(cue)),
               cue.native_start_flags)
              for cue in document.room_cues if cue.scene_boundary_trigger == phase)
        for phase in ("start", "end")
    ))
    renamed_objects: dict[str, dict[str, list[str]]] = {}
    for sequence in document.interaction_sequences:
        for step in sequence.steps:
            if isinstance(step, RenameObjectStep):
                names = renamed_objects.setdefault(sequence.room, {}).setdefault(step.hotspot_id, [])
                if step.name not in names:
                    names.append(step.name)
    for room_name, objects in renamed_objects.items():
        for hotspot in objects:
            symbol = runtime_object_name_symbol(room_name, hotspot)
            if symbol in header or symbol in bootstrap:
                raise ValueError(f"Native object name symbol conflicts with bootstrap: {symbol}")
            header += f"\nint {symbol};\n"
    used_costumes = {actor.costume for actor in document.actors} | runtime_costumes
    if document.ego_costume is not None:
        used_costumes.add(document.ego_costume)
    if used_costumes:
        cost_compiler = _tool(upstream, "cost")
        from .scumm_costume_sound import costume_uses_sound_marks
        if any(costume_uses_sound_marks(costume) for costume in document.costumes
               if costume.name in used_costumes):
            from .scumm_costume_sound_profile import verify_classic_costume_sound_compiler
            verify_classic_costume_sound_compiler(cost_compiler, runner)
        for costume_name in sorted(used_costumes):
            source = resources / f"{costume_name}.scost"
            target = resources / f"{costume_name}.cost"
            if not source.is_file():
                raise ValueError(f"Missing native costume source: {source.name}")
            target.unlink(missing_ok=True)
            runner([str(cost_compiler), "-o", str(target), "-I", str(resources),
                    str(source)], check=True)
            if not target.is_file() or not target.read_bytes().startswith(b"COST"):
                raise RuntimeError(f"ScummC did not produce native COST: {costume_name}")
            target_in_bootstrap = road / target.name
            if target_in_bootstrap.exists():
                raise ValueError(f"Actor costume conflicts with upstream fixture: {target.name}")
            shutil.copyfile(target, target_in_bootstrap)
    language_catalog = None
    custom_font = resources / "multilingual-font.char"
    if custom_font.exists():
        # Glyphs needed by the stock 7-bit UI and story text must be present.
        # This rejects truncated or malformed resources before the linker runs.
        verify_char_resource(custom_font, set(range(32, 127)))
        manifest_path = resources / "language-package.json"
        if manifest_path.exists():
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            catalog_file = resources / "language-catalog.json"
            if (not catalog_file.is_file()
                    or manifest.get("format_version") != 1
                    or manifest.get("char_sha256") != hashlib.sha256(custom_font.read_bytes()).hexdigest()
                    or manifest.get("catalog_sha256") != hashlib.sha256(catalog_file.read_bytes()).hexdigest()):
                raise ValueError("Language package checksum mismatch")
            from .localization import charset_plan, parse_catalog
            catalog = parse_catalog(catalog_file.read_text(encoding="utf-8"))
            plan = charset_plan(catalog)
            expected = {f"{code:02X}": chr(code) for code in range(32, 127)}
            expected.update({f"{code:02X}": glyph for glyph, code in plan.extra_glyphs})
            if manifest.get("languages") != list(catalog.languages) or manifest.get("glyph_map") != expected:
                raise ValueError("Language package glyph map mismatch")
            verify_char_resource(custom_font, {code for _, code in plan.extra_glyphs} | set(range(32, 127)))
            language_catalog = catalog
        if not stock_fonts_probe:
            bootstrap = inject_multilingual_charset(bootstrap)
        shutil.copyfile(custom_font, road / custom_font.name)
    if (graphical_language_buttons or screen_language_gui) and not localize_story:
        raise ValueError("Graphical language selectors require --localize-story")
    if graphical_language_buttons and screen_language_gui:
        raise ValueError("Choose one graphical language selector mode")
    if voice_variants and localize_story:
        if language_catalog is None:
            raise ValueError("Localized story and voice require a verified language package")
        from .story_localization import validate_story_catalog
        validate_story_catalog(document, language_catalog)
    voice_charset = _voice_charset(document, resources, upstream,
                                  language_catalog if localize_story else None)
    if voice_charset is not None and language_catalog is not None and localize_story:
        # The common CHAR must encode the union of story and voice glyphs.
        # The signed input package was verified above before replacement.
        from .localization import parse_catalog
        language_catalog = parse_catalog((resources / "language-catalog.json").read_text(encoding="utf-8"))
        shutil.copyfile(resources / "multilingual-font.char", road / "multilingual-font.char")
    elif voice_charset is not None and language_catalog is None:
        from .localization import parse_catalog
        language_catalog = parse_catalog((resources / "language-catalog.json").read_text(encoding="utf-8"))
        if not stock_fonts_probe:
            bootstrap = inject_multilingual_charset(bootstrap)
        shutil.copyfile(resources / "multilingual-font.char", road / "multilingual-font.char")
    if document.custom_charset is not None:
        if stock_fonts_probe:
            raise ValueError("Der Standard-Schrifttest darf keine zugewiesene Projektschrift ignorieren.")
        if not custom_font.exists():
            bootstrap = inject_multilingual_charset(bootstrap)
        _stage_assigned_charset(document.custom_charset, resources, road, language_catalog)
    from .scumm_charset_switch import TextCharsetStep, install_charset_switch
    charset_choices = {step.choice for seq in document.interaction_sequences
                       for step in seq.steps if isinstance(step, TextCharsetStep)}
    if charset_choices:
        alternate_filename = None
        if "alternate" in charset_choices:
            if document.alternate_charset is not None:
                from .localization import CharsetPlan, charset_plan
                from .studio_native_charset_assignment import verify_custom_charset_for_export
                plan = charset_plan(language_catalog) if language_catalog else CharsetPlan(())
                alternate_filename = "studio-alternate.char"
                (road / alternate_filename).write_bytes(
                    verify_custom_charset_for_export(document.alternate_charset, plan))
            else:
                from .localization import charset_plan
                if language_catalog is not None and charset_plan(language_catalog).extra_glyphs:
                    raise ValueError("Die mitgelieferte alternative Schrift enthält nicht alle Spielzeichen. "
                                     "Eine passende alternative Spielschrift zuweisen.")
                alternate_filename = "vera-small.char"
        bootstrap, header = install_charset_switch(bootstrap, header, alternate_filename=alternate_filename)
    from .scumm_localized_action_names import (
        LocalizedActionSlots, localized_action_names, refresh_action_labels_after_language_change,
    )
    action_labels = LocalizedActionSlots(
        localized_action_names(document.custom_verbs, language_catalog if localize_story else None),
        document.interaction_sequences,
    )
    notice_names = (NoticeNameBindings(document, language_catalog if localize_story else None)
                    if name_slots else None)
    from .scumm_recipe_inspection import PREFIX as RECIPE_INSPECTION_PREFIX, recipe_instrumentation
    recipe_probes = (recipe_instrumentation(document, native_inspection)
                     if native_inspection is not None
                     and native_inspection.interaction.startswith(RECIPE_INSPECTION_PREFIX) else {})
    bound_speakers = {}
    for actor in document.actors:
        if actor.talk_hotspot is not None:
            bound_speakers.setdefault(actor.room, {}).setdefault(actor.talk_hotspot, actor.id)
    if localize_story or document.dialogue_voice_cues or document.dialogue_animation_cues or renamed_objects or recipe_probes or bound_speakers:
        from .scumm_assets import (initial_object_class_symbols, inventory_use_sources, object_arrival_rooms,
                                   room_combination_bindings, scummc_room_source)
        sources = inventory_use_sources(document.rooms)
        native_arrivals = object_arrival_rooms(document.rooms)
        class_symbols = initial_object_class_symbols(document.rooms)
        for room in document.rooms:
            if not (localize_story or document.dialogue_voice_cues or document.dialogue_animation_cues
                    or room.name in renamed_objects or room.name in recipe_probes or room.name in bound_speakers):
                continue
            room_source = scummc_room_source(room, language_catalog if localize_story else None,
                                   graphical_language_buttons=graphical_language_buttons,
                                   dialogue_voice_cues=tuple(cue for cue in document.dialogue_voice_cues
                                                             if cue.line_id.startswith(f"room.{room.name.lower()}.")),
                                   dialogue_animation_cues=dialogue_animation_bindings(document, room),
                                   authored_arrival=room.name in arrival_rooms,
                                   object_arrival=room.name in native_arrivals,
                                   use_source_ids={item for owner, item in sources if owner == room.name},
                                   combination_bindings=room_combination_bindings(room.name, document.rooms),
                                   traversed_passages=traversed_passages,
                                   runtime_object_names=renamed_objects.get(room.name),
                                   initial_class_symbols=class_symbols,
                                   shared_route_aliases=shared_aliases,
                                   recipe_probe=recipe_probes.get(room.name),
                                   bound_dialogue_actors=bound_speakers.get(room.name),
                                   classic_presentation=document.classic_presentation)
            if graphical_language_buttons and action_labels.names:
                room_source = refresh_action_labels_after_language_change(room_source, qualified=True)
            (resources / f"{room.name}.scc").write_text(room_source, encoding="utf-8")
    if localize_story:
        if language_catalog is None:
            raise ValueError("Localized story export requires a verified language package")
        from .story_localization import validate_story_catalog
        from .scumm_assets import scummc_room_source
        if graphical_language_buttons:
            from .scumm_language_buttons import write_button_sprites
        # Voice lines were added only after validating the original story
        # catalogue. The native room-localization compiler consumes its story IDs.
        if voice_charset is None:
            validate_story_catalog(document, language_catalog)
        if graphical_language_buttons:
            for room in document.rooms:
                write_button_sprites(room, language_catalog, resources)
    if language_room_probe and (language_catalog is None or len(document.rooms) < 2):
        raise ValueError("Room language probe needs a language package and two rooms")
    if language_catalog is not None:
        bootstrap, header = inject_language_keys(bootstrap, header, language_catalog)
        if language_room_probe:
            bootstrap = inject_language_room_probe(bootstrap, document.rooms[1].name,
                                                   language_catalog)
        if screen_language_gui or (voice_variants and not graphical_language_buttons):
            bootstrap, header = inject_screen_language_verbs(bootstrap, header,
                                                             language_catalog)
    if action_labels.names:
        bootstrap, header = action_labels.install(bootstrap, header)
    track_verb_availability = bool(document.cursor_action_order) or any(isinstance(step, RoomActionImageStep)
                                  or isinstance(step, VerbPresentationStep) and step.availability is not None
                                  for sequence in document.interaction_sequences for step in sequence.steps)
    if track_verb_availability:
        bootstrap, header = inject_classic_verb_availability(bootstrap, header)
    from .scumm_verb_presentation import (install_classic_action_labels, install_verb_graphics,
                                          install_verb_icon_objects, verb_icon_object)
    bootstrap = install_classic_action_labels(bootstrap, document.classic_action_labels)
    verb_icons = {binding.verb: binding.item_id for binding in document.verb_icons}
    bootstrap, header = install_verb_graphics(
        bootstrap, header, {verb: verb_icon_object(item_id) for verb, item_id in verb_icons.items()})
    bootstrap, header = install_verb_icon_objects(bootstrap, header, verb_icons)
    from .scumm_custom_verbs import ActionBarPositionStep, ActionBarSlotStep, install_custom_verbs
    from .scumm_verb_text_layout import TextLayoutSlots
    text_slots = TextLayoutSlots.for_project(document.custom_verbs, document.interaction_sequences)
    action_bar_verbs = {step.verb for sequence in document.interaction_sequences
                        for step in sequence.steps if isinstance(step, ActionBarSlotStep)}
    position_verbs = {step.verb for sequence in document.interaction_sequences
                      for step in sequence.steps if isinstance(step, ActionBarPositionStep)}
    bootstrap = inject_cursor_action_cycle(bootstrap, document.cursor_action_order,
                                          tuple(verb.id for verb in document.custom_verbs))
    bootstrap, header = install_custom_verbs(bootstrap, header, document.custom_verbs,
                                             byte_for=voice_charset.byte_for if voice_charset else None,
                                             track_availability=track_verb_availability,
                                             action_bar_verbs=action_bar_verbs, position_verbs=position_verbs,
                                             text_slots=text_slots,
                                             action_labels=action_labels)
    from .scumm_project import OBJECT_FALLBACK_VERB
    object_fallback = any(item.verb == OBJECT_FALLBACK_VERB for item in document.interaction_sequences)
    if object_fallback:
        from .scumm_bootstrap import inject_object_fallback
        bootstrap, header = inject_object_fallback(bootstrap, header)
    from .scumm_bootstrap import inject_unhandled_action_cues
    feedback, feedback_by_verb = [], []
    for cue in document.room_cues:
        if cue.start_on_unhandled_action:
            action = (global_cue_symbol(cue), tuple(game_variable_symbol(value) for value in room_cue_inputs(cue)),
                      cue.native_start_flags)
            if cue.unhandled_action_verb is None:
                feedback.append(action)
            else:
                feedback_by_verb.append((cue.unhandled_action_verb, *action))
    bootstrap = inject_unhandled_action_cues(bootstrap, feedback, filtered_cues=feedback_by_verb)
    if any(item.fallback_when_unmatched for item in document.interaction_sequences):
        from .scumm_bootstrap import inject_guarded_verb_fallback
        bootstrap, header = inject_guarded_verb_fallback(bootstrap, header, object_fallback=object_fallback)
    from .scumm_cursor import RestoreProjectCursorStep, cursor_for_export, install_cursor_appearance, install_cursor_restore
    cursor = cursor_for_export(document)
    if cursor is not None:
        from .scumm_assets import _indexed_bmp
        w, h, pixels = cursor.padded()
        palette = document.rooms[0].palette
        bmp_palette = palette + ((0, 0, 0),) * (256 - len(palette))
        (road / "cursor.bmp").write_bytes(_indexed_bmp(w, h, pixels, bmp_palette))
        bootstrap = install_cursor_appearance(bootstrap, cursor)
        if any(isinstance(step, RestoreProjectCursorStep)
               for sequence in document.interaction_sequences for step in sequence.steps):
            bootstrap, header = install_cursor_restore(bootstrap, header, cursor)
    from .scumm_cue_condition import walk_cue_actions
    from .scumm_named_calculation import CalculateWithNamedFormula, install_named_calculations
    used_formulas = {step.calculation_id for scene in document.interaction_sequences
                     for step in walk_cue_actions(scene.steps) if isinstance(step, CalculateWithNamedFormula)}
    bootstrap, header = install_named_calculations(
        bootstrap, header, tuple(item for item in document.named_calculations if item.id in used_formulas))
    controls = tuple(step for steps in
                     (*(scene.steps for scene in document.interaction_sequences),
                      *(walk_cue_actions((*cue.steps, *cue.on_cancel)) for cue in document.room_cues))
                     for step in steps if isinstance(step, GameplayControlStep))
    absolute_controls = any(step.operation.startswith("hard_") for step in controls)
    if controls:
        bootstrap, header = inject_gameplay_controls(bootstrap, header, absolute=absolute_controls)
    named_tracks = named_music_bootstrap_assets(document.interaction_sequences, document.rooms)
    from .scumm_costume_sound import actor_costume_sound_symbol
    figure_sounds = {actor_costume_sound_symbol(binding.sound_id): binding.sound_id
                    for actor in document.actors for binding in actor.costume_sounds}
    named_sounds = {**named_tracks, **figure_sounds}
    for symbol, music_id in named_sounds.items():
        # The bootstrap compiles with -R road; room resources compile with -R resources.
        target = road / f"{symbol}.soun"
        if target.exists():
            raise ValueError(f"Native Musikressource kollidiert mit der ScummC-Vorlage: {symbol}")
        shutil.copyfile(resources / f"{music_id}.soun", target)
    bootstrap = install_named_music_resources(bootstrap, named_sounds)
    from .scumm_player_switch import SwitchPlayerStep, switchable_inventory, preserve_switch_arrival
    switchable = any(isinstance(step, SwitchPlayerStep) for sequence in document.interaction_sequences
                     for step in sequence.steps)
    bootstrap = inject_direct_dialogue_input(bootstrap, document.rooms)
    bootstrap = inject_inventory_objects(bootstrap, icon_ids, layout=document.inventory_layout)
    if switchable:
        bootstrap, header = switchable_inventory(bootstrap, header)
    (resources / "bootstrap.scc").write_text(bootstrap, encoding="utf-8")
    global_cues = [cue for cue in document.room_cues if cue.scope == "game"]
    for room_name in sorted({cue.room for cue in global_cues}):
        if f"room {room_name};" not in header:
            header += f"\nroom {room_name};\n"
    for cue in global_cues:
        header += f"script {global_cue_symbol(cue)};\n"
    sequences = actor_palette_export_sequences(document)
    inspection = None
    if native_inspection is not None:
        from .scumm_native_inspection import (INSPECTION_SCRATCH, bind_inspection_point,
                                              declare_inspection_rooms, inspection_points)
        if not recipe_probes:
            inspection = bind_inspection_point(document, sequences, native_inspection)
        if any(point.uses_scratch for point in inspection_points(native_inspection)):
            # Only the separate test export carries this measurement slot.
            if INSPECTION_SCRATCH in header or INSPECTION_SCRATCH in bootstrap:
                raise ValueError("Nativer Messwert kollidiert mit der Spielvorlage.")
            header += f"\nint {INSPECTION_SCRATCH};\n"
    (resources / "common.sch").write_text(inject_inventory_declarations(header, icon_ids), encoding="utf-8")
    for name in icon_ids:
        icon = resources / f"Inv_{name}.bmp"
        if not icon.is_file():
            raise ValueError(f"Missing inventory icon: {name}")
        shutil.copyfile(icon, road / icon.name)

    for item_id in sorted(set(verb_icons.values())):
        for disabled in (False, True):
            name = verb_icon_object(item_id, disabled=disabled) + ".bmp"
            shutil.copyfile(resources / name, road / name)

    linker = _tool(upstream, "sld")
    include_args = ["-I", str(upstream / "include"), "-I", str(resources), "-I", str(road)]
    dependency_rows = []

    def collect_dependencies(scope, source, search):
        if write_dependency_report:
            from .scumm_build_dependencies import compiler_dependencies
            dependency_rows.append((scope, compiler_dependencies(compiler, source, search, resources,
                                                                 upstream, road, runner)))
    from .scumm_cursor import ObjectImageCursorStep, verify_compiled_object_cursors
    object_cursors = {}
    for sequence in sequences:
        for step in sequence.steps:
            if isinstance(step, ObjectImageCursorStep):
                owner, image = step.image(document.rooms, sequence.room, sequence.playfield_bounds)
                object_cursors.setdefault(owner, set()).add(image.id)
    objects = []
    overlays = {}
    from .scumm_screen_overlay import prepare_screen_overlays
    from .studio_screen_overlay import ScreenOverlayStep, overlay_indices
    from .scumm_music_queue import plan_queued_music
    music_markers, _ = plan_queued_music(sequences, document.music_assets)
    for room in document.rooms:
        for sequence in (item for item in sequences if item.room == room.name):
            for step in (item for item in sequence.steps if isinstance(item, ScreenOverlayStep)):
                key = room.name, step.symbol
                if key not in overlays:
                    overlays[key] = step.width, step.height, overlay_indices(step, room.palette, room.palette_cycles)
        if any(name == room.name for name, _ in overlays):
            from .scumm_assets import _indexed_bmp
            (resources / f"ASOverlay_{room.name}.bmp").write_bytes(
                _indexed_bmp(8, 8, bytes(64), room.palette)
            )
        room_source = resources / f"{room.name}.scc"
        raw_room = room_source.read_text(encoding="utf-8")
        if inspection is not None and inspection[0].room == room.name:
            raw_room = declare_inspection_rooms(raw_room, header, inspection)
        if switchable:
            raw_room = preserve_switch_arrival(raw_room)
        rendered = inject_actor_room_animations(
            raw_room, room.name,
            document.actors, document.costumes)
        rendered = inject_actor_room_zclip(rendered, room.name, document.actors)
        rendered = inject_actor_talk_bindings(rendered, room.name, document.actors, room)
        rendered = inject_actor_count_rules(rendered, room.name,
                                            document.animation_rules,
                                            document.actors, document.costumes, room)
        rendered = inject_actor_input_rules(rendered, room.name,
                                            document.animation_input_rules, room)
        rendered = inject_actor_animation_triggers(rendered, room.name,
                                                   document.animation_triggers,
                                                   document.actors, document.costumes)
        rendered = inject_interaction_sequences(rendered, room.name,
                                                sequences,
                                                document.actors, document.costumes, room,
                                                (*document.sound_assets, *document.device_sound_assets), voice_charset,
                                                document.default_voice_language, classic_voices,
                                                inventory_rooms=document.rooms,
                                                music_assets=document.music_assets,
                                                runtime_object_names=renamed_objects.get(room.name),
                                                room_cues=document.room_cues, state_lists=document.state_lists,
                                                state_grids=document.state_grids,
                                                absolute_controls=absolute_controls,
                                                graphic_verbs=verb_icons, music_markers=music_markers,
                                                shared_route_aliases=shared_aliases,
                                                project_verbs=document.custom_verbs, action_bar_verbs=action_bar_verbs,
                                                text_slots=text_slots, action_labels=action_labels,
                                                notice_names=notice_names,
                                                checkpoint_music_modes=document.checkpoint_music_modes,
                                                music_groups=document.music_groups,
                                                 **({"native_inspection": inspection}
                                                    if inspection is not None and inspection[0].room == room.name else {}))
        if shared_aliases:
            rendered = retain_room_route_actors(rendered, tuple(actor.id for actor in document.actors))
        room_source.write_text(rendered, encoding="utf-8")
        compiler_source = room_source
        if room.palette_cycles:
            from .scumm_room_cycles import cycle_free_compiler_source, install_room_cycles
            # Keep the canonical authoring source, but do not ask ScummC to
            # read cycle addresses after their compiler symbols are released.
            compiler_source = resources / f"{room.name}.compiler.scc"
            compiler_source.write_text(cycle_free_compiler_source(rendered, room.palette_cycles),
                                       encoding="utf-8")
        target = resources / f"{room.name}.roobj"
        target.unlink(missing_ok=True)
        runner([str(compiler), "-V", "6", *include_args, "-R", str(resources),
                "-o", str(target), str(compiler_source)], check=True)
        if not target.is_file() or target.stat().st_size == 0:
            raise RuntimeError(f"ScummC did not produce {target.name}")
        collect_dependencies(f"Raum {room.name}", compiler_source, resources)
        if room.authored_background:
            from .scumm_room_strip_export import fix_compiled_room_strips
            # The compiler's vertical strips can corrupt detailed original
            # paintings in the native v6 interpreter. Preserve their exact
            # authored indices by using the compatible horizontal codec.
            original = target.read_bytes()
            corrected = fix_compiled_room_strips(original, room.geometry.room_width,
                                                  room.geometry.room_height, bytes(room.pixels))
            if corrected != original:
                target.write_bytes(corrected)
                print(f"{room.name}: native vertical background strips encoded losslessly as horizontal strips", flush=True)
        from .scumm_cue_result import awaited_slot_count
        available_cues = {cue.id: cue for cue in document.room_cues
                          if cue.room == room.name or cue.scope == "game"}
        repeats = tuple((cue.scope, len(room_cue_inputs(cue)) + len(room_cue_temporaries(cue))
                         + awaited_slot_count(cue.steps, available_cues)
                         + int(any(isinstance(step, RoomCueStep) and step.operation == 'wait'
                                   for step in walk_cue_actions(cue.steps))),
                         None if cue.repeat_until_stopped else cue.repetitions,
                         cue.repeat_until_stopped and cue.handoff_to is not None)
                        for cue in document.room_cues if cue.room == room.name and cue.steps
                        and (cue.repeat_until_stopped or cue.repetitions > 1))
        if repeats:
            from .scumm_cue_repeat import verify_compiled_cue_repeats
            verify_compiled_cue_repeats(target.read_bytes(), repeats)
        if room.palette_cycles:
            target.write_bytes(install_room_cycles(target.read_bytes(), room.palette_cycles))
        if room.palette_sets:
            from .scumm_room_palette_sets import install_room_palette_sets
            target.write_bytes(install_room_palette_sets(target.read_bytes(), room.palette_sets))
        if room.name in object_cursors:
            verify_compiled_object_cursors(target.read_bytes(), room.name, object_cursors[room.name])
        objects.append(target)

    bootstrap_object = resources / "bootstrap.roobj"
    bootstrap_object.unlink(missing_ok=True)
    runner([str(compiler), "-V", "6", *include_args, "-R", str(road),
            "-o", str(bootstrap_object), str(resources / "bootstrap.scc")], check=True)
    if not bootstrap_object.is_file() or bootstrap_object.stat().st_size == 0:
        raise RuntimeError("ScummC did not compile the bootstrap")
    collect_dependencies("Spielstart", resources / "bootstrap.scc", road)

    if overlays:
        compiled = (*objects, bootstrap_object)
        originals = tuple(path.read_bytes() for path in compiled)
        updated = prepare_screen_overlays(originals, overlays)
        for path, before, after in zip(compiled, originals, updated):
            if after != before:
                path.write_bytes(after)

    # A previous successful build is not evidence that this linker call
    # produced both resources. Link into an empty sibling staging directory
    # and publish only after both new files and the goal manifest exist.
    # Preserve the previous game when compilation/linking is incomplete.
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".scumm-link-", dir=output.parent) as tmp:
        staged = Path(tmp).resolve()
        target = staged / "tentacle"
        name_options = ["-write-room-names"] if write_room_names else []
        link_options = ["-key", "0x69", *name_options, *floating_prop_link_options(document),
                        *inventory_link_options(document.rooms),
                        *array_link_options(bootstrap, document.interaction_sequences)]
        linked_objects = (bootstrap_object, *objects)
        runner([str(linker), "-o", str(target), *link_options, *map(str, linked_objects)],
               check=True, cwd=road)
        for suffix in (".000", ".001"):
            binary = target.with_suffix(suffix)
            if not binary.is_file() or binary.stat().st_size == 0:
                raise RuntimeError(f"Linker did not produce {binary.name}")
        if cursor is not None:
            from .scumm_cursor import validate_linked_cursor
            validate_linked_cursor(target.with_suffix(".001").read_bytes())
        sou = target.with_suffix(".sou")
        validate_classic_sou(sou.read_bytes() if sou.is_file() else None, classic_voices)
        from .scumm_link_bundle import LINK_BUNDLE_NAME, write_link_bundle
        if write_linker_bundle:
            outputs = [target.with_suffix(".000"), target.with_suffix(".001")]
            if classic_voices:
                outputs.append(sou)
            write_link_bundle(staged / LINK_BUNDLE_NAME, linker, link_options, linked_objects, outputs)
        shutil.copyfile(resources / "game-goal.json", staged / "game-goal.json")
        from .scumm_build_dependencies import DEPENDENCY_REPORT_NAME
        if dependency_rows:
            report = ["ScummC v6 – Eingabedateien des Spielpakets",
                      "ScummC meldet Skripte und Ressourcen, die für jeden Raum eingelesen wurden."]
            for scope, items in dependency_rows:
                report.extend(("", scope, *(f"  {item}" for item in items)))
            (staged / DEPENDENCY_REPORT_NAME).write_text("\n".join(report) + "\n", encoding="utf-8")
        output.mkdir(parents=True, exist_ok=True)
        for name in ("tentacle.000", "tentacle.001", "game-goal.json"):
            (staged / name).replace(output / name)
        if dependency_rows:
            (staged / DEPENDENCY_REPORT_NAME).replace(output / DEPENDENCY_REPORT_NAME)
        else:
            (output / DEPENDENCY_REPORT_NAME).unlink(missing_ok=True)
        if write_linker_bundle:
            (staged / LINK_BUNDLE_NAME).replace(output / LINK_BUNDLE_NAME)
        else:
            (output / LINK_BUNDLE_NAME).unlink(missing_ok=True)
        if classic_voices:
            sou.replace(output / sou.name)
        else:
            (output / sou.name).unlink(missing_ok=True)
    return output


def main() -> int:
    options = sys.argv[4:]
    allowed = {"--language-room-probe", "--localize-story", "--language-buttons",
               "--screen-language-gui", "--stock-fonts-probe"}
    if (len(sys.argv) < 4 or len(options) != len(set(options)) or set(options) - allowed
            or ("--stock-fonts-probe" in options and "--localize-story" not in options)):
        print("Usage: python -m adventure_studio.scumm_toolchain STORY_BUILD_DIRECTORY SCUMMC_DIRECTORY GAME_OUTPUT_DIRECTORY [--language-room-probe] [--localize-story] [--language-buttons] [--screen-language-gui] [--stock-fonts-probe]")
        return 2
    print(compile_story_game(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]),
                             language_room_probe="--language-room-probe" in options,
                             localize_story="--localize-story" in options,
                             graphical_language_buttons="--language-buttons" in options,
                             screen_language_gui="--screen-language-gui" in options,
                             stock_fonts_probe="--stock-fonts-probe" in options))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

