"""Export individual indexed frames straight from the visual room workspace."""
from pathlib import Path
import shutil
from tempfile import mkdtemp

from .studio_indexed_palette import read_indexed_artwork
from .studio_indexed_tiles import split_indexed_artwork


def _integer(value):
    if type(value) is not int and (type(value) is not float or not value.is_integer()):
        raise ValueError("Pixelmaße und Palettenplatz brauchen ganze Zahlen.")
    return int(value)


def generate_indexed_tiles(paths, width, height, prefix, pattern, edge, fill):
    if not paths:
        raise ValueError("Mindestens einen indizierten Sprite-Bogen wählen.")
    sources = tuple(read_indexed_artwork(Path(path).read_bytes()) for path in paths)
    directory = Path(mkdtemp(prefix="adventure-indexed-tiles-"))
    output = directory / "sprite-kacheln.zip"
    try:
        plan = split_indexed_artwork(
            sources, _integer(width), _integer(height), output, prefix=prefix,
            pattern=pattern, edge=edge, fill=_integer(fill) if edge == "pad" else 0,
        )
        return (f"{plan.count} BMP-Kacheln; {plan.partial} Randfelder. "
                f"Erste Datei: {plan.first_name}; letzte: {plan.last_name}.",
                plan.first.preview(), str(output))
    except (ValueError, OSError):
        shutil.rmtree(directory)
        raise


def build_indexed_tile_controls(gr):
    with gr.Accordion("Indizierte Sprite-Bögen in BMPs zerlegen", open=False, elem_id="native-indexed-tiles"):
        gr.Markdown("Wähle die Bögen in der gewünschten Reihenfolge. Die Kacheln zählen "
                    "zeilenweise ab 0; ihre Palette bleibt erhalten.")
        sources = gr.File(label="Indizierte Sprite-Bögen (PNG/BMP)", type="filepath",
                          file_types=[".png", ".bmp"], file_count="multiple", elem_id="native-tiles-sources")
        with gr.Row():
            width = gr.Number(label="Kachelbreite", value=32, precision=0, elem_id="native-tiles-width")
            height = gr.Number(label="Kachelhöhe", value=32, precision=0, elem_id="native-tiles-height")
        with gr.Row():
            prefix = gr.Textbox(label="Dateibasis", value="frame", elem_id="native-tiles-prefix")
            pattern = gr.Textbox(label="Dateinamenvorlage", value="{name}-{n:02d}.bmp",
                                 elem_id="native-tiles-pattern")
        with gr.Row():
            edge = gr.Dropdown(label="Unvollständige Randkacheln",
                               choices=[("Sichtbare Pixel exportieren", "crop"),
                                        ("Auf Kachelgröße auffüllen", "pad"),
                                        ("Nur vollständige Kacheln exportieren", "complete")],
                               value="crop", elem_id="native-tiles-edge")
            fill = gr.Number(label="Palettenplatz zum Auffüllen", value=0, precision=0,
                              elem_id="native-tiles-fill")
        action = gr.Button("BMP-Kacheln erstellen", elem_id="native-tiles-build")
        status = gr.Textbox(label="Rasterergebnis", interactive=False, elem_id="native-tiles-status")
        preview = gr.Image(label="Erste BMP-Kachel", interactive=False)
        output = gr.File(label="BMP-Kacheln als ZIP herunterladen", interactive=False,
                         elem_id="native-tiles-download")

    def build(*values):
        try:
            return generate_indexed_tiles(*values)
        except (ValueError, OSError) as exc:
            return f"Kein Kachel-ZIP erzeugt: {exc}", None, None

    inputs = [sources, width, height, prefix, pattern, edge, fill]
    outputs = [status, preview, output]
    for field in inputs:
        field.change(lambda: ("", None, None), None, outputs, show_progress="hidden")
    action.click(build, inputs, outputs)
