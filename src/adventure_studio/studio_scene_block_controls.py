"""Regieblock beside the existing cutscene timeline, with reviewed atomic insertion."""
from .studio_scene_block import KINDS, selected_scene, scene_resources, build_staging_step, prepare_scene_block, adopt_scene_block, describe_block
from .studio_cutscene_preview import cutscene_preview
from hashlib import sha256

def build_scene_block(gr):
    with gr.Accordion("Mehrere Regieschritte gemeinsam einfügen", open=False, elem_id="studio-scene-block"):
        gr.Markdown("Wähle die vorhandene Interaktion oben. Bereite Ton, Blickrichtung, Gesten und Pausen in Reihenfolge vor. Der Block wird erst nach Prüfung vor dem gewählten Schritt eingefügt. Dialoge, Bedingungen und vorhandene Schritte bleiben erhalten.")
        position = gr.Dropdown(label="Einfügen vor", elem_id="scene-block-position")
        kind = gr.Dropdown(label="Regieaktion", choices=list(KINDS), value="Actor animieren", elem_id="scene-block-kind")
        with gr.Row():
            actor = gr.Dropdown(label="Figur", elem_id="scene-block-actor")
            animation = gr.Dropdown(label="Animation", elem_id="scene-block-animation")
            direction = gr.Dropdown(label="Blickrichtung", choices=[("Nord","N"),("Ost","E"),("Süd","S"),("West","W")], value="S", visible=False, elem_id="scene-block-direction")
        with gr.Row():
            sound = gr.Dropdown(label="Raumton", visible=False, elem_id="scene-block-sound")
            duration = gr.Number(label="Wartebilder oder Sekunden", value=1, precision=0, visible=False, elem_id="scene-block-duration")
        with gr.Row():
            add = gr.Button("Schritt zum Entwurf hinzufügen", elem_id="scene-block-add")
            undo = gr.Button("Letzten Entwurfsschritt entfernen", elem_id="scene-block-undo")
            clear = gr.Button("Entwurf verwerfen", elem_id="scene-block-clear")
        listing = gr.Textbox(label="Regieentwurf", lines=7, interactive=False, elem_id="scene-block-list")
        review = gr.Button("Gesamtablauf prüfen", elem_id="scene-block-review")
        summary = gr.Textbox(label="Prüfergebnis", interactive=False, elem_id="scene-block-status")
        preview = gr.HTML(elem_id="scene-block-preview")
        adopt = gr.Button("Geprüften Regieblock einfügen", interactive=False, elem_id="scene-block-adopt")
        staged, ticket = gr.State(None), gr.State(None)

    def bind(native, selection, action_outputs, publish):
        # Generic native editor refreshes may fire during a long drafting session.
        # They may update choices, but must never erase the staged actions.
        def choices(raw, selected, current_pos, who, current_sound):
            try:
                _, scene = selected_scene(raw, selected)
                from .studio_sequences import sequence_steps
                steps = sequence_steps(raw, selected)
                actors, _, sounds = scene_resources(raw, selected)
                pos = [(f"{i+1}. {label}", i) for i,label in enumerate(steps)] + [("Am Ende", len(scene.steps))]
                return (gr.update(choices=pos, value=current_pos if current_pos in {i for _,i in pos} else None),
                        gr.update(choices=actors, value=who if who in actors else None),
                        gr.update(choices=sounds, value=current_sound if current_sound in sounds else None))
            except ValueError:
                return gr.update(choices=[], value=None), gr.update(choices=[], value=None), gr.update(choices=[], value=None)
        gr.on([native.change, selection.change], choices, [native,selection,position,actor,sound],
              [position,actor,sound], trigger_mode="always_last", show_progress="hidden")
        def animations(raw, selected, who, chosen):
            try: _, names, _ = scene_resources(raw, selected, who)
            except ValueError: names = []
            return gr.update(choices=names, value=chosen if chosen in names else None)
        actor.change(animations,[native,selection,actor,animation],animation,show_progress="hidden")
        def controls(action):
            return (gr.update(visible=action.startswith("Actor")),gr.update(visible=action=="Actor animieren"),gr.update(visible=action=="Actor drehen"),gr.update(visible=action.startswith("Sound")),gr.update(visible=action in (KINDS[-2], KINDS[-1])))
        kind.change(controls,kind,[actor,animation,direction,sound,duration],show_progress="hidden")
        def context(raw, selected):
            selected_scene(raw, selected)
            return selected, sha256(raw.encode()).hexdigest()
        def draft_steps(raw, selected, draft):
            bound = context(raw, selected)
            if draft is not None and draft[0] != bound:
                raise ValueError("Der Entwurf gehört zu einer anderen Projektfassung oder Interaktion. Bitte verwerfen, bevor du einen neuen Block beginnst.")
            return bound, draft[1] if draft is not None else ()
        def staged_result(draft):
            steps = draft[1] if draft else ()
            return draft, describe_block(steps), "", "", None, gr.update(interactive=False)
        draft_outputs=[staged,listing,summary,preview,ticket,adopt]
        def append(raw,selected,draft,k,a,anim,s,d,n):
            try:
                bound,steps=draft_steps(raw,selected,draft)
                step=build_staging_step(k,a,anim,s,d,n)
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc
            return staged_result((bound,(*steps,step)))
        serial={"concurrency_id":"native-step-editor","concurrency_limit":1}
        add.click(append,[native,selection,staged,kind,actor,animation,sound,direction,duration],draft_outputs,**serial)
        def remove_last(draft):
            if draft and len(draft[1]) > 1:
                return staged_result((draft[0],draft[1][:-1]))
            return staged_result(None)
        undo.click(remove_last,staged,draft_outputs,**serial)
        clear.click(lambda: staged_result(None),[],draft_outputs,**serial)
        def check(raw,selected,pos,draft):
            try:
                _,steps=draft_steps(raw,selected,draft)
                plan=prepare_scene_block(raw,selected,pos,steps)
                return f"{len(steps)} Regieschritte geprüft. Noch nicht eingefügt.",cutscene_preview(plan.candidate,selected),plan,gr.update(interactive=True)
            except ValueError as exc:
                return str(exc),"",None,gr.update(interactive=False)
        review.click(check,[native,selection,position,staged],[summary,preview,ticket,adopt],**serial)
        def apply(raw,selected,pos,draft,plan):
            try:
                _,steps=draft_steps(raw,selected,draft)
                candidate=adopt_scene_block(raw,selected,pos,steps,plan)
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc
            return {**publish(candidate,selected,int(pos)),staged:None,listing:"",summary:"Regieblock eingefügt.",preview:"",ticket:None,adopt:gr.update(interactive=False)}
        adopt.click(apply,[native,selection,position,staged,ticket],[*action_outputs,*draft_outputs],**serial)
    return bind
