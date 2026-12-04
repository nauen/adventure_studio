"""Optional advanced v6 room metadata controls, with no preview of fake alpha."""

from .scumm_room_trns import review_room_trns, verify_room_trns_review


def build_room_trns_controls(gr, selected_value, assign_value):
    with gr.Accordion("Erweiterte Raummetadaten: TRNS-Farbindex",open=False,
                      elem_id="native-room-trns"):
        gr.Markdown("Diese Einstellung schreibt den Raumindex in den nativen Export. "
                    "Gewöhnliche deckende ScummC-Grafik bleibt deckend. "
                    "Das ist nicht der Hintergrundschlüssel eines Objekts.")
        index = gr.Textbox(label="Raum-Palettenplatz (0–255)",placeholder="Leer: Compilerstandard",
                           elem_id="native-room-trns-index")
        review = gr.Button("Raumindex prüfen",elem_id="native-room-trns-review")
        summary = gr.Textbox(label="Raumindex",interactive=False,elem_id="native-room-trns-status")
        adopt = gr.Button("Geprüften Raumindex übernehmen",interactive=False,
                          elem_id="native-room-trns-adopt")
        pending = gr.State()
        selection = gr.State()

    def bind(native_state, native_room, native_report):
        def read(raw,room,shown):
            if not raw or not room:
                return "", "Bitte zuerst Projekt und Raum auswählen.", None, gr.update(interactive=False), None
            stamp=review_room_trns(raw,room,None)[:2]
            # Studio can refresh unchanged native state after a save. Only
            # reset a prepared value when the actual room or revision changes.
            if shown and tuple(shown)==stamp:
                return (gr.skip(),)*5
            saved=selected_value(raw,room)
            message="Compilerstandard" if saved is None else f"Gespeicherter Raumindex: {saved}"
            return "" if saved is None else str(saved),message,None,gr.update(interactive=False),stamp

        def preview(raw,room,value):
            try:
                ticket=review_room_trns(raw,room,value)
                selected_value(raw,room)  # Reject a stale/nonexistent room.
                message="Compilerstandard" if ticket[2] is None else f"Raumindex {ticket[2]}"
                return f"{room}: {message}. Noch nicht übernommen.",ticket,gr.update(interactive=True)
            except ValueError as exc:
                return str(exc),None,gr.update(interactive=False)

        def apply(raw,room,value,checked):
            try:
                index_value=verify_room_trns_review(raw,room,value,checked)
                updated=assign_value(raw,room,index_value)
                message="Compilerstandard" if index_value is None else f"Raumindex {index_value}"
                return updated,f"{room}: {message} gespeichert."
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc

        gr.on([native_state.change,native_room.change],read,[native_state,native_room,selection],
              [index,summary,pending,adopt,selection],show_progress="hidden",trigger_mode="always_last",
              concurrency_id="room-trns-edit")
        inputs=[native_state,native_room,index]
        review.click(preview,inputs,[summary,pending,adopt],concurrency_id="room-trns-edit")
        adopt.click(apply,[*inputs,pending],[native_state,native_report],concurrency_id="room-trns-edit")

    return bind
