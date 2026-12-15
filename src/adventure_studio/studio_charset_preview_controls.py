"""Preview and explicitly assign an existing v6 ScummC CHAR file."""

from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path

from .localization import CharsetPlan, charset_plan, parse_catalog
from .scumm_native_charset import parse_scummc_charset
from .scumm_project import canonical_json, parse_document
from .studio_native_charset_assignment import NativeCharsetAssignment, verify_custom_charset_for_export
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
    # limit: domain: the Studio custom glyph map uses one slot per character in its reserved range 128–253.
    if not isinstance(table, dict) or len(table) > 126 or any(
        len(label) != 1 or ord(label) <= 126 or type(slot) is not int or not 128 <= slot < 254
        for label, slot in table.items()
    ):
        raise ValueError("Die Glyphen-Zuordnung muss Sonderzeichen auf Byte-Slots 128–253 abbilden.")
    return table


def _read_charset_upload(charset_path):
    if not charset_path:
        raise ValueError("Bitte eine eigenständige .char-Datei auswählen.")
    path = Path(charset_path)
    with path.open("rb") as stream:
        data = stream.read(_MAX_CHAR_BYTES + 1)
    if len(data) > _MAX_CHAR_BYTES:
        raise ValueError("Die .char-Datei ist größer als eine v6-Zeichentabelle.")
    return data


def _read_language_catalog(catalog_path):
    if not catalog_path:
        return None
    with Path(catalog_path).open(encoding="utf-8") as stream:
        return parse_catalog(stream.read(1_000_001))


def review_charset_upload(charset_path, catalog_path, mapping_raw):
    charset = parse_scummc_charset(_read_charset_upload(charset_path))
    mapping = _mapping(mapping_raw)
    rows = ()
    catalog = _read_language_catalog(catalog_path)
    if catalog is not None:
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


def assign_charset_upload(raw, charset_path, catalog_path, mapping_raw):
    if raw is None:
        raise ValueError("Bitte zuerst ein natives Projekt oder ein gemeinsames Studio-Projekt öffnen.")
    document = parse_document(raw)
    mapping = tuple(sorted(_mapping(mapping_raw).items()))
    assignment = NativeCharsetAssignment(_read_charset_upload(charset_path), mapping)
    catalog = _read_language_catalog(catalog_path)
    verify_custom_charset_for_export(assignment, charset_plan(catalog) if catalog else CharsetPlan(()))
    return canonical_json(replace(document, custom_charset=assignment))


def remove_charset_assignment(raw):
    if raw is None:
        raise ValueError("Kein natives Projekt geöffnet.")
    return canonical_json(replace(parse_document(raw), custom_charset=None))


def assign_alternate_charset_upload(raw, charset_path, catalog_path):
    if raw is None:
        raise ValueError("Bitte zuerst ein Studio-Projekt öffnen.")
    document = parse_document(raw)
    catalog = _read_language_catalog(catalog_path)
    plan = charset_plan(catalog) if catalog else CharsetPlan(
        document.custom_charset.special_mapping if document.custom_charset else ())
    assignment = NativeCharsetAssignment(_read_charset_upload(charset_path), plan.extra_glyphs)
    verify_custom_charset_for_export(assignment, plan)
    return canonical_json(replace(document, alternate_charset=assignment))


def _alternate_charset_label(raw):
    alternate = parse_document(raw).alternate_charset if raw else None
    if alternate is None:
        return "Mitgelieferte Kompaktschrift"
    return "Eigene alternative Schrift · " + sha256(alternate.char_bytes).hexdigest()[:12]


def _assignment_label(raw):
    assignment = parse_document(raw).custom_charset if raw else None
    if assignment is None:
        return "Keine eigene Schrift zugewiesen. Der Export benutzt weiterhin die Standardschrift."
    return (f"Eigene Spielschrift zugewiesen ({len(assignment.char_bytes)} Bytes, "
            f"SHA-256 {sha256(assignment.char_bytes).hexdigest()[:12]}). "
            "Mit dem gemeinsamen Projekt speichern.")


