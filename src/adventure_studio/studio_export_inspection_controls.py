"""Normal export-panel controls for inspecting a previously linked game."""
from pathlib import Path
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .scumm_export_inspection import inspect_export, read_export_archive
from .scumm_native_soun import unpack_linked_sound
from .scumm_room_bitmap import room_background_image


_SOUND_SOURCES = {
    "midi": ("Einzel-MIDI", "mid"), "gmd": ("General MIDI", "mid"),
    "voc": ("Creative Voice", "voc"), "adl": ("AdLib", "adl"),
    "rol": ("Roland", "rol"), "spk": ("PC Speaker", "spk"),
}


def sound_source_type(variant):
    label, extension = _SOUND_SOURCES[variant.kind]
    if extension not in ("mid", "voc") and variant.data.startswith(b"MThd"):
        from .studio_midi_tracks import read_midi
        try:
            read_midi(variant.data)
        except ValueError:
            pass
        else:
            return f"{label} (MIDI-Datei)", "mid"
    return label, extension


def sound_sources(resources, selected):
    match = next((row for row in resources if row.key == selected and row.tag == "SOUN"), None)
    if match is None:
        return None, ()
    return match, unpack_linked_sound(match.data)


def download_sound_source(resources, selected, kind):
    match, variants = sound_sources(resources, selected)
    variant = next((value for value in variants if value.kind == kind), None)
    if not match or variant is None:
        raise ValueError("Bitte eine verfügbare Tonquelle aus der gewählten Ressource auswählen.")
    extension = sound_source_type(variant)[1]
    stem = match.key.replace("/", "-")
    target = Path(tempfile.mkdtemp(prefix="studio-v6-sound-")) / f"{stem}-{kind}.{extension}"
    target.write_bytes(variant.data)
    return str(target)


def room_title(resource):
    return f"Raum {resource.room}" + (f" ({resource.room_name})" if resource.room_name else "")


def matching_resources(resources, room, tag):
    return [r for r in resources if (room is None or r.room == int(room)) and (tag is None or r.tag == tag)]


def download_room_block(archive, room_number):
    if not archive or not room_number:
        raise ValueError("Bitte ein geprüftes Spielpaket und einen Raum auswählen.")
    room = next((entry for entry in read_export_archive(archive).rooms
                 if str(entry.room) == str(room_number)), None)
    if room is None:
        raise ValueError("Der gewählte Raum gehört nicht zum geprüften Spielpaket.")
    target = Path(tempfile.mkdtemp(prefix="studio-v6-room-")) / room.filename
    target.write_bytes(room.data)
    return str(target)


