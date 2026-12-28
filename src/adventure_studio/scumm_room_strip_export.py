"""Lossless horizontal fallback for ScummC's problematic vertical room strips.

Classic SCUMM v6 uses eight-pixel SMAP strips. The pinned compiler can
choose the vertical zigzag codec for detailed authored backgrounds;
stock ScummVM has shown torn vertical bands on actual paintings. Encode
only those strips horizontally from the original indexed room bitmap.
Leave all other compressed strips, palette, masks and script data intact.
"""
from struct import pack
from .scumm_binary import parse_chunks, _offsets
from .scumm_room_bitmap import _strip


def _chunk(tag, payload):
    return tag.encode("ascii") + pack(">I", 8+len(payload)) + payload


def _horizontal_strip(pixels):
    """Opaque classic zigzag H8 (codec 28); unchanged or absolute color."""
    if not pixels:
        raise ValueError("Ein Bildstreifen darf nicht leer sein.")
    color=pixels[0]
    out=bytearray((28,color))
    bits=0;available=0
    def write(value,n):
        nonlocal bits,available
        bits |= value << available
        available += n
        while available >= 8:
            out.append(bits & 255)
            bits >>= 8
            available -= 8
    for new in pixels[1:]:
        if new==color:
            write(0,1)
        else:
            write(1,2)  # LSB first 1,0 selects an absolute eight-bit color.
            write(new,8)
            color=new
    # The stock decoder reads a command after the last displayed pixel.
    # Pad the terminal unchanged-color command and its read-ahead.
    write(0,1)
    if available:
        out.append(bits & 255)
    out.extend(b"\0\0")
    encoded=bytes(out)
    if _strip(memoryview(encoded),len(pixels))!=pixels:
        raise ValueError("Interner horizontaler SMAP-Codec änderte Bildpixel.")
    return encoded


def horizontal_room_strips(smap: bytes, width: int, height: int, pixels: bytes) -> bytes:
    """Replace only opaque vertical codec strips by literal H8 data."""
    if width<=0 or width%8 or height<=0 or len(pixels)!=width*height:
        raise ValueError("Ungültige Raumgrafik für SMAP-Export.")
    chunks=parse_chunks(smap)
    if len(chunks)!=1 or chunks[0].tag!="SMAP":
        raise ValueError("Erwarteter SMAP-Bildblock fehlt.")
    count=width//8
    _offsets(smap,chunks[0],count,4,zero_ok=False)
    offsets=[int.from_bytes(smap[i:i+4],"little") for i in range(8,8+4*count,4)]
    offsets.append(len(smap))
    strips=[]
    changed=False
    for index,(start,end) in enumerate(zip(offsets,offsets[1:])):
        data=smap[start:end]
        if data[0] in range(14,19):
            explicit=b"".join(pixels[y*width+index*8:y*width+index*8+8] for y in range(height))
            data=_horizontal_strip(explicit)
            changed=True
        strips.append(data)
    if not changed:
        return smap
    pos=8+4*count
    table=bytearray()
    for data in strips:
        table.extend(pack("<I",pos))
        pos+=len(data)
    return _chunk("SMAP",bytes(table)+b"".join(strips))


def fix_compiled_room_strips(room_object: bytes, width: int, height: int, pixels: bytes) -> bytes:
    """Replace RMIM/IM00/SMAP before linking a classic v6 room object."""
    if (len(room_object)<9 or room_object[:4]!=b"room" or room_object[8]!=6
            or int.from_bytes(room_object[4:8],"big")!=len(room_object)):
        raise ValueError("Erwartetes ScummC-v6-Raumobjekt fehlt.")
    body=room_object[9:]
    rmim,=(c for c in parse_chunks(body) if c.tag=="RMIM")
    im00,=rmim.find("IM00")
    smap,=im00.find("SMAP")
    before=body[smap.offset:smap.end]
    after=horizontal_room_strips(before,width,height,pixels)
    if after==before:
        return room_object
    image=_chunk("IM00",body[im00.offset+8:smap.offset]+after+body[smap.end:im00.end])
    rmim_data=_chunk("RMIM",body[rmim.offset+8:im00.offset]+image+body[im00.end:rmim.end])
    return _chunk("room",b"\x06"+body[:rmim.offset]+rmim_data+body[rmim.end:])
