"""A normal room-editor action for a portable, reviewed room environment."""
from pathlib import Path

from .studio_room_environment import apply_environment, preview_environment


def build_room_environment_controls(gr):
    with gr.Group(elem_id="native-room-environment"):
        gr.Markdown("**Raumumgebung wiederverwenden:** Hintergrund, Tiefenmasken und vorhandene "
                    "Laufbereiche aus einem Studio-Raumpaket gemeinsam übernehmen. "
                    "Gegenstände, Gespräche und Raumverbindungen bleiben im Zielprojekt.")
        file = gr.File(label="Raumumgebung (ZIP)", type="filepath", file_types=[".zip"],
                       elem_id="native-room-environment-file")
        check = gr.Button("Raumumgebung prüfen", elem_id="native-room-environment-preview")
        status = gr.Textbox(label="Prüfergebnis", interactive=False, elem_id="native-room-environment-status")
        view = gr.Image(label="Vorschau der Raumumgebung", interactive=False, format="png")
        adopt = gr.Button("Geprüfte Raumumgebung übernehmen", interactive=False,
                          elem_id="native-room-environment-apply")
        ticket = gr.State()

    def source(path):
        if not path:
            raise ValueError("Bitte zuerst ein Raumumgebungspaket wählen.")
        return Path(path).read_bytes()

    def clear():
        return "", None, None, gr.update(interactive=False)

    def verify(raw, room, path):
        try:
            checked = preview_environment(raw, room, source(path))
            w, h = checked.artwork.width, checked.artwork.height
            paths = (f"{checked.walkbox_count} Laufbereiche" if checked.walkbox_count is not None
                     else "Laufbereiche bleiben erhalten")
            return (f"{room}: {w} × {h}, {checked.mask_count} Tiefenmasken, {paths}. Noch nicht übernommen.",
                    checked.artwork.preview(), checked.ticket, gr.update(interactive=True))
        except (ValueError, OSError, TypeError) as error:
            return f"Kein gültiges Raumumgebungspaket: {error}", None, None, gr.update(interactive=False)

    def bind(native_state, native_room, native_selectors, native_outputs, native_report):
        inputs = [native_state, native_room, file]
        outputs = [status, view, ticket, adopt]
        for field in (file, native_room):
            field.change(clear, None, outputs, show_progress="hidden")
        check.click(verify, inputs, outputs)

        def apply(raw, room, path, checked):
            try:
                updated = apply_environment(raw, room, source(path), checked)
            except (ValueError, OSError, TypeError) as error:
                raise gr.Error(str(error)) from error
            return (updated, *native_selectors(updated, selected_room=room),
                    f"Raumumgebung für {room} gespeichert.", "Geprüfte Raumumgebung übernommen.",
                    None, gr.update(interactive=False))

        adopt.click(apply, [*inputs, ticket], [native_state, *native_outputs, native_report, status, ticket, adopt])

    return bind
