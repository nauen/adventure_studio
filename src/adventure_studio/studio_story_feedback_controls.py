"""Regular room and object authoring for shared story captions and action feedback."""
from .scumm_project import parse_document
from .scumm_speech_placement import SpeechPlacement
from .studio_sequences import author_object_feedback, author_story_subtitles


def _room(raw, name):
    return next((room for room in parse_document(raw).rooms if room.name == name), None) if raw else None


def _object(raw, name, key):
    room = _room(raw, name)
    return next((obj for obj in room.hotspots if obj.id == key), None) if room else None


def build_story_subtitle_controls(gr):
    loaded = gr.State(None)
    with gr.Accordion("Story-Untertitel im Spielbild", open=False, elem_id="room-story-subtitles"):
        gr.Markdown("Position für Dialoge, Beschreibungen und Rätselmeldungen in diesem Raum. "
                    "Eine ausdrücklich positionierte Einzelzeile bleibt unverändert.")
        align = gr.Dropdown(label="Textausrichtung", choices=[("Spielstandard", ""), ("Linksbündig", "left"),
                            ("Zentriert", "center")], value="", interactive=False,
                            elem_id="room-story-subtitle-align")
        with gr.Row():
            x = gr.Number(label="X", precision=0, interactive=False, elem_id="room-story-subtitle-x")
            y = gr.Number(label="Y", precision=0, interactive=False, elem_id="room-story-subtitle-y")
            right = gr.Number(label="Rechte Textgrenze (optional)", precision=0, interactive=False,
                              elem_id="room-story-subtitle-right")
        save = gr.Button("Story-Untertitel speichern", interactive=False, elem_id="room-story-subtitle-save")

    def selection(raw, name):
        room = _room(raw, name)
        return (name, room.story_subtitles) if room else None

    def load(raw, name, previous):
        context = selection(raw, name)
        if context == previous:
            return (gr.skip(),) * 6
        p = context[1] if context else None
        return (context, gr.update(value=p.alignment if p else "", interactive=context is not None),
                gr.update(value=p.x if p else 160, interactive=p is not None),
                gr.update(value=p.y if p else 18, interactive=p is not None),
                gr.update(value=p.clip_right if p else 304, interactive=p is not None),
                gr.update(interactive=context is not None))

    def apply(raw, name, context, direction, px, py, bound):
        try:
            if context is None or selection(raw, name) != tuple(context):
                raise ValueError("Bitte den aktuellen Raum erneut laden.")
            p = SpeechPlacement.from_form(px, py, direction, bound) if direction else None
            return author_story_subtitles(raw, name, p), "Story-Untertitel gespeichert."
        except ValueError as exc:
            raise gr.Error(str(exc)) from exc

    def bind(native, room, report):
        gr.on([native.change, room.change], load, [native, room, loaded],
              [loaded, align, x, y, right, save], trigger_mode="always_last",
              concurrency_id="story-subtitle-edit", show_progress="hidden")
        align.input(lambda value: tuple(gr.update(interactive=bool(value)) for _ in range(3)),
                    align, [x, y, right], show_progress="hidden")
        save.click(apply, [native, room, loaded, align, x, y, right], [native, report],
                   concurrency_id="story-subtitle-edit")
    return bind


def build_object_feedback_controls(gr):
    loaded = gr.State(None)
    with gr.Accordion("Rückmeldungen zu diesem Gegenstand", open=False, elem_id="object-feedback"):
        gr.Markdown("Leer lassen, wenn keine zusätzliche Meldung erscheinen soll. "
                    "Die erfolgreiche Inventarkombination und vorhandene Use-Regeln bleiben unverändert.")
        reload = gr.Button("Gewählten Gegenstand laden", elem_id="object-feedback-load")
        context_label = gr.Textbox(label="Geladener Gegenstand", interactive=False, elem_id="object-feedback-context")
        pickup = gr.Textbox(label="Text beim Aufheben", lines=2, interactive=False,
                            elem_id="object-pickup-text")
        miss = gr.Textbox(label="Text bei unpassendem Inventargegenstand", lines=2, interactive=False,
                          elem_id="object-use-miss-text")
        save = gr.Button("Objektrückmeldungen speichern", interactive=False, elem_id="object-feedback-save")

    def selection(raw, room, key):
        obj = _object(raw, room, key)
        return (room, key, obj.pickup, obj.pickup_text, obj.use_miss_text) if obj else None

    def load(raw, room, key, previous):
        context = selection(raw, room, key)
        if context == previous:
            return (gr.skip(),) * 5
        return (context, f"{room} / {key}" if context else "", gr.update(value=(context[3] or "") if context else "",
                                   interactive=bool(context and context[2])),
                gr.update(value=(context[4] or "") if context else "", interactive=context is not None),
                gr.update(interactive=context is not None))

    def apply(raw, room, key, context, pickup_text, miss_text):
        try:
            if context is None or selection(raw, room, key) != tuple(context):
                raise ValueError("Bitte den aktuellen Gegenstand erneut laden.")
            return author_object_feedback(raw, room, key, pickup_text.strip() or None,
                                          miss_text.strip() or None), "Objektrückmeldungen gespeichert."
        except ValueError as exc:
            raise gr.Error(str(exc)) from exc

    def bind(native, room, obj, report):
        gr.on([native.change, room.change, obj.change], load, [native, room, obj, loaded],
              [loaded, context_label, pickup, miss, save], trigger_mode="always_last",
              concurrency_id="story-feedback-edit", show_progress="hidden")
        reload.click(lambda raw, room, key: load(raw, room, key, None), [native, room, obj],
                     [loaded, context_label, pickup, miss, save],
                     concurrency_id="story-feedback-edit", show_progress="hidden")
        save.click(apply, [native, room, obj, loaded, pickup, miss], [native, report],
                   concurrency_id="story-feedback-edit")
    return bind
