"""Inspect a native costume without changing the open Studio project."""

from pathlib import Path

from .scumm_costume_tracks import costume_animation_slots, preview_costume_step, read_costume_tracks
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

    def choose_clip(selected):
        return gr.update(interactive=not selected), gr.update(value=1, interactive=bool(selected))

    def show(costume_file, palette_file, selected, clip, number):
        if not costume_file or not palette_file or selected is None:
            return None, gr.skip()
        try:
            if clip:
                return inspect_costume_animation(costume_file, palette_file, clip, number)
            return inspect_costume_picture(costume_file, palette_file, selected)
        except (ValueError, OSError) as exc:
            return None, str(exc)

    costume.change(index, costume, [picture, animation, step, status, image], show_progress="hidden")
    animation.input(choose_clip, animation, [picture, step], show_progress="hidden")
    gr.on([palette.change, picture.change, animation.change, step.change],
          show, [costume, palette, picture, animation, step], [image, status],
          trigger_mode="always_last", show_progress="hidden")
