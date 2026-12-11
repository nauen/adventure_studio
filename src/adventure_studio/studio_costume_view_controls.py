"""Inspect a native costume and expose its inputs for an editable copy."""

from pathlib import Path

from .scumm_costume_pose_session import (
    costume_pose_length, preview_costume_pose, seek_costume_pose, select_costume_pose,
)
from .scumm_costume_tracks import costume_animation_slots
from .scumm_costume_view import costume_pictures, read_costume_palette, read_costume_picture


# ScummC cost_lexer.c orders native directions West, East, South, North.
DIRECTIONS = ("West", "Ost", "Süd", "Nord")


def inspect_costume_picture(costume_file, palette_file, picture):
    if not costume_file or not palette_file or picture is None:
        raise ValueError("Kostüm, Raumpalette und Bild auswählen.")
    limb, frame = map(int, picture.split(":"))
    costume = read_costume_picture(Path(costume_file).read_bytes(), limb, frame)
    palette = read_costume_palette(Path(palette_file).read_bytes())
    return (costume.preview(palette),
            f"{costume.width} × {costume.height} Pixel · Anker ({costume.x}, {costume.y})")


def _animation_pose(costume_file, costume, animation, context):
    return context[2] if context and context[:2] == (costume_file, animation) else (
        select_costume_pose((), costume, int(animation)))


def inspect_costume_animation(costume_file, palette_file, animation, step, context=None):
    if type(step) is not int or step < 1:
        raise ValueError("Der Animationsschritt muss eine ganze Zahl ab 1 sein.")
    costume = Path(costume_file).read_bytes()
    palette = read_costume_palette(Path(palette_file).read_bytes())
    pose = _animation_pose(costume_file, costume, animation, context)
    image, anchor = preview_costume_pose(costume, palette, int(animation), seek_costume_pose(pose, step - 1))
    if image is None:
        return None, f"Schritt {step}: keine sichtbare Ebene."
    mode = "mit Wiederholung" if costume_pose_length(pose) is None else "ohne Wiederholung"
    return image, (f"Schritt {step} · {mode} · "
                   f"{image.width} × {image.height} Pixel · Anker ({anchor[0]}, {anchor[1]})")


