"""One reviewed gesture and all selected dialogue bindings in the figures editor."""
from .studio_named_gesture import prepare_named_gesture, apply_named_gesture, gesture_lines
from .studio_actors import costume_summary


def build_named_gesture_controls(gr):
    with gr.Accordion("Mehrere Bilder als benannte Geste übernehmen", open=False, elem_id="native-named-gesture"):
        gr.Markdown("Oben das Kostüm wählen. PNG-Posen gemeinsam laden; die Dateinamen werden Frame-IDs. "
                    "Die Folge nutzt die angezeigte Bildreihenfolge; Bildnummern können wiederholt werden. "
                    "Eine freie native Animationsnummer wird automatisch gewählt (oder eine weitere Blickrichtung ergänzt). "
                    "Die Geste läuft einmal und kann mehreren Dialogzeilen dieses Kostüms zugewiesen werden. "
                    "Die Vorschau ist ein Editor-GIF, nicht die Laufzeitgeschwindigkeit.")
        files = gr.File(label="PNG-Posen in Abspielreihenfolge", file_types=[".png"],
                        file_count="multiple", type="filepath", elem_id="native-gesture-files")
        name = gr.Textbox(label="Name der Geste", elem_id="native-gesture-name")
        direction = gr.Dropdown(label="Blickrichtung", choices=[("Nord","N"),("Ost","E"),("Süd","S"),("West","W")],
                                value="S", elem_id="native-gesture-direction")
        order = gr.Textbox(label="Bildnummern in Abspielreihenfolge (optional, z. B. 1,2,2,3)",
                           elem_id="native-gesture-order")
        lines = gr.Dropdown(label="Geste in diesen Dialogzeilen starten", multiselect=True,
                            choices=[], value=[], elem_id="native-gesture-lines")
        review = gr.Button("Geste und Dialogzuordnung prüfen", elem_id="native-gesture-review")
        status = gr.Textbox(label="Prüfergebnis", interactive=False, elem_id="native-gesture-status")
        preview = gr.Image(label="Vorschau der einmaligen Geste", format="gif", interactive=False,
                           elem_id="native-gesture-preview")
        adopt = gr.Button("Geprüfte Geste und Dialogzuordnung übernehmen", interactive=False,
                          elem_id="native-gesture-adopt")
        ticket = gr.State(None)

    def bind(native, costume, summary):
        def refresh(raw, selected, current):
            options = gesture_lines(raw, selected)
            valid = {identity for _,identity in options}
            return gr.update(choices=list(options),value=[v for v in (current or []) if v in valid])
        gr.on([native.change,costume.change], refresh,[native,costume,lines],[lines],
              show_progress="hidden",trigger_mode="always_last")

        def check(raw, selected, *args):
            try:
                result = prepare_named_gesture(raw, selected, *args)
                return (f"{len(result.frame_ids)} Bilder, {len(result.commands)} Schritte, "
                        f"{len(args[-1] or [])} Dialogzeilen. Noch nicht übernommen.",
                        str(result.preview),result.ticket,gr.update(interactive=True))
            except (ValueError,OSError) as exc:
                return str(exc),None,None,gr.update(interactive=False)

        def apply(raw,selected,*args):
            try:
                result=apply_named_gesture(raw,selected,*args)
            except (ValueError,OSError) as exc:
                raise gr.Error(str(exc)) from exc
            return result,costume_summary(result,selected),"Geste und Dialogzuordnung gespeichert.",None,gr.update(interactive=False)
        inputs=[native,costume,name,direction,files,order,lines]
        serial={"concurrency_id":"named-gesture","concurrency_limit":1}
        review.click(check,inputs,[status,preview,ticket,adopt],**serial)
        adopt.click(apply,[*inputs,ticket],[native,summary,status,ticket,adopt],**serial)
        # Keep the general report untouched; the own status shows the result.
    return bind
