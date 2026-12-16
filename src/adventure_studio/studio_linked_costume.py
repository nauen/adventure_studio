"""Reuse an editable classic costume directly from a linked game."""
from dataclasses import replace
from hashlib import sha256

from .scumm_costume_recovery import recover_costume
from .scumm_costume_view import costume_pictures, read_costume_palette, read_costume_picture
from .scumm_project import canonical_json, parse_document


def linked_costume_choices(rows):
    def room(row):
        return f"Raum {row.room}" + (f" ({row.room_name})" if row.room_name else "")

    return (
        [(f"Kostüm {row.number} · abgelegt in {room(row)}", row.key)
         for row in rows if row.tag == "COST" and not row.in_room],
        [(room(row), row.key) for row in rows if row.tag == "PALS" and row.in_room],
    )


def _selection(rows, costume_key, palette_key):
    def unique(key, tag, in_room):
        candidates = [row for row in rows if row.key == key and row.tag == tag and row.in_room == in_room]
        if len(candidates) != 1:
            raise ValueError("Ein Kostüm und die Palette seines Einsatzraums aus demselben Spielpaket wählen.")
        return candidates[0].data

    return unique(costume_key, "COST", False), unique(palette_key, "PALS", True)


def _costume_copy(raw, name, data, palette):
    if not raw or not (name or "").strip():
        raise ValueError("Ein Zielprojekt öffnen und der Kostümkopie einen Namen geben.")
    document = parse_document(raw)
    name = name.strip()
    if any(item.name.casefold() == name.casefold() for item in document.costumes):
        raise ValueError("Der Kostümname wird bereits verwendet. Bitte einen anderen Namen wählen.")
    return document, recover_costume(data, palette, name)


def _ticket(raw, name, costume_key, palette_key, data, palette_data):
    return tuple(sha256(value).hexdigest() for value in
                 (raw.encode(), name.encode(), costume_key.encode(), palette_key.encode(), data, palette_data))


def preview_linked_costume(raw, name, rows, costume_key, palette_key):
    data, palette_data = _selection(rows, costume_key, palette_key)
    palette = read_costume_palette(palette_data)
    _, copy = _costume_copy(raw, name, data, palette)
    image = read_costume_picture(data, *costume_pictures(data)[0]).preview(palette)
    return image, f"{copy.name}: {len(copy.frames)} Bilder, {len(copy.animations)} Animationsgruppen.", _ticket(
        raw, name, costume_key, palette_key, data, palette_data)


def add_linked_costume(raw, name, rows, costume_key, palette_key, ticket):
    data, palette_data = _selection(rows, costume_key, palette_key)
    if not raw or not name or ticket != _ticket(raw, name, costume_key, palette_key, data, palette_data):
        raise ValueError("Bitte die aktuelle Auswahl zuerst in der Vorschau prüfen.")
    document, copy = _costume_copy(raw, name, data, read_costume_palette(palette_data))
    return canonical_json(replace(document, costumes=(*document.costumes, copy)))
