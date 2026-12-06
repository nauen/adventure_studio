"""Inspect a native costume without changing the open Studio project."""

from pathlib import Path

from .scumm_costume_tracks import (
    costume_animation_slots, costume_preview_length, preview_costume_step, read_costume_tracks,
)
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


def inspect_costume_animation(costume_file, palette_file, animation, step):
    if type(step) is not int or step < 1:
        raise ValueError("Der Animationsschritt muss eine ganze Zahl ab 1 sein.")
    costume = Path(costume_file).read_bytes()
    palette = read_costume_palette(Path(palette_file).read_bytes())
    tracks = read_costume_tracks(costume, int(animation))
    image, anchor = preview_costume_step(costume, palette, int(animation), step - 1)
    if image is None:
        return None, f"Schritt {step}: keine sichtbare Ebene."
    mode = "mit Wiederholung" if any(t.loop and t.commands for t in tracks) else "ohne Wiederholung"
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
    timer = gr.Timer(0.3, active=False)
    playing = gr.State(None)
    image = gr.Image(label="Kostümbild mit originalen Farben", interactive=False, format="png",
                     elem_id="native-costume-view-image", height=190)
    status = gr.Textbox(label="Bildgröße und Anker", interactive=False, elem_id="native-costume-view-status")

    def index(path):
        empty = gr.update(choices=[], value=None, interactive=False)
        clear = gr.update(value=1, interactive=False)
        if not path:
            return empty, empty, clear, "", None
        try:
            resource = Path(path).read_bytes()
            choices = [(f"Ebene {limb} · Bild {pic}", f"{limb}:{pic}")
                       for limb, pic in costume_pictures(resource)]
        except (ValueError, OSError) as exc:
            return empty, empty, clear, str(exc), None
        available = gr.update(choices=choices, value=choices[0][1], interactive=True)
        try:
            clips = [(f"Animation {slot // 4} · {DIRECTIONS[slot % 4]}", str(slot))
                     for slot in costume_animation_slots(resource)]
        except ValueError as exc:
            return available, empty, clear, str(exc), None
        return (available, gr.update(choices=[("Einzelbild", ""), *clips], value="", interactive=bool(clips)),
                clear, "", None)

    def choose_clip(costume_file, palette_file, picture_choice, selected):
        rendered, caption = show(costume_file, palette_file, picture_choice, selected, 1)
        return (gr.update(interactive=not selected), gr.update(value=1, interactive=bool(selected)),
                *playback_state(None, bool(costume_file and palette_file and selected)), rendered, caption)

    def show(costume_file, palette_file, selected, clip, number):
        if not costume_file or not palette_file or selected is None:
            return None, gr.skip()
        try:
            if clip:
                return inspect_costume_animation(costume_file, palette_file, clip, number)
            return inspect_costume_picture(costume_file, palette_file, selected)
        except (ValueError, OSError) as exc:
            return None, str(exc)

    def playback_state(active, ready):
        return active, gr.update(active=active is not None), gr.update(
            value="Pause" if active else "Abspielen", interactive=ready)

    def toggle_play(active, costume_file, palette_file, clip, number):
        if active:
            return (*playback_state(None, bool(costume_file and palette_file and clip)), *([gr.skip()] * 3))
        if not (costume_file and palette_file and clip):
            return (*playback_state(None, False), *([gr.skip()] * 3))
        try:
            limit = costume_preview_length(Path(costume_file).read_bytes(), int(clip))
            if type(number) is not int or number < 1 or (limit is not None and number >= limit):
                number = 1
            image, caption = inspect_costume_animation(costume_file, palette_file, clip, number)
            active = (costume_file, palette_file, clip, limit) if limit is None or number < limit else None
            return (*playback_state(active, True), number, image, caption)
        except (OSError, ValueError) as exc:
            return (*playback_state(None, True), gr.skip(), None, str(exc))

    def advance(active, costume_file, palette_file, clip, number):
        if not active:
            return (gr.skip(),) * 6
        if active[:3] != (costume_file, palette_file, clip):
            return (*playback_state(None, bool(costume_file and palette_file and clip)), *([gr.skip()] * 3))
        try:
            if type(number) is not int or number < 1:
                raise ValueError("Der Animationsschritt muss eine ganze Zahl ab 1 sein.")
            limit = active[3]
            next_step = number + 1
            if limit is not None:
                next_step = min(next_step, limit)
            image, caption = inspect_costume_animation(costume_file, palette_file, clip, next_step)
            active = active if limit is None or next_step < limit else None
            return (*playback_state(active, True), next_step, image, caption)
        except (OSError, ValueError) as exc:
            return (*playback_state(None, True), gr.skip(), None, str(exc))

    costume.change(index, costume, [picture, animation, step, status, image], show_progress="hidden")
    gr.on([palette.change, picture.change, step.input],
          show, [costume, palette, picture, animation, step], [image, status],
          trigger_mode="always_last", show_progress="hidden")
    playback_outputs = [playing, timer, play]
    callbacks = dict(concurrency_id="native-costume-preview", concurrency_limit=1, show_progress="hidden")
    animation.input(choose_clip, [costume, palette, picture, animation],
                    [picture, step, *playback_outputs, image, status], **callbacks)
    gr.on([costume.change, palette.change],
          lambda c, p, a: playback_state(None, bool(c and p and a)),
          [costume, palette, animation], playback_outputs, **callbacks)
    inputs = [playing, costume, palette, animation, step]
    outputs = [*playback_outputs, step, image, status]
    play.click(toggle_play, inputs, outputs, **callbacks)
    timer.tick(advance, inputs, outputs, trigger_mode="once", **callbacks)
