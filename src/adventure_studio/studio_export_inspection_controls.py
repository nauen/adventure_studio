"""Normal export-panel controls for inspecting a previously linked game."""
from pathlib import Path
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .scumm_export_inspection import read_export_archive
from .scumm_boxedit_companions import assemble_walkbox_resources, is_scummc_default_walkbox_bundle
from .scumm_native_soun import unpack_linked_sound
from .scumm_room_bitmap import object_frame_image, object_frame_states, object_screen_frame_states, room_background_image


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


def download_room_graphics(resources, room_number):
    from .scumm_room_graphics import room_graphics_archive

    if not resources or not room_number:
        raise ValueError("Bitte ein geprüftes Spielpaket und einen Raum auswählen.")
    room_number = int(room_number)
    data = room_graphics_archive(resources, room_number)
    target = Path(tempfile.mkdtemp(prefix="studio-v6-room-graphics-")) / f"raum-{room_number:03}-grafik.zip"
    target.write_bytes(data)
    return str(target)


def linked_room_walkboxes(resources, room_number):
    if not resources or not room_number:
        raise ValueError("Bitte ein geprüftes Spielpaket und einen Raum auswählen.")
    blocks = {}
    for row in matching_resources(resources, room_number, None):
        if not row.in_room or row.tag not in ("BOXD", "BOXM", "SCAL"):
            continue
        if row.tag in blocks:
            raise ValueError(f"{row.tag} ist im gewählten Raum doppelt vorhanden.")
        blocks[row.tag] = row.data
    if "BOXD" not in blocks:
        raise ValueError("Keine BOXD-Laufbereiche im gewählten Raum.")
    geometry, routes, scales = blocks["BOXD"], blocks.get("BOXM"), blocks.get("SCAL")
    if is_scummc_default_walkbox_bundle(geometry, routes, scales):
        raise ValueError("Der Raum enthält keine angelegten Laufbereiche. ScummC hat nur einen Platzhalter gespeichert.")
    return assemble_walkbox_resources(geometry, route_file=routes, scale_file=scales)


def download_room_walkboxes(resources, room_number):
    data = linked_room_walkboxes(resources, room_number)
    target = Path(tempfile.mkdtemp(prefix="studio-v6-room-boxes-")) / f"raum-{int(room_number):03}-laufbereiche.box"
    target.write_bytes(data)
    return str(target)



def download_room_environment(resources, room_number):
    from .scumm_room_graphics import room_graphics_archive

    number = int(room_number)
    boxes = linked_room_walkboxes(resources, number)
    data = room_graphics_archive(resources, number, walkboxes=boxes)
    target = Path(tempfile.mkdtemp(prefix="studio-v6-room-environment-")) / f"raum-{number:03}-umgebung.zip"
    target.write_bytes(data)
    return str(target)


def object_image_choices(resources, selected):
    room_states = object_frame_states(resources, selected)
    overlay_states = object_screen_frame_states(resources, selected)
    return ([(f"Zustand {state}" + (" · Raumgrafik" if state in overlay_states else ""), f"room:{state}")
             for state in room_states]
            + [(f"Zustand {state} · Transparente Einblendung", f"screen:{state}") for state in overlay_states])


def download_object_frame(resources, selected, image_choice):
    if not selected or image_choice not in {value for _, value in object_image_choices(resources, selected)}:
        raise ValueError("Bitte ein Objektbild und einen verfügbaren Bildzustand auswählen.")
    mode, state_text = image_choice.split(":", 1)
    screen, state = mode == "screen", int(state_text)
    image = object_frame_image(resources, selected, state, screen_overlay=screen)
    stem = selected.replace("/", "-")
    variant = "einblendung" if screen else "bild"
    target = Path(tempfile.mkdtemp(prefix="studio-v6-object-image-")) / f"{stem}-{variant}-{state:02}.png"
    image.save(target)
    return str(target)


