"""Reuse existing room audio and room presentation without authoring cue scripts."""
from .studio_room_ambience import ambience_sources, prepare_room_ambience, adopt_room_ambience
from .scumm_project import parse_document
from hashlib import sha256

def build_room_ambience(gr):
    with gr.Accordion("Dauerhafte Raumkulisse aus vorhandenem Ton",open=False,elem_id="room-ambience"):
        gr.Markdown("Wähle vorhandenen Originalton und Zielräume. Der Ton startet beim Betreten, wird erst nach Ende erneut gespielt und stoppt beim Verlassen. Optional die Bedienleisten-Farben aus dem Quellraum übernehmen. Im Quellraum kann derselbe Ton ohne Kopie weitergenutzt werden: Wähle den Quellraum als Ziel und die Endung seiner bestehenden Sound-ID. Vorhandene Sounds und Abläufe werden nicht überschrieben.")
        load=gr.Button("Vorhandene Räume und Töne laden",elem_id="room-ambience-load")
        ready=gr.Textbox(label="Auswahlstatus",interactive=False,elem_id="room-ambience-loaded")
        source=gr.Dropdown(label="Originalton im Projekt",elem_id="room-ambience-source")
        targets=gr.Dropdown(label="Zielräume",multiselect=True,elem_id="room-ambience-targets")
        suffix=gr.Textbox(label="Endung der Sound-ID (Raum-ID wird vorangestellt)",value="Wache",elem_id="room-ambience-suffix")
        name=gr.Textbox(label="Name des Hintergrundablaufs",value="Nachtwache",elem_id="room-ambience-name")
        colors=gr.Checkbox(label="Bedienleisten-Farben der Vorlage übernehmen",value=False,elem_id="room-ambience-colors")
        pause=gr.Checkbox(label="In Zwischenszenen pausieren und danach fortsetzen",value=False,elem_id="room-ambience-pause-scene")
        review=gr.Button("Raumkulisse prüfen und anhören",elem_id="room-ambience-review")
        summary=gr.Textbox(label="Geplanter Ablauf",interactive=False,lines=4,elem_id="room-ambience-summary")
        preview=gr.Audio(label="Vorhandener Originalton",interactive=False,elem_id="room-ambience-audio")
        adopt=gr.Button("Geprüfte Raumkulisse übernehmen",interactive=False,elem_id="room-ambience-adopt")
        loaded,ticket=gr.State(None),gr.State(None)
    def bind(native,report):
        serial={"concurrency_id":"room-ambience","concurrency_limit":1}
        def ctx(raw): return sha256(raw.encode()).hexdigest()
        def choose(raw):
            doc=parse_document(raw)
            return ctx(raw),"Räume und Töne geladen.",gr.update(choices=ambience_sources(raw),value=None),gr.update(choices=[r.name for r in doc.rooms],value=[]),None,"",None,gr.update(interactive=False)
        load.click(choose,native,[loaded,ready,source,targets,ticket,summary,preview,adopt],**serial)
        def check(raw,bound,src,dest,end,label,copy,scene_pause):
            try:
                if ctx(raw)!=bound: raise ValueError("Bitte aktuelle Räume und Töne erneut laden.")
                plan=prepare_room_ambience(raw,src,dest,end,label,copy,pause_during_scene=scene_pause)
                return plan.ticket,"\n".join(plan.descriptions)+"\nNoch nicht übernommen.",plan.audio,gr.update(interactive=True)
            except ValueError as exc:
                return None,str(exc),None,gr.update(interactive=False)
        review.click(check,[native,loaded,source,targets,suffix,name,colors,pause],[ticket,summary,preview,adopt],**serial)
        def apply(raw,bound,src,dest,end,label,copy,scene_pause,plan):
            try:
                if ctx(raw)!=bound: raise ValueError("Bitte aktuelle Räume und Töne erneut laden.")
                updated=adopt_room_ambience(raw,src,dest,end,label,copy,plan,pause_during_scene=scene_pause)
            except ValueError as exc: raise gr.Error(str(exc)) from exc
            return updated,"Raumkulisse gespeichert.",None,"",None,"Raumkulisse gespeichert.",gr.update(interactive=False)
        adopt.click(apply,[native,loaded,source,targets,suffix,name,colors,pause,ticket],
                    [native,report,loaded,ready,ticket,summary,adopt],**serial)
    return bind
