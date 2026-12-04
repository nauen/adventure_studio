"""Resolve a visible authored costume color to its actual exported COST slot."""

from dataclasses import dataclass


# ClassicProc3Renderer in ScummVM v2.8.0 applies the shadow table for color 13.
CLASSIC_ACTOR_SHADOW_COLOR = 13


@dataclass(frozen=True)
class ActorPaletteStep:
    actor_id: str
    slot: int
    color: int | None

    def __post_init__(self):
        if not isinstance(self.actor_id, str) or not self.actor_id:
            raise ValueError("Bitte einen Actor auswählen.")
        if type(self.slot) is not int or not 1 <= self.slot <= 255:
            raise ValueError("Einen nicht transparenten Kostümfarbplatz wählen.")
        if self.color is not None and (type(self.color) is not int or not 0 <= self.color < 255):
            raise ValueError("Raumfarbe 0–254 wählen; 255 bedeutet native Rückkehr zur Kostümfarbe.")


def costume_palette_slot_map(authored, exported):
    """Use the verified packed frame bytes, including any deduplicated colors."""
    if authored.name != exported.name or len(authored.frames) != len(exported.frames):
        raise ValueError("Die COST-Frame-Zuordnung ist nicht mehr eindeutig.")
    slots = {}
    for original, packed in zip(authored.frames, exported.frames):
        if (original.id, original.width, original.height, len(original.pixels)) != (
                packed.id, packed.width, packed.height, len(packed.pixels)):
            raise ValueError("Ein COST-Frame wurde beim Paletten-Pack-Schritt ersetzt.")
        for local, native in zip(original.pixels, packed.pixels):
            if (local == 0) != (native == 0) or slots.setdefault(local, native) != native:
                raise ValueError("Ein COST-Farbplatz ist nicht eindeutig auf native Frames abgebildet.")
    slots.pop(0, None)
    return slots


def resolve_actor_palette_operands(step, authored, exported, authored_room_palette, exported_room_palette):
    slot = costume_palette_slot_map(authored, exported).get(step.slot)
    if slot is None:
        raise ValueError("Der gewählte Kostümfarbplatz ist ungenutzt.")
    if step.color is None:
        return slot, 255
    if step.color == CLASSIC_ACTOR_SHADOW_COLOR:
        return slot, step.color
    if step.color >= len(authored_room_palette) or step.color >= len(exported_room_palette):
        raise ValueError("Der gewählte Raumfarbplatz ist nicht vorhanden.")
    if authored_room_palette[step.color] != exported_room_palette[step.color]:
        raise ValueError("Der gewählte Raumfarbplatz wurde vom Export für Kostümfarben überschrieben.")
    return slot, step.color
