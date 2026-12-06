"""Inspect a native costume without changing the open Studio project."""

from pathlib import Path

from .scumm_costume_view import costume_pictures, read_costume_palette, read_costume_picture


def inspect_costume_picture(costume_file, palette_file, picture):
    if not costume_file or not palette_file or picture is None:
        raise ValueError("Kostüm, Raumpalette und Bild auswählen.")
    limb, frame = map(int, picture.split(":"))
    costume = read_costume_picture(Path(costume_file).read_bytes(), limb, frame)
    palette = read_costume_palette(Path(palette_file).read_bytes())
    return (costume.preview(palette),
            f"{costume.width} × {costume.height} Pixel · Anker ({costume.x}, {costume.y})")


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
    picture = gr.Dropdown(label="Kostümbild", choices=[], interactive=False, elem_id="native-costume-view-picture")
    image = gr.Image(label="Kostümbild mit originalen Farben", interactive=False, format="png",
                     elem_id="native-costume-view-image", height=190)
    status = gr.Textbox(label="Bildgröße und Anker", interactive=False, elem_id="native-costume-view-status")

    def index(path):
        empty = gr.update(choices=[], value=None, interactive=False)
        if not path:
            return empty, "", None
        try:
            choices = [(f"Ebene {limb} · Bild {pic}", f"{limb}:{pic}")
                       for limb, pic in costume_pictures(Path(path).read_bytes())]
            return gr.update(choices=choices, value=choices[0][1], interactive=True), "", None
        except (ValueError, OSError) as exc:
            return empty, str(exc), None

    def show(costume_file, palette_file, selected):
        if not costume_file or not palette_file or selected is None:
            return None, gr.skip()
        try:
            return inspect_costume_picture(costume_file, palette_file, selected)
        except (ValueError, OSError) as exc:
            return None, str(exc)

    costume.change(index, costume, [picture, status, image], show_progress="hidden")
    gr.on([palette.change, picture.change], show, [costume, palette, picture], [image, status],
          trigger_mode="always_last", show_progress="hidden")
