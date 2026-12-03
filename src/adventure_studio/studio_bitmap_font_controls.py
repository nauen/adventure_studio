"""Studio panel to convert indexed glyph art to a downloadable native CHAR."""

from hashlib import sha256
from math import isfinite
from pathlib import Path
from subprocess import CalledProcessError
from tempfile import mkdtemp

from .scumm_native_charset import parse_scummc_charset
from .scumm_toolchain import _tool
from .studio_bitmap_font_conversion import prepare_bitmap_font
from .studio_native_charset_preview import render_charset_contact_sheet


def _slot(value):
    if type(value) not in (int, float) or not isfinite(value) or int(value) != value or not 0 <= value <= 255:
        raise ValueError("Der Startslot muss eine ganze Zahl zwischen 0 und 255 sein.")
    return int(value)


def build_bitmap_font_controls(gr, scummc_path):
    with gr.Accordion("Gezeichnetes BMP in eine SCUMM-Schrift wandeln", open=False):
        gr.Markdown("Wähle ein unkomprimiertes indiziertes BMP. Die letzte Palettenfarbe markiert "
                    "die Glyphenrahmen. Der Startslot bestimmt, welche Zeichenplätze nacheinander "
                    "gefüllt werden. Auch einzelne Sonderglyphen können als CHAR gespeichert werden.")
        source = gr.File(label="Indizierte BMP-Glyphentabelle", file_types=[".bmp"], type="binary",
                         elem_id="native-bitmap-font-source")
        slot = gr.Number(label="Erster Byte-Slot (0–255)", value=32, precision=0,
                         elem_id="native-bitmap-font-slot")
        convert = gr.Button("BMP prüfen und als CHAR bauen", elem_id="native-bitmap-font-preview")
        status = gr.Textbox(label="Bitmap-Schriftprüfung", interactive=False, elem_id="native-bitmap-font-status")
        image = gr.Image(label="Konvertierte Glyphen", interactive=False, elem_id="native-bitmap-font-image")
        download = gr.File(label="Native CHAR-Datei herunterladen", interactive=False,
                           elem_id="native-bitmap-font-download")

    def build(payload, selected_slot, folder):
        try:
            if not isinstance(payload, bytes) or not payload:
                raise ValueError("Bitte zuerst ein indiziertes BMP hochladen.")
            if not isinstance(folder, str) or not folder.strip():
                raise ValueError("Bitte den ScummC-Ordner unter „Spielbares SCUMM-ZIP erzeugen“ eintragen.")
            tool = _tool(Path(folder.strip()), "char")
            prepared = prepare_bitmap_font(payload, _slot(selected_slot), tool)
            slots = [glyph.slot for glyph in prepared.plan.glyphs]
            native = parse_scummc_charset(prepared.char_bytes)
            image = render_charset_contact_sheet(native, slots)
            digest = sha256(prepared.char_bytes).hexdigest()
            target = Path(mkdtemp(prefix="studio-bitmap-glyphs-")) / f"glyphen-{slots[0]}-{slots[-1]}.char"
            target.write_bytes(prepared.char_bytes)
            return (f"{len(slots)} Glyphen in Slots {slots[0]} bis {slots[-1]}; SHA-256 {digest[:12]}. "
                    "CHAR erstellt, keine Spielschrift zugewiesen.", image, str(target))
        except (ValueError, OSError, RuntimeError, CalledProcessError) as error:
            return f"Kein CHAR erzeugt: {error}", None, None

    outputs = [status, image, download]
    options = {"concurrency_id": "native-bitmap-font", "concurrency_limit": 1}
    convert.click(build, [source, slot, scummc_path], outputs, **options)
    for field in [source, slot, scummc_path]:
        field.change(lambda: ("", None, None), None, outputs, show_progress="hidden", **options)
