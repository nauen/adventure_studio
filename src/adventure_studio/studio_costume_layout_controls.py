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
    loaded = gr.State(None)
    fields = [frame, x, y, next_x, next_y, mirror, commit, loaded]

    def values(choices, context):
        return (gr.update(choices=list(choices), value=context[1], interactive=True),
                *(gr.update(value=v, interactive=True) for v in context[2:]),
                gr.update(interactive=True), (choices, context))

    def form(raw, name, active_frame, previous):
        if not (raw and name):
            return (gr.update(choices=[], value=None, interactive=False),
                    *(gr.update(value=None, interactive=False) for _ in range(4)),
                    gr.update(value=False, interactive=False),
                    gr.update(interactive=False), None)
        old_choices, old_context = previous or ((), ())
        try:
            choices, context = costume_layout_context(
                raw, name, active_frame if old_context and old_context[0] == name else None)
        except ValueError:
            return (gr.skip(),) * len(fields)
        if old_context == context and active_frame == context[1]:
            if choices != old_choices:
                return (gr.update(choices=list(choices), value=active_frame),
                        *(gr.skip() for _ in fields[1:-1]), (choices, context))
            return (gr.skip(),) * len(fields)
        return values(choices, context)

    gr.on([project.change, costume.change, frame.input], form,
          [project, costume, frame, loaded], fields, trigger_mode="always_last",
          preprocess=False, show_progress="hidden", concurrency_id="costume-layout")

    def bind(report):
        def save(raw, name, picture, left, top, dx, dy, mirrored, previous):
            try:
                reviewed = previous[1] if previous else None
                revised = set_costume_layout(raw, name, picture, left, top, dx, dy, mirrored, reviewed)
                choices, context = costume_layout_context(revised, name, picture)
                return (revised, f"Bildposition für {picture} gespeichert.",
                        *values(choices, context))
            except ValueError as error:
                raise gr.Error(str(error)) from error

        commit.click(save, [project, costume, frame, x, y, next_x, next_y, mirror, loaded],
                     [project, report, *fields], concurrency_id="costume-layout",
                     show_progress="minimal")

    return bind
