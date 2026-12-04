"""Lossless indexed sheet slicing and safe BMP file naming for Studio."""
from dataclasses import dataclass
import re
from string import Formatter
from zipfile import ZIP_DEFLATED, ZipFile

from .studio_indexed_palette import IndexedArtwork


_ZIP_FILENAME_BYTES = (1 << 16) - 1  # ZIP local and central filename length field.
_OUTPUT_BYTES = 64 * 1024 * 1024


@dataclass(frozen=True)
class TilePlan:
    count: int
    partial: int
    first: IndexedArtwork
    first_name: str
    last_name: str


def _check_grid(width, height, edge):
    if any(type(value) is not int or value < 1 for value in (width, height)):
        raise ValueError("Die Kachelmaße brauchen positive ganze Pixelgrößen.")
    if edge not in ("crop", "pad", "complete"):
        raise ValueError("Unbekannte Behandlung der Randkacheln.")


def _template(prefix, pattern):
    if not isinstance(prefix, str) or not re.fullmatch(r"[\w-]+", prefix):
        raise ValueError("Den Namen aus Buchstaben, Zahlen, Unterstrichen oder Bindestrichen bilden.")
    if not isinstance(pattern, str):
        raise ValueError("Bitte eine Dateinamenvorlage eingeben.")
    minimum = 0
    prefix_bytes = len(prefix.encode("utf-8"))
    max_digits = str(_ZIP_FILENAME_BYTES)
    for literal, field, spec, conversion in Formatter().parse(pattern):
        width = re.fullmatch(r"0([1-9][0-9]*)d", spec) if spec else None
        if (not re.fullmatch(r"[\w.-]*", literal)
                or field not in (None, "name", "n") or conversion
                or (spec and (field != "n" or width is None))):
            raise ValueError("Die Vorlage darf nur Dateizeichen, {name}, {n} oder z. B. {n:02d} verwenden.")
        minimum += len(literal.encode("utf-8"))
        if field == "name":
            minimum += prefix_bytes
        if field == "n":
            digits = width[1] if width else "1"
            # Check width before int/format can allocate a huge result.
            if (len(digits), digits) > (len(max_digits), max_digits):
                raise ValueError("Die Nummernbreite überschreitet das ZIP-Format.")
            minimum += int(digits)
        if minimum > _ZIP_FILENAME_BYTES:
            raise ValueError("Ein ZIP-Dateiname darf höchstens 65535 UTF-8-Bytes belegen.")

    def render(number):
        name = pattern.format(name=prefix, n=number)
        if len(name.encode("utf-8")) > _ZIP_FILENAME_BYTES:
            raise ValueError("Ein ZIP-Dateiname darf höchstens 65535 UTF-8-Bytes belegen.")
        if not re.fullmatch(r"[\w-][\w.-]*\.bmp", name, re.IGNORECASE):
            raise ValueError("Kacheldateien brauchen einen einfachen Namen mit .bmp.")
        return name

    return render


def _tile(artwork, x, y, width, height, edge, fill):
    visible_w, visible_h = min(width, artwork.width - x), min(height, artwork.height - y)
    partial = (visible_w, visible_h) != (width, height)
    if edge == "complete" and partial:
        return None, True
    if edge == "pad":
        if type(fill) is not int or not 0 <= fill < len(artwork.palette):
            raise ValueError(f"Randfarbe braucht einen vorhandenen Palettenplatz 0–{len(artwork.palette)-1}.")
        w, h = width, height
    else:
        w, h = visible_w, visible_h
    padding = bytes((fill,)) if edge == "pad" else b""
    rows = []
    for row in range(visible_h):
        start = (y + row) * artwork.width + x
        rows.append(artwork.indices[start:start + visible_w] + padding * (w - visible_w))
    rows.extend([padding * w] * (h - visible_h))
    return IndexedArtwork(w, h, artwork.palette, b"".join(rows)), partial


def _frames(sources, width, height, edge, fill):
    for artwork in sources:
        for y in range(0, artwork.height, height):
            for x in range(0, artwork.width, width):
                yield _tile(artwork, x, y, width, height, edge, fill)


def split_indexed_artwork(sources, width, height, target, *, prefix="frame",
                          pattern="{name}-{n:02d}.bmp", edge="crop", fill=0):
    """Stream ordered BMPs into an archive; do not quantize or modify inputs."""
    _check_grid(width, height, edge)
    # Bound the downloadable uncompressed BMP payload (account for each
    # palette, row padding, header and the maximum requested rectangle).
    if edge == "pad" and ((width + 3) & ~3) * height > _OUTPUT_BYTES:
        raise ValueError("Die aufgefüllte Kachel würde die 64-MiB-Ausgabegrenze alleine überschreiten.")
    render = _template(prefix, pattern)
    first, first_name, last_name = None, None, None
    size = 22  # end-of-central-directory record
    count = partial = 0
    used = set()
    with ZipFile(target, "w", ZIP_DEFLATED) as archive:
        for artwork, cut in _frames(sources, width, height, edge, fill):
            partial += int(cut)
            if artwork is None:
                continue
            name = render(count)
            if name.casefold() in used:
                raise ValueError("Die Namensvorlage muss jeder Kachel einen eigenen Dateinamen geben.")
            used.add(name.casefold())
            bmp_size = 54 + 4 * len(artwork.palette) + ((artwork.width + 3) & ~3) * artwork.height
            size += bmp_size + 76 + 2 * len(name.encode("utf-8"))
            if size > _OUTPUT_BYTES:
                raise ValueError("Die Kacheln würden zusammen mehr als 64 MiB unkomprimierte BMP- und ZIP-Nutzdaten erzeugen.")
            archive.writestr(name, artwork.bmp())
            if first is None:
                first, first_name = artwork, name
            last_name = name
            count += 1
        if not count:
            raise ValueError("Keine Kachel für dieses Raster; andere Maße oder Randbehandlung wählen.")
    return TilePlan(count, partial, first, first_name, last_name)
