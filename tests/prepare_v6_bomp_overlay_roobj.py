"""Diagnostic-only BOMP graft before sld; not a Studio authoring path."""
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
