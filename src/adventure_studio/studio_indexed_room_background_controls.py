"""Regular Studio controls for a reviewed exact-palette backdrop import."""
from pathlib import Path

from .studio_indexed_room_background import apply_indexed_background, prepare_indexed_background


def _bytes(path):
    if not path:
        raise ValueError("Bitte einen indizierten Hintergrund auswählen.")
    return Path(path).read_bytes()


def build_indexed_room_background_controls(gr):
    with gr.Accordion("Indizierten Raumhintergrund mit festen Palettenplätzen übernehmen",
                      open=False, elem_id="native-indexed-background"):
        gr.Markdown("Für vorgegebene Palettenplätze, etwa bei einer Wasser- oder Lichtanimation. "
                    "Das Studio behält die Pixelindizes bei und meldet Konflikte mit vorhandenen Objektfarben.")
        file = gr.File(label="Deckender indizierter Hintergrund (BMP oder PNG)", type="filepath",
                       file_types=[".bmp", ".png"], elem_id="native-indexed-background-file")
        expand = gr.Checkbox(label="Raum nach rechts erweitern", value=False,
                             elem_id="native-indexed-background-expand")
        review = gr.Button("Palettenplätze prüfen", elem_id="native-indexed-background-preview")
        result = gr.Textbox(label="Prüfergebnis", interactive=False, elem_id="native-indexed-background-status")
        snapshot = gr.Image(label="Vorschau des geprüften Hintergrunds", format="png", interactive=False)
        apply = gr.Button("Geprüften indizierten Hintergrund übernehmen", interactive=False,
                          elem_id="native-indexed-background-apply")
        ticket = gr.State()

    def clear():
        return "", None, None, gr.update(interactive=False)

    def preview(raw, room, path, grow):
        try:
            if not raw:
                raise ValueError("Bitte zuerst ein Projekt öffnen.")
            verified = prepare_indexed_background(raw, room, _bytes(path), grow)
            art = verified.artwork
            changed = ", ".join(map(str, verified.changed_slots[:12])) or "keine"
            if len(verified.changed_slots) > 12:
                changed += f" und {len(verified.changed_slots)-12} weitere"
            summary = (f"{room}: {art.width} × {art.height} Pixel, {len(art.palette)} Palettenplätze. "
                       f"Geänderte RGB-Plätze: {changed}. Noch nicht übernommen.")
            return summary, art.preview(), verified.ticket, gr.update(interactive=True)
        except (ValueError, OSError) as exc:
            return f"Kein gültiger Hintergrund: {exc}", None, None, gr.update(interactive=False)

    def bind(native_state, native_room, native_selectors, native_outputs, native_report):
        inputs = [native_state, native_room, file, expand]
        outputs = [result, snapshot, ticket, apply]
        for field in (file, expand, native_room):
            field.change(clear, None, outputs, show_progress="hidden")
        review.click(preview, inputs, outputs)

        def adopt(raw, room, path, grow, checked):
            try:
                if not raw:
                    raise ValueError("Bitte zuerst ein Projekt öffnen.")
                updated = apply_indexed_background(raw, room, _bytes(path), grow, checked)
            except (ValueError, OSError) as exc:
                raise gr.Error(str(exc)) from exc
            return (updated, *native_selectors(updated, selected_room=room),
                    f"Indizierter Raumhintergrund für {room} gespeichert.",
                    "Geprüfte Palettenplätze und Pixelindizes übernommen.", None,
                    gr.update(interactive=False))

        apply.click(adopt, [*inputs, ticket],
                    [native_state, *native_outputs, native_report, result, ticket, apply])

    return bind
