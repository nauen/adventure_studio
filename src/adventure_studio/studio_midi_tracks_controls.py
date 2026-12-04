"""Prepare and review MIDI in Studio before using the existing music importer."""
from hashlib import sha256
from pathlib import Path
from tempfile import mkdtemp

from .studio_midi_tracks import edit_midi_tracks, midi_track_overview, read_midi


def _source(path):
    if not path or Path(path).suffix.lower() not in (".mid", ".midi"):
        raise ValueError("Eine MIDI-Datei auswählen.")
    return Path(path).read_bytes()


def _picks(value):
    return tuple(int(item) for item in (value or ()))


def inspect_midi_source(path):
    raw = _source(path)
    midi = read_midi(raw)
    summary = [[row["index"], row["events"], ", ".join(map(str, row["channels"])),
                row["duration_ticks"]] for row in midi_track_overview(raw)]
    root = Path(mkdtemp(prefix="adventure-midi-events-"))
    dump = root / "midi-ereignisse.txt"
    with dump.open("w", encoding="utf-8") as file:
        file.write(f"MIDI-Typ {midi.kind}; Zeitbasis 0x{midi.division:04X}\n")
        for index, track in enumerate(midi.tracks):
            file.write(f"\nSpur {index}\n")
            for event in track.events:
                file.write(f"{event.tick:>10}  {event.message.hex(' ')}\n")
    return f"MIDI-Typ {midi.kind} mit {len(midi.tracks)} Spuren.", summary, str(dump)


def preview_midi_edit(path, strip, merge, desired):
    source = _source(path)
    removed, combined = _picks(strip), _picks(merge)
    output_type = None if desired == "source" else int(desired)
    binary = edit_midi_tracks(source, strip=removed, merge=combined, output_type=output_type)
    out = read_midi(binary)
    checksum = sha256(binary).hexdigest()
    directory = Path(mkdtemp(prefix="adventure-midi-edit-"))
    path = directory / "bearbeitete-musik.mid"
    path.write_bytes(binary)
    ticket = {"source_sha": sha256(source).hexdigest(), "result_sha": checksum, "file": str(path),
              "strip": list(removed), "merge": list(combined), "type": desired}
    status = f"MIDI-Typ {out.kind} mit {len(out.tracks)} Spuren erstellt. SHA-256 {checksum[:12]}."
    return status, str(path), ticket


def checked_midi_for_import(path, strip, merge, desired, ticket):
    source = _source(path)
    if (not ticket or ticket["source_sha"] != sha256(source).hexdigest() or
            ticket["strip"] != list(_picks(strip)) or ticket["merge"] != list(_picks(merge)) or
            ticket["type"] != desired):
        raise ValueError("Bitte die aktuelle Spurauswahl zuerst prüfen.")
    output = Path(ticket["file"]).read_bytes()
    if sha256(output).hexdigest() != ticket["result_sha"]:
        raise ValueError("Die geprüfte MIDI-Ausgabe ist nicht mehr unverändert.")
    return ticket["file"]


def build_midi_track_controls(gr):
    with gr.Accordion("MIDI-Spuren prüfen und bearbeiten", open=False, elem_id="native-midi-editor"):
        source = gr.File(label="MIDI-Quelle", type="filepath", file_types=[".mid", ".midi"],
                         elem_id="native-midi-source")
        input_status = gr.Textbox(label="Quelldatei", interactive=False, elem_id="native-midi-source-status")
        table = gr.Dataframe(headers=["Spur", "Ereignisse", "Kanäle", "Ticks bis Spur-Ende"],
                             datatype=["number", "number", "str", "number"], interactive=False)
        events = gr.File(label="Ereignisliste herunterladen", interactive=False)
        remove = gr.Dropdown(label="Originalspuren entfernen", multiselect=True,
                             elem_id="native-midi-strip")
        merge = gr.Dropdown(label="Originalspuren zusammenführen (erste Auswahl bleibt Ziel)",
                            multiselect=True, elem_id="native-midi-merge")
        kind = gr.Radio([("Wie Quelldatei", "source"), ("Typ 0", "0"), ("Typ 1", "1"), ("Typ 2", "2")],
                        value="source", label="MIDI-Dateityp", elem_id="native-midi-type")
        prepare = gr.Button("MIDI-Variante prüfen und erstellen", elem_id="native-midi-build")
        report = gr.Textbox(label="Bearbeitete MIDI", interactive=False, elem_id="native-midi-status")
        export = gr.File(label="Bearbeitete MIDI herunterladen", interactive=False,
                         elem_id="native-midi-download")
        assign = gr.Button("Geprüfte MIDI der Raummusik zuweisen", elem_id="native-midi-assign")
        ticket = gr.State()

    def inspect(path):
        try:
            status, rows, info = inspect_midi_source(path)
            choices = [(f"Spur {int(row[0])}", str(int(row[0]))) for row in rows]
            return status, rows, info, gr.update(choices=choices, value=[]), gr.update(choices=choices, value=[]), "", None, None
        except (ValueError, OSError) as exc:
            return f"Keine MIDI-Spuren: {exc}", [], None, gr.update(choices=[], value=[]), gr.update(choices=[], value=[]), "", None, None

    source.change(inspect, [source], [input_status, table, events, remove, merge, report, export, ticket])

    def preview(*args):
        try:
            return preview_midi_edit(*args)
        except (ValueError, OSError) as exc:
            return f"Keine MIDI erzeugt: {exc}", None, None

    fields = [source, remove, merge, kind]
    outputs = [report, export, ticket]
    for field in (remove, merge, kind):
        field.input(lambda: ("", None, None), None, outputs, show_progress="hidden")
    prepare.click(preview, fields, outputs)

    def bind(native_state, native_room, music_id, native_music_import, native_outputs, native_report):
        def activate(raw, room, selected_id, path, strip, merge, desired, prepared):
            try:
                midi = checked_midi_for_import(path, strip, merge, desired, prepared)
            except (ValueError, OSError) as exc:
                raise gr.Error(str(exc)) from exc
            return native_music_import(raw, room, selected_id, midi)

        assign.click(activate, [native_state, native_room, music_id, *fields, ticket],
                     [native_state, *native_outputs, native_report])

    return bind
