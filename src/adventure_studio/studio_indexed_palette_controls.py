"""Palette preparation in the visual room workspace, without changing rooms."""
from pathlib import Path
from tempfile import mkdtemp
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .studio_indexed_palette import (
    join_artwork_palettes, read_indexed_artwork, swap_palette_slots,
)


def _artwork(path):
    if not path:
        raise ValueError("Bitte ein Bild auswählen.")
    return read_indexed_artwork(Path(path).read_bytes())


def _slot(value):
    if not isinstance(value, (int, float)) or not float(value).is_integer():
        raise ValueError("Palettenplätze müssen ganze Zahlen sein.")
    return int(value)


def _download(artwork, filename):
    output = Path(mkdtemp(prefix="adventure-palette-")) / filename
    output.write_bytes(artwork.bmp())
    return artwork.preview(), str(output)


def review_palette_swap(paths, first, second):
    a, b = _slot(first), _slot(second)
    paths = (paths,) if isinstance(paths, (str, Path)) else tuple(paths or ())
    if not paths:
        raise ValueError("Bitte mindestens ein indiziertes Bild auswählen.")
    if len(paths) == 1:
        selected = swap_palette_slots(_artwork(paths[0]), a, b)
        return (f"Plätze {a} und {b} getauscht. Die sichtbaren Bildfarben sind unverändert.",
                *_download(selected, "palette-getauscht.bmp"))
    images = []
    for path in paths:
        try:
            images.append(swap_palette_slots(_artwork(path), a, b))
        except (ValueError, OSError) as exc:
            raise ValueError(f"{Path(path).name}: {exc}") from exc
    output = Path(mkdtemp(prefix="adventure-palette-")) / "palette-getauscht.zip"
    with ZipFile(output, "w") as archive:
        for i, (path, image) in enumerate(zip(paths, images, strict=True), 1):
            stem = Path(path).stem.replace("\\", "_")
            member = ZipInfo(f"{i}-{stem}.bmp")
            member.compress_type = ZIP_DEFLATED
            archive.writestr(member, image.bmp())
    return (f"Plätze {a} und {b} in {len(images)} Bildern getauscht. "
            "Die sichtbaren Farben sind unverändert; die Vorschau zeigt das erste Bild.",
            images[0].preview(), str(output))


def review_palette_join(paths, picture):
    if not paths or type(picture) is not int:
        raise ValueError("Bitte Bilder hinzufügen und die Bildquelle auswählen.")
    sources = tuple(_artwork(path) for path in paths)
    joined = join_artwork_palettes(sources, picture)
    return (f"{len(joined.palette)} Palettenplätze aus {len(sources)} Bildern; "
            f"Bilddaten aus Datei {picture + 1}.",
            *_download(joined, "paletten-verbunden.bmp"))


def build_indexed_palette_controls(gr):
    def checked(fn):
        def run(*values):
            try:
                return fn(*values)
            except (ValueError, OSError) as exc:
                return f"Kein BMP erzeugt: {exc}", None, None
        return run

    def clear():
        return "", None, None

    with gr.Accordion("Indizierte Bildpaletten bearbeiten", open=False, elem_id="native-indexed-palette"):
        gr.Markdown("BMP-, PNG- und GIF-Quelldateien bleiben unverändert. Bei GIF wird nur das erste Bild verwendet. Die Werkzeuge "
                    "erhalten die sichtbaren Farben und ändern nur die Palettenordnung.")
        with gr.Group():
            source = gr.File(label="Indizierte Bilder", file_count="multiple", type="filepath",
                             file_types=[".png", ".bmp", ".gif"],
                             elem_id="native-palette-swap-source")
            with gr.Row():
                first = gr.Number(label="Erster Palettenplatz", value=0, precision=0,
                                  elem_id="native-palette-swap-first")
                second = gr.Number(label="Zweiter Palettenplatz", value=1, precision=0,
                                   elem_id="native-palette-swap-second")
            swap = gr.Button("Palettenplätze tauschen", elem_id="native-palette-swap-button")
            swap_status = gr.Textbox(label="Letzter Tausch", interactive=False, elem_id="native-palette-swap-status")
            swap_image = gr.Image(label="Vorschau des letzten Tauschs", interactive=False)
            swap_output = gr.File(label="Letztes Tauschergebnis (BMP oder ZIP)", interactive=False,
                                  elem_id="native-palette-swap-output")
        with gr.Group():
            sources = gr.File(label="Indizierte Bilder in Palettenreihenfolge", file_count="multiple",
                              type="filepath", file_types=[".png", ".bmp", ".gif"],
                              elem_id="native-palette-join-sources")
            picture = gr.Dropdown(label="Datei, deren Bild erhalten bleibt",
                                  elem_id="native-palette-join-picture")
            join = gr.Button("Paletten zusammenfügen", elem_id="native-palette-join-button")
            join_status = gr.Textbox(label="Gemeinsame Palette", interactive=False,
                                     elem_id="native-palette-join-status")
            join_image = gr.Image(label="Vorschau der gemeinsamen Palette", interactive=False)
            join_output = gr.File(label="BMP mit gemeinsamer Palette", interactive=False,
                                  elem_id="native-palette-join-output")

    out_swap = [swap_status, swap_image, swap_output]
    # The explicitly labeled last result belongs to the swap click.
    # An asynchronous input refresh must not erase a finished download.
    swap.click(checked(review_palette_swap), [source, first, second], out_swap)

    def refresh_choices(paths):
        choices = [(f"{i + 1}: {Path(path).name}", i) for i, path in enumerate(paths or ())]
        return gr.update(choices=choices, value=0 if choices else None), "", None, None

    out_join = [join_status, join_image, join_output]
    sources.change(refresh_choices, sources, [picture, *out_join], show_progress="hidden")
    picture.input(clear, None, out_join, show_progress="hidden")
    join.click(checked(review_palette_join), [sources, picture], out_join)

    from .studio_indexed_tile_controls import build_indexed_tile_controls
    build_indexed_tile_controls(gr)