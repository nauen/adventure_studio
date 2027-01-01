"""Normal figures-editor import of named editable Studio costume resources."""
from pathlib import Path
from hashlib import sha256
from .scumm_project import parse_document
from .studio_editable_costume import (
    editable_costume_choices, prepare_editable_costume_copy, adopt_editable_costume_copy,
)


def build_editable_costume_controls(gr,raw_project):
    with gr.Accordion("Editierbares Kostüm aus eigenem Studio-Projekt übernehmen",open=False,elem_id="editable-costume-copy"):
        gr.Markdown("Wähle ein eigenes .studio.json-Projekt und eine benannte Original-Costume. "
                    "Die Bilder, Anker, Ebenen, Paletten und benannten Animationen werden kopiert, ohne native Ressourcen zu rekonstruieren. "
                    "Du kannst die Kopie einer vorhandenen Zielfigur zuweisen; ihre Position und Dialogbindung bleiben erhalten. "
                    "Das Quellprojekt bleibt unverändert. Nach einem Dateiwechsel erneut Quellkostüme laden. "
                    "Erst die geprüfte Übernahme ändert das Zielprojekt.")
        source=gr.File(label="Eigenes editierbares Quellprojekt",file_types=[".json"],type="filepath",elem_id="editable-costume-source")
        load=gr.Button("Quellkostüme laden",elem_id="editable-costume-load")
        ready=gr.Textbox(label="Quellstatus",interactive=False,elem_id="editable-costume-loaded")
        source_name=gr.Dropdown(label="Benannte Costume aus Quellprojekt",choices=[],elem_id="editable-costume-source-name")
        target_name=gr.Textbox(label="Neue Costume-ID im Zielprojekt",elem_id="editable-costume-target-name")
        actor=gr.Dropdown(label="Optionale vorhandene Zielfigur",choices=[],elem_id="editable-costume-actor")
        check=gr.Button("Kopie und Zuordnung prüfen",elem_id="editable-costume-preview")
        status=gr.Textbox(label="Geprüfte Kopie",interactive=False,lines=6,elem_id="editable-costume-status")
        picture=gr.Image(label="Vorschau der Original-Costume",interactive=False,elem_id="editable-costume-image")
        adopt=gr.Button("Geprüfte Kopie übernehmen",interactive=False,elem_id="editable-costume-adopt")
        source_loaded,ticket=gr.State(None),gr.State(None)
    serial={"concurrency_id":"editable-costume-copy","concurrency_limit":1}

    def cleared():
        return (None,"",gr.update(choices=[],value=None),gr.update(choices=[],value=None),
                None,"",None,gr.update(interactive=False))

    def get_source(path):
        if not path:raise ValueError("Bitte eigenes Studio-Projekt wählen.")
        return Path(path).read_text(encoding="utf-8")

    def load_source(raw,path):
        try:
            if not raw:raise ValueError("Bitte zuerst ein Zielprojekt öffnen.")
            text=get_source(path);costumes=editable_costume_choices(text)
            if not costumes:raise ValueError("Das Quellprojekt enthält keine eigenen Costumes.")
            choices=[("Nur Kopie anlegen",None),*((a.id,a.id) for a in parse_document(raw).actors)]
            return (sha256(text.encode()).hexdigest(),f"{len(costumes)} editierbare Costumes geladen.",
                    gr.update(choices=costumes,value=None),gr.update(choices=choices,value=None),
                    None,"",None,gr.update(interactive=False))
        except (ValueError,OSError) as exc:
            fields=cleared()
            return fields[:1]+(str(exc),)+fields[2:]

    def review(raw,path,loaded,choice,name,actor_id):
        try:
            text=get_source(path)
            if sha256(text.encode()).hexdigest()!=loaded:
                raise ValueError("Bitte das aktuelle Quellprojekt erneut laden.")
            preview=prepare_editable_costume_copy(raw,text,choice,name,actor_id)
            return preview.ticket,"NOCH NICHT ÜBERNOMMEN\n"+preview.summary,preview.image,gr.update(interactive=True)
        except (ValueError,OSError) as exc:
            return None,str(exc),None,gr.update(interactive=False)

    def bind(native_asset_edit,native_outputs):
        def apply(raw,path,loaded,choice,name,actor_id,checked):
            try:
                text=get_source(path)
                if sha256(text.encode()).hexdigest()!=loaded:
                    raise ValueError("Bitte das aktuelle Quellprojekt erneut laden.")
                result=native_asset_edit(adopt_editable_costume_copy,raw,text,choice,name,actor_id,checked)
            except (ValueError,OSError) as exc:
                raise gr.Error(str(exc)) from exc
            return (*result,None,f"Editierbare Costume {name.strip()} übernommen.",None,gr.update(interactive=False))
        # A File.change event can arrive after the explicit load and clear
        # its just-loaded choices. The source hash already guards both
        # review and adoption against a different uploaded file. Only the
        # explicit load resets the saved selection and preview.
        load.click(load_source,[raw_project,source],[source_loaded,ready,source_name,actor,ticket,status,picture,adopt],**serial)
        check.click(review,[raw_project,source,source_loaded,source_name,target_name,actor],
                    [ticket,status,picture,adopt],**serial)
        adopt.click(apply,[raw_project,source,source_loaded,source_name,target_name,actor,ticket],
                    [*native_outputs,ticket,status,picture,adopt],**serial)
    return bind
