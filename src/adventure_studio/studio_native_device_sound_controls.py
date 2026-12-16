"""Gradio panel for one sound ID and independent source files per device."""

from .studio_native_device_sound_preview import accept_device_sound_upload, preview_device_sound_upload

_INPUTS = (
    ("midi", "Einzel-MIDI (ohne Alternativen)"),
    ("gmd", "General MIDI"), ("adl", "AdLib"), ("rol", "Roland / MT-32"),
    ("voc", "Digitalisiertes VOC"), ("spk", "PC-Lautsprecher"),
)
_LABELS = dict(_INPUTS)


def build_device_sound_controls(gr):
    with gr.Accordion("Gerätevarianten für einen Raumsound", open=False):
        gr.Markdown("Übernimm einen vollständigen SOUN-Block aus dem Spielpaket-Inspektor oder wähle einzelne Quelldateien. "
                    "ScummVM spielt die zum Gerät passende Variante, nicht alle gleichzeitig. "
                    "Die Dateien werden nicht zwischen Geräten umgerechnet.")
        identifier = gr.Textbox(label="Gemeinsame Sound-ID", value="DeviceCue", elem_id="native-soun-id")
        sound_block = gr.File(label="Vollständiger SOUN-Block", type="binary", elem_id="native-soun-block")
        files = [gr.File(label=label, type="binary", elem_id=f"native-soun-{kind}")
                 for kind, label in _INPUTS]
        with gr.Row():
            preview_button = gr.Button("Tonvarianten prüfen", elem_id="native-soun-preview")
            apply_button = gr.Button("Als einen Raumsound übernehmen", elem_id="native-soun-adopt",
                                     interactive=False)
        status = gr.Textbox(label="SOUN-Prüfung", interactive=False, elem_id="native-soun-status")
        table = gr.Dataframe(headers=["Gerät", "Bytes", "Prüfsumme"], datatype=["str", "number", "str"],
                             interactive=False, elem_id="native-soun-variants")
    pending = gr.State(None)

    def bind(raw, room, report, scope_from_project, assign_device_asset,
             refresh_native_selectors, native_outputs):
        group = {"concurrency_id": "native-soun-import", "concurrency_limit": 1}

        def review(current, selected, identifier, block, *payloads):
            try:
                if not current or not selected:
                    raise ValueError("Bitte zuerst ein Projekt und einen Raum wählen.")
                selection = dict(zip(_LABELS, payloads, strict=True))
                checked = preview_device_sound_upload(current, selected, identifier, selection,
                                                      sound_block=block, **scope_from_project(current))
                rows = [[_LABELS[row.kind], row.payload_bytes, row.payload_sha256[:12]]
                        for row in checked.rows]
                return (checked, f"{selected}: {identifier}, {len(rows)} Tonvariante(n). Noch nicht übernommen.",
                        rows, gr.update(interactive=True))
            except (TypeError, ValueError, OSError) as error:
                return None, str(error), [], gr.update(interactive=False)

        def adopt(current, selected, identifier, block, *payloads_and_preview):
            *payloads, checked = payloads_and_preview
            try:
                if not current or not selected:
                    raise ValueError("Bitte zuerst ein Projekt und einen Raum wählen.")
                selection = dict(zip(_LABELS, payloads, strict=True))
                asset = accept_device_sound_upload(current, selected, identifier, selection, checked,
                                                  sound_block=block, **scope_from_project(current))
                updated = assign_device_asset(current, asset)
                return (updated, *refresh_native_selectors(updated, selected_room=selected),
                        f"Gerätesound {identifier} in {selected} gespeichert.",
                        None, "", [], gr.update(interactive=False))
            except (TypeError, ValueError, OSError) as error:
                raise gr.Error(str(error)) from error

        inputs = [raw, room, identifier, sound_block, *files]
        outputs = [pending, status, table, apply_button]
        preview_button.click(review, inputs, outputs, **group)
        apply_button.click(adopt, [*inputs, pending], [raw, *native_outputs, report, *outputs], **group)

        def reset():
            return None, "", [], gr.update(interactive=False)

        for item in [room, identifier, sound_block, *files]:
            item.change(reset, None, outputs, show_progress="hidden", **group)

    return bind
