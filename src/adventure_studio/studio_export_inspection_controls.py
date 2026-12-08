"""Normal export-panel controls for inspecting a previously linked game."""
from pathlib import Path
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .scumm_export_inspection import inspect_export


def matching_resources(resources, room, tag):
    return [r for r in resources if (room is None or r.room == int(room)) and (tag is None or r.tag == tag)]


def download_resources(resources, selected=None):
    if selected is not None:
        match = next((r for r in resources if r.key == selected), None)
        if match is None:
            raise ValueError("Die gewählte Ressource gehört nicht zur aktuellen Liste.")
        target = Path(tempfile.mkdtemp(prefix="studio-v6-resource-")) / (match.key.replace("/", "-") + ".bin")
        target.write_bytes(match.data)
        return str(target)
    if not resources:
        raise ValueError("Keine Ressourcen für die gewählten Filter.")
    target = Path(tempfile.mkdtemp(prefix="studio-v6-resources-")) / "scumm-ressourcen.zip"
    with ZipFile(target, "w", compression=ZIP_DEFLATED) as archive:
        for resource in sorted(resources, key=lambda row: row.key):
            member = ZipInfo(resource.key + ".bin")
            member.compress_type = ZIP_DEFLATED
            archive.writestr(member, resource.data)
    return str(target)


def build_export_inspection_controls(gr, generated):
    gr.Markdown("### Ressourcen im Spielpaket\nPrüfe ein vorhandenes SCUMM-ZIP, ohne es erneut zu bauen.")
    source = gr.File(label="Anderes SCUMM-Spielpaket (optional)", file_types=[".zip"], type="filepath",
                     elem_id="native-export-inspect-source")
    inspect = gr.Button("Spielpaket prüfen", elem_id="native-export-inspect")
    report = gr.Textbox(label="Prüfergebnis", interactive=False, elem_id="native-export-inspect-status")
    records = gr.State()
    with gr.Row():
        room = gr.Dropdown(label="Raum", choices=[("Alle Räume", "")], value="", elem_id="native-export-inspect-room")
        tag = gr.Dropdown(label="Ressourcentyp", choices=[("Alle Typen", "")], value="", elem_id="native-export-inspect-kind")
    table = gr.Dataframe(headers=["Raum", "Typ", "ID / Position", "Bytes"],
                         datatype=["number", "str", "str", "number"], interactive=False,
                         elem_id="native-export-inspect-table")
    entry = gr.Dropdown(label="Ressource", elem_id="native-export-inspect-entry")
    with gr.Row():
        one = gr.Button("Ressource entnehmen", elem_id="native-export-inspect-one")
        all_visible = gr.Button("Gefilterte Ressourcen als ZIP", elem_id="native-export-inspect-zip")
    download = gr.File(label="Originalressourcen herunterladen", interactive=False,
                       elem_id="native-export-inspect-download")

    def labels(resource):
        number = f"Position {resource.number + 1}" if resource.in_room else f"ID {resource.number}"
        return [resource.room, resource.tag.strip(), number, len(resource.data)]

    def show(resources, room_number, kind):
        rows = matching_resources(resources or (), room_number or None, kind or None)
        values = [labels(row) for row in rows]
        choices = [(f"Raum {room} · {tag} · {number}", row.key)
                   for row, (room, tag, number, _) in zip(rows, values, strict=True)]
        return values, gr.update(choices=choices, value=None), None

    def load(archive, latest_export):
        path = archive or latest_export
        reset_room, reset_kind = [("Alle Räume", "")], [("Alle Typen", "")]
        try:
            if not path:
                raise ValueError("Erst ein Spielpaket bauen oder eine ZIP-Datei wählen.")
            rows = inspect_export(path)
        except (ValueError, OSError) as exc:
            return (None, f"Kein Spielpaket geprüft: {exc}",
                    gr.update(choices=reset_room, value=""), gr.update(choices=reset_kind, value=""),
                    *show(None, None, None))
        rooms = sorted({row.room for row in rows})
        kinds = sorted({row.tag for row in rows})
        return (rows, f"{Path(path).name}: {len(rooms)} Räume, {len(rows)} Ressourcen.",
                gr.update(choices=reset_room + [(f"Raum {r}", str(r)) for r in rooms], value=""),
                gr.update(choices=reset_kind + [(k.strip(), k) for k in kinds], value=""),
                *show(rows, None, None))

    fields = [records, room, tag]
    shown = [table, entry, download]
    inspect.click(load, [source, generated], [records, report, room, tag, *shown],
                  concurrency_id="export-inspector", concurrency_limit=1)
    for control in (room, tag):
        control.input(show, fields, shown, concurrency_id="export-inspector", concurrency_limit=1)

    def download_filtered(resources, room_number, kind, selected=None, *, one_only=False):
        try:
            if one_only and not selected:
                raise ValueError("Bitte eine Ressource aus der Liste auswählen.")
            rows = matching_resources(resources or (), room_number or None, kind or None)
            return download_resources(rows, selected)
        except (ValueError, OSError) as exc:
            raise gr.Error(str(exc)) from exc

    one.click(lambda *args: download_filtered(*args, one_only=True), [*fields, entry], [download],
              concurrency_id="export-inspector", concurrency_limit=1)
    all_visible.click(download_filtered, fields, [download], concurrency_id="export-inspector", concurrency_limit=1)
