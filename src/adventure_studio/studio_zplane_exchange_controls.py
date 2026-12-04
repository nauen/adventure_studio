"""Visual read-only preview and explicit adoption for native ZP0n masks."""

from io import BytesIO
from pathlib import Path
import tempfile

from PIL import Image

from .studio_zplane_exchange import apply_zplane_exchange, review_zplane_exchange


def _source(path):
    if not path:
        raise ValueError("Bitte eine native ZP00–ZP09-Datei auswählen.")
    source = Path(path)
    if source.stat().st_size > 64 * 1024 * 1024:
        raise ValueError("Die Quelldatei überschreitet das Speicherbudget von 64 MiB pro Maske.")
    return source.read_bytes()


def build_zplane_exchange_controls(gr):
    with gr.Accordion("Native Z-Ebene als Bild öffnen", open=False, elem_id="native-zplane-exchange"):
        gr.Markdown("Weiße Pixel verdecken Figuren. Schwarze Pixel lassen sie sichtbar. "
                    "Der Prüfschritt ändert das Projekt nicht. Die geprüfte Ebene lässt sich "
                    "als Bild herunterladen oder ausdrücklich auf die oben gewählte Raumebene übernehmen.")
        file = gr.File(label="Nativer Einzelblock ZP00–ZP09", type="filepath", elem_id="native-zplane-exchange-file")
        use_room = gr.Checkbox(label="Maße des gewählten Raums verwenden", value=True,
                               elem_id="native-zplane-exchange-room-size")
        with gr.Row():
            width = gr.Number(label="Quellbreite", value=320, precision=0, interactive=False,
                              elem_id="native-zplane-exchange-width")
            height = gr.Number(label="Quellhöhe", value=200, precision=0, interactive=False,
                               elem_id="native-zplane-exchange-height")
        review = gr.Button("Native Z-Ebene prüfen", elem_id="native-zplane-exchange-review")
        note = gr.Textbox(label="Ergebnis der Maskenprüfung", interactive=False,
                          elem_id="native-zplane-exchange-status")
        image = gr.Image(label="Vorschau der nativen Z-Ebene", format="png", interactive=False,
                         elem_id="native-zplane-exchange-preview")
        with gr.Row():
            bmp = gr.File(label="Editierbares BMP", elem_id="native-zplane-exchange-bmp")
            png = gr.File(label="Studio-kompatibles PNG", elem_id="native-zplane-exchange-png")
        adopt = gr.Button("Geprüfte Z-Ebene auf den Raum anwenden", interactive=False,
                          elem_id="native-zplane-exchange-adopt")
        ticket = gr.State()

    def clear():
        return "", None, None, None, None, gr.update(interactive=False)

    def verify(raw, room, index, path, w, h, automatic):
        try:
            checked = review_zplane_exchange(raw, room, index, _source(path), w, h, automatic)
            root = Path(tempfile.mkdtemp(prefix="adventure-zplane-"))
            bmp_path = root / f"ZP{checked.mask.index:02d}.bmp"
            png_path = root / f"ZP{checked.mask.index:02d}.png"
            bmp_path.write_bytes(checked.mask.bmp())
            png_bytes = checked.mask.png()
            png_path.write_bytes(png_bytes)
            with Image.open(BytesIO(png_bytes)) as source:
                preview = source.copy()
            preview.thumbnail((960, 600), Image.Resampling.NEAREST)
            return (checked.summary, preview, str(bmp_path), str(png_path), checked.ticket,
                    gr.update(interactive=checked.ticket is not None))
        except (ValueError, OSError) as exc:
            return f"Keine gültige Z-Maske: {exc}", *clear()[1:]

    def bind(native_state, native_room, native_index, native_selectors, native_outputs, native_report):
        inputs = [native_state, native_room, native_index, file, width, height, use_room]
        outputs = [note, image, bmp, png, ticket, adopt]
        for field in (file, width, height, use_room, native_room, native_index):
            field.change(clear, None, outputs, show_progress="hidden", trigger_mode="always_last")
        use_room.input(lambda automatic: [gr.update(interactive=not automatic)] * 2,
                       [use_room], [width, height], show_progress="hidden")
        review.click(verify, inputs, outputs)

        def apply(raw, room, idx, path, w, h, automatic, approved):
            try:
                changed = apply_zplane_exchange(raw, room, idx, _source(path), w, h, automatic, approved)
            except (ValueError, OSError) as exc:
                raise gr.Error(str(exc)) from exc
            return (changed, *native_selectors(changed, selected_room=room),
                    f"Native Z-Maske für {room} gespeichert.",
                    f"{room} / ZP{idx:02d} übernommen.", None, gr.update(interactive=False))

        adopt.click(apply, [*inputs, ticket], [native_state, *native_outputs, native_report, note, ticket, adopt])

    return bind
