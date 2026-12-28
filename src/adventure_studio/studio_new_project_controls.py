"""Create a separate downloadable draft, leaving the open adventure untouched."""
from pathlib import Path
import tempfile

from .studio_new_project import new_adventure


def build_new_project(gr):
    with gr.Accordion("Neues Abenteuer beginnen", open=False, elem_id="new-adventure"):
        gr.Markdown("Erstelle eine eigene Story mit Startszene, einem ersten Gegenstandsrätsel und optionaler Zielszene. "
                    "Das neue Projekt wird separat gespeichert; das geöffnete Projekt bleibt unverändert. "
                    "Danach kannst du Originalgrafiken, Figuren, Dialoge und Ton im Studio gestalten.")
        fields = [
            gr.Textbox(label="Kapiteltitel", elem_id="new-adventure-chapter"),
            gr.Textbox(label="Handlung und Ziel", lines=2, elem_id="new-adventure-synopsis"),
            gr.Textbox(label="Startszene", elem_id="new-adventure-start"),
            gr.Textbox(label="Beschreibung der Startszene", lines=2, elem_id="new-adventure-start-description"),
            gr.Textbox(label="Zielszene (optional)", elem_id="new-adventure-goal"),
            gr.Textbox(label="Beschreibung der Zielszene", lines=2, elem_id="new-adventure-goal-description"),
            gr.Textbox(label="Erster benötigter Gegenstand", elem_id="new-adventure-item"),
            gr.Textbox(label="Beschreibung des Gegenstands", elem_id="new-adventure-item-description"),
            gr.Textbox(label="Erfolgstext", elem_id="new-adventure-ending"),
        ]
        hero = gr.Checkbox(label="Eigene Spielfigur des geöffneten Projekts übernehmen", value=False,
                           elem_id="new-adventure-hero")
        style = gr.Checkbox(label="Bedienleisten-Farbgestaltung des geöffneten Projekts übernehmen", value=False,
                            elem_id="new-adventure-style")
        create = gr.Button("Separaten Projektentwurf erstellen", elem_id="new-adventure-create")
        status = gr.Textbox(label="Projektentwurf", interactive=False, elem_id="new-adventure-status")
        file = gr.File(label="Neues Studio-Projekt herunterladen", elem_id="new-adventure-download")
    def bind(native):
        def generate(*args):
            try:
                raw = new_adventure(*args[:-3], current_native=args[-3], reuse_hero=args[-2], reuse_style=args[-1])
                path = Path(tempfile.mkdtemp(prefix="adventure-studio-new-")) / "neues-abenteuer.studio.json"
                path.write_text(raw, encoding="utf-8")
                return str(path), "Separates Projekt erstellt. Öffne es als gemeinsames Studio-Projekt und gestalte die Medien."
            except (ValueError, OSError) as exc:
                return None, str(exc)
        create.click(generate, [*fields, native, hero, style], [file,status])
    return bind