def build_costume_view_controls(gr):
    gr.Markdown("**Vorhandenes SCUMM-Kostüm ansehen**\n\n"
                "Das Kostüm speichert nur Farbnummern. Wähle die zugehörige "
                "Raumpalette als PALS oder indiziertes BMP. Die Vorschau "
                "ändert weder die Dateien noch das Projekt.")
    with gr.Row():
        costume = gr.File(label="Kostümdatei (COST)", file_types=[".cost"], type="filepath",
                          elem_id="native-costume-view-source")
        palette = gr.File(label="Raumpalette (PALS oder BMP)", file_types=[".pals", ".bmp"], type="filepath",
                          elem_id="native-costume-view-palette")
    with gr.Row():
        picture = gr.Dropdown(label="Kostümbild", choices=[], interactive=False, elem_id="native-costume-view-picture")
        animation = gr.Dropdown(label="Animation und Blickrichtung", choices=[], interactive=False,
                                elem_id="native-costume-view-animation")
        step = gr.Number(label="Animationsschritt ab 1", value=1, precision=0, interactive=False,
                         elem_id="native-costume-view-animation-step")
        play = gr.Button("Abspielen", interactive=False, elem_id="native-costume-view-play")
        reset = gr.Button("Vorschau zurücksetzen", interactive=False, elem_id="native-costume-view-reset")
    timer = gr.Timer(0.3, active=False)
    playing = gr.State(None)
    pose_context = gr.State(None)
    image = gr.Image(label="Kostümbild mit originalen Farben", interactive=False, format="png",
                     elem_id="native-costume-view-image", height=190)
    status = gr.Textbox(label="Bildgröße und Anker", interactive=False, elem_id="native-costume-view-status")

    with gr.Row():
        recovery_name = gr.Textbox(label="Name der bearbeitbaren Kopie", elem_id="native-costume-recovery-name")
        recovery_button = gr.Button("Als bearbeitbares Kostüm übernehmen", elem_id="native-costume-recovery-save",
                                    interactive=False)
    gr.on([costume.change, palette.change], lambda c, p: gr.update(interactive=bool(c and p)),
          [costume, palette], [recovery_button], trigger_mode="always_last", show_progress="hidden")

    def index(path, palette_file):
        empty = gr.update(choices=[], value=None, interactive=False)
        clear = gr.update(value=1, interactive=False)
        if not path:
            return empty, empty, clear, "", None, None, gr.update(interactive=False)
        try:
            resource = Path(path).read_bytes()
            choices = [(f"Ebene {limb} · Bild {pic}", f"{limb}:{pic}")
                       for limb, pic in costume_pictures(resource)]
        except (ValueError, OSError) as exc:
            return empty, empty, clear, str(exc), None, None, gr.update(interactive=False)
        available = gr.update(choices=choices, value=choices[0][1], interactive=True)
        try:
            clips = [(f"Animation {slot // 4} · {DIRECTIONS[slot % 4]}", str(slot))
                     for slot in costume_animation_slots(resource)]
        except ValueError as exc:
            return available, empty, clear, str(exc), None, None, gr.update(interactive=False)
        rendered, caption = display(path, palette_file, choices[0][1], None, 1, None)
        return (available, gr.update(choices=[("Einzelbild", ""), *clips], value="", interactive=bool(clips)),
                clear, caption, rendered, None, gr.update(interactive=False))

    def choose_clip(costume_file, palette_file, picture_choice, selected, context):
        origin = None
        try:
            if costume_file and selected:
                previous = (seek_costume_pose(context[2], context[3] - 1)
                            if context and context[0] == costume_file else ())
                pose = select_costume_pose(previous, Path(costume_file).read_bytes(), int(selected))
                origin = (costume_file, selected, pose, 1)
            rendered, caption = display(costume_file, palette_file, picture_choice, selected, 1, origin)
        except (ValueError, OSError) as exc:
            rendered, caption = None, str(exc)
        ready = bool(costume_file and palette_file and selected)
        return (gr.update(interactive=not selected), gr.update(value=1, interactive=bool(selected)),
                *playback_state(None, ready), rendered, caption, origin, gr.update(interactive=bool(origin)))

    def reset_clip(costume_file, palette_file, picture_choice, selected):
        return choose_clip(costume_file, palette_file, picture_choice, selected, None)

    def display(costume_file, palette_file, selected, clip, number, context):
        if not costume_file or not palette_file or selected is None:
            return None, gr.skip()
        try:
            if clip:
                return inspect_costume_animation(costume_file, palette_file, clip, number, context)
            return inspect_costume_picture(costume_file, palette_file, selected)
        except (ValueError, OSError) as exc:
            return None, str(exc)

    def viewed_at(context, costume_file, clip, number):
        if context and context[:2] == (costume_file, clip) and type(number) is int and number >= 1:
            return (*context[:3], number)
        return gr.skip()

    def change_picture(costume_file, palette_file, selected, clip, number, context):
        rendered, caption = display(costume_file, palette_file, selected, clip, number, context)
        return rendered, caption, viewed_at(context, costume_file, clip, number)

    def playback_state(active, ready):
        return active, gr.update(active=active is not None), gr.update(
            value="Pause" if active else "Abspielen", interactive=ready)

    def toggle_play(active, costume_file, palette_file, clip, number, context):
        if active:
            return (*playback_state(None, bool(costume_file and palette_file and clip)), *([gr.skip()] * 4))
        if not (costume_file and palette_file and clip):
            return (*playback_state(None, False), *([gr.skip()] * 4))
        try:
            pose = _animation_pose(costume_file, Path(costume_file).read_bytes(), clip, context)
            limit = costume_pose_length(pose)
            if type(number) is not int or number < 1 or (limit is not None and number >= limit):
                number = 1
            image, caption = inspect_costume_animation(costume_file, palette_file, clip, number, context)
            active = (costume_file, palette_file, clip, limit) if limit is None or number < limit else None
            return (*playback_state(active, True), number, image, caption, viewed_at(context, costume_file, clip, number))
        except (OSError, ValueError) as exc:
            return (*playback_state(None, True), gr.skip(), None, str(exc), gr.skip())

    def advance(active, costume_file, palette_file, clip, number, context):
        if not active:
            return (gr.skip(),) * 7
        if active[:3] != (costume_file, palette_file, clip):
            return (*playback_state(None, bool(costume_file and palette_file and clip)), *([gr.skip()] * 4))
        try:
            if type(number) is not int or number < 1:
                raise ValueError("Der Animationsschritt muss eine ganze Zahl ab 1 sein.")
            limit = active[3]
            next_step = number + 1
            if limit is not None:
                next_step = min(next_step, limit)
            image, caption = inspect_costume_animation(costume_file, palette_file, clip, next_step, context)
            active = active if limit is None or next_step < limit else None
            return (*playback_state(active, True), next_step, image, caption, viewed_at(context, costume_file, clip, next_step))
        except (OSError, ValueError) as exc:
            return (*playback_state(None, True), gr.skip(), None, str(exc), gr.skip())

    playback_outputs = [playing, timer, play]
    callbacks = dict(concurrency_id="native-costume-preview", concurrency_limit=1, show_progress="hidden")
    costume.change(index, [costume, palette], [picture, animation, step, status, image, pose_context, reset],
                   **callbacks)
    gr.on([palette.change, picture.input, step.input],
          change_picture, [costume, palette, picture, animation, step, pose_context],
          [image, status, pose_context], trigger_mode="always_last", **callbacks)
    clip_inputs = [costume, palette, picture, animation]
    clip_outputs = [picture, step, *playback_outputs, image, status, pose_context, reset]
    animation.input(choose_clip, [*clip_inputs, pose_context], clip_outputs, **callbacks)
    reset.click(reset_clip, clip_inputs, clip_outputs, **callbacks)
    gr.on([costume.change, palette.change],
          lambda c, p, a: playback_state(None, bool(c and p and a)),
          [costume, palette, animation], playback_outputs, **callbacks)
    inputs = [playing, costume, palette, animation, step, pose_context]
    outputs = [*playback_outputs, step, image, status, pose_context]
    play.click(toggle_play, inputs, outputs, **callbacks)
    timer.tick(advance, inputs, outputs, trigger_mode="once", **callbacks)
    return recovery_button, recovery_name, costume, palette
