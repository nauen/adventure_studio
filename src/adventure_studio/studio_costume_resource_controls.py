"""Normal figures-editor controls for a portable classic costume."""

from pathlib import Path
import subprocess
from tempfile import mkdtemp

from .studio_costume_resource import costume_resource_zip


def build_costume_resource_controls(gr, raw_project, selected_costume, scummc_path):
    with gr.Row():
        header = gr.Checkbox(label="Animationsnamen als Datei mitgeben",
                             elem_id="native-costume-download-header")
        header_prefix = gr.Textbox(label="Präfix für mitgegebene Animationsnamen (optional)",
                                   elem_id="native-costume-download-prefix")
        export = gr.Button("Kostüm und Farbpalette herunterladen", elem_id="native-costume-resource-button")
    file = gr.File(label="Kostüm-Archiv", interactive=False, elem_id="native-costume-resource-file")

    from .studio_costume_palette_fit import prepare_costume_palette_fit, adopt_costume_palette_fit
    with gr.Accordion("Kostümfarben bei voller Raumpalette anpassen", open=False, elem_id="costume-palette-fit"):
        gr.Markdown("Wenn ein detailliertes Kostüm wegen der nativen 256-Farben-Raumpalette nicht exportierbar ist, prüfe die aktuell gewählte Costume. Nur tatsächlich fehlende Farben werden mit der nächstgelegenen stabilen Projektfarbe ersetzt. Links Original, rechts Vorschlag an der am stärksten betroffenen Pose. Andere Figuren, Bilder, Animationen und Räume bleiben unverändert. Ohne ausdrückliche Übernahme ändert sich nichts.")
        fit_review=gr.Button("Gewählte Costume prüfen",elem_id="costume-palette-fit-review")
        fit_result=gr.Textbox(label="Geprüfte Farbänderungen",lines=4,interactive=False,elem_id="costume-palette-fit-status")
        fit_image=gr.Image(label="Original und Vorschlag",interactive=False,elem_id="costume-palette-fit-preview")
        fit_apply=gr.Button("Geprüfte Farben übernehmen",interactive=False,elem_id="costume-palette-fit-adopt")
        fit_ticket=gr.State(None)

    def check_palette(raw,name):
        try:
            if not raw or not name:raise ValueError("Bitte vorhandene Costume wählen.")
            review=prepare_costume_palette_fit(raw,name)
            return review.ticket,review.summary,review.image,gr.update(interactive=bool(review.changes))
        except ValueError as error:
            return None,str(error),None,gr.update(interactive=False)

    def apply_palette(raw,name,ticket):
        try:
            updated=adopt_costume_palette_fit(raw,name,ticket)
        except ValueError as error:
            raise gr.Error(str(error)) from error
        return updated,None,"Geprüfte Kostümfarben übernommen.",None,gr.update(interactive=False)

    serial={"concurrency_id":"costume-palette-fit","concurrency_limit":1}
    fit_review.click(check_palette,[raw_project,selected_costume],[fit_ticket,fit_result,fit_image,fit_apply],**serial)
    fit_apply.click(apply_palette,[raw_project,selected_costume,fit_ticket],
                    [raw_project,fit_ticket,fit_result,fit_image,fit_apply],**serial)

    def build_archive(raw, name, tools_path, include_header, prefix):
        if not raw or not name:
            raise gr.Error("Bitte zuerst ein vorhandenes Kostüm auswählen.")
        if not tools_path or not tools_path.strip():
            raise gr.Error("Bitte zuerst den ScummC-Installationsordner angeben.")
        try:
            archive = costume_resource_zip(raw, name, Path(tools_path.strip()),
                                           header_prefix=(prefix or "").strip() if include_header else None)
        except (ValueError, OSError, subprocess.CalledProcessError) as error:
            raise gr.Error(f"Das Kostüm konnte nicht exportiert werden: {error}") from error
        path = Path(mkdtemp(prefix="adventure-studio-costume-")) / f"{name}.zip"
        path.write_bytes(archive)
        return str(path)

    export.click(build_archive, [raw_project, selected_costume, scummc_path, header, header_prefix], [file])
