"""Staged Studio control panel for native conversion of selected TTF/OTF fonts."""

from dataclasses import replace
from pathlib import Path
from subprocess import CalledProcessError

from .scumm_native_charset import parse_scummc_charset
from .scumm_project import canonical_json, parse_document
from .scumm_toolchain import _tool
from .studio_font_conversion import accept_scalable_font_preview, preview_scalable_font
from .studio_native_charset_preview import render_charset_contact_sheet


def _catalog(raw_path):
    if not raw_path:
        return None
    with Path(raw_path).open(encoding="utf-8") as stream:
        return stream.read(1_000_001)


def build_scalable_font_controls(gr, catalog_file, native_state, scummc_path):
    with gr.Accordion("TTF/OTF in eine SCUMM-Spielschrift wandeln", open=False):
        gr.Markdown("Wähle eine Schriftquelle. Für zusätzliche Sprachzeichen wird der geladene "
                    "Sprachkatalog verwendet. Eine optionale zweite Schrift liefert fehlende Glyphen; "
                    "ohne sie muss die gewählte Quelle alle benötigten Zeichen enthalten. "
                    "Die Konvertierung verwendet den ScummC-Ordner unter „Spielbares SCUMM-ZIP erzeugen“.")
        source = gr.File(label="Schrift (TTF/OTF)", file_types=[".ttf", ".otf"], type="filepath",
                         elem_id="native-ttf-source")
        fallback = gr.File(label="Optionale Ersatzschrift", file_types=[".ttf", ".otf"], type="filepath",
                           elem_id="native-ttf-fallback")
        with gr.Row():
            prepare = gr.Button("Spielschrift erzeugen und prüfen", elem_id="native-ttf-preview")
            apply = gr.Button("Geprüfte Schrift im Projekt übernehmen", interactive=False, elem_id="native-ttf-adopt")
        status = gr.Textbox(label="Schriftkonvertierung", interactive=False, elem_id="native-ttf-status")
        image = gr.Image(label="Glyphen nach Byte-Slot", interactive=False, elem_id="native-ttf-image")
    pending = gr.State(None)

    def convert(raw, font, replacement, catalog, compiler):
        try:
            if not font or not compiler or not compiler.strip():
                raise ValueError("Bitte Schriftdatei und lokale ScummC-Toolchain wählen.")
            actual = _tool(Path(compiler.strip()), "char")
            preview = preview_scalable_font(raw, Path(font), actual, _catalog(catalog),
                                            Path(replacement) if replacement else None)
            native = parse_scummc_charset(preview.prepared.assignment.char_bytes)
            required = len(preview.prepared.assignment.special_mapping)
            return (preview, f"Native CHAR-Datei erstellt: {len(native.glyphs)} Slots, "
                             f"{required} zusätzliche Zeichen. Noch nicht zugewiesen.",
                    render_charset_contact_sheet(native), gr.update(interactive=True))
        except (ValueError, OSError, RuntimeError, CalledProcessError) as error:
            return None, f"Keine Spielschrift erzeugt: {error}", None, gr.update(interactive=False)

    def adopt(raw, font, replacement, catalog, previous):
        try:
            if not font:
                raise ValueError("Bitte Schriftdatei erneut prüfen.")
            assignment = accept_scalable_font_preview(raw, Path(font), _catalog(catalog), previous,
                                                      Path(replacement) if replacement else None)
            updated = canonical_json(replace(parse_document(raw), custom_charset=assignment))
            return updated, None, "Spielschrift zugewiesen. Das gemeinsame Studio-Projekt jetzt speichern.", None, gr.update(interactive=False)
        except (ValueError, OSError) as error:
            raise gr.Error(str(error)) from error

    outputs = [pending, status, image, apply]
    options = {"concurrency_id": "native-scalable-font", "concurrency_limit": 1}
    prepare.click(convert, [native_state, source, fallback, catalog_file, scummc_path], outputs, **options)
    apply.click(adopt, [native_state, source, fallback, catalog_file, pending], [native_state, *outputs], **options)

    def reset():
        return None, "", None, gr.update(interactive=False)

    for field in [source, fallback, catalog_file]:
        field.change(reset, None, outputs, show_progress="hidden", **options)
