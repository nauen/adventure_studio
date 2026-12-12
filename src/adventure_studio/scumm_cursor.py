"""One authored classic VGA pointer, mapped to the native room palette."""
from dataclasses import dataclass
from functools import lru_cache

# ScummVM 2.8.1 _grabbedCursor and Road's configured 320×144 playfield.
_NATIVE_CURSOR_BYTES = 16384
_VIEWPORT = (320, 144)


def _geometry(width, height):
    if any(type(n) is not int or n <= 0 for n in (width, height)):
        raise ValueError("Die Zeigergrafik braucht eine positive Breite und Höhe.")
    w, h = ((n + 7) // 8 * 8 for n in (width, height))
    if w > _VIEWPORT[0] or h > _VIEWPORT[1] or w * h > _NATIVE_CURSOR_BYTES:
        raise ValueError("Das Zeigerbild überschreitet den nativen Bildbereich oder Zeigerspeicher.")
    return w, h


@dataclass(frozen=True)
class CursorAppearance:
    width: int
    height: int
    pixels: bytes
    x: int
    y: int
    transparent: int

    def __post_init__(self):
        _geometry(self.width, self.height)
        if (type(self.x) is not int or type(self.y) is not int
                or not (0 <= self.x < self.width and 0 <= self.y < self.height)):
            raise ValueError("Der Klickpunkt muss innerhalb der Zeigergrafik liegen.")
        if type(self.transparent) is not int or not 0 <= self.transparent <= 255:
            raise ValueError("Ungültige Transparenzfarbe der Zeigergrafik.")
        if (not isinstance(self.pixels, bytes) or len(self.pixels) != self.width * self.height
                or not any(p not in (self.transparent, 255) for p in self.pixels)):
            raise ValueError("Die Zeigergrafik muss sichtbare Pixel in gültiger Größe enthalten.")

    def padded(self):
        w, h = _geometry(self.width, self.height)
        tail = bytes([self.transparent]) * (w - self.width)
        pixels = b"".join(self.pixels[i:i+self.width] + tail
                          for i in range(0, len(self.pixels), self.width))
        return w, h, pixels + bytes([self.transparent]) * (w * (h - self.height))


def import_cursor_png(path, palette, x=0, y=0):
    from PIL import Image

    try:
        with Image.open(path) as source:
            if source.format != "PNG":
                raise ValueError("Bitte eine PNG-Datei als Zeigergrafik wählen.")
            w, h = source.size
            _geometry(w, h)
            rgba = source.convert("RGBA")
    except (OSError, Image.DecompressionBombError) as error:
        raise ValueError("Die Zeigergrafik konnte nicht gelesen werden.") from error

    @lru_cache(maxsize=16384)
    def index(rgb):
        return min(range(min(255, len(palette))), key=lambda i: sum((a-b)**2 for a, b in zip(rgb, palette[i])))

    indices = [index(pixel[:3]) if pixel[3] >= 128 else 255 for pixel in rgba.getdata()]
    used = set(indices)
    transparent = next((i for i in range(min(254, len(palette)), -1, -1) if i not in used), 255)
    return CursorAppearance(w, h, bytes(transparent if p == 255 else p for p in indices),
                            x, y, transparent)


def preview_cursor(appearance, palette, *, mark=True):
    from PIL import Image, ImageDraw

    image = Image.new("RGBA", (appearance.width, appearance.height))
    image.putdata([(0, 0, 0, 0) if c in (appearance.transparent, 255)
                   else (*(palette[c] if c < len(palette) else (0, 0, 0)), 255) for c in appearance.pixels])
    scale = max(1, min(12, 144 // max(image.size)))
    image = image.resize((image.width * scale, image.height * scale), Image.Resampling.NEAREST)
    if mark:
        draw = ImageDraw.Draw(image)
        x, y = appearance.x * scale + scale // 2, appearance.y * scale + scale // 2
        draw.line((x-5, y, x+5, y), fill="white", width=3)
        draw.line((x, y-5, x, y+5), fill="white", width=3)
        draw.line((x-5, y, x+5, y), fill="black")
        draw.line((x, y-5, x, y+5), fill="black")
    return image


def install_cursor_appearance(source, appearance):
    """Reuse Road's non-interactive pointer object and native show hook."""
    before = ("    object cursor {\n        x = 0;\n        y = 0;\n        w = 16;\n"
              '        h = 16;\n        name = "cursor";')
    w, h, _ = appearance.padded()
    after = before.replace("w = 16;", f"w = {w};").replace("h = 16;", f"h = {h};").replace(
        '"cursor";', '"Studio Pointer";')
    hook = "        if(cursorOn) return;"
    if source.count(before) != 1 or source.count(hook) != 1:
        raise ValueError("Die erwartete native Zeigerressource fehlt im ScummC-Exportprofil.")
    return source.replace(before, after).replace(hook, hook + f"""

        unless(cursorLoaded) {{
            cursorLoaded = 1;
            loadFlObject(cursor,ResRoom);
            setCursorImage(cursor,ResRoom);
            setCursorHotspot({appearance.x},{appearance.y});
            setCursorTransparency({appearance.transparent});
        }}
""")


def validate_linked_cursor(binary):
    """Check the actual encoded frame size, not a guessed image limit."""
    from .scumm_binary import parse_chunks, _descendants

    raw = bytes(byte ^ 0x69 for byte in binary)
    rooms = [c for c in _descendants(parse_chunks(raw)) if c.tag == "ROOM"]
    found = []
    for room in rooms:
        # Road's resource-only room has an 8×8 placeholder. Authored
        # playable rooms are at least the 320-pixel native viewport.
        if not any(raw[n.offset+8:n.offset+12] == b"\x08\x00\x08\x00"
                   for n in room.find("RMHD")):
            continue
        for obj in room.find("OBCD"):
            if not any(raw[n.offset+8:n.end].split(b"\0", 1)[0] == b"Studio Pointer"
                       for n in obj.find("OBNA")):
                continue
            head, = obj.find("CDHD")
            encoded_id = raw[head.offset+8:head.offset+10]
            for image in room.find("OBIM"):
                ih, = image.find("IMHD")
                if raw[ih.offset+8:ih.offset+10] == encoded_id:
                    found.extend(image.find("IM01"))
    if len(found) != 1:
        raise ValueError("Die native Zeigergrafik konnte im Export nicht eindeutig bestätigt werden.")
    if found[0].size > _NATIVE_CURSOR_BYTES:
        raise ValueError("Das codierte Zeigerbild überschreitet den nativen Speicher; weniger Bildfläche oder Farbdetails verwenden.")


CAPTURE_PLAYFIELD_CURSOR = "Mauszeiger aus Spielbild übernehmen"
RESTORE_PROJECT_CURSOR = "Projektzeiger wiederherstellen"


@dataclass(frozen=True)
class RestoreProjectCursorStep:
    """Restore the project cursor graphic without changing cursor visibility."""


def standard_project_cursor():
    # Draw the ordinary v6 crosshair on a transparent background. An
    # authored PNG cursor, when present, always overrides this fallback.
    def pixel(x, y):
        if x == 7 or (y == 6 and x < 15):
            return 15
        if x in (6, 8) or (y in (5, 7) and x < 15):
            return 0
        return 255
    return CursorAppearance(16, 13, bytes(pixel(x, y) for y in range(13) for x in range(16)), 7, 6, 255)


def cursor_for_export(document):
    if document.cursor_appearance is not None:
        return document.cursor_appearance
    if any(isinstance(step, RestoreProjectCursorStep)
           for sequence in document.interaction_sequences for step in sequence.steps):
        return standard_project_cursor()
    return None


def install_cursor_restore(source, header, appearance):
    room = "room ResRoom {"
    marker = "    // setup the cursor"
    if source.count(marker) != 1 or header.count(room) != 1:
        raise ValueError("Die erwartete native Zeigerressource fehlt im ScummC-Exportprofil.")
    script = f"""    script ASRestoreProjectCursor() {{
        unless(cursorLoaded) {{
            cursorLoaded = 1;
            loadFlObject(cursor,ResRoom);
        }}
        setCursorHotspot(0,0);
        setCursorImage(cursor,ResRoom);
        setCursorHotspot({appearance.x},{appearance.y});
        setCursorTransparency({appearance.transparent});
    }}

"""
    return (source.replace(marker, script + marker, 1),
            header.replace(room, room + "\n    script ASRestoreProjectCursor();", 1))


@dataclass(frozen=True)
class PlayfieldCursorStep:
    """A classic VGA cursor copied from the rendered game, not a room asset."""

    first: tuple[int, int]
    second: tuple[int, int]
    hotspot: tuple[int, int] = (0, 0)
    transparent: int = 255

    def __post_init__(self):
        if any(not isinstance(point, tuple) or len(point) != 2 or any(
                type(value) is not int for value in point
        ) for point in (self.first, self.second, self.hotspot)):
            raise ValueError("Für Bildausschnitt und Klickpunkt ganze Pixelkoordinaten eingeben.")
        x, y, width, height = self.rectangle
        if not (0 <= x < x + width <= _VIEWPORT[0] and 0 <= y < y + height <= 200):
            raise ValueError("Der Bildausschnitt muss innerhalb des Spielbildschirms liegen.")
        if width * height > _NATIVE_CURSOR_BYTES:
            raise ValueError("Der Bildausschnitt überschreitet den nativen Zeigerspeicher.")
        if not (0 <= self.hotspot[0] < width and 0 <= self.hotspot[1] < height):
            raise ValueError("Der Klickpunkt muss innerhalb des Bildausschnitts liegen.")
        if type(self.transparent) is not int or not 0 <= self.transparent <= 255:
            raise ValueError("Ungültige Transparenzfarbe der Zeigergrafik.")

    @property
    def rectangle(self):
        x1, x2 = sorted((self.first[0], self.second[0]))
        y1, y2 = sorted((self.first[1], self.second[1]))
        return x1, y1, x2 - x1 + 1, y2 - y1 + 1

    def scummc(self, playfield_bounds=None):
        x, y, width, height = self.rectangle
        top, bottom = (0, _VIEWPORT[1]) if playfield_bounds is None else playfield_bounds
        # The engine locates the buffer by the starting Y only, then reads
        # every row. Do not copy across the active game's screen boundary.
        if not top <= y < y + height <= bottom:
            raise ValueError("Der Bildausschnitt muss vollständig im aktiven Spielbereich liegen.")
        hx, hy = self.hotspot
        # Zero is valid for both the outgoing and incoming native cursor.
        lines = ["setCursorHotspot(0,0);", f"grabCursor({x},{y},{width},{height});"]
        if self.hotspot != (0, 0):
            lines.append(f"setCursorHotspot({hx},{hy});")
        if self.transparent != 255:
            lines.append(f"setCursorTransparency({self.transparent});")
        if width * height * 4 > _NATIVE_CURSOR_BYTES:
            # EGA dithering quadruples the required bytes. Mode 13 is EGA
            # in classic v6; leave the existing cursor untouched there.
            lines = ["if (VAR_VIDEOMODE != 13) {", *("    " + line for line in lines), "}"]
        return lines


OBJECT_IMAGE_CURSOR = "Mauszeiger aus Objektbild übernehmen"


@dataclass(frozen=True)
class ObjectImageCursorStep:
    object_id: str
    x: int = 0
    y: int = 0
    transparent: int = 255

    def __post_init__(self):
        if not isinstance(self.object_id, str) or not self.object_id:
            raise ValueError("Bitte ein vorhandenes Objektbild für den Zeiger auswählen.")
        if any(type(n) is not int or n < 0 for n in (self.x, self.y, self.transparent)) or self.transparent > 255:
            raise ValueError("Klickpunkt und Transparenzfarbe müssen gültige ganze Zahlen sein.")

    def image(self, rooms, current_room, bounds=None):
        owner, sep, object_id = self.object_id.partition("::")
        if not sep:
            owner, object_id = current_room, owner
        room = next((r for r in rooms if r.name == owner), None)
        obj = next((h for h in room.hotspots if h.id == object_id), None) if room else None
        if obj is None or obj.sprite_pixels is None or (sep and owner == current_room):
            raise ValueError("Bitte ein vorhandenes erstes Objektbild für den Zeiger auswählen.")
        top, bottom = bounds or (0, _VIEWPORT[1])
        if (top != 0 or obj.width > _VIEWPORT[0] or obj.height > bottom
                or obj.width * obj.height > _NATIVE_CURSOR_BYTES):
            raise ValueError("Das Objektbild muss in das aktive Spielbild und den nativen Zeigerspeicher passen.")
        if self.x >= obj.width or self.y >= obj.height:
            raise ValueError("Der Klickpunkt muss innerhalb des Objektbilds liegen.")
        return owner, obj

    def scummc(self, rooms, room, bounds=None):
        owner, obj = self.image(rooms, room, bounds)
        lines = ["setCursorHotspot(0,0);", f"setCursorImage({self.object_id},{owner});",
                 f"setCursorHotspot({self.x},{self.y});", f"setCursorTransparency({self.transparent});"]
        # The EGA renderer needs four bytes per logical pixel.
        if obj.width * obj.height * 4 > _NATIVE_CURSOR_BYTES:
            return ["if (VAR_VIDEOMODE != 13) {", *("    " + line for line in lines), "}"]
        return lines


def verify_compiled_object_cursors(roobj, room, object_ids):
    from .scumm_binary import parse_chunks
    from .scumm_screen_overlay import _payload, _room_objects

    chosen = {obj.rid: obj.name for obj in _room_objects(roobj)
              if obj.room == room and obj.name in object_ids}
    if set(chosen.values()) != object_ids:
        raise ValueError(f"{room}: Native Zeigerquelle konnte nicht eindeutig zugeordnet werden.")
    top, = parse_chunks(roobj)
    data = _payload(roobj, top)[1:]
    found = set()
    for chunk in parse_chunks(data):
        if chunk.tag != "obim":
            continue
        obj = _payload(data, chunk)
        header, *images = parse_chunks(obj)
        rid = int.from_bytes(_payload(obj, header)[:2], "little")
        if rid not in chosen:
            continue
        for image in images:
            if image.tag == "IM01":
                # ScummVM checks the size including the chunk header, even
                # when the decoded pixel dimensions would fit.
                if image.size > _NATIVE_CURSOR_BYTES:
                    raise ValueError(f"{room}/{chosen[rid]}: Das codierte Objektbild ist zu groß für den Zeiger.")
                found.add(rid)
    if found != set(chosen):
        raise ValueError(f"{room}: Ein natives erstes Zeigerbild fehlt.")
