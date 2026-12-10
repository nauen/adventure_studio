"""Compile a checked list/row snapshot into a separate native text value."""
from dataclasses import dataclass
import re

from .scumm_room_notice import RASTER_BYTES
from .scumm_state_grid import state_grid_symbol
from .scumm_state_lists import state_list_symbol

CAPTION_COPY_KIND = "Textwert aus Zeichencodes übernehmen"
GLYPH_CODE_SCRATCH = ("ASGlyphCodeIndex", "ASGlyphCodeSize", "ASGlyphCodeByte")


@dataclass(frozen=True)
class GlyphCodeSource:
    identifier: str
    row: int | None = None  # one-based, independent of grid width

    def __post_init__(self):
        if self.row is None:
            state_list_symbol(self.identifier)
        else:
            state_grid_symbol(self.identifier)
            if type(self.row) is not int or not 1 <= self.row <= 32768:
                raise ValueError("Für den Zeichencode eine vorhandene Tabellenzeile wählen.")

    def values(self, document):
        return self.source_values(document.state_lists, document.state_grids)

    def source_values(self, state_lists, state_grids):
        entries = state_lists if self.row is None else state_grids
        selected = next((entry for entry in entries if entry.id == self.identifier), None)
        if selected is None or not selected.byte_storage:
            raise ValueError("Zeichencodes benötigen eine vorhandene Liste oder Tabelle im Zeichencode-Format.")
        if self.row is None:
            return selected.values
        if self.row > len(selected.values):
            raise ValueError("Die gewählte Tabellenzeile ist nicht mehr vorhanden.")
        return selected.values[self.row - 1]


    @property
    def selection(self):
        return f"list:{self.identifier}" if self.row is None else f"grid:{self.identifier}:{self.row}"

    @classmethod
    def from_selection(cls, value):
        if isinstance(value, str):
            if match := re.fullmatch(r"list:([A-Za-z][A-Za-z0-9_]*)", value):
                return cls(match[1])
            if match := re.fullmatch(r"grid:([A-Za-z][A-Za-z0-9_]*):([1-9][0-9]{0,4})", value):
                return cls(match[1], int(match[2]))
        raise ValueError("Für den Zeichencode eine Liste oder Tabellenzeile wählen.")

    def native_cell(self, index):
        if self.row is None:
            return f"{state_list_symbol(self.identifier)}[{index}]"
        return f"{state_grid_symbol(self.identifier)}[{self.row - 1},{index}]"


@dataclass(frozen=True)
class CopyGlyphCodeStep:
    source: GlyphCodeSource
    name: str

    def __post_init__(self):
        from .scumm_live_caption import caption_variable_symbol

        if not isinstance(self.source, GlyphCodeSource):
            raise ValueError("Für den Textwert eine Zeichenliste oder Tabellenzeile wählen.")
        caption_variable_symbol(self.name)


def glyph_code_choices(document):
    lists = [(f"Werteliste: {item.label}", GlyphCodeSource(item.id).selection)
             for item in document.state_lists if item.byte_storage]
    grids = [(f"Wertetabelle: {item.label} · Zeile {row}", GlyphCodeSource(item.id, row).selection)
             for item in document.state_grids if item.byte_storage
             for row in range(1, len(item.values) + 1)]
    return [*lists, *grids]


def glyph_code_copy_commands(source: GlyphCodeSource, width: int, target_name: str):
    """Validate first, then replace the text value only after an all-or-nothing copy.

    The caller reserves GLYPH_CODE_SCRATCH as three globals. These commands do
    not yield, so the scratch values cannot leak between native actions.
    width is the validated source row/list length, not an author-provided limit.
    """
    from .scumm_live_caption import caption_variable_symbol

    if type(width) is not int or not 1 <= width <= 32768:
        raise ValueError("Die gewählte Zeichenliste hat keine gültige Breite.")
    # The first element beyond the actual renderer limit decides overflow.
    # Never encode the full 32768 cell width as a signed ScummC literal.
    scan_width = min(width, RASTER_BYTES + 1)
    cursor, count, byte = GLYPH_CODE_SCRATCH
    target = caption_variable_symbol(target_name)
    cell = source.native_cell(cursor)
    return (
        f"{cursor} = 0;", f"{count} = 0;",
        f"while ({cursor} < {scan_width}) {{",
        f"    {byte} = {cell};",
        f"    if ({byte} == 0) {cursor} = {scan_width};",
        # The classic text renderer recognizes control bytes; do not
        # reinterpret arbitrary numeric cells as formatted glyph strings.
        f"    else if ({byte} < 32 || {byte} == 127 || {byte} == 255 || {count} >= {RASTER_BYTES}) {{",
        f"        {count} = -1;", f"        {cursor} = {scan_width};",
        "    } else {", f"        {count}++;", f"        {cursor}++;", "    }", "}",
        f"if ({count} >= 0) {{",
        # Inclusive native maximum index reserves the final NUL even when
        # the source contained no terminator at all.
        f"    dimChar({target},{count});",
        f"    {cursor} = 0;",
        f"    while ({cursor} < {count}) {{",
        f"        {target}[{cursor}] = {cell};",
        f"        {cursor}++;",
        "    }",
        f"    {target}[{count}] = 0;",
        "}",
    )

