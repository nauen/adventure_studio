"""Edit marked native speech on a previously authored VOC dialogue step."""

from math import isfinite

from .studio_classic_voice_marks import edit_voice_native_marks, format_voice_marks


def voice_mark_view(raw, identity, number, language):
    from .scumm_project import VoiceLineStep, parse_document
    from .studio_sequences import _identity

    empty = ([], None, False, "", "Zuerst eine gesprochene Zeile auswählen.", False)
    if (not raw or not identity or type(number) not in (int,float)
            or not isfinite(number) or int(number) != number):
        return empty
    document = parse_document(raw)
    sequence = next((item for item in document.interaction_sequences if _identity(item)==identity),None)
    if sequence is None or not 0 <= int(number) < len(sequence.steps):
        return empty
    step = sequence.steps[int(number)]
    if not isinstance(step,VoiceLineStep) or step.thought:
        return empty
    translations = dict((item.language,item) for item in step.variants)
    choices = [(f"Standardsprache ({document.default_voice_language})",None),
               *[(label.upper(),label) for label in sorted(translations)]]
    selected = language if language in translations else None
    recording = translations[selected] if selected is not None else step
    if recording.sound_id is None:
        return choices,selected,False,"","Dieser Untertitel hat noch keine VOC-Aufnahme.",False
    ticks = recording.native_mouth_ticks
    count = "" if ticks is None else f" · {len(ticks)} Mundmarke(n)"
    info = f"VOC {recording.sound_id}{count}"
    return choices,selected,ticks is not None,format_voice_marks(ticks or ()),info,True


def build_classic_voice_controls(gr):
    with gr.Accordion("Native Sprache und Mundbewegung", open=False, elem_id="native-classic-voice"):
        gr.Markdown("Wähle eine gespeicherte gesprochene Zeile mit VOC-Aufnahme. "
                    "Die Mundmarken wechseln die Sprechpose in Zeitreihenfolge. "
                    "Die Einstellung gilt nur für die gewählte Aufnahme und Sprache.")
        language = gr.Dropdown(label="Aufnahme für Sprache", choices=[], elem_id="native-classic-voice-language")
        enabled = gr.Checkbox(value=False,label="Native Sprachwiedergabe verwenden",
                              elem_id="native-classic-voice-enabled")
        ticks = gr.Textbox(label="Mundmarken in Ticks", placeholder="42, 94, 143",
                           info="Kommagetrennt. Ein leeres Feld verwendet native Sprache ohne explizite Mundwechsel.",
                           elem_id="native-classic-voice-ticks")
        summary = gr.Textbox(label="Gewählte Aufnahme", interactive=False, elem_id="native-classic-voice-summary")
        save = gr.Button("Mundmarken für diese Aufnahme speichern", interactive=False,
                         elem_id="native-classic-voice-save")

    def get_fields(raw, identity, step, selected):
        choices, selected, status, markers, note, available = voice_mark_view(raw,identity,step,selected)
        return gr.update(choices=choices,value=selected),status,markers,note,gr.update(interactive=available)

    def bind(native_state, native_sequence, native_step, native_edit, native_outputs, native_report):
        inputs = [native_state,native_sequence,native_step,language]
        outputs = [language,enabled,ticks,summary,save]
        gr.on([native_state.change,native_sequence.change,native_step.change,language.input],
              get_fields,inputs,outputs,preprocess=False,trigger_mode="always_last",show_progress="hidden")

        def apply(raw,identity,step,selected,yes,marks):
            result=list(native_edit(edit_voice_native_marks,raw,identity,step,yes,marks,selected))
            # Other interaction edits intentionally select step 1. This one
            # edits an existing line so keep that same ordinal in view.
            position=1+native_outputs.index(native_step)
            result[position]=dict(result[position],value=int(step))
            result[-1]="Native Sprachwiedergabe und Mundmarken gespeichert."
            return tuple(result)

        save.click(apply,[*inputs,enabled,ticks],[native_state,*native_outputs,native_report])

    return bind
