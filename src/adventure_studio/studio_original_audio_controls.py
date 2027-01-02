"""Normal reviewed room sound import from local original WAV files."""
from hashlib import sha256

from .scumm_project import parse_document
from .studio_original_audio import review_original_audio, adopt_original_audio


def build_original_audio(gr):
    with gr.Accordion("Originalton als WAV vorbereiten und übernehmen", open=False, elem_id="original-audio"):
        gr.Markdown("Wähle einen Raum und eine Original-WAV-Datei (PCM, Mono oder Stereo). "
                    "Das Studio mischt und resampelt lokal mit FFmpeg auf native 20 kHz, 8 Bit, Mono. "
                    "Höre die tatsächliche native Fassung vor der Übernahme an. Keine Übertragung an einen Dienst. "
                    "Neue Töne stehen danach in den normalen Interaktions- und Raumkulissenwerkzeugen bereit.")
        load = gr.Button("Gewählten Raum und Originaltöne laden", elem_id="original-audio-load")
        context = gr.Textbox(label="Geladener Zielraum", interactive=False, elem_id="original-audio-context")
        sound = gr.Dropdown(label="Sound-ID wählen oder neue eingeben", allow_custom_value=True, elem_id="original-audio-id")
        source = gr.File(label="Original-WAV", file_types=[".wav"], type="binary", elem_id="original-audio-file")
        replacing = gr.Checkbox(label="Bestehenden Ton ausdrücklich ersetzen (bisherige Zuordnungen bleiben)", value=False,
                               elem_id="original-audio-replace")
        prepare = gr.Button("Native Tonfassung prüfen", elem_id="original-audio-review")
        summary = gr.Textbox(label="Geplanter Import", interactive=False, lines=5, elem_id="original-audio-summary")
        preview = gr.Audio(label="Tatsächliche native Tonfassung", interactive=False, elem_id="original-audio-preview")
        adopt = gr.Button("Geprüften Originalton übernehmen", interactive=False, elem_id="original-audio-adopt")
        loaded, ticket = gr.State(None), gr.State(None)

    def bind(native, room, report, native_selectors, native_outputs):
        serial = {"concurrency_id": "original-room-audio", "concurrency_limit": 1}

        def initialize(raw, selected):
            if not raw or not selected:
                raise gr.Error("Bitte zuerst ein Projekt und einen Raum wählen.")
            doc = parse_document(raw)
            return ((sha256(raw.encode()).hexdigest(),selected), selected,
                    gr.update(choices=[a.id for a in doc.sound_assets if a.room == selected],value=None),
                    False,None,"",None,gr.update(interactive=False))

        load.click(initialize,[native,room],[loaded,context,sound,replacing,ticket,summary,preview,adopt],**serial)

        def check(raw,selected,bound,identity,data,replace_existing):
            try:
                if not raw or (sha256(raw.encode()).hexdigest(),selected)!=bound:
                    raise ValueError("Bitte den aktuellen Raum erneut laden.")
                plan=review_original_audio(raw,selected,identity,data,replace_existing)
                return plan,plan.description,plan.audio,gr.update(interactive=True)
            except (TypeError,ValueError,OSError) as exc:
                return None,str(exc),None,gr.update(interactive=False)

        def apply(raw,selected,bound,identity,data,replace_existing,plan):
            try:
                if not raw or (sha256(raw.encode()).hexdigest(),selected)!=bound:
                    raise ValueError("Bitte den aktuellen Raum erneut laden.")
                updated=adopt_original_audio(raw,selected,identity,data,replace_existing,plan)
                return (updated,*native_selectors(updated,selected_room=selected),
                        f"Originalton für {selected} als {identity} gespeichert.",None,"",None,
                        "Originalton gespeichert.",None,gr.update(interactive=False))
            except (TypeError,ValueError,OSError) as exc:
                raise gr.Error(str(exc)) from exc

        inputs=[native,room,loaded,sound,source,replacing]
        prepare.click(check,inputs,[ticket,summary,preview,adopt],**serial)
        adopt.click(apply,[*inputs,ticket],[native,*native_outputs,report,loaded,context,ticket,summary,preview,adopt],**serial)
    return bind