def download_object_graphics(resources, selected, image_choice):
    from .scumm_room_graphics import object_graphics_archive

    if not isinstance(image_choice, str) or not image_choice.startswith("room:"):
        raise ValueError("Bitte einen Objektbildzustand für die Raumgrafik auswählen.")
    if not selected or image_choice not in {value for _, value in object_image_choices(resources, selected)}:
        raise ValueError("Bitte ein Objektbild und einen verfügbaren Bildzustand auswählen.")
    state = int(image_choice.removeprefix("room:"))
    data = object_graphics_archive(resources, selected, state)
    stem = selected.replace("/", "-")
    target = Path(tempfile.mkdtemp(prefix="studio-v6-object-graphics-")) / f"{stem}-grafik-{state:02}.zip"
    target.write_bytes(data)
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
    report_file = gr.File(label="Prüfbericht herunterladen (JSON)", interactive=False,
                          elem_id="native-export-inspect-report-file")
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
    with gr.Row():
        graphics_save = gr.Button("Hintergrund und Tiefenmasken als ZIP herunterladen",
                                  interactive=False, elem_id="native-export-room-graphics-save")
        graphics_file = gr.File(label="Raumgrafikpaket (PNG-Dateien)", interactive=False,
                                elem_id="native-export-room-graphics-file")
    with gr.Row():
        walks_save = gr.Button("Laufbereiche als Boxdatei herunterladen", interactive=False,
                               elem_id="native-export-room-box-save")
        walks_file = gr.File(label="Laufbereiche, Routen und Perspektive", interactive=False,
                             elem_id="native-export-room-box-file")
    walks_note = gr.Markdown(visible=False, elem_id="native-export-room-box-note")
    with gr.Row():
        environment_save = gr.Button("Raumumgebung als ZIP herunterladen", interactive=False,
                                     elem_id="native-export-room-environment-save")
        environment_file = gr.File(label="Hintergrund, Tiefenmasken und Laufbereiche", interactive=False,
                                   elem_id="native-export-room-environment-file")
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

    with gr.Group(visible=False, elem_id="native-export-object-images") as object_panel:
        gr.Markdown("**Bild aus diesem Objekt verwenden**")
        object_state = gr.Dropdown(label="Bildzustand", elem_id="native-export-object-state")
        object_save = gr.Button("Objektbild als PNG herunterladen", elem_id="native-export-object-save")
        object_graphics_save = gr.Button("Objektbild mit vorhandenen Tiefenmasken als ZIP herunterladen",
                                         interactive=False, elem_id="native-export-object-graphics-save")
        object_note = gr.Markdown(visible=False)
        object_file = gr.File(label="Objektbild oder Grafikpaket", interactive=False, elem_id="native-export-object-file")

    def object_view(resources, selected):
        if not any(row.key == selected and row.tag == "OBIM" for row in resources):
            return (gr.update(visible=False), gr.update(choices=[], value=None),
                    gr.update(interactive=False), gr.update(interactive=False), gr.update(visible=False), None)
        try:
            choices = object_image_choices(resources, selected)
            return (gr.update(visible=True), gr.update(choices=choices, value=choices[0][1] if choices else None),
                    gr.update(interactive=bool(choices)),
                    gr.update(interactive=bool(choices and choices[0][1].startswith("room:"))),
                    gr.update(visible=not choices,
                              value="Dieses Objektbild kann nur als Originalressource heruntergeladen werden."),
                    None)
        except ValueError:
            return (gr.update(visible=True), gr.update(choices=[], value=None),
                    gr.update(interactive=False), gr.update(interactive=False),
                    gr.update(visible=True, value="Dieses Objektbild kann nur als Originalressource heruntergeladen werden."),
                    None)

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
        walks_ready, walks_status = False, ""
        if room_number:
            try:
                linked_room_walkboxes(resources, room_number)
                walks_ready = True
            except ValueError as exc:
                walks_status = f"Keine direkt importierbare Boxdatei: {exc} Originalblöcke sind einzeln entnehmbar."
        return (values, gr.update(choices=choices, value=None), None, *sound_view((), None), *object_view((), None),
                gr.update(interactive=bool(room_number)), None,
                gr.update(interactive={"RMHD", "RMIM", "PALS"} <= room_tags), None,
                gr.update(interactive={"RMHD", "RMIM", "PALS"} <= room_tags), None,
                gr.update(interactive=walks_ready), None,
                gr.update(value=walks_status, visible=bool(walks_status)),
                gr.update(interactive=walks_ready and {"RMHD", "RMIM", "PALS"} <= room_tags), None)

    def load(archive, latest_export):
        path = archive or latest_export
        reset_room, reset_kind = [("Alle Räume", "")], [("Alle Typen", "")]
        try:
            if not path:
                raise ValueError("Erst ein Spielpaket bauen oder eine ZIP-Datei wählen.")
            inventory = read_export_archive(path, include_room_blocks=False, include_report=True)
            rows = inventory.resources
            target = Path(tempfile.mkdtemp(prefix="studio-v6-inspection-")) / "scumm-pruefbericht.json"
            target.write_bytes(inventory.report)
        except (ValueError, OSError) as exc:
            return (None, None, f"Kein Spielpaket geprüft: {exc}", None,
                    gr.update(choices=reset_room, value=""), gr.update(choices=reset_kind, value=""),
                    *show(None, None, None))
        rooms = {row.room: room_title(row) for row in rows}
        kinds = sorted({row.tag for row in rows})
        return (rows, str(path), f"{Path(path).name}: {len(rooms)} Räume, {len(rows)} Ressourcen.", str(target),
                gr.update(choices=reset_room + [(rooms[r], str(r)) for r in sorted(rooms)], value=""),
                gr.update(choices=reset_kind + [(k.strip(), k) for k in kinds], value=""),
                *show(rows, None, None))

    fields = [records, room, tag]
    sound_fields = [sound_panel, sound_kind, sound_save, sound_note, sound_download]
    object_fields = [object_panel, object_state, object_save, object_graphics_save, object_note, object_file]
    shown = [table, entry, download, *sound_fields, *object_fields, room_save, room_file, image_save, image_file,
             graphics_save, graphics_file, walks_save, walks_file, walks_note, environment_save, environment_file]
    inspect.click(load, [source, generated], [records, checked_archive, report, report_file, room, tag, *shown],
                  concurrency_id="export-inspector", concurrency_limit=1)
    gr.on([source.change, generated.change], lambda: (None, None, None), [], [report_file, graphics_file, environment_file],
          concurrency_id="export-inspector", concurrency_limit=1)
    for control in (room, tag):
        control.input(show, fields, shown, concurrency_id="export-inspector", concurrency_limit=1)

    def entry_view(resources, room_number, kind, selected):
        visible = matching_resources(resources or (), room_number or None, kind or None)
        return (*sound_view(visible, selected), *object_view(visible, selected))

    entry.input(entry_view, [*fields, entry], [*sound_fields, *object_fields],
                concurrency_id="export-inspector", concurrency_limit=1)
    sound_kind.input(lambda: None, [], [sound_download],
                     concurrency_id="export-inspector", concurrency_limit=1)
    object_state.input(lambda state: (gr.update(interactive=bool(state and state.startswith("room:"))), None),
                       [object_state], [object_graphics_save, object_file],
                       concurrency_id="export-inspector", concurrency_limit=1)

    def download_object(resources, room_number, kind, selected, state, *, graphics=False):
        resources = resources or ()
        visible = matching_resources(resources, room_number or None, kind or None)
        try:
            if not any(row.key == selected and row.tag == "OBIM" for row in visible):
                raise ValueError("Das gewählte Objektbild gehört nicht zum aktuellen Filter.")
            return (download_object_graphics if graphics else download_object_frame)(resources, selected, state)
        except (ValueError, OSError) as exc:
            raise gr.Error(str(exc)) from exc

    object_save.click(download_object, [*fields, entry, object_state], [object_file],
                      concurrency_id="export-inspector", concurrency_limit=1)

    object_graphics_save.click(lambda *args: download_object(*args, graphics=True),
                               [*fields, entry, object_state], [object_file],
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

    def selected_room_graphics(resources, room_number):
        try:
            return download_room_graphics(resources, room_number)
        except (ValueError, OSError) as exc:
            raise gr.Error(str(exc)) from exc

    graphics_save.click(selected_room_graphics, [records, room], [graphics_file],
                        concurrency_id="export-inspector", concurrency_limit=1)

    def selected_room_environment(resources, room_number):
        try:
            return download_room_environment(resources, room_number)
        except (ValueError, OSError) as exc:
            raise gr.Error(str(exc)) from exc

    environment_save.click(selected_room_environment, [records, room], [environment_file],
                           concurrency_id="export-inspector", concurrency_limit=1)

    def selected_room_walkboxes(resources, room_number):
        try:
            return download_room_walkboxes(resources, room_number)
        except (ValueError, OSError) as exc:
            raise gr.Error(str(exc)) from exc

    walks_save.click(selected_room_walkboxes, [records, room], [walks_file],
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
