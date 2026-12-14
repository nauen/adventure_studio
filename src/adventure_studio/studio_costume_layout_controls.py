"""Normal costume controls for existing pictures, mirroring and layer placement."""

from .studio_actors import costume_layout_context, set_costume_layout


def build_costume_layout_controls(gr, project, costume):
    gr.Markdown("**Bildposition im Kostüm**\n\n"
                "Die Position gilt relativ zum Figuranker. Der Versatz verschiebt nur "
                "danach gezeichnete Ebenen derselben Pose, nicht die Figur. "
                "Positive Werte gehen nach rechts und unten.")
    with gr.Row():
        frame = gr.Dropdown(label="Kostümbild zum Ausrichten", choices=[],
                            elem_id="native-costume-layout-frame", interactive=False)
        mirror = gr.Checkbox(label="West-Ansicht spiegeln", value=False,
                             elem_id="native-costume-layout-mirror", interactive=False)
    with gr.Row():
        x = gr.Number(label="Bildposition X", elem_id="native-costume-layout-x", interactive=False)
        y = gr.Number(label="Bildposition Y", elem_id="native-costume-layout-y", interactive=False)
    with gr.Row():
        next_x = gr.Number(label="Folgende Ebenen: Versatz X",
                           elem_id="native-costume-layout-next-x", interactive=False)
        next_y = gr.Number(label="Folgende Ebenen: Versatz Y",
                           elem_id="native-costume-layout-next-y", interactive=False)
    commit = gr.Button("Bildposition speichern", elem_id="native-costume-layout-save", interactive=False)
    available = gr.State(())
    loaded = gr.State(None)
    fields = [x, y, next_x, next_y, mirror, commit, loaded]

    def choices_for(raw, name, active, previous):
        choices = ()
        if raw and name:
            try:
                choices, _ = costume_layout_context(raw, name, active)
            except ValueError:
                pass
        # A late refresh with the same options must never write an old
        # picture back over an explicit selection.
        if choices == previous:
            return gr.skip(), gr.skip()
        chosen = active if active in choices else (choices[0] if choices else None)
        return gr.update(choices=list(choices), value=chosen, interactive=bool(choices)), choices

    def values(context):
        return (*(gr.update(value=v, interactive=True) for v in context[2:]),
                gr.update(interactive=True), context)

    def form(raw, name, active, previous):
        if raw and name and active:
            try:
                _, context = costume_layout_context(raw, name, active)
                if context[1] == active:
                    return (gr.skip(),) * len(fields) if previous == context else values(context)
            except ValueError:
                pass
        return (*(gr.update(value=None, interactive=False) for _ in range(4)),
                gr.update(value=False, interactive=False), gr.update(interactive=False), None)

    gr.on([project.change, costume.change], choices_for,
          [project, costume, frame, available], [frame, available], trigger_mode="always_last",
          preprocess=False, show_progress="hidden", concurrency_id="costume-layout")
    gr.on([project.change, costume.change, frame.change], form,
          [project, costume, frame, loaded], fields, trigger_mode="always_last",
          preprocess=False, show_progress="hidden", concurrency_id="costume-layout")

    def bind(report):
        def save(raw, name, picture, left, top, dx, dy, mirrored, previous):
            try:
                revised = set_costume_layout(raw, name, picture, left, top, dx, dy, mirrored, previous)
                _, context = costume_layout_context(revised, name, picture)
                return (revised, f"Bildposition für {picture} gespeichert.", *values(context))
            except ValueError as error:
                raise gr.Error(str(error)) from error

        commit.click(save, [project, costume, frame, x, y, next_x, next_y, mirror, loaded],
                     [project, report, *fields], concurrency_id="costume-layout",
                     show_progress="minimal")

    return bind