def build_charset_preview_controls(gr, catalog_file, native_state, scummc_path=None):
    from .studio_font_bitmap_export_controls import build_font_bitmap_export_controls

    build_font_bitmap_export_controls(gr)
    if scummc_path is not None:
        from .studio_font_conversion_controls import build_scalable_font_controls
        from .studio_bitmap_font_controls import build_bitmap_font_controls
        build_scalable_font_controls(gr, catalog_file, native_state, scummc_path)
        build_bitmap_font_controls(gr, scummc_path)

    with gr.Accordion("Eigene SCUMM-Schrift prüfen (.char)", open=False):
        gr.Markdown("Zeigt die Glyphen einer ScummC-Datei und prüft bei Bedarf ihre "
                    "Zuordnung zum geladenen Sprachkatalog. Die Farben sind nur Vorschau. "
                    "Nur die ausdrückliche Zuweisung ändert das Projekt. Die Wahl gilt für alle Spieltexte.")
        source = gr.File(label="ScummC-Zeichensatz", file_types=[".char"],
                         type="filepath", elem_id="native-char-source")
        mapping = gr.Textbox(label="Optionale Zuordnung der Sonderzeichen (JSON)",
                             placeholder='{"ä": 128}', elem_id="native-char-mapping")
        render = gr.Button("Schriftvorschau anzeigen", elem_id="native-char-preview")
        status = gr.Textbox(label="Schriftprüfung", interactive=False, elem_id="native-char-status")
        image = gr.Image(label="Glyphen nach Byte-Slot", interactive=False, elem_id="native-char-image")
        coverage = gr.Dataframe(headers=["Zeichen", "Unicode", "Benötigt", "Zugeordnet", "Prüfung"],
                                datatype=["str"] * 5, interactive=False, elem_id="native-char-coverage")
        assigned = gr.Textbox(label="Aktuelle Spielschrift", interactive=False, elem_id="native-char-assigned",
                              value=_assignment_label(None))
        apply = gr.Button("Als Spielschrift übernehmen", elem_id="native-char-apply")
        remove = gr.Button("Standardschrift wiederherstellen", elem_id="native-char-remove")

        gr.Markdown("Die alternative Spielschrift ist nur aktiv, wenn ein Interaktionsablauf sie auswählt. "
                    "Eine eigene Alternative muss dieselbe Zeichenbelegung wie der Sprachkatalog nutzen.")
        alternative = gr.Textbox(label="Alternative Spielschrift", interactive=False,
                                 elem_id="native-char-alternate", value=_alternate_charset_label(None))
        apply_alternative = gr.Button("Als alternative Spielschrift übernehmen", elem_id="native-char-alternate-apply")
        remove_alternative = gr.Button("Mitgelieferte Kompaktschrift verwenden", elem_id="native-char-alternate-remove")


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

    def apply_checked(raw, selected, catalog, declared):
        try:
            updated = assign_charset_upload(raw, selected, catalog, declared)
            return updated, _assignment_label(updated)
        except (ValueError, OSError) as error:
            raise gr.Error(str(error)) from error

    def remove_checked(raw):
        try:
            return remove_charset_assignment(raw), _assignment_label(None)
        except ValueError as error:
            raise gr.Error(str(error)) from error

    apply.click(apply_checked, [native_state, source, catalog_file, mapping], [native_state, assigned])
    remove.click(remove_checked, [native_state], [native_state, assigned])
    native_state.change(_assignment_label, [native_state], [assigned], show_progress="hidden")

    def apply_alternate_checked(raw, selected, catalog):
        try:
            updated = assign_alternate_charset_upload(raw, selected, catalog)
        except (ValueError, OSError) as error:
            raise gr.Error(str(error)) from error
        return updated, _alternate_charset_label(updated)

    def remove_alternate_checked(raw):
        if raw is None:
            raise gr.Error("Kein Studio-Projekt geöffnet.")
        updated = canonical_json(replace(parse_document(raw), alternate_charset=None))
        return updated, _alternate_charset_label(updated)

    apply_alternative.click(apply_alternate_checked, [native_state, source, catalog_file], [native_state, alternative])
    remove_alternative.click(remove_alternate_checked, [native_state], [native_state, alternative])
    native_state.change(_alternate_charset_label, [native_state], [alternative], show_progress="hidden")
