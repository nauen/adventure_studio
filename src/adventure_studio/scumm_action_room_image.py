"""Native v6 bitmap presentation for a project action using a local object."""
from dataclasses import dataclass
import re

from .scumm_verb_presentation import CUSTOM_VERB_ID


ACTION_ROOM_IMAGE_KIND = "Raumobjekt als Spielaktions-Symbol zeigen"
RESTORE_ACTION_LABEL_KIND = "Projekttext der Spielaktion wieder anzeigen"


@dataclass(frozen=True)
class RoomActionImageStep:
    verb: str
    object_id: str | None

    def __post_init__(self):
        if not isinstance(self.verb, str) or not CUSTOM_VERB_ID.fullmatch(self.verb):
            raise ValueError("Bitte eine eigene Spielaktion in der Aktionsleiste wählen.")
        if self.object_id is not None and (not isinstance(self.object_id, str)
                or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", self.object_id)):
            raise ValueError("Bitte ein vorhandenes Objektbild aus diesem Raum wählen.")

    def image_commands(self, x, y, width, height, bottom_of_scene=144, *, rebuild=()):
        if self.object_id is None:
            raise ValueError("Eine Bildaktion braucht ein Raumobjekt.")
        coords = verb_bitmap_position(x, y, width, height, bottom_of_scene)
        # Clear the previous text or image result first. Restore the authored
        # active/disabled/hidden state separately after setting presentation.
        return (f"setCurrentVerb({self.verb});", "setVerbOff();", "redrawVerb();", *rebuild,
                f"setVerbImage({self.object_id});", f"setVerbXY({coords[0]},{coords[1]});")


def verb_bitmap_position(x, y, width, height, bottom_of_scene=144):
    if any(type(n) is not int for n in (x, y, width, height, bottom_of_scene)):
        raise ValueError("Das Aktionssymbol braucht eine gültige Bildposition.")
    left = x // 8 * 8
    if not (0 <= left < 320 and 0 < width <= 320 - left and width % 8 == 0
            and 0 <= bottom_of_scene <= y < 200 and 0 < height <= 200 - y and height % 8 == 0):
        raise ValueError("Das gewählte Bild muss vollständig in die sichtbare Aktionsleiste passen.")
    return left, y
