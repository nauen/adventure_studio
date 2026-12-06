"""Normal figures-editor controls for a portable classic costume."""

from pathlib import Path
import subprocess
from tempfile import mkdtemp

from .studio_costume_resource import costume_resource_zip


def build_costume_resource_controls(gr, raw_project, selected_costume, scummc_path):
    with gr.Row():
        header = gr.Checkbox(label="Animationsnamen als Datei mitgeben",
                             elem_id="native-costume-download-header")
        header_prefix = gr.Textbox(label="Präfix der Animationsnamen (optional)", visible=False,
                                   elem_id="native-costume-download-prefix")
        export = gr.Button("Kostüm und Farbpalette herunterladen", elem_id="native-costume-resource-button")
    file = gr.File(label="Kostüm-Archiv", interactive=False, elem_id="native-costume-resource-file")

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

    header.input(lambda enabled: gr.update(visible=enabled), [header], [header_prefix],
                 show_progress="hidden")
    export.click(build_archive, [raw_project, selected_costume, scummc_path, header, header_prefix], [file])
