"""Fit several room paintings and object images into one reviewed native art palette."""
from dataclasses import dataclass, replace
from hashlib import sha256
from io import BytesIO
from itertools import chain

from PIL import Image, ImageOps

from .scumm_project import canonical_json, parse_document
from .scumm_assets import _align_inventory_icon_palettes
from .scumm_cue_condition import walk_cue_actions
from .scumm_palette_transition import RoomPaletteTransition
from .scumm_room_palette_actions import RoomColor, RoomLight, RoomPaletteTransfer
from .studio_indexed_palette import IndexedArtwork
from .studio_indexed_room_background import prepare_indexed_background
from .studio_indexed_object_review import apply_indexed_object, review_indexed_object


@dataclass(frozen=True)
class ArtSource:
    room: str
    data: bytes
    object_id: str | None = None
    state: int = 1
    keep_cycle_pixels: bool = False
    fit_background: bool = False


@dataclass(frozen=True)
class FittedArtwork:
    source: ArtSource
    original: Image.Image
    fitted: Image.Image
    mean_error: float


@dataclass(frozen=True)
class SharedArtReview:
    project: str
    images: tuple[FittedArtwork, ...]
    palette_slots: tuple[int, ...]
    ticket: tuple


def _ticket(raw, sources):
    return (sha256(raw.encode('utf-8')).hexdigest(), tuple(
        (s.room, s.object_id, s.state, s.keep_cycle_pixels, s.fit_background, sha256(s.data).hexdigest()) for s in sources))


def _source_image(source, room):
    if source.object_id is None:
        size = room.geometry.room_width, room.geometry.room_height
        if room.palette_cycles and not source.keep_cycle_pixels:
            raise ValueError(f'{room.name}: Farbzyklen zuerst entfernen oder bei demselben Gemälde die animierten Pixel ausdrücklich behalten.')
    else:
        if source.fit_background:
            raise ValueError("Größenanpassung ist nur für Raumhintergründe vorgesehen.")
        obj = next((h for h in room.hotspots if h.id == source.object_id), None)
        if obj is None or obj.sprite_pixels is None:
            raise ValueError('Bitte ein Objekt mit vorhandenem Grundbild wählen.')
        size = obj.width, obj.height
    try:
        with Image.open(BytesIO(source.data), formats=['PNG']) as im:
            if getattr(im, 'n_frames', 1) != 1 or source.data[24] > 8:
                raise ValueError('Bitte ein statisches PNG mit höchstens 8 Bit pro Kanal wählen.')
            if im.size != size and (not source.fit_background or source.keep_cycle_pixels):
                raise ValueError(f'{source.room}/{source.object_id or "Hintergrund"}: PNG muss exakt {size[0]} × {size[1]} Pixel groß sein.')
            rgba = im.convert('RGBA')
            if rgba.getchannel('A').getextrema() != (255, 255):
                raise ValueError('Raum- und Objektbilder müssen deckend sein. Für Objektbilder den passenden Raumausschnitt in Objektgröße verwenden. Tiefenmasken sind separate Daten.')
            rgb=rgba.convert('RGB')
            return ImageOps.fit(rgb,size,method=Image.Resampling.LANCZOS) if rgb.size!=size else rgb
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError('PNG-Datei konnte nicht gelesen werden.') from exc


def _quantized(colors, count):
    if not colors or count <= 0:
        return []
    if len(set(colors)) <= count:
        return sorted(set(colors))
    strip = Image.new('RGB', (len(colors), 1))
    strip.putdata(colors)
    q = strip.quantize(colors=count, method=Image.Quantize.MEDIANCUT)
    flat = q.getpalette()
    return [tuple(flat[i*3:i*3+3]) for i in sorted(set(q.getdata()))]


def _distance(a, b):
    return sum((x-y)**2 for x,y in zip(a,b))


