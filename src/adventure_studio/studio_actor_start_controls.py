"""Edit initial animation for the same figure selected in the placement tool."""

from .scumm_project import parse_document
from .studio_actors import set_actor_initial_animation
from .studio_sequences import actor_animations


def start_animation_context(raw, actor_id):
    actor = next((item for item in parse_document(raw).actors if item.id == actor_id), None) if raw else None
    if actor is None:
        return None
    choices = tuple(dict.fromkeys(actor_animations(raw, actor.id)))
    return actor.id, choices, actor.initial_animation


def edit_start_animation(raw, actor_id, animation, seen):
    context = start_animation_context(raw, actor_id)
    if context is None or context != seen:
        raise ValueError("Bitte zuerst die Startanimation der ausgewählten Figur laden.")
    if animation is not None and animation not in context[1]:
        raise ValueError("Die Startanimation gehört nicht zur ausgewählten Figur.")
    return set_actor_initial_animation(raw, actor_id, animation)


def build_actor_start_controls(gr, project, placement_actor):
    summary = gr.Markdown("Wähle die Figur für ihre Startanimation.",
                          elem_id="native-actor-start-context")
    with gr.Row():
        animation = gr.Dropdown(label="Startanimation", choices=[("Keine Startanimation", None)],
                                interactive=False, elem_id="native-actor-start-animation")
        save = gr.Button("Startanimation speichern", interactive=False, elem_id="native-actor-start-save")
    loaded = gr.State(None)
    fields = [summary, animation, save, loaded]

    def render(state):
        if state is None:
            return ("Wähle die Figur für ihre Startanimation.",
                    gr.update(choices=[("Keine Startanimation", None)], value=None, interactive=False),
                    gr.update(interactive=False), None)
        actor, options, stored = state
        return (f"Startanimation für {actor}",
                gr.update(choices=[("Keine Startanimation", None), *((name, name) for name in options)],
                          value=stored, interactive=True),
                gr.update(interactive=True), state)

    def form(raw, actor, previous):
        state = start_animation_context(raw, actor)
        return (gr.skip(),) * len(fields) if state == previous else render(state)

    gr.on([project.change, placement_actor.change], form,
          [project, placement_actor, loaded], fields, trigger_mode="always_last",
          preprocess=False, show_progress="hidden", concurrency_id="actor-start-animation")

    def bind(report):
        def commit(raw, actor, chosen, previous):
            try:
                revised = edit_start_animation(raw, actor, chosen, previous)
                return (revised, f"Startanimation für {actor} gespeichert.",
                        *render(start_animation_context(revised, actor)))
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc

        save.click(commit, [project, placement_actor, animation, loaded],
                   [project, report, *fields], concurrency_id="actor-start-animation",
                   show_progress="minimal")

    return bind
