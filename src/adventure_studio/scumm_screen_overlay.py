"""Adapt classic v6 compiled rooms for temporary screen overlays."""
from dataclasses import dataclass
from struct import pack

from adventure_studio.scumm_binary import parse_chunks


def _chunk(tag, payload):
    return tag.encode("ascii") + pack(">I", 8 + len(payload)) + payload


def _replace(blob, chunk, payload):
    return blob[:chunk.offset] + _chunk(chunk.tag, payload) + blob[chunk.end:]


def _payload(blob, chunk):
    return blob[chunk.offset + 8:chunk.end]


def bomp_chunk(width, height, pixels):
    if not (0 < width <= 0xFFFF and 0 < height <= 0xFFFF and len(pixels) == width * height):
        raise ValueError("Invalid BOMP dimensions")
    payload = bytearray(pack("<5H", 0, width, height, 0, 0))
    for row in range(height):
        scan = pixels[row * width:(row + 1) * width]
        packets = b"".join(bytes(((len(literal) - 1) << 1,)) + literal
                           for start in range(0, width, 128)
                           if (literal := scan[start:start + 128]))
        # limit: native: ScummVM 2.9.0 bomp.cpp advances by the unsigned 16-bit row prefix.
        if len(packets) > 0xFFFF:
            raise ValueError("BOMP row exceeds its native 16-bit byte length")
        payload.extend(pack("<H", len(packets)))
        payload.extend(packets)
    return _chunk("BOMP", payload)


def graft_room_image(roobj, object_rid, width, height, pixels):
    """Keep ScummC's SMAP; add a BOMP sibling for a known compiler object RID."""
    root, = parse_chunks(roobj)
    data = _payload(roobj, root)
    if root.tag != "room" or data[:1] != b"\x06":
        raise ValueError("Expected one classic v6 room object")
    contents = data[1:]
    targets = []
    for child in parse_chunks(contents):
        if child.tag != "obim":
            continue
        obj = _payload(contents, child)
        header, *images = parse_chunks(obj)
        if header.tag != "imhd" or len(meta := _payload(obj, header)) < 18:
            raise ValueError("Expected the compiler's v6 object image header")
        if int.from_bytes(meta[:2], "little") == object_rid:
            targets.append((child, obj, images))
    if len(targets) != 1:
        raise ValueError("Expected one matching compiler room object")
    child, obj, images = targets[0]
    image, = (c for c in images if c.tag == "IM01")
    if len(image.find("SMAP")) != 1 or image.find("BOMP"):
        raise ValueError("Expected an ordinary, unmodified object image")
    new_obj = _replace(obj, image, _payload(obj, image) + bomp_chunk(width, height, pixels))
    return _replace(roobj, root, data[:1] + _replace(contents, child, new_obj))


@dataclass(frozen=True)
class _Object:
    room: str
    name: str
    rid: int
    address: int
    address_offset: int


def _symbols(data, start, end):
    """Pinned ScummC scc_write_sym: status, name, type, subtype, RID, address."""
    while start < end:
        if start + 2 > end or data[start] not in b"IE":
            raise ValueError("Invalid ScummC linker symbol status")
        status, size = data[start:start + 2]
        position = start + 2 + size
        if not size or position + 6 > end:
            raise ValueError("Invalid ScummC linker symbol record")
        name = data[start + 2:position].decode("ascii")
        kind = data[position]
        rid, address = (int.from_bytes(data[position + n:position + n + 2], "little")
                        for n in (2, 4))
        yield status == ord("E"), name, kind, rid, address, position + 4
        start = position + 6


def _room_objects(roobj):
    room, = parse_chunks(roobj)
    data = _payload(roobj, room)
    if room.tag != "room" or data[:1] != b"\x06":
        raise ValueError("Expected one classic v6 room object")
    stab, = (chunk for chunk in parse_chunks(data[1:]) if chunk.tag == "STAB")
    content = 9 + stab.offset + 8
    global_symbols, *room_symbols = parse_chunks(roobj[content:content + stab.size - 8])
    if global_symbols.tag != "GSYM":
        raise ValueError("Invalid ScummC global symbol table")
    room_rid = {
        rid: name for owned, name, kind, rid, _, _ in
        _symbols(roobj, content + 8, content + global_symbols.end) if kind == 2 and owned
    }
    for table in room_symbols:
        if table.tag != "RSYM" or table.size < 10:
            raise ValueError("Invalid ScummC room symbol table")
        first = content + table.offset + 8
        name = room_rid.get(int.from_bytes(roobj[first:first + 2], "little"))
        if name is None:
            continue
        for owned, symbol, kind, rid, address, at in _symbols(roobj, first + 2, content + table.end):
            if owned and kind == 9:
                yield _Object(name, symbol, rid, address, at)


