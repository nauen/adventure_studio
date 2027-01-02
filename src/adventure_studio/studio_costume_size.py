"""Rescale an existing native costume while retaining its animation identity."""
from dataclasses import replace
from hashlib import sha256
from PIL import Image, ImageDraw

from .scumm_project import parse_document, canonical_json
from .scumm_costume import validate_costume


def resize_costume(raw, name, percent):
    if type(percent) not in (int, float) or int(percent) != percent or percent <= 0:
        raise ValueError("Bitte eine positive ganzzahlige Figurengröße in Prozent wählen.")
    doc = parse_document(raw)
    old = next((c for c in doc.costumes if c.name == name), None)
    if old is None:
        raise ValueError("Bitte eine vorhandene Figur auswählen.")

    def scale(value):
        return round(value * percent / 100)

    frames = []
    for frame in old.frames:
        width, height = max(1, scale(frame.width)), max(1, scale(frame.height))
        # Native COST uses byte-sized frame dimensions. Validate before allocating.
        if not (1 <= width <= 255 and 1 <= height <= 255):
            raise ValueError("Die native Figurengröße muss je Bild zwischen 1 und 255 Pixeln liegen.")
        indices = Image.frombytes("L", (frame.width, frame.height), frame.pixels)
        pixels = indices.resize((width, height), Image.Resampling.NEAREST).tobytes()
        frames.append(replace(frame, width=width, height=height, pixels=pixels,
                              offset_x=scale(frame.offset_x), offset_y=scale(frame.offset_y),
                              advance_x=scale(frame.advance_x), advance_y=scale(frame.advance_y)))
    changed = replace(old, frames=tuple(frames))
    validate_costume(changed)
    candidate = canonical_json(replace(doc, costumes=tuple(changed if c is old else c for c in doc.costumes)))
    parse_document(candidate)
    return candidate


def size_preview(raw, name, percent):
    candidate = resize_costume(raw, name, percent)
    before = next(c for c in parse_document(raw).costumes if c.name == name)
    after = next(c for c in parse_document(candidate).costumes if c.name == name)
    # Display the same pose at the same magnification and with a fixed foot
    # reference. The screen-space anchor is not recentered after scaling.
    first, second = before.frames[0], after.frames[0]
    left = min(first.offset_x, second.offset_x, 0)
    right = max(first.offset_x + first.width, second.offset_x + second.width, 1)
    top = min(first.offset_y, second.offset_y, 0)
    bottom = max(first.offset_y + first.height, second.offset_y + second.height, 1)
    width, height = right - left + 12, bottom - top + 20
    factor = min(4, max(1, 320 // max(width, height)))
    canvas = Image.new("RGB", (width * factor * 2, height * factor), (38, 42, 48))
    pen = ImageDraw.Draw(canvas)
    for i, frame in enumerate((first, second)):
        rgba = bytes(ch for value in frame.pixels for ch in
                     ((*before.palette[before.palette_first + value], 255) if value else (0, 0, 0, 0)))
        sprite = Image.frombytes("RGBA", (frame.width, frame.height), rgba).resize(
            (frame.width * factor, frame.height * factor), Image.Resampling.NEAREST)
        x, y = (i * width + 6 - left) * factor, (6 - top) * factor
        pen.line((i * width * factor, y, (i+1)*width*factor-1, y), fill=(125, 125, 105))
        canvas.paste(sprite, (x + frame.offset_x * factor, y + frame.offset_y * factor), sprite)
        pen.text((i*width*factor+4, canvas.height-13), f"{frame.width} x {frame.height}", fill=(235,235,225))
    return candidate, canvas, (sha256(raw.encode()).hexdigest(), name, int(percent))


def build_costume_size_controls(gr):
    with gr.Accordion("Gesamte Figur proportional skalieren", open=False, elem_id="costume-size"):
        gr.Markdown("Wähle die vorhandene Figur. Passe alle Bilder, Anker und Vorschübe gemeinsam an; "
                    "vorhandene Bewegungen, Gesten, Farben und Zuordnungen bleiben erhalten. "
                    "Die Perspektive einzelner Räume anschließend mit SCAL prüfen.")
        percent = gr.Number(label="Neue Größe in Prozent der aktuellen Figur", value=125, precision=0,
                            elem_id="costume-size-percent")
        review = gr.Button("Figurengröße vorher/nachher prüfen", elem_id="costume-size-review")
        preview = gr.Image(label="Gleicher Bildmaßstab und Fußanker", interactive=False, elem_id="costume-size-preview")
        status = gr.Textbox(label="Prüfergebnis", interactive=False, elem_id="costume-size-status")
        adopt = gr.Button("Geprüfte Figurengröße übernehmen", interactive=False, elem_id="costume-size-adopt")
        pending = gr.State(None)
    def bind(native, selected, report):
        def plan(raw, name, value):
            try:
                _, image, ticket = size_preview(raw, name, value)
                return image, ticket, "Alle Bilder geprüft. Noch nicht übernommen.", gr.update(interactive=True)
            except ValueError as exc:
                return None, None, str(exc), gr.update(interactive=False)
        def apply(raw, name, value, ticket):
            try:
                if ticket != (sha256(raw.encode()).hexdigest(), name, value):
                    raise ValueError("Bitte die aktuelle Figurengröße erneut prüfen.")
                candidate = resize_costume(raw, name, value)
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc
            return candidate, None, "Figurengröße übernommen.", gr.update(interactive=False), "Figurengröße übernommen."
        review.click(plan, [native, selected, percent], [preview, pending, status, adopt],
                     concurrency_id="costume-size")
        adopt.click(apply, [native, selected, percent, pending], [native, pending, status, adopt, report],
                    concurrency_id="costume-size")
    return bind
