"""Room-editor controls for deliberate import and download of native walkbox data."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from tempfile import mkdtemp

from .studio_walkbox_history_controls import tracked_walkbox_event
from .studio_walkbox_companion_controls import apply_walkbox_upload, build_companion_inputs, preview_walkbox_upload
from .studio_walkbox_exchange import (RoomWalkboxExchange, apply_room_walkbox_exchange,
                                       export_room_walkbox_exchange, preview_room_walkbox_exchange)


@dataclass(frozen=True)
class UploadedWalkboxes:
    file_sha256: str
    preview: RoomWalkboxExchange


def preview_upload(raw, room, payload):
    if not raw or not room or not isinstance(payload, bytes):
        raise ValueError("Bitte einen Raum und eine Walkbox-Datei wählen.")
    preview = preview_room_walkbox_exchange(raw, room, payload)
    return UploadedWalkboxes(sha256(payload).hexdigest(), preview)


def apply_upload(raw, room, payload, pending):
    if pending is None:
        raise ValueError("Keine geprüfte Datei. Bitte zuerst die Vorschau laden.")
    if not isinstance(payload, bytes) or sha256(payload).hexdigest() != pending.file_sha256:
        raise ValueError("Die Datei wurde geändert. Bitte die Vorschau neu laden.")
    return apply_room_walkbox_exchange(raw, room, pending.preview)


def _summary(preview):
    edited = ", ".join(map(str, preview.changed_boxes)) or "keine"
    gates = ", ".join(preview.protected_gates) or "keine"
    routes = "ändern sich" if preview.routes_changed else "bleiben gleich"
    scales = "ändert sich" if preview.scales_changed else "bleibt gleich"
    return (f"{preview.room_name} · {preview.resource.variant}\n"
            f"Walkboxen: {preview.original_count} → {preview.imported_count}; "
            f"geänderte Boxnummern: {edited}.\n"
            f"Routen {routes}. Skalierung {scales}. Geschützte Rätselsperren: {gates}.\n"
            "Noch nicht übernommen.")


def build_walkbox_exchange_controls(gr):
    with gr.Accordion("Laufzonen-Dateien austauschen", open=False):
        gr.Markdown("Lade eine ScummC-Boxdatei oder einen BOXD-Extrakt mit Routen und Skalierung oder nur eine "
                    "SCAL-Datei. Getrennte Routen- und Perspektivdateien kannst du unten ergänzen. "
                    "Prüfe, was sich im gewählten Raum ändert, bevor du übernimmst. "
                    "Nach einer Datei-, Raum- oder Projektänderung erneut prüfen.")
        upload = gr.File(label="ScummC-Datei", type="binary",
                         file_types=[".box", ".boxd", ".scal"], elem_id="native-box-exchange-file")
        routes_upload, scale_upload = build_companion_inputs(gr)
        with gr.Row():
            preview_button = gr.Button("Datei prüfen", elem_id="native-box-exchange-preview")
            apply_button = gr.Button("Geprüfte Daten übernehmen", interactive=False,
                                     elem_id="native-box-exchange-apply")
        info = gr.Textbox(label="Auswirkung auf den gewählten Raum", lines=4,
                          interactive=False, elem_id="native-box-exchange-info")
        with gr.Row():
            download_box = gr.Button("Laufzonen-Datei erzeugen", elem_id="native-box-exchange-export")
            download_scale = gr.Button("SCAL-Datei erzeugen", elem_id="native-box-exchange-export-scale")
        result = gr.File(label="Datei zum Herunterladen", interactive=False,
                         elem_id="native-box-exchange-download")
    pending = gr.State(None)

    def bind(raw, room, report, history=None):
        group = {"concurrency_id": "box-routes-editor", "concurrency_limit": 1}

        def review(current, selected, data, routes, scale):
            try:
                checked = preview_walkbox_upload(current, selected, data, routes, scale)
            except ValueError as error:
                return None, str(error), gr.update(interactive=False)
            return checked, _summary(checked.preview), gr.update(interactive=True)

        def adopt(current, selected, data, routes, scale, checked):
            try:
                changed = apply_walkbox_upload(current, selected, data, routes, scale, checked)
            except ValueError as error:
                raise gr.Error(str(error)) from error
            return (changed, f"Laufzonen-Daten für {selected} im Projekt übernommen.",
                    None, "", gr.update(interactive=False))

        def download(current, selected, scale_only):
            if not current or not selected:
                raise gr.Error("Bitte zuerst ein Projekt und einen Raum wählen.")
            try:
                data = export_room_walkbox_exchange(current, selected, scale_only=scale_only)
                path = Path(mkdtemp(prefix="adventure-studio-boxes-")) / (
                    f"{selected}.scal" if scale_only else f"{selected}.box")
                path.write_bytes(data)
            except (ValueError, OSError) as error:
                raise gr.Error(str(error)) from error
            return str(path)

        # Change events may arrive after an explicit preview, especially
        # while the browser is still settling an upload. They must not
        # erase its server-side confirmation. The apply operation checks
        # the file, room and project again against that confirmation.
        gr.on([raw.change, room.change], lambda: None, [], [result],
              trigger_mode="always_last", show_progress="hidden", **group)
        inputs = [raw, room, upload, routes_upload, scale_upload]
        preview_button.click(review, inputs, [pending, info, apply_button], **group)
        tracked_walkbox_event(apply_button.click, history)(adopt, [*inputs, pending],
                           [raw, report, pending, info, apply_button], **group)
        download_box.click(lambda current, selected: download(current, selected, False),
                           [raw, room], [result], **group)
        download_scale.click(lambda current, selected: download(current, selected, True),
                             [raw, room], [result], **group)

    return bind