def prepare_screen_overlays(compiled_rooms, images):
    """Graft indexed (width, height, pixels) onto named generated room objects.

    The linker normally allocates classic v6 objects from 17. BOMP rendering
    requires a native ID of at least 30. Reserve carriers after regular
    auto-allocated symbols without changing any of those ordinary addresses.
    The compiler's script and image relocations still refer to the original RID.
    """
    if not images:
        return compiled_rooms
    parsed = [tuple(_room_objects(blob)) for blob in compiled_rooms]
    symbols = [sym for group in parsed for sym in group]
    matches = {(sym.room, sym.name): sym for sym in symbols}
    if len(matches) != len(symbols) or not images.keys() <= matches.keys():
        raise ValueError("Expected one generated screen overlay object per asset")
    regular = [sym for key, sym in matches.items() if key not in images]
    used = {sym.address for sym in regular if sym.address != 0xFFFF}
    addresses = {}
    candidate = max(30, 17 + len(regular))
    for key in sorted(images):
        while candidate in used:
            candidate += 1
        # The v6 push-word instruction interprets a literal as signed.
        if candidate > 32767 or matches[key].address != 0xFFFF:
            raise ValueError("ScummC cannot address the generated screen overlay")
        addresses[key] = candidate
        candidate += 1
    result = []
    for data, objects in zip(compiled_rooms, parsed):
        adjusted = bytearray(data)
        overlays = []
        for obj in objects:
            key = (obj.room, obj.name)
            if key in images:
                adjusted[obj.address_offset:obj.address_offset + 2] = pack("<H", addresses[key])
                overlays.append((obj.rid, images[key]))
        blob = bytes(adjusted)
        for rid, image in overlays:
            blob = graft_room_image(blob, rid, *image)
        result.append(blob)
    return tuple(result)


def show_screen_overlay(symbol, x, y, seconds, indent, *, width=0, height=0,
                        timer="ASOverlayTicks", return_bounds=None):
    """Draw on each frame using native delaySeconds ticks, optionally on the whole screen."""
    draw = (
        f"{indent}{timer} = {seconds} * 60;\n"
        f"{indent}while ({timer} > 0) {{\n"
        f"{indent}    enqueueObject({symbol},{x},{y},{width},{height},255,255,1);\n"
        f"{indent}    breakScript();\n"
        f"{indent}    {timer} -= VAR_TIMER;\n"
        f"{indent}}}\n"
    )
    if return_bounds is None or return_bounds == (0, 200):
        return draw
    top, bottom = return_bounds
    # BOMP uses the native main virtual screen: hiding verbs alone does not
    # extend its usual 144-line clipping area. Restore the exact prior field.
    return (f"{indent}ResRoom::ASPreparePlayfield();\n"
            f"{indent}setScreen(0, 200);\n"
            f"{indent}fadeIn(0);\n" + draw +
            f"{indent}setScreen({top}, {bottom});\n"
            f"{indent}fadeIn(0);\n"
            f"{indent}ResRoom::ASRedrawActiveVerbs();\n")


def overlay_room_source(source, steps, room_name):
    if not steps:
        return source
    import re

    assets = sorted({step.symbol for step in steps})
    if any(re.search(rf"\b{symbol}\b", source) for symbol in assets):
        raise ValueError("Ein erzeugter Name der Bild-Einblendung ist bereits vergeben.")
    # Only the BOMP inside IM01 is drawn; the linker also expects a small
    # ordinary SMAP. The v6 Untouchable class prevents even the stub hitbox.
    declarations = "".join(
        f'    object {symbol} {{\n'
        '        x = 0; y = 0; w = 8; h = 8;\n'
        '        name = "Overlay";\n'
        f'        states = {{{{0, 0, "ASOverlay_{room_name}.bmp"}}}};\n'
        '        class = { ASOverlayUntouchable };\n'
        '        state = 0;\n'
        '    }\n'
        for symbol in assets
    )
    marker = re.search(r"^    (?:object \w+ \{|local script entry\(\) \{)", source, re.M)
    if marker is None:
        raise ValueError("Die native Raumdefinition für die Bild-Einblendung fehlt.")
    return ("class ASOverlayUntouchable @32;\n" + source[:marker.start()]
            + declarations + source[marker.start():])
