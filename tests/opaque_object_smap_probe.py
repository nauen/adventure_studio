"""Read exact indices in the opaque Classic SMAP codecs used by this fixture."""

from struct import unpack_from

from adventure_studio.scumm_binary import parse_chunks


def _walk(chunks):
    for chunk in chunks:
        yield chunk
        yield from _walk(chunk.children)


def read_opaque_strip(block, height):
    mode=block[0] if block else -1
    if mode==1:
        if len(block)<1+8*height:
            raise ValueError("Incomplete native raw strip")
        return block[1:1+8*height]
    if len(block)<2 or mode not in (*range(14,19),*range(24,29)):
        raise ValueError(f"Overspecified fixture: not an opaque raw/zigzag mode: {mode}")
    vertical=mode<20
    width=mode%10
    color=block[1]
    bit=16
    direction=-1
    output=bytearray(8*height)

    def get(n=1):
        nonlocal bit
        if bit+n>len(block)*8:
            raise ValueError("Truncated native zigzag strip")
        value=sum(((block[(bit+i)//8]>>((bit+i)%8))&1)<<i for i in range(n))
        bit+=n
        return value

    for i in range(len(output)):
        pos=(i%height)*8+i//height if vertical else i
        output[pos]=color
        if i+1==len(output) or not get():
            continue
        if not get():
            color=get(width)
            direction=-1
        else:
            if get():
                direction=-direction
            color=(color+direction)&255
    return bytes(output)


def read_named_object_smap(blob, label, state):
    if not isinstance(label,bytes) or not label or type(state) is not int or state not in (1,2,3):
        raise ValueError("Need one natively named object and a valid state")
    decoded=blob.translate(bytes(n^0x69 for n in range(256)))
    matches=[]
    for room in (r for r in _walk(parse_chunks(blob,xor_key=0x69)) if r.tag=="ROOM"):
        for control in room.find("OBCD"):
            name,=control.find("OBNA")
            if decoded[name.offset+8:name.end].split(b"\0",1)[0]!=label:
                continue
            ch,=control.find("CDHD")
            oid,=unpack_from("<H",decoded,ch.offset+8)
            for image in room.find("OBIM"):
                ih,=image.find("IMHD")
                if unpack_from("<H",decoded,ih.offset+8)[0]==oid:
                    matches.append((oid,image,ih))
    if len(matches)!=1:
        raise ValueError(f"Object name has {len(matches)} linked image targets")
    oid,image,ih=matches[0]
    width,height=unpack_from("<HH",decoded,ih.offset+20)
    if not width or width%8 or not height:
        raise ValueError("Invalid native object dimensions")
    frame,=image.find(f"IM0{state}")
    chunk,=frame.find("SMAP")
    offsets=[unpack_from("<I",decoded,chunk.offset+8+4*i)[0] for i in range(width//8)]
    if not offsets or offsets[0]<8+4*len(offsets) or sorted(set(offsets))!=offsets or offsets[-1]>=chunk.size:
        raise ValueError("Invalid native strip offsets")
    strips=[read_opaque_strip(decoded[chunk.offset+i:chunk.offset+j],height)
            for i,j in zip(offsets,(*offsets[1:],chunk.size))]
    return oid,(width,height),b"".join(strip[y*8:y*8+8] for y in range(height) for strip in strips)
