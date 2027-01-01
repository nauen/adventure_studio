"""Regieblock beside the existing cutscene timeline, with reviewed atomic insertion."""
from .studio_scene_block import KINDS, EGO_SPEAKER, selected_scene, scene_resources, build_staging_step, prepare_scene_block, adopt_scene_block, describe_block, scene_block_shot_preview
from .studio_cutscene_preview import cutscene_preview
from hashlib import sha256
from .studio_screen_overlay import SCREEN_OVERLAY_KIND

def build_scene_block(gr):
    with gr.Accordion("Mehrere Regieschritte gemeinsam einfügen", open=False, elem_id="studio-scene-block"):
        gr.Markdown("Wähle die vorhandene Interaktion oben und lade sie für den Regieentwurf. Bereite Ton, Blickrichtung, Gesten, Sprechzeilen, Vollbildeinstellungen und Pausen in Reihenfolge vor. Neue Sprechzeilen übernehmen die Untertitelposition des Raums und lassen sich danach mit der üblichen Rollenstimme vertonen. Ein großes Original-PNG wird für die Vollbildeinstellung direkt auf 320 × 200 und die vorhandenen stabilen Bildfarben angepasst; die Farbplätze der Figuren bleiben frei. Der Block wird erst nach Prüfung vor dem gewählten Schritt eingefügt. Dialoge, Bedingungen und vorhandene Schritte bleiben erhalten.")
        load_scene = gr.Button("Gewählte Interaktion für den Regieentwurf laden", elem_id="scene-block-load")
        loaded_label = gr.Textbox(label="Geladener Regiekontext", interactive=False, elem_id="scene-block-loaded")
        position = gr.Dropdown(label="Einfügen vor", elem_id="scene-block-position")
        kind = gr.Dropdown(label="Regieaktion", choices=list(KINDS), value="Actor animieren", elem_id="scene-block-kind")
        with gr.Row():
            actor = gr.Dropdown(label="Figur", elem_id="scene-block-actor")
            animation = gr.Dropdown(label="Animation", elem_id="scene-block-animation")
            direction = gr.Dropdown(label="Blickrichtung", choices=[("Nord","N"),("Ost","E"),("Süd","S"),("West","W")], value="S", visible=False, elem_id="scene-block-direction")
        with gr.Row():
            sound = gr.Dropdown(label="Raumton", visible=False, elem_id="scene-block-sound")
            duration = gr.Number(label="Wartebilder oder Sekunden", value=1, precision=0, visible=False, elem_id="scene-block-duration")
        overlay = gr.File(label="Original-PNG für Vollbildeinstellung (320 × 200 Vorschau)",file_types=[".png"],type="filepath",visible=False,elem_id="scene-block-overlay")
        subtitle = gr.Textbox(label="Sprechtext", lines=3, visible=False, elem_id="scene-block-subtitle")
        with gr.Row():
            add = gr.Button("Schritt zum Entwurf hinzufügen", elem_id="scene-block-add")
            undo = gr.Button("Letzten Entwurfsschritt entfernen", elem_id="scene-block-undo")
            clear = gr.Button("Entwurf verwerfen", elem_id="scene-block-clear")
        listing = gr.Textbox(label="Regieentwurf", lines=7, interactive=False, elem_id="scene-block-list")
        review = gr.Button("Gesamtablauf prüfen", elem_id="scene-block-review")
        summary = gr.Textbox(label="Prüfergebnis", interactive=False, elem_id="scene-block-status")
        preview = gr.HTML(elem_id="scene-block-preview")
        shot_preview=gr.Image(label="Vollbildeinstellung in nativer Raumpalette",interactive=False,format="png",elem_id="scene-block-shot-preview")
        adopt = gr.Button("Geprüften Regieblock einfügen", interactive=False, elem_id="scene-block-adopt")
        staged, ticket, loaded = gr.State(None), gr.State(None), gr.State(None)

    def bind(native, selection, action_outputs, publish):
        # Bind the draft explicitly to the chosen interaction. Automatic changes
        # of the surrounding native editor must not rerender its form or clear
        # its resources while the author is choosing from an open dropdown.
        serial={"concurrency_id":"native-step-editor","concurrency_limit":1}
        def choices(raw, selected, previous, draft, current_pos, who, current_animation, current_sound):
            try:
                bound, _ = draft_steps(raw, selected, draft)
                _, scene = selected_scene(raw, selected)
                from .studio_sequences import sequence_steps, sequence_choices
                steps = sequence_steps(raw, selected)
                if previous != bound:
                    current_pos = who = current_animation = current_sound = None
                actors, names, sounds = scene_resources(raw, selected, who)
                actor_choices=[("Spielfigur (Ego – Sprechzeile)",EGO_SPEAKER), *[(a,a) for a in actors]]
                pos = [(f"{i+1}. {label}", i) for i,label in enumerate(steps)] + [("Am Ende", len(scene.steps))]
                label = next(label for label, identity in sequence_choices(raw) if identity == selected)
                return (bound, label,
                        gr.update(choices=pos, value=current_pos if current_pos in {i for _,i in pos} else None),
                        gr.update(choices=actor_choices, value=who if who in (*actors,EGO_SPEAKER) else None),
                        gr.update(choices=names, value=current_animation if current_animation in names else None),
                        gr.update(choices=sounds, value=current_sound if current_sound in sounds else None),
                        None if previous != bound else gr.skip())
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc
        load_scene.click(choices,[native,selection,loaded,staged,position,actor,animation,sound],
                         [loaded,loaded_label,position,actor,animation,sound,overlay],**serial)
        def animations(raw, selected, bound, who, chosen):
            try:
                require_loaded(raw, selected, bound)
                _, names, _ = scene_resources(raw, selected, who)
            except ValueError:
                names = []
            return gr.update(choices=names, value=chosen if chosen in names else None)
        actor.input(animations,[native,selection,loaded,actor,animation],animation,show_progress="hidden")
        def controls(action):
            shot = action==SCREEN_OVERLAY_KIND
            speaking = action=="Gesprochene Zeile"
            return (gr.update(visible=action.startswith("Actor") or speaking),
                    gr.update(visible=action=="Actor animieren"),gr.update(visible=action=="Actor drehen"),
                    gr.update(visible=action.startswith("Sound")),gr.update(visible=shot or action in (KINDS[-2], KINDS[-1])),
                    gr.update(visible=shot),gr.update(visible=speaking))
        kind.input(controls,kind,[actor,animation,direction,sound,duration,overlay,subtitle],show_progress="hidden")
        def context(raw, selected):
            selected_scene(raw, selected)
            return selected, sha256(raw.encode()).hexdigest()
        def require_loaded(raw, selected, bound):
            if context(raw, selected) != bound:
                raise ValueError("Bitte die gewählte Interaktion für den Regieentwurf laden.")
        def draft_steps(raw, selected, draft):
            bound = context(raw, selected)
            if draft is not None and draft[0] != bound:
                raise ValueError("Der Entwurf gehört zu einer anderen Projektfassung oder Interaktion. Bitte verwerfen, bevor du einen neuen Block beginnst.")
            return bound, draft[1] if draft is not None else ()
        def staged_result(draft):
            steps = draft[1] if draft else ()
            return draft, describe_block(steps), "", "", None, None, gr.update(interactive=False)
        draft_outputs=[staged,listing,summary,preview,shot_preview,ticket,adopt]
        def append(raw,selected,loaded_context,draft,k,a,anim,s,d,n,path,text):
            try:
                require_loaded(raw,selected,loaded_context)
                bound,steps=draft_steps(raw,selected,draft)
                doc,scene=selected_scene(raw,selected)
                room=next(room for room in doc.rooms if room.name==scene.room)
                step=build_staging_step(k,a,anim,s,d,n,subtitle=text,speech_placement=room.story_subtitles,overlay_path=path,shot_room=room)
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc
            # The imported shot is now stored in the draft; the upload input
            # is available again for the next original, avoiding stale reuse.
            return (*staged_result((bound,(*steps,step))),None if k==SCREEN_OVERLAY_KIND else gr.skip())
        add.click(append,[native,selection,loaded,staged,kind,actor,animation,sound,direction,duration,overlay,subtitle],
                  [*draft_outputs,overlay],**serial)
        def remove_last(draft):
            if draft and len(draft[1]) > 1:
                return staged_result((draft[0],draft[1][:-1]))
            return staged_result(None)
        undo.click(remove_last,staged,draft_outputs,**serial)
        clear.click(lambda: staged_result(None),[],draft_outputs,**serial)
        def check(raw,selected,loaded_context,pos,draft):
            try:
                require_loaded(raw,selected,loaded_context)
                _,steps=draft_steps(raw,selected,draft)
                plan=prepare_scene_block(raw,selected,pos,steps)
                return (f"{len(steps)} Regieschritte geprüft. Noch nicht eingefügt.",cutscene_preview(plan.candidate,selected),
                        scene_block_shot_preview(raw,selected,steps),plan,gr.update(interactive=True))
            except ValueError as exc:
                return str(exc),"",None,None,gr.update(interactive=False)
        review.click(check,[native,selection,loaded,position,staged],[summary,preview,shot_preview,ticket,adopt],**serial)
        def apply(raw,selected,loaded_context,pos,draft,plan):
            try:
                require_loaded(raw,selected,loaded_context)
                _,steps=draft_steps(raw,selected,draft)
                candidate=adopt_scene_block(raw,selected,pos,steps,plan)
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc
            return {**publish(candidate,selected,int(pos)),staged:None,listing:"",summary:"Regieblock eingefügt. Für einen weiteren Block bitte Interaktion erneut laden.",preview:"",shot_preview:None,ticket:None,loaded:None,loaded_label:"",adopt:gr.update(interactive=False)}
        adopt.click(apply,[native,selection,loaded,position,staged,ticket],[*action_outputs,*draft_outputs,loaded,loaded_label],**serial)
    return bind
