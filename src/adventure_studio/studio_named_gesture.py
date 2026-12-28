"""Review a batch of PNG poses as one reusable native speaker gesture."""
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import re
from tempfile import mkdtemp

from .scumm_project import parse_document
from .studio_actors import add_costume_frame, set_costume_animation, render_costume_preview
from .studio_sequences import _dialogue_animation_targets, edit_dialogue_animation


@dataclass(frozen=True)
class GestureReview:
    project: str
    frame_ids: tuple[str, ...]
    commands: tuple[str, ...]
    slot: int
    ticket: tuple
    preview: Path


def gesture_lines(raw, costume_name):
    if not raw or not costume_name:
        return ()
    doc = parse_document(raw)
    actors = {a.id for a in doc.actors if a.costume == costume_name}
    choices = [(f"{actor} / {line}", identity)
               for identity, (line, actor) in _dialogue_animation_targets(doc).items()
               if actor in actors]
    counts = Counter(label for label, _ in choices)
    parts = {"dialogue": "Gespräch", "stage": "Folgestufe", "choice": "Antwort",
             "reply": "Zeile", "talk": "Zeile", "opening": "Einstieg"}
    def qualifier(identity):
        return re.sub(r"\.(dialogue|stage|choice|reply|talk|opening)\.(\d+)",
                      lambda m: f" · {parts[m[1]]} {int(m[2])+1}",
                      identity.removeprefix("room."))
    return tuple((label if counts[label] == 1 else f"{label} ({qualifier(identity)})", identity)
                 for label, identity in choices)


def prepare_named_gesture(raw, costume_name, name, direction, paths, order, lines):
    if not raw:
        raise ValueError("Bitte zuerst ein Studio-Projekt laden.")
    doc = parse_document(raw)
    costume = next((c for c in doc.costumes if c.name == costume_name), None)
    if costume is None or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name or ""):
        raise ValueError("Bitte Kostüm und eindeutigen Animationsnamen wählen.")
    if direction not in ("N", "E", "S", "W"):
        raise ValueError("Bitte Blickrichtung wählen.")
    paths = tuple(Path(p) for p in paths or ())
    if not paths or len(paths) > 64:
        raise ValueError("Bitte 1 bis 64 PNG-Posen wählen.")
    if any(p.suffix.lower() != ".png" for p in paths):
        raise ValueError("Nur PNG-Posen verwenden.")
    ids = tuple(p.stem for p in paths)
    if (len(set(ids)) != len(ids) or set(ids) & {f.id for f in costume.frames}
            or any(not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", i) for i in ids)):
        raise ValueError("PNG-Dateinamen müssen freie, eindeutige Frame-IDs sein (Buchstaben, Zahlen, Unterstrich).")
    # Keep the existing index for another direction of the same named gesture.
    # Do not silently overwrite an authored direction.
    existing = next((a for a in costume.animations if a.name == name), None)
    if existing is not None:
        if existing.index is None or existing.index < 24 or any(d.direction == direction for d in existing.directions):
            raise ValueError("Diese Gestenrichtung ist bereits belegt oder nicht als native Sprechgeste geeignet.")
        slot = existing.index
    else:
        used = {a.index for a in costume.animations}
        slot = next((i for i in range(28, 61, 4) if i not in used), None)
        if slot is None:
            raise ValueError("Keine freie native Gestennummer verfügbar.")
    if order and order.strip():
        try:
            steps = tuple(int(i.strip()) for i in order.split(","))
        except ValueError as exc:
            raise ValueError("Bildfolge: Nummern mit Komma trennen.") from exc
    else:
        steps = tuple(range(1, len(ids) + 1))
    if not steps or len(steps) > 128 or any(i < 1 or i > len(ids) for i in steps):
        raise ValueError("Bildfolge muss vorhandene Bildnummern verwenden (maximal 128 Schritte).")
    commands = tuple(ids[i - 1] for i in steps)
    lines = tuple(lines or ())
    allowed = {identity for _, identity in gesture_lines(raw, costume_name)}
    if len(set(lines)) != len(lines) or not set(lines) <= allowed:
        raise ValueError("Bitte nur Dialogzeilen von Figuren mit diesem Kostüm auswählen.")
    ticket = (sha256(raw.encode()).hexdigest(), costume_name, name, direction,
              tuple((p.name, sha256(p.read_bytes()).hexdigest()) for p in paths), steps, lines)
    candidate = raw
    for p, identity in zip(paths, ids):
        candidate = add_costume_frame(candidate, costume_name, str(p), identity)
    candidate = set_costume_animation(candidate, costume_name, name, slot, direction,
                                      ",".join(commands), False)
    for line in lines:
        candidate = edit_dialogue_animation(candidate, line, name, True)
    preview = Path(mkdtemp(prefix="studio-gesture-")) / "geste.gif"
    render_costume_preview(candidate, costume_name, name, direction, 180, preview)
    return GestureReview(candidate, ids, commands, slot, ticket, preview)


def apply_named_gesture(raw, costume_name, name, direction, paths, order, lines, ticket):
    review = prepare_named_gesture(raw, costume_name, name, direction, paths, order, lines)
    if ticket != review.ticket:
        raise ValueError("Bitte die aktuelle Geste und Dialogzuordnung erneut prüfen.")
    return review.project
