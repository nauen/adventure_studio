"""Write native CYCL data without relying on ScummC's cycle symbol lifetime."""
from struct import pack


def scummc_cycle_line(cycle):
    return (f"    cycle {cycle.name} = {{{cycle.period_ticks},"
            f"{2 if cycle.reverse else 0},{cycle.first},{cycle.last}}};\n")


def cycle_free_compiler_source(rendered, cycles):
    """Compile the rest of the generated room normally, with an empty CYCL."""
    for cycle in cycles:
        line = scummc_cycle_line(cycle)
        if rendered.count(line) != 1:
            raise ValueError(f"Expected one generated cycle declaration: {cycle.name}")
        rendered = rendered.replace(line, "", 1)
    return rendered


def install_room_cycles(data, cycles):
    """Install canonical native records into an empty v6 ScummC room object."""
    if not cycles:
        return data
    # limit: native: stock SCUMM v6 uses a fixed array of 16 CYCL slots.
    if len(cycles) > 16:
        raise ValueError("Stock SCUMM v6 permits at most 16 room cycles.")
    if (len(data) < 9 or data[:4] != b"room" or data[8] != 6
            or int.from_bytes(data[4:8], "big") != len(data)):
        raise ValueError("Expected a complete ScummC v6 room object.")
    index = 9  # ScummC's room-object version byte follows the chunk header.
    found = None
    while index < len(data):
        size = int.from_bytes(data[index+4:index+8], "big")
        if size < 8 or index + size > len(data):
            raise ValueError("Invalid generated room-object chunk.")
        if data[index:index+4] == b"CYCL":
            if found is not None or data[index+8:index+size] != b"\0":
                raise ValueError("Expected a single, empty generated CYCL chunk.")
            found = index
        index += size
    if found is None:
        raise ValueError("Missing generated CYCL chunk.")
    records = bytearray()
    for slot, cycle in enumerate(cycles, 1):
        if not (1 <= cycle.period_ticks <= 16384 and 0 <= cycle.first < cycle.last <= 255):
            raise ValueError("Invalid authored SCUMM v6 cycle.")
        records.extend(pack(">BHHHBB", slot, 0, 16384 // cycle.period_ticks,
                            2 if cycle.reverse else 0, cycle.first, cycle.last))
    records.append(0)
    replacement = b"CYCL" + pack(">I", 8 + len(records)) + records
    size = len(data) + len(records) - 1
    return data[:4] + pack(">I", size) + data[8:found] + replacement + data[found+9:]