def download_room_background(resources, room_number):
    if not resources or not room_number:
        raise ValueError("Bitte ein geprüftes Spielpaket und einen Raum auswählen.")
    room_number = int(room_number)
    image = room_background_image(resources, room_number)
    target = Path(tempfile.mkdtemp(prefix="studio-v6-room-image-")) / f"raum-{room_number:03}-hintergrund.png"
    image.save(target)
    return str(target)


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
    checked_archive = gr.State()
    with gr.Row():
        room = gr.Dropdown(label="Raum", choices=[("Alle Räume", "")], value="", elem_id="native-export-inspect-room")
        tag = gr.Dropdown(label="Ressourcentyp", choices=[("Alle Typen", "")], value="", elem_id="native-export-inspect-kind")
    with gr.Row():
        room_save = gr.Button("Raumblock herunterladen", elem_id="native-export-inspect-room-block", interactive=False)
        room_file = gr.File(label="Nativer Raumblock (.lflf, kein spielbares Paket)", interactive=False,
                            elem_id="native-export-inspect-room-file")
    with gr.Row():
        image_save = gr.Button("Raumhintergrund als PNG herunterladen", elem_id="native-export-room-image-save",
                               interactive=False)
        image_file = gr.File(label="Indiziertes Raumbild", interactive=False, elem_id="native-export-room-image-file")
    table = gr.Dataframe(headers=["Raum", "Typ", "ID / Position", "Bytes"],
                         datatype=["number", "str", "str", "number"], interactive=False,
                         elem_id="native-export-inspect-table")
    entry = gr.Dropdown(label="Ressource", elem_id="native-export-inspect-entry")
    with gr.Row():
        one = gr.Button("Ressource entnehmen", elem_id="native-export-inspect-one")
        all_visible = gr.Button("Gefilterte Ressourcen als ZIP", elem_id="native-export-inspect-zip")
    download = gr.File(label="Originalressourcen herunterladen", interactive=False,
                       elem_id="native-export-inspect-download")

    with gr.Group(visible=False, elem_id="native-export-sound-sources") as sound_panel:
        gr.Markdown("**Ton aus dieser Ressource verwenden**")
        sound_kind = gr.Dropdown(label="Tonquelle", elem_id="native-export-sound-kind")
        sound_save = gr.Button("Tonquelle herunterladen", elem_id="native-export-sound-save")
        sound_note = gr.Markdown(visible=False)
        sound_download = gr.File(label="Entnommene Tonquelle", interactive=False, elem_id="native-export-sound-file")

    def sound_view(resources, selected):
        try:
            resource, variants = sound_sources(resources or (), selected)
            choices = [(sound_source_type(item)[0], item.kind) for item in variants]
            return (gr.update(visible=resource is not None), gr.update(choices=choices, value=choices[0][1] if choices else None),
                    gr.update(interactive=bool(choices)), gr.update(visible=False), None)
        except ValueError:
            return (gr.update(visible=True), gr.update(choices=[], value=None),
                    gr.update(interactive=False),
                    gr.update(visible=True, value="Dieses Tonformat kann nur als Originalressource heruntergeladen werden."),
                    None)

    def labels(resource):
        number = f"Position {resource.number + 1}" if resource.in_room else f"ID {resource.number}"
        return [resource.room, resource.tag.strip(), number, len(resource.data)]

    def show(resources, room_number, kind):
        rows = matching_resources(resources or (), room_number or None, kind or None)
        values = [labels(row) for row in rows]
        choices = [(f"{room_title(row)} · {tag} · {number}", row.key)
                   for row, (_, tag, number, _) in zip(rows, values, strict=True)]
        room_tags = {r.tag for r in matching_resources(resources or (), room_number, None) if r.in_room} if room_number else set()
        return (values, gr.update(choices=choices, value=None), None, *sound_view((), None),
                gr.update(interactive=bool(room_number)), None,
                gr.update(interactive={"RMHD", "RMIM", "PALS"} <= room_tags), None)

    def load(archive, latest_export):
        path = archive or latest_export
        reset_room, reset_kind = [("Alle Räume", "")], [("Alle Typen", "")]
        try:
            if not path:
                raise ValueError("Erst ein Spielpaket bauen oder eine ZIP-Datei wählen.")
            rows = inspect_export(path)
        except (ValueError, OSError) as exc:
            return (None, None, f"Kein Spielpaket geprüft: {exc}",
                    gr.update(choices=reset_room, value=""), gr.update(choices=reset_kind, value=""),
                    *show(None, None, None))
        rooms = {row.room: room_title(row) for row in rows}
        kinds = sorted({row.tag for row in rows})
        return (rows, str(path), f"{Path(path).name}: {len(rooms)} Räume, {len(rows)} Ressourcen.",
                gr.update(choices=reset_room + [(rooms[r], str(r)) for r in sorted(rooms)], value=""),
                gr.update(choices=reset_kind + [(k.strip(), k) for k in kinds], value=""),
                *show(rows, None, None))

    fields = [records, room, tag]
    sound_fields = [sound_panel, sound_kind, sound_save, sound_note, sound_download]
    shown = [table, entry, download, *sound_fields, room_save, room_file, image_save, image_file]
    inspect.click(load, [source, generated], [records, checked_archive, report, room, tag, *shown],
                  concurrency_id="export-inspector", concurrency_limit=1)
    for control in (room, tag):
        control.input(show, fields, shown, concurrency_id="export-inspector", concurrency_limit=1)

    entry.input(lambda resources, room_number, kind, selected: sound_view(
        matching_resources(resources or (), room_number or None, kind or None), selected),
        [*fields, entry], sound_fields, concurrency_id="export-inspector", concurrency_limit=1)
    sound_kind.input(lambda: None, [], [sound_download],
                     concurrency_id="export-inspector", concurrency_limit=1)

    def selected_room_block(archive, room_number):
        try:
            return download_room_block(archive, room_number)
        except (ValueError, OSError) as exc:
            raise gr.Error(str(exc)) from exc

    room_save.click(selected_room_block, [checked_archive, room], [room_file],
                    concurrency_id="export-inspector", concurrency_limit=1)

    def selected_room_background(resources, room_number):
        try:
            return download_room_background(resources, room_number)
        except (ValueError, OSError) as exc:
            raise gr.Error(str(exc)) from exc

    image_save.click(selected_room_background, [records, room], [image_file],
                     concurrency_id="export-inspector", concurrency_limit=1)

    def download_sound(resources, room_number, kind, selected, source):
        try:
            rows = matching_resources(resources or (), room_number or None, kind or None)
            return download_sound_source(rows, selected, source)
        except (ValueError, OSError) as exc:
            raise gr.Error(str(exc)) from exc

    sound_save.click(download_sound, [*fields, entry, sound_kind], [sound_download],
                     concurrency_id="export-inspector", concurrency_limit=1)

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
