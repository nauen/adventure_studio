"""Lossless indexed sheet slicing and safe BMP file naming for Studio."""
from dataclasses import dataclass
import re
from string import Formatter
from zipfile import ZIP_DEFLATED, ZipFile

from .studio_indexed_palette import IndexedArtwork


@dataclass(frozen=True)
class TilePlan:
    count: int
    partial: int
    first: IndexedArtwork
    first_name: str
    last_name: str


def _check_grid(width, height, edge):
    if any(type(value) is not int or not 1 <= value <= 100000 for value in (width, height)):
        raise ValueError("Die Kachelmaße brauchen ganze Pixelgrößen von 1 bis 100000.")
    if edge not in ("crop", "pad", "complete"):
        raise ValueError("Unbekannte Behandlung der Randkacheln.")


def _template(prefix, pattern):
    if not isinstance(prefix, str) or not re.fullmatch(r"[\w-]{1,70}", prefix, re.UNICODE):
        raise ValueError("Den Namen aus Buchstaben, Zahlen, Unterstrichen oder Bindestrichen bilden.")
    if not isinstance(pattern, str) or len(pattern) > 160:
        raise ValueError("Die Dateinamenvorlage ist zu lang.")
    parts = list(Formatter().parse(pattern))
    for literal, field, spec, conversion in parts:
        if (not re.fullmatch(r"[\w.-]*", literal)
                or field not in (None, "name", "n") or conversion
                or (spec and (field != "n" or re.fullmatch(r"0[1-8]d", spec) is None))):
            raise ValueError("Die Vorlage darf nur Dateizeichen, {name}, {n} oder {n:02d} verwenden.")

    def render(number):
        name = pattern.format(name=prefix, n=number)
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
    if edge == "pad" and ((width + 3) & ~3) * height > 64 * 1024 * 1024:
        raise ValueError("Die aufgefüllte Kachel würde die 64-MiB-Ausgabegrenze alleine überschreiten.")
    render = _template(prefix, pattern)
    first, first_name, last_name = None, None, None
    size = count = partial = 0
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
            size += bmp_size
            if size > 64 * 1024 * 1024:
                raise ValueError("Die Kacheln würden zusammen mehr als 64 MiB unkomprimierte BMP-Daten erzeugen.")
            archive.writestr(name, artwork.bmp())
            if first is None:
                first, first_name = artwork, name
            last_name = name
            count += 1
        if not count:
            raise ValueError("Keine Kachel für dieses Raster; andere Maße oder Randbehandlung wählen.")
    return TilePlan(count, partial, first, first_name, last_name)
