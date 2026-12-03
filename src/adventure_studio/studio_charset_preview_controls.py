"""Read-only upload preview for an existing v6 ScummC CHAR file."""

import json
from pathlib import Path

from .localization import parse_catalog
from .scumm_native_charset import parse_scummc_charset
from .studio_native_charset_preview import preview_catalog_charset, render_charset_contact_sheet

# Maximal standalone 4bpp layout for 256 glyphs of 255 × 255 pixels.
_MAX_CHAR_BYTES = 33 + 256 * (4 + 4 + (255 * 255 * 4 + 7) // 8)


def _mapping(raw):
    if not raw or not raw.strip():
        return {}

    def unique_pairs(pairs):
        result = {}
        for label, slot in pairs:
            if label in result:
                raise ValueError(f"Doppelte Zuordnung für {label!r}.")
            result[label] = slot
        return result

    try:
        table = json.loads(raw, object_pairs_hook=unique_pairs)
    except (ValueError, RecursionError) as error:
        raise ValueError(f"Ungültige Glyphen-Zuordnung: {error}") from error
    if not isinstance(table, dict) or len(table) > 126 or any(
        len(label) != 1 or ord(label) <= 126 or type(slot) is not int or not 128 <= slot < 254
        for label, slot in table.items()
    ):
        raise ValueError("Die Glyphen-Zuordnung muss Sonderzeichen auf Byte-Slots 128–253 abbilden.")
    return table


def review_charset_upload(charset_path, catalog_path, mapping_raw):
    if not charset_path:
        raise ValueError("Bitte eine eigenständige .char-Datei auswählen.")
    path = Path(charset_path)
    with path.open("rb") as stream:
        data = stream.read(_MAX_CHAR_BYTES + 1)
    if len(data) > _MAX_CHAR_BYTES:
        raise ValueError("Die .char-Datei ist größer als eine v6-Zeichentabelle.")
    charset = parse_scummc_charset(data)
    mapping = _mapping(mapping_raw)
    rows = ()
    if catalog_path:
        catalog = parse_catalog(Path(catalog_path).read_text(encoding="utf-8"))
        rows = preview_catalog_charset(catalog, charset, mapping)
    present = sum(glyph is not None for glyph in charset.glyphs)
    issues = sum(row.status != "vorhanden" for row in rows)
    status = (f"Vorschau: {present} von {len(charset.glyphs)} Slots belegt, "
              f"{charset.bits_per_pixel} Bit je Pixel; nicht übernommen.")
    if rows:
        status += f" Sprachkatalog: {len(rows)} Zeichen, {issues} mit Prüfbedarf."
    image = render_charset_contact_sheet(charset)
    return status, image, [
        [row.character if row.character != " " else "(Leerzeichen)",
         f"U+{ord(row.character):04X}", f"0x{row.required_slot:02X}",
         "—" if row.declared_slot is None else f"0x{row.declared_slot:02X}", row.status]
        for row in rows
    ]


def build_charset_preview_controls(gr, catalog_file):
    with gr.Accordion("Eigene SCUMM-Schrift prüfen (.char)", open=False):
        gr.Markdown("Zeigt die Glyphen einer ScummC-Datei und prüft bei Bedarf ihre "
                    "Zuordnung zum geladenen Sprachkatalog. Die Farben sind nur Vorschau. "
                    "Es werden keine Schriftdateien ins Projekt oder Spiel übernommen.")
        source = gr.File(label="ScummC-Zeichensatz", file_types=[".char"],
                         type="filepath", elem_id="native-char-source")
        mapping = gr.Textbox(label="Optionale Zuordnung der Sonderzeichen (JSON)",
                             placeholder='{"ä": 128}', elem_id="native-char-mapping")
        render = gr.Button("Schriftvorschau anzeigen", elem_id="native-char-preview")
        status = gr.Textbox(label="Schriftprüfung", interactive=False, elem_id="native-char-status")
        image = gr.Image(label="Glyphen nach Byte-Slot", interactive=False, elem_id="native-char-image")
        coverage = gr.Dataframe(headers=["Zeichen", "Unicode", "Benötigt", "Zugeordnet", "Prüfung"],
                                datatype=["str"] * 5, interactive=False, elem_id="native-char-coverage")

    def render_checked(*args):
        try:
            return review_charset_upload(*args)
        except (ValueError, OSError) as error:
            return f"Keine Vorschau: {error}", None, []

    outputs = [status, image, coverage]
    for field in [source, catalog_file]:
        field.change(lambda: ("", None, []), None, outputs, show_progress="hidden")
    mapping.input(lambda: ("", None, []), None, outputs, show_progress="hidden")
    render.click(render_checked, [source, catalog_file, mapping], outputs)
