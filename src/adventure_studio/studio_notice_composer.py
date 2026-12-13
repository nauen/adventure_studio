"""Ordinary room notice editor controls for further text and live values."""
from .scumm_room_notice import NoticePart


def notice_part_from_choice(reference):
    if isinstance(reference, str) and reference.startswith("var:"):
        return NoticePart("number", reference[4:])
    if isinstance(reference, str) and reference.startswith("caption:"):
        return NoticePart("caption", reference[8:])
    raise ValueError("Bitte einen vorhandenen Spiel- oder Textwert wählen.")


def complete_notice_parts(prefix, reference, suffix, extra):
    """Keep the original single-value form intact when no extra part is used."""
    if not extra:
        return ()
    prefix_parts = (NoticePart("text", prefix),) if prefix else ()
    if reference is not None:
        prefix_parts += (notice_part_from_choice(reference),)
        if suffix:
            prefix_parts += (NoticePart("text", suffix),)
    return (*prefix_parts, *extra)


def part_label(part):
    return part.value if part.kind == "text" else f"[{part.value}]"


def build_notice_composer(gr):
    with gr.Group(visible=False, elem_id="room-notice-composer") as panel:
        gr.Markdown("**Weitere Text- und Wertebausteine**")
        with gr.Row():
            text = gr.Textbox(label="Textbaustein", elem_id="room-notice-part-text")
            source = gr.Dropdown(label="Aktueller Spiel- oder Textwert", elem_id="room-notice-part-value")
        with gr.Row():
            add_text = gr.Button("Text hinzufügen", elem_id="room-notice-part-add-text")
            add_value = gr.Button("Spiel- oder Textwert hinzufügen", elem_id="room-notice-part-add-value")
        preview = gr.Textbox(label="Reihenfolge der Bausteine", interactive=False,
                             elem_id="room-notice-part-preview")
        with gr.Row():
            selected = gr.Dropdown(label="Baustein bearbeiten", elem_id="room-notice-part-select")
            replace_part = gr.Button("Baustein ersetzen", elem_id="room-notice-part-replace")
            earlier = gr.Button("Nach vorn", elem_id="room-notice-part-earlier")
            later = gr.Button("Nach hinten", elem_id="room-notice-part-later")
            delete = gr.Button("Entfernen", elem_id="room-notice-part-delete")
    draft = gr.State(())
    outputs = [draft, selected, preview, text, source]

    def render(parts, index=None):
        options = [(f"{i+1}. {part_label(part)}", i) for i, part in enumerate(parts)]
        chosen = parts[index] if index is not None else None
        value = (("var:" if chosen.kind == "number" else "caption:") + chosen.value
                 if chosen and chosen.kind != "text" else None)
        return (tuple(parts), gr.update(choices=options, value=index), "".join(map(part_label, parts)),
                chosen.value if chosen and chosen.kind == "text" else "", value)

    def bind(native, action, notice_kind, choices):
        action.change(lambda kind: gr.update(visible=kind == notice_kind), [action], [panel],
                      queue=False, show_progress="hidden")
        native.change(lambda raw: gr.update(choices=choices(raw)), [native], [source],
                      trigger_mode="always_last", show_progress="hidden")
        action.input(lambda kind: render(()) if kind != notice_kind else (gr.skip(),) * len(outputs),
                     [action], outputs, queue=False, show_progress="hidden")
        selected.input(lambda parts, index: render(parts, index)[3:], [draft, selected],
                       [text, source], queue=False, show_progress="hidden")
        text.input(lambda: None, [], [source], queue=False, show_progress="hidden")
        source.input(lambda: "", [], [text], queue=False, show_progress="hidden")

        def mutate(raw, parts, index, line, ref, op):
            try:
                if op in ("add-text", "add-value", "replace"):
                    if op == "add-text" or op == "replace" and ref is None:
                        part = NoticePart("text", line)
                    else:
                        if ref not in {value for _, value in choices(raw)}:
                            raise ValueError("Bitte einen vorhandenen Spiel- oder Textwert wählen.")
                        part = notice_part_from_choice(ref)
                    if op != "replace":
                        return render((*parts, part))
                if index is None or not 0 <= index < len(parts):
                    raise ValueError("Bitte zuerst einen Baustein auswählen.")
                changed = list(parts)
                if op == "replace":
                    changed[index] = part
                elif op == "delete":
                    del changed[index]
                    index = None
                else:
                    other = index + (-1 if op == "earlier" else 1)
                    if 0 <= other < len(changed):
                        changed[index], changed[other] = changed[other], changed[index]
                        index = other
                return render(changed, index)
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc

        for button, op in ((add_text, "add-text"), (add_value, "add-value"),
                           (replace_part, "replace"), (earlier, "earlier"), (later, "later"),
                           (delete, "delete")):
            button.click(lambda raw, parts, index, line, ref, operation=op:
                         mutate(raw, parts, index, line, ref, operation),
                         [native, draft, selected, text, source], outputs,
                         concurrency_id="notice-composer", concurrency_limit=1)

    return draft, outputs, render, bind
