"""Place explicitly declared PCM in the Studio's native sound asset list."""
from math import isfinite

from .studio_raw_pcm_sound import apply_raw_room_sound, export_raw_voc, preview_raw_room_sound


def _sample_rate(rate):
    if type(rate) not in (int, float) or not isfinite(rate) or int(rate) != rate:
        raise ValueError("Bitte eine ganze Abtastrate in Hz eingeben.")
    return int(rate)


def build_raw_pcm_controls(gr):
    with gr.Accordion("Rohes 8-Bit-Mono-PCM als VOC importieren", open=False):
        gr.Markdown("Wähle unverpackte unsigned 8-Bit-Mono-Samples. Rohdaten enthalten keine Rate: "
                    "Gib die Abtastrate an und prüfe vor dem Import die tatsächlich kodierte Rate. "
                    "Das Studio verändert oder resampelt die Samples nicht.")
        pcm = gr.File(label="Rohe PCM-Datei", type="binary",
                      elem_id="native-raw-pcm-file")
        with gr.Row():
            sound_id = gr.Textbox(label="Sound-ID", value="RawVoice", elem_id="native-raw-pcm-id")
            rate = gr.Number(label="Abtastrate in Hz", value=22050, precision=0, elem_id="native-raw-pcm-rate")
            preview_button = gr.Button("PCM prüfen", elem_id="native-raw-pcm-preview")
            apply_button = gr.Button("Als VOC dem Raum zuweisen", interactive=False, elem_id="native-raw-pcm-apply")
        info = gr.Textbox(label="Kodiertes VOC", interactive=False, elem_id="native-raw-pcm-info")
        gr.Markdown("**VOC-Datei herunterladen:** Das ist auch ohne Projekt möglich und ändert keinen Raum.")
        with gr.Row():
            filename = gr.Textbox(label="Dateiname (leer: output.voc)", elem_id="native-raw-pcm-filename")
            standalone = gr.Button("VOC-Datei erstellen", elem_id="native-raw-pcm-convert")
        converted = gr.File(label="VOC herunterladen", interactive=False, elem_id="native-raw-pcm-download")
        conversion_info = gr.Textbox(label="VOC-Downloadstatus", interactive=False, elem_id="native-raw-pcm-download-status")
    pending = gr.State(None)

    def convert(data, requested, requested_name):
        try:
            path, checked = export_raw_voc(data, _sample_rate(requested), requested_name)
            hz = f"{checked.native_hz:.2f}".rstrip("0").rstrip(".").replace(".", ",")
            return path, f"VOC-Datei erstellt: {checked.requested_hz} Hz gewählt, {hz} Hz kodiert. Kein Projekt geändert."
        except (TypeError, ValueError, OSError) as error:
            return None, str(error)

    standalone.click(convert, [pcm, rate, filename], [converted, conversion_info],
                     concurrency_id="standalone-pcm-export", concurrency_limit=1)
    gr.on([pcm.change, rate.input, filename.input], lambda: (None, ""), [], [converted, conversion_info],
          concurrency_id="standalone-pcm-export", concurrency_limit=1, show_progress="hidden")

    def bind(raw, room, report, refresh_native_selectors, native_outputs):
        group = {"concurrency_id": "native-pcm-import", "concurrency_limit": 1}

        def review(current, selected, identifier, data, requested):
            try:
                if not current or not selected:
                    raise ValueError("Bitte zuerst ein Projekt und einen Raum wählen.")
                checked = preview_raw_room_sound(current, selected, identifier, data, _sample_rate(requested))
                hz = f"{checked.native_hz:.2f}".rstrip("0").rstrip(".").replace(".", ",")
                summary = (f"{selected}: {identifier}, {checked.samples} Samples. "
                           f"Gewählt {checked.requested_hz} Hz, kodiert {hz} Hz. Noch nicht importiert.")
                return checked, summary, gr.update(interactive=True)
            except (TypeError, ValueError, OSError) as error:
                return None, str(error), gr.update(interactive=False)

        def adopt(current, selected, identifier, data, requested, checked):
            try:
                if not current or not selected:
                    raise ValueError("Bitte zuerst ein Projekt und einen Raum wählen.")
                updated = apply_raw_room_sound(current, selected, identifier, data, _sample_rate(requested), checked)
                return (updated, *refresh_native_selectors(updated, selected_room=selected),
                        f"PCM für {selected} als VOC unter {identifier} gespeichert.", None, "",
                        gr.update(interactive=False))
            except (TypeError, ValueError, OSError) as error:
                raise gr.Error(str(error)) from error

        inputs = [raw, room, sound_id, pcm, rate]
        preview_button.click(review, inputs, [pending, info, apply_button], **group)
        apply_button.click(adopt, [*inputs, pending],
                           [raw, *native_outputs, report, pending, info, apply_button], **group)
    return bind
