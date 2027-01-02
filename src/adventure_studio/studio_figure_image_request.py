"""A visible provider brief for the exact selected native direction-sheet workflow."""
import json
from .scumm_project import parse_document
from .story_document import parse_story_document


def figure_image_request(story_raw, raw, costume_name, actor_id, create_new,
                         width, height, gesture, design, stage):
    if (not raw or not isinstance(design,str) or not design.strip()
            or stage not in ("walk","speech") or type(gesture) is not bool):
        raise ValueError("Bitte Figurenbeschreibung, Ziel und Bildbogen wählen.")
    if any(type(n) not in (int,float) or int(n)!=n or n<1 for n in (width,height)):
        raise ValueError("Bitte gültige native Framegröße wählen.")
    doc=parse_document(raw)
    if create_new and actor_id is not None:
        actors=[a for a in doc.actors if a.id==actor_id]
        if not actors:
            raise ValueError("Bitte vorhandene Story-Figur wählen.")
    else:
        actors=[a for a in doc.actors if not create_new and a.costume==costume_name]
    story=parse_story_document(story_raw) if story_raw else None
    roles=[]
    for actor in actors:
        character=next((c for c in story.characters if actor.id=="Speaker"+c.id
                        and c.scene_id==actor.room),None) if story else None
        roles.append({"actor":actor.id,"name":actor.display_name or actor.id,
                      "role":character.description if character else ""})
    columns=["Stand","Schritt-Kontakt","Durchgang","Gegenschritt"] if stage=="walk" else [
        "Neutral im Stand","Sprechpose im Stand",*(["Signalpose im Stand"] if gesture else [])]
    return json.dumps({
        "costume":costume_name,"target_roles":roles or [{"name":"Spielfigur"}],
        "design":design.strip(),"native_size":[int(width),int(height)],
        "rows":["Ost / rechts","West / links","Süd / vorne","Nord / hinten"],
        "columns":columns,
        "reference_instruction":("Originale eigenständige Figur konsistent entwerfen." if stage=="walk" else
            "Den angezeigten Laufbogen als Identitätsreferenz verwenden: exakt dieselbe Figur, Kleidung und Proportionen."),
        "art_direction":"Eigenständige hochwertige klassische Point-and-Click-Pixel-Art, klare Silhouette, ausdrucksstarke natürliche Posen. Exakt ein transparenter PNG-Bogen mit den angegebenen Zeilen und Spalten in dieser Reihenfolge. Jede Ganzkörperpose mit Füßen auf derselben Grundlinie, genügend echten transparenten Rändern und Zwischenräumen; keine Beschriftung, Rahmen, Kulisse, Duplikatfiguren oder überlappende Zellen."
    },ensure_ascii=False,indent=2)
