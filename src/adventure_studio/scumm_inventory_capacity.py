"""Plan the native inventory table for the objects an author can hold."""
from collections.abc import Iterable

DEFAULT_STOCK_LINKER_SLOTS = 20
MAX_V6_LINKER_INVENTORY_SLOTS = 0xFFFF


def inventory_link_options(rooms: Iterable) -> list[str]:
    # The whole game's distinct pickable room objects may coexist in native
    # inventory. The displayed page size and current owner are independent.
    n = len({(room.name, hotspot.id) for room in rooms for hotspot in room.hotspots if hotspot.pickup})
    if n > MAX_V6_LINKER_INVENTORY_SLOTS:
        raise ValueError(f"Die SCUMM-v6-Inventartabelle kann höchstens {MAX_V6_LINKER_INVENTORY_SLOTS} Plätze speichern.")
    return ["-max-inventory", str(n)] if n > DEFAULT_STOCK_LINKER_SLOTS else []