def prepare_shared_artwork(raw, sources):
    sources = tuple(sources)
    if not sources or len({(s.room,s.object_id,s.state if s.object_id else 0) for s in sources}) != len(sources):
        raise ValueError('Bitte mindestens eine eindeutige Bildzuordnung wählen.')
    doc = parse_document(raw)
    rooms = {r.name:r for r in doc.rooms}
    if any(s.room not in rooms for s in sources):
        raise ValueError('Bitte vorhandene Räume wählen.')
    # Inventory travels across the entire game. Extend the common color bank
    # in every room, even if only selected rooms receive new images. Existing
    # palette entries and unselected room pixels are never changed.
    selected = doc.rooms
    images = tuple(_source_image(s, rooms[s.room]) for s in sources)
    animated = {i for r in selected for c in r.palette_cycles for i in range(c.first,c.last+1)}
    changed_indices = {i for r in selected for p in r.palette_sets for i,_ in p.changes}
    reserved = animated | changed_indices | {255}
    # Explicit native palette writes must not turn newly imported static art
    # into another unintended effect. Keep those slots outside the shared fit.
    actions = chain((a for seq in doc.interaction_sequences if seq.room in {r.name for r in selected}
                     for a in walk_cue_actions(seq.steps)),
                    (a for cue in doc.room_cues for a in walk_cue_actions((*cue.steps, *cue.on_cancel))))
    for a in actions:
        if isinstance(a, (RoomLight, RoomPaletteTransition)):
            reserved.update(range(a.first, a.last+1))
        elif isinstance(a, RoomColor):
            reserved.add(a.index)
        elif isinstance(a, RoomPaletteTransfer):
            reserved.add(a.target)
    # Never recolor an existing entry; reuse only common ordinary art colors.
    # Keep eight high slots available for newly authored effects in fresh rooms.
    common = {i:selected[0].palette[i] for i in range(48,min(len(r.palette) for r in selected))
              if i not in reserved and all(r.palette[i] == selected[0].palette[i] for r in selected)}
    available = [i for i in range(max(48,max(len(r.palette) for r in selected)),247) if i not in reserved]
    existing = set(common.values())
    by_source = [list(im.getdata()) for im in images]
    object_colors = [rgb for s,pixels in zip(sources,by_source) if s.object_id for rgb in pixels if rgb not in existing]
    # Small readable props receive color budget before the much larger paintings.
    added = _quantized(object_colors, len(available))
    existing.update(added)
    remaining = [rgb for s,pixels in zip(sources,by_source) if s.object_id is None for rgb in pixels if rgb not in existing]
    added += _quantized(remaining, len(available)-len(added))
    additions = dict(zip(available, added))
    shared = {**common, **additions}
    if not shared:
        raise ValueError('Keine gemeinsamen freien oder gleichfarbigen Kunst-Palettenplätze; zuerst gleiche Raumgrundpaletten vorbereiten.')
    palette_updates = {}
    for r in selected:
        p = list(r.palette)
        if additions:
            p.extend([(0,0,0)] * (max(additions)+1-len(p)))
            for i,rgb in additions.items(): p[i] = rgb
        palette_updates[r.name] = tuple(p)
    # The existing combined-project format persists a palette override with
    # its authored-background flag. Keep the unselected room paint byte-exact.
    candidate = canonical_json(replace(doc, rooms=tuple(
        replace(r,palette=palette_updates[r.name],authored_background=True)
        if r.palette != palette_updates[r.name] else r for r in doc.rooms)))
    lookup = {rgb:min(shared,key=lambda i:(_distance(rgb,shared[i]),i))
              for rgb in set(rgb for pixels in by_source for rgb in pixels)}
    previews = []
    for s,im,pixels in zip(sources,images,by_source):
        room = rooms[s.room]; palette = palette_updates[s.room]
        indices = bytearray(lookup[rgb] for rgb in pixels)
        if s.object_id is None and s.keep_cycle_pixels:
            active = {i for c in room.palette_cycles for i in range(c.first,c.last+1)}
            for i,phase in enumerate(room.pixels):
                if phase in active: indices[i] = phase
        art = IndexedArtwork(im.width, im.height, palette, bytes(indices))
        fitted = Image.frombytes('P', im.size, bytes(indices)); fitted.putpalette(bytes(c for rgb in palette for c in rgb)); fitted = fitted.convert('RGB')
        error = sum(sum(abs(a-b) for a,b in zip(x,y)) for x,y in zip(pixels,fitted.getdata()))/(3*len(pixels))
        if s.object_id is None:
            candidate = prepare_indexed_background(candidate,s.room,art.bmp()).project
        else:
            bmp=art.bmp(); review=review_indexed_object(candidate,bmp,s.room,s.object_id,s.state)
            candidate=apply_indexed_object(candidate,bmp,s.room,s.object_id,s.state,review.ticket)
        previews.append(FittedArtwork(s,im,fitted,error))
    _align_inventory_icon_palettes(parse_document(candidate).rooms)
    return SharedArtReview(candidate,tuple(previews),tuple(sorted(shared)),_ticket(raw,sources))


def apply_shared_artwork(raw,sources,ticket):
    sources=tuple(sources)
    if ticket!=_ticket(raw,sources):
        raise ValueError('Bitte aktuelle Bildzuordnungen und Projekt erneut prüfen.')
    return prepare_shared_artwork(raw,sources).project
