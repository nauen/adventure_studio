"""Studio download for an indexed artist-editable charset sheet."""
from io import BytesIO
from pathlib import Path
from tempfile import mkdtemp

from PIL import Image

from .studio_font_bitmap_export import render_native_font_bitmap


def _integer(value, name):
    if not isinstance(value, (int, float)) or not float(value).is_integer():
        raise ValueError(f"{name} muss eine ganze Zahl sein.")
    return int(value)


def review_font_bitmap_export(path, width, spacing, palette):
    if not path:
        raise ValueError("Bitte eine native CHAR-Datei auswählen.")
    source = Path(path)
    if source.suffix.lower() != ".char":
        raise ValueError("Bitte eine Datei mit der Endung .char auswählen.")
    sheet = render_native_font_bitmap(
        source.read_bytes(), _integer(width, "Breite"), _integer(spacing, "Abstand"),
        None if palette is None else _integer(palette, "Palettengröße"),
    )
    output = Path(mkdtemp(prefix="adventure-font-bmp-")) / "scumm-glyphen.bmp"
    output.write_bytes(sheet.bmp)
    with Image.open(BytesIO(sheet.bmp)) as image:
        image.thumbnail((1400, 1000), Image.Resampling.NEAREST)
        preview = image.convert("RGB")
    return (f"{len(sheet.populated_slots)} Glyphen, {sheet.width} × {sheet.height} Pixel, "
            f"{sheet.colors} Palettenfarben. Leere Slots bleiben im Raster leer.",
            preview, str(output))


def build_font_bitmap_export_controls(gr):
    with gr.Accordion("SCUMM-Schrift als indiziertes BMP exportieren", open=False):
        gr.Markdown("Exportiert eine bearbeitbare Bildtafel. Das Spielprojekt bleibt unverändert.")
        source = gr.File(label="Native CHAR-Datei", file_types=[".char"],
                         type="filepath", elem_id="native-char-bmp-source")
        width = gr.Number(label="Bitmap-Breite in Pixeln", value=800, precision=0,
                          elem_id="native-char-bmp-width")
        space = gr.Number(label="Abstand in Pixeln", value=8, precision=0,
                          elem_id="native-char-bmp-space")
        palette = gr.Number(label="Palettengröße (leer = automatisch)", value=None, precision=0,
                             elem_id="native-char-bmp-palette")
        action = gr.Button("BMP erstellen", elem_id="native-char-bmp-build")
        status = gr.Textbox(label="Ausgabe", interactive=False, elem_id="native-char-bmp-status")
        preview = gr.Image(label="Glyphentafel", interactive=False, elem_id="native-char-bmp-image")
        download = gr.File(label="Indiziertes BMP herunterladen", interactive=False,
                           elem_id="native-char-bmp-download")

    def build_checked(*args):
        try:
            return review_font_bitmap_export(*args)
        except (ValueError, OSError) as exc:
            return f"Kein BMP erzeugt: {exc}", None, None

    for control in (source, width, space, palette):
        control.change(lambda: ("", None, None), None, [status, preview, download], show_progress="hidden")
    action.click(build_checked, [source, width, space, palette], [status, preview, download])
