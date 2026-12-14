"""Plan the actual array resource table, preserving ScummC's small-game default."""
import re

from .scumm_live_caption import SetCaptionValueStep, caption_variable_symbol
from .scumm_glyph_code_copy import CopyGlyphCodeStep
from .scumm_room_notice import RoomNoticeStep


DEFAULT_ARRAY_TABLE = 100
MAX_ARRAY_TABLE = 0xFFFF
_DIM_TARGET = re.compile(r'^\s*dim(?:Int|Char)(?:2)?\(\s*([A-Za-z][A-Za-z0-9_]*)\s*,', re.M)
_LITERAL_TARGET = re.compile(r'^\s*([A-Za-z][A-Za-z0-9_]*)\[0\]\s*=\s*"', re.M)


def array_store_symbols(bootstrap: str, sequences) -> set[str]:
    """Collect distinct live stores in the generated classic bootstrap and typed scene steps.

    Reading the generated bootstrap avoids mirroring feature conditions for
    inventory display, packed lists, numeric tables, and custom action state.
    The matcher is deliberately specific to the allocation shapes emitted by
    the current supported editor, not arbitrary supplied ScummC source.
    """
    stores = set(_DIM_TARGET.findall(bootstrap)) | set(_LITERAL_TARGET.findall(bootstrap))
    # The canonical Use statement can allocate this literal in a per-room
    # handler after the bootstrap. It reuses the same global until cleared.
    stores.add("sntcPrepo")
    for seq in sequences:
        for step in seq.steps:
            if isinstance(step, (SetCaptionValueStep, CopyGlyphCodeStep)):
                stores.add(caption_variable_symbol(step.name))
            elif isinstance(step, RoomNoticeStep) and step.presentation == "modal":
                stores.add("VAR_GUI_COLORS")
    return stores


def array_link_options(bootstrap: str, sequences) -> list[str]:
    limit = 1 + len(array_store_symbols(bootstrap, sequences))  # ScummVM never uses array slot zero.
    if limit > MAX_ARRAY_TABLE:
        raise ValueError(f"Die SCUMM-v6-Tabelle unterstützt höchstens {MAX_ARRAY_TABLE - 1} belegte Array-Plätze.")
    return ["-max-array", str(limit)] if limit > DEFAULT_ARRAY_TABLE else []
