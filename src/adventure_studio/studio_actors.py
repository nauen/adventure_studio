"""Author playable native Actors and Costumes from Studio-uploaded PNG art."""

from __future__ import annotations

from dataclasses import replace
from math import isfinite
from pathlib import Path

from .scumm_costume_sound import CostumeSoundBinding, costume_sound_marker, costume_sound_slot
from .scumm_costume import CostumeAnimation, CostumeAsset, CostumeDirection, CostumeFrame, CostumeLayerTrack
from .scumm_project import ActorAsset, canonical_json, parse_document


def costume_names(raw: str) -> tuple[str, ...]:
    return tuple(costume.name for costume in parse_document(raw).costumes)


def actor_summary(raw: str) -> str:
    actors = parse_document(raw).actors
    return "\n".join(f"{actor.id}: {actor.costume} in {actor.room} bei ({actor.x}, {actor.y}), {actor.direction}"
                     + (f" → Talk: {actor.talk_hotspot}" if actor.talk_hotspot else "")
                     for actor in actors) or "Noch keine nativen Actors"


def _costume_image(path: str) -> tuple[int, int, bytes, tuple[tuple[int, int, int], ...]]:
    if not path:
        raise ValueError("Bitte ein PNG-Bild für die Costume auswählen")
    try:
        from PIL import Image
    except ImportError as error:
        raise ValueError("PNG-Import benötigt Pillow (Studio-Abhängigkeit)") from error
    with Image.open(Path(path)) as source:
        if source.format != "PNG":
            raise ValueError("Costume-Bild muss eine PNG-Datei sein")
        image = source.convert("RGBA")
    width, height = image.size
    if not 1 <= width <= 255 or not 1 <= height <= 255:
        raise ValueError("Costume-Frame benötigt 1–255 Pixel Breite und Höhe")
    pixel_bytes = image.tobytes()
    pixels = [tuple(pixel_bytes[index:index + 4])
              for index in range(0, len(pixel_bytes), 4)]
    if any(alpha not in (0, 255) for *_, alpha in pixels):
        raise ValueError("Native Costume unterstützt keine Teiltransparenz; PNG-Alpha muss 0 oder 255 sein")
    colors = [(r, g, b) for r, g, b, alpha in pixels if alpha == 255]
    if not colors:
        raise ValueError("Costume-Frame benötigt sichtbare Pixel")
    distinct = sorted(set(colors))
    if len(distinct) <= 31:
        palette_colors = distinct
        indices = {rgb: index + 1 for index, rgb in enumerate(palette_colors)}
        values = bytes(0 if pixel[3] == 0 else indices[pixel[:3]] for pixel in pixels)
    else:
        # ScummC's selected COST range contains 32 colors, including local
        # index zero for transparency. Quantization is explicit in the UI.
        image_colors = Image.new("RGB", (len(colors), 1))
        image_colors.putdata(colors)
        quantized = image_colors.quantize(colors=31, method=Image.Quantize.MEDIANCUT)
        palette_values = quantized.getpalette()
        used = sorted(set(quantized.tobytes()))
        palette_colors = [tuple(palette_values[i*3:i*3+3]) for i in used]
        mapping = {value: index + 1 for index, value in enumerate(used)}
        opaque_indices = iter(mapping[value] for value in quantized.tobytes())
        values = bytes(0 if pixel[3] == 0 else next(opaque_indices) for pixel in pixels)
    palette = [(0, 0, 0)] * 48
    for index, rgb in enumerate(palette_colors, start=17):
        palette[index] = rgb
    return width, height, values, tuple(palette)


def create_costume(raw: str, png_path: str, name: str, playable: bool = False) -> str:
    """Create a Costume from actual uploaded art, with a native idle and action pose."""
    document = parse_document(raw)
    width, height, pixels, palette = _costume_image(png_path)
    frame = CostumeFrame("Pose0", width, height, pixels, -width // 2, 1 - height)
    directions = tuple(CostumeDirection(direction, (frame.id,))
                       for direction in ("N", "E", "S", "W"))
    actions = tuple(CostumeDirection(direction, (frame.id,), loop=False)
                    for direction in ("N", "E", "S", "W"))
    costume = CostumeAsset(name, palette, (frame,), (
        CostumeAnimation("stand", directions, 12),
        CostumeAnimation("talk_start", directions, 16),
        CostumeAnimation("talk_stop", directions, 20),
        CostumeAnimation("gesture", actions, 24)))
    if playable:
        costume = replace(costume, animations=(CostumeAnimation("init", directions, 4),
                                               CostumeAnimation("walk", directions, 8),
                                               *costume.animations))
    return canonical_json(replace(document, costumes=(*document.costumes, costume)))


def add_recovered_costume(raw: str, name: str, costume_file: str, palette_file: str) -> str:
    """Add an editable copy using the existing native costume model and checks."""
    from .scumm_costume_recovery import recover_costume
    from .scumm_costume_view import read_costume_palette

    if not name or not costume_file or not palette_file:
        raise ValueError("Für die Kostümkopie Name, COST-Datei und passende Palette wählen.")
    document = parse_document(raw)
    if any(item.name.casefold() == name.casefold() for item in document.costumes):
        raise ValueError("Dieser Kostümname wird bereits verwendet. Bitte einen anderen Namen wählen.")
    costume = recover_costume(Path(costume_file).read_bytes(),
                              read_costume_palette(Path(palette_file).read_bytes()), name)
    return canonical_json(replace(document, costumes=(*document.costumes, costume)))


def _costume_layout_context(document, name, frame_id):
    costume = next((item for item in document.costumes if item.name == name), None)
    if costume is None:
        raise ValueError("Bitte ein vorhandenes Kostüm auswählen.")
    choices = tuple(item.id for item in costume.frames)
    frame = next((item for item in costume.frames if item.id == frame_id), costume.frames[0])
    return costume, choices, (name, frame.id, frame.offset_x, frame.offset_y,
                              frame.advance_x, -frame.advance_y, costume.mirror_west)


def costume_layout_context(raw: str, name: str, frame_id: str | None):
    _, choices, context = _costume_layout_context(parse_document(raw), name, frame_id)
    return choices, context


def set_costume_layout(raw, name, frame_id, x, y, next_x, next_y, mirror_west, loaded):
    """Edit a picture's anchor and where later, visible layers are drawn."""
    document = parse_document(raw)
    costume, _, current = _costume_layout_context(document, name, frame_id)
    if frame_id != current[1] or tuple(loaded or ()) != current:
        raise ValueError("Das ausgewählte Kostümbild hat sich geändert. Bitte die aktuellen Werte verwenden.")
    if any(type(n) not in (int, float) or not isfinite(n) or n != int(n)
           for n in (x, y, next_x, next_y)):
        raise ValueError("Position und Ebenenversatz brauchen ganze Pixelwerte.")
    frames = tuple(replace(frame, offset_x=int(x), offset_y=int(y),
                           advance_x=int(next_x), advance_y=-int(next_y))
                   if frame.id == frame_id else frame for frame in costume.frames)
    updated = replace(costume, frames=frames, mirror_west=mirror_west)
    return canonical_json(replace(document, costumes=tuple(
        updated if item.name == name else item for item in document.costumes)))


def costume_summary(raw: str, name: str | None) -> str:
    document = parse_document(raw)
    costume = next((costume for costume in document.costumes if costume.name == name), None)
    if costume is None:
        return "Bitte eine Costume wählen"
    frames = ", ".join(frame.id for frame in costume.frames)
    animations = "\n".join(
        f"{animation.name} ({animation.index if animation.index is not None else 'Standard'}): "
        + "; ".join(f"{direction.direction} = {', '.join(direction.commands)}"
                     for direction in animation.directions)
        for animation in costume.animations)
    return f"Frames: {frames}\nAnimationen:\n{animations}"


def add_costume_frame(raw: str, name: str, png_path: str, frame_id: str) -> str:
    """Add visible artwork without silently recoloring previously authored frames."""
    document = parse_document(raw)
    existing = next((item for item in document.costumes if item.name == name), None)
    if existing is None:
        raise ValueError("Bitte eine vorhandene Costume auswählen")
    width, height, values, imported_palette = _costume_image(png_path)
    used = {pixel for frame in existing.frames for pixel in frame.pixels if pixel}
    palette = list(existing.palette)
    color_indices = {palette[existing.palette_first + index]: index for index in sorted(used)}
    free_indices = iter(index for index in range(1, existing.palette_last - existing.palette_first + 1)
                        if index not in used)
    mapping = {0: 0}
    for source_index in sorted(set(values) - {0}):
        color = imported_palette[16 + source_index]
        if color in color_indices:
            mapping[source_index] = color_indices[color]
        else:
            next_index = next(free_indices, None)
            if next_index is None:
                raise ValueError("Costume-Palette enthält bereits 31 Farben; bitte PNG-Farben angleichen")
            palette[existing.palette_first + next_index] = color
            color_indices[color] = next_index
            mapping[source_index] = next_index
    frame = CostumeFrame(frame_id, width, height,
                         bytes(mapping[value] for value in values), -width // 2, 1 - height)
    updated = replace(existing, palette=tuple(palette), frames=(*existing.frames, frame))
    costumes = tuple(updated if item.name == name else item for item in document.costumes)
    return canonical_json(replace(document, costumes=costumes))


def costume_layer_names(raw: str, costume_name: str | None) -> tuple[str, ...]:
    costume = next((item for item in parse_document(raw).costumes if item.name == costume_name), None)
    return costume.layer_order if costume else ()


def add_costume_layer(raw: str, costume_name: str, layer: str, before: str | None) -> str:
    document = parse_document(raw)
    costume = next((item for item in document.costumes if item.name == costume_name), None)
    if costume is None or (before is not None and before not in costume.layer_order):
        raise ValueError("Bitte Kostüm und eine vorhandene Ebene auswählen.")
    if not isinstance(layer, str) or not layer.strip() or layer in costume.layer_order:
        raise ValueError("Die neue Ebene benötigt einen eigenen Namen.")
    index = costume.layer_order.index(before) if before is not None else len(costume.layer_order)
    updated = replace(costume, layer_order=(*costume.layer_order[:index], layer, *costume.layer_order[index:]))
    return canonical_json(replace(document, costumes=tuple(
        updated if item.name == costume_name else item for item in document.costumes)))


def set_costume_animation(raw: str, costume_name: str, animation_name: str, index: int | float,
                          direction: str, commands: str, loop: bool, layer: str = "body") -> str:
    """Author a native COST command sequence on one layer in one direction."""
    document = parse_document(raw)
    costume = next((item for item in document.costumes if item.name == costume_name), None)
    if costume is None:
        raise ValueError("Bitte eine vorhandene Costume auswählen")
    if type(index) not in (int, float) or int(index) != index:
        raise ValueError("Animationsindex muss eine ganze Zahl sein")
    if layer not in costume.layer_order:
        raise ValueError("Bitte eine vorhandene Kostümebene auswählen")
    if not isinstance(commands, str) or (layer == "body" and not commands.strip()):
        raise ValueError("Animation benötigt Frame-IDs oder native COST-Kommandos")
    sequence = tuple(token.strip() for token in commands.split(",")) if commands.strip() else ()
    if any(not token for token in sequence):
        raise ValueError("Animation enthält einen leeren Schritt")

    def change_track(previous):
        if layer == "body":
            return replace(previous, commands=sequence, loop=loop)
        other = tuple(track for track in previous.layers if track.layer != layer)
        return replace(previous, layers=(*other, CostumeLayerTrack(layer, sequence, loop)))

    new_direction = change_track(CostumeDirection(direction, ()))
    animations = list(costume.animations)
    position = next((i for i, item in enumerate(animations) if item.name == animation_name), None)
    if position is None:
        animations.append(CostumeAnimation(animation_name, (new_direction,), int(index)))
    else:
        current = animations[position]
        previous = next((item for item in current.directions if item.direction == direction), None)
        if previous is not None:
            new_direction = change_track(previous)
        directions = tuple(item for item in current.directions if item.direction != direction)
        animations[position] = replace(current, index=int(index),
                                       directions=(*directions, new_direction))
    updated = replace(costume, animations=tuple(animations))
    costumes = tuple(updated if item.name == costume_name else item for item in document.costumes)
    return canonical_json(replace(document, costumes=costumes))


def costume_frame_names(raw: str, costume_name: str | None) -> tuple[str, ...]:
    costume = next((item for item in parse_document(raw).costumes if item.name == costume_name), None)
    return tuple(frame.id for frame in costume.frames) if costume else ()


def set_costume_speaking_pose(raw: str, costume_name: str, frame_id: str) -> str:
    """Assign one imported pose to the native dialogue gesture in every direction."""
    document = parse_document(raw)
    costume = next((item for item in document.costumes if item.name == costume_name), None)
    if costume is None:
        raise ValueError("Bitte eine vorhandene Costume auswählen")
    if frame_id not in {frame.id for frame in costume.frames}:
        raise ValueError("Bitte ein vorhandenes Costume-Frame als Sprechpose wählen")
    existing = next((animation for animation in costume.animations if animation.name == "gesture"), None)
    if existing is not None and existing.index not in (None, 24):
        raise ValueError("Die vorhandene gesture-Animation verwendet einen anderen nativen Index")
    stand = next((animation for animation in costume.animations if animation.name == "stand"), None)
    if stand is None or stand.index != 12:
        raise ValueError("Die Sprechpose benötigt eine native stand-Animation mit Index 12")
    for name, index in (("talk_start", 16), ("talk_stop", 20)):
        previous = next((animation for animation in costume.animations if animation.name == name), None)
        if previous is not None and previous.index != index:
            raise ValueError(f"Die native {name}-Animation benötigt Index {index}")

    def body_directions(animation_name, bodies):
        previous = next((animation for animation in costume.animations if animation.name == animation_name), None)
        layers = {item.direction: item.layers for item in previous.directions} if previous else {}
        return tuple(CostumeDirection(direction, commands, True, layers.get(direction, ()))
                     for direction, commands in bodies)

    frames = tuple((direction, (frame_id,)) for direction in ("N", "E", "S", "W"))
    gesture = CostumeAnimation("gesture", body_directions("gesture", frames), 24)
    talk_start = CostumeAnimation("talk_start", body_directions("talk_start", frames), 16)
    talk_stop = CostumeAnimation("talk_stop", body_directions("talk_stop", (
        (direction.direction, direction.commands) for direction in stand.directions)), 20)
    animations = tuple(animation for animation in costume.animations
                       if animation.name not in ("gesture", "talk_start", "talk_stop"))
    updated = replace(costume, animations=(*animations, talk_start, talk_stop, gesture))
    costumes = tuple(updated if item.name == costume_name else item for item in document.costumes)
    return canonical_json(replace(document, costumes=costumes))


def set_costume_direction_speaking_pose(raw: str, costume_name: str,
                                        direction: str, frame_id: str) -> str:
    """Replace one native speaking direction without changing the other three."""
    return set_costume_direction_speaking_sequence(raw, costume_name, direction, frame_id)


def set_costume_direction_speaking_sequence(raw: str, costume_name: str,
                                            direction: str, frame_ids: str) -> str:
    """Author an ordered, looping native speaking sequence for one direction."""
    document = parse_document(raw)
    costume = next((item for item in document.costumes if item.name == costume_name), None)
    if costume is None:
        raise ValueError("Bitte eine vorhandene Costume auswählen")
    if direction not in ("N", "E", "S", "W"):
        raise ValueError("Bitte eine gültige Blickrichtung N/E/S/W auswählen")
    if not isinstance(frame_ids, str) or not frame_ids.strip():
        raise ValueError("Bitte mindestens ein PNG-Frame für die Sprechfolge wählen")
    sequence = tuple(item.strip() for item in frame_ids.split(","))
    available = {frame.id for frame in costume.frames}
    if any(not item or item not in available for item in sequence):
        raise ValueError("Bitte ein vorhandenes Costume-Frame für jeden Schritt der Sprechfolge wählen")
    by_name = {animation.name: animation for animation in costume.animations}
    for name, index in (("stand", 12), ("talk_start", 16),
                        ("talk_stop", 20), ("gesture", 24)):
        animation = by_name.get(name)
        if animation is None or animation.index != index:
            raise ValueError(f"Die Sprechpose benötigt {name} mit nativem Index {index}")
        if {item.direction for item in animation.directions} != {"N", "E", "S", "W"}:
            raise ValueError(f"Die Animation {name} benötigt alle vier Blickrichtungen")
    animations = tuple(replace(animation, directions=tuple(
        replace(item, commands=sequence, loop=True) if item.direction == direction else item
        for item in animation.directions))
        if animation.name in ("gesture", "talk_start") else animation
        for animation in costume.animations)
    costumes = tuple(replace(costume, animations=animations) if item.name == costume_name
                     else item for item in document.costumes)
    return canonical_json(replace(document, costumes=costumes))


def costume_direction_speaking_frame(raw: str, costume_name: str | None,
                                     direction: str) -> str | None:
    costume = next((item for item in parse_document(raw).costumes
                    if item.name == costume_name), None)
    gesture = next((item for item in costume.animations if item.name == "gesture"), None) if costume else None
    selected = next((item for item in gesture.directions if item.direction == direction), None) if gesture else None
    if selected and len(selected.commands) == 1 and selected.commands[0] in {f.id for f in costume.frames}:
        return selected.commands[0]
    return None


def costume_animation_names(raw: str, costume_name: str | None) -> tuple[str, ...]:
    costume = next((item for item in parse_document(raw).costumes if item.name == costume_name), None)
    return tuple(item.name for item in costume.animations) if costume else ()


def costume_animation_steps(raw: str, costume_name: str | None,
                            animation_name: str | None, direction: str, layer: str = "body") -> tuple[str, ...]:
    costume = next((item for item in parse_document(raw).costumes if item.name == costume_name), None)
    animation = next((item for item in costume.animations if item.name == animation_name), None) if costume else None
    selected = next((item for item in animation.directions if item.direction == direction), None) if animation else None
    if selected and layer != "body":
        selected = next((track for track in selected.layers if track.layer == layer), None)
    return selected.commands if selected else ()


def costume_timeline_images(raw: str, costume_name: str | None,
                            animation_name: str | None, direction: str, layer: str = "body"):
    """Render real authored frame pixels and native command cards in order."""
    from PIL import Image, ImageDraw

    costume = next((item for item in parse_document(raw).costumes if item.name == costume_name), None)
    if costume is None:
        return []
    frames = {frame.id: frame for frame in costume.frames}
    results = []
    for index, command in enumerate(costume_animation_steps(raw, costume_name, animation_name, direction, layer)):
        if command in frames:
            frame = frames[command]
            pixels = bytes(component for value in frame.pixels for component in
                           ((*costume.palette[costume.palette_first + value], 255)
                            if value else (0, 0, 0, 0)))
            original = Image.frombytes("RGBA", (frame.width, frame.height), pixels)
            scale = min(8, 96 / max(frame.width, frame.height))
            enlarged = original.resize((max(1, round(frame.width * scale)),
                                        max(1, round(frame.height * scale))),
                                       Image.Resampling.NEAREST)
            card = Image.new("RGB", (112, 112), (42, 45, 52))
            card.paste(enlarged, ((112 - enlarged.width) // 2, (112 - enlarged.height) // 2), enlarged)
        else:
            card = Image.new("RGB", (112, 112), (42, 45, 52))
            slot = costume_sound_slot(command)
            label = f"Tonmarke {slot}" if slot is not None else command
            ImageDraw.Draw(card).text((15, 48), label, fill=(244, 232, 155))
        results.append((card, f"{index + 1}. {label if command not in frames else command}"))
    return results


def _actor_pose_costume(raw: str, actor_id: str | None):
    document = parse_document(raw)
    actor = next((a for a in document.actors if a.id == actor_id), None)
    return next((c for c in document.costumes if actor and c.name == actor.costume), None)


def _pose_frame_ids(costume, animation, direction: str) -> tuple[str, ...]:
    if costume is None or animation is None:
        return ()
    selected = next((d for d in animation.directions if d.direction == direction), None)
    ids = {frame.id for frame in costume.frames}
    return tuple(dict.fromkeys(cmd for cmd in selected.commands if cmd in ids)) if selected else ()


def actor_pose_animation_choices(raw: str, actor_id: str | None) -> tuple[str, ...]:
    """Only animations containing at least one actual image frame."""
    costume = _actor_pose_costume(raw, actor_id)
    return tuple(a.name for a in costume.animations if any(
        _pose_frame_ids(costume, a, d.direction) for d in a.directions)) if costume else ()


def actor_pose_directions(raw: str, actor_id: str | None, animation: str = "stand") -> tuple[str, ...]:
    """Directions with a real frame in the selected authored animation."""
    costume = _actor_pose_costume(raw, actor_id)
    selected = next((a for a in costume.animations if a.name == animation), None) if costume else None
    return tuple(d for d in ("N", "E", "S", "W") if _pose_frame_ids(costume, selected, d))


def actor_pose_frame_choices(raw: str, actor_id: str | None, animation: str,
                             direction: str) -> tuple[str, ...]:
    """Unique image IDs in command order; native control commands are not poses."""
    costume = _actor_pose_costume(raw, actor_id)
    selected = next((a for a in costume.animations if a.name == animation), None) if costume else None
    return _pose_frame_ids(costume, selected, direction)


def render_scaled_actor_pose(raw: str, actor_id: str, direction: str, scale: int, *,
                             animation: str = "stand", frame_id: str | None = None):
    """Return an authored image from a selected animation, scaled offset and frame ID.

    Preserve the local COST palette and transparent index zero. Nearest-neighbor
    scaling is an editor approximation, not ScummVM's costume rasterizer.
    """
    from PIL import Image

    if type(scale) is not int or not 1 <= scale <= 255:
        raise ValueError("Actor-Vorschau benötigt eine Skalierung von 1–255")
    costume = _actor_pose_costume(raw, actor_id)
    selected = next((a for a in costume.animations if a.name == animation), None) if costume else None
    choices = _pose_frame_ids(costume, selected, direction)
    if not choices or (frame_id is not None and frame_id not in choices):
        raise ValueError("Kein Bildframe für diese Actor-Animation und Blickrichtung vorhanden")
    frame = next(f for f in costume.frames if f.id == (frame_id if frame_id is not None else choices[0]))
    rgba = bytes(channel for value in frame.pixels for channel in
                 ((*costume.palette[costume.palette_first + value], 255)
                  if value else (0, 0, 0, 0)))
    image = Image.frombytes("RGBA", (frame.width, frame.height), rgba)
    image = image.resize((max(1, round(frame.width * scale / 255)),
                          max(1, round(frame.height * scale / 255))), Image.Resampling.NEAREST)
    offset = (round(frame.offset_x * scale / 255), round(frame.offset_y * scale / 255))
    return image, offset, frame.id


def render_costume_frame(raw: str, costume_name: str, frame_id: str):
    """Display an authored native COST bitmap, with its indexed palette.

    This is a still Editor preview. Native animation timing, actor movement,
    and ScummVM's renderer are intentionally not simulated here.
    """
    from PIL import Image

    costume = next((item for item in parse_document(raw).costumes
                    if item.name == costume_name), None)
    if costume is None:
        raise ValueError("Die Costume der Sprecherfigur ist nicht vorhanden")
    frame = next((item for item in costume.frames if item.id == frame_id), None)
    if frame is None:
        raise ValueError("Das gewählte PNG-Frame gehört nicht zur Sprecher-Costume")
    rgba = bytes(channel for value in frame.pixels for channel in
                 ((*costume.palette[costume.palette_first + value], 255)
                  if value else (0, 0, 0, 0)))
    original = Image.frombytes("RGBA", (frame.width, frame.height), rgba)
    scale = min(8, 224 / max(frame.width, frame.height))
    image = original.resize((max(1, round(frame.width * scale)),
                             max(1, round(frame.height * scale))),
                            Image.Resampling.NEAREST)
    canvas = Image.new("RGB", (256, 256), (36, 40, 48))
    canvas.paste(image, ((256 - image.width) // 2,
                         (256 - image.height) // 2), image)
    return canvas


def render_costume_preview(raw: str, costume_name: str, animation_name: str,
                           direction: str, frame_duration_ms: int | float,
                           destination: Path) -> Path:
    """Render authored frame order as a preview GIF, not a SCUMM runtime simulation."""
    document = parse_document(raw)
    costume = next((item for item in document.costumes if item.name == costume_name), None)
    if costume is None:
        raise ValueError("Bitte eine Costume auswählen")
    animation = next((item for item in costume.animations if item.name == animation_name), None)
    if animation is None:
        raise ValueError("Bitte eine Animation auswählen")
    selected = next((item for item in animation.directions if item.direction == direction), None)
    if selected is None:
        raise ValueError("Diese Animation hat keine Frames für die gewählte Richtung")
    return render_costume_frame_sequence_preview(
        raw, costume_name, selected.commands, frame_duration_ms,
        destination, loop=selected.loop)



def render_costume_frame_sequence_preview(
        raw: str, costume_name: str, frame_ids: tuple[str, ...],
        frame_duration_ms: int | float, destination: Path, *, loop: bool = True) -> Path:
    """Render existing native COST pixel frames in order, without project edits."""
    from PIL import Image

    if (type(frame_duration_ms) not in (int, float) or int(frame_duration_ms) != frame_duration_ms
            or not 40 <= frame_duration_ms <= 2000):
        raise ValueError("Vorschau-Framezeit muss zwischen 40 und 2000 Millisekunden liegen")
    document = parse_document(raw)
    costume = next((item for item in document.costumes if item.name == costume_name), None)
    if costume is None:
        raise ValueError("Bitte eine vorhandene Costume auswählen")
    by_id = {frame.id: frame for frame in costume.frames}
    frames = [by_id[command] for command in frame_ids if command in by_id]
    if not frames:
        raise ValueError("Die Animationsfolge enthält keine darstellbaren Frames")
    # All poses share the same native actor origin. A fixed canvas and nearest-
    # neighbor scaling retain the relative frame offsets and pixel-art edges.
    left = min(frame.offset_x for frame in frames)
    top = min(frame.offset_y for frame in frames)
    right = max(frame.offset_x + frame.width for frame in frames)
    bottom = max(frame.offset_y + frame.height for frame in frames)
    scale = min(8, 224 / max(right - left, bottom - top))
    rendered = []
    for frame in frames:
        rgba = bytes(channel for value in frame.pixels for channel in
                     ((*costume.palette[costume.palette_first + value], 255)
                      if value else (0, 0, 0, 0)))
        original = Image.frombytes("RGBA", (frame.width, frame.height), rgba)
        image = original.resize((max(1, round(frame.width * scale)),
                                 max(1, round(frame.height * scale))), Image.Resampling.NEAREST)
        canvas = Image.new("RGB", (256, 256), (36, 40, 48))
        x = round((256 - (right - left) * scale) / 2 + (frame.offset_x - left) * scale)
        y = round((256 - (bottom - top) * scale) / 2 + (frame.offset_y - top) * scale)
        canvas.paste(image, (x, y), image)
        rendered.append(canvas)
    destination.parent.mkdir(parents=True, exist_ok=True)
    options = {"save_all": True, "append_images": rendered[1:],
               "duration": int(frame_duration_ms), "optimize": False, "disposal": 2}
    if loop:
        options["loop"] = 0
    rendered[0].save(destination, format="GIF", **options)
    return destination


def edit_costume_timeline(raw: str, costume_name: str, animation_name: str,
                          direction: str, step_number: int | float | None,
                          operation: str, command: str | None = None, *, layer: str = "body") -> str:
    """Edit a native command sequence without altering other directions or layers."""
    document = parse_document(raw)
    costume = next((item for item in document.costumes if item.name == costume_name), None)
    if costume is None:
        raise ValueError("Bitte eine Costume auswählen")
    animation = next((item for item in costume.animations if item.name == animation_name), None)
    if animation is None:
        raise ValueError("Bitte eine vorhandene Animation auswählen")
    selected = next((item for item in animation.directions if item.direction == direction), None)
    if selected is None:
        raise ValueError("Die gewählte Animation hat noch keine Folge für diese Richtung")
    if layer not in costume.layer_order:
        raise ValueError("Bitte eine vorhandene Kostümebene auswählen")
    track = selected if layer == "body" else next((t for t in selected.layers if t.layer == layer),
                                                   CostumeLayerTrack(layer, ()))
    commands = list(track.commands)
    if operation == "Anhängen":
        if command is None:
            raise ValueError("Bitte ein Frame oder COST-Kommando wählen")
        if costume_sound_slot(command) is not None and not track.loop and commands:
            # The native decoder must return from its last animation tick.
            # Keep the existing closing frame after a newly added sound.
            commands.insert(len(commands) - 1, command)
        else:
            commands.append(command)
    else:
        if (step_number is None or type(step_number) not in (int, float)
                or int(step_number) != step_number or not 0 <= int(step_number) < len(commands)):
            raise ValueError("Bitte einen gültigen Animationsschritt auswählen")
        index = int(step_number)
        if operation == "Entfernen":
            if len(commands) == 1 and layer == "body":
                raise ValueError("Eine native Richtung benötigt mindestens einen Animationsschritt")
            commands.pop(index)
        elif operation in ("Nach oben", "Nach unten"):
            other = index + (-1 if operation == "Nach oben" else 1)
            if not 0 <= other < len(commands):
                raise ValueError("Animationsschritt ist bereits am Rand")
            commands[index], commands[other] = commands[other], commands[index]
        else:
            raise ValueError("Unbekannte Timeline-Aktion")
    if layer == "body":
        updated_direction = replace(selected, commands=tuple(commands))
    else:
        other_tracks = tuple(t for t in selected.layers if t.layer != layer)
        updated_direction = replace(selected, layers=(*other_tracks, replace(track, commands=tuple(commands))))
    updated_animation = replace(animation, directions=tuple(
        updated_direction if item.direction == direction else item for item in animation.directions))
    updated_costume = replace(costume, animations=tuple(
        updated_animation if item.name == animation_name else item for item in costume.animations))
    costumes = tuple(updated_costume if item.name == costume_name else item for item in document.costumes)
    return canonical_json(replace(document, costumes=costumes))


def add_actor(raw: str, actor_id: str, costume_name: str, room: str, x: int | float,
              y: int | float, direction: str, display_name: str) -> str:
    document = parse_document(raw)
    if (type(x) not in (int, float) or type(y) not in (int, float)
            or int(x) != x or int(y) != y):
        raise ValueError("Actor-Position benötigt ganze Pixelkoordinaten")
    actor = ActorAsset(actor_id, costume_name, room, int(x), int(y), direction,
                       display_name or None)
    return canonical_json(replace(document, actors=(*document.actors, actor)))


def move_actor(raw: str, actor_id: str, room: str, x: int | float, y: int | float,
               direction: str) -> str:
    document = parse_document(raw)
    if (type(x) not in (int, float) or type(y) not in (int, float)
            or int(x) != x or int(y) != y):
        raise ValueError("Actor-Position benötigt ganze Pixelkoordinaten")
    selected = next((actor for actor in document.actors if actor.id == actor_id), None)
    if selected is None:
        raise ValueError("Unbekannter Actor")
    if selected.talk_hotspot is not None and selected.room != room:
        raise ValueError("Vor dem Raumwechsel die NPC-Dialogbindung entfernen")
    actors = tuple(replace(actor, room=room, x=int(x), y=int(y), direction=direction)
                   if actor.id == actor_id else actor for actor in document.actors)
    return canonical_json(replace(document, actors=actors))


def set_actor_talk_target(raw: str, actor_id: str, room: str | None,
                          hotspot_id: str | None) -> str:
    """Bind a visible native Actor to an existing Talk object, or remove the link."""
    document = parse_document(raw)
    actor = next((item for item in document.actors if item.id == actor_id), None)
    if actor is None:
        raise ValueError("Unbekannter Actor")
    if room is not None and hotspot_id is None:
        raise ValueError("Bitte ein Dialogobjekt auswählen")
    if hotspot_id is not None and room != actor.room:
        raise ValueError("Actor und Dialogobjekt müssen im selben Raum liegen")
    actors = tuple(replace(item, talk_hotspot=hotspot_id) if item.id == actor_id else item
                   for item in document.actors)
    return canonical_json(replace(document, actors=actors))


def set_actor_talk_cue(raw: str, actor_id: str, cue_id: str | None) -> str:
    """Choose or clear a reusable rule for the selected figure's speech animation."""
    return _set_actor_behavior(raw, actor_id, talk_cue=cue_id)


def set_actor_walk_cue(raw: str, actor_id: str, cue_id: str | None) -> str:
    """Choose or clear a reusable rule for the selected figure's walk animation."""
    return _set_actor_behavior(raw, actor_id, walk_cue=cue_id)


def _set_actor_behavior(raw: str, actor_id: str, **binding) -> str:
    document = parse_document(raw)
    if not any(actor.id == actor_id for actor in document.actors):
        raise ValueError("Unbekannter Actor")
    actors = tuple(replace(actor, **binding) if actor.id == actor_id else actor
                   for actor in document.actors)
    return canonical_json(replace(document, actors=actors))


def set_ego_costume(raw: str, costume_name: str | None) -> str:
    """Choose an authored native COST for the existing player, or restore the default."""
    return canonical_json(replace(parse_document(raw), ego_costume=costume_name))


def set_actor_costume_sound(raw: str, actor_id: str, slot: int, sound_id: str | None) -> str:
    """Assign the selected classic cue to an existing named sound, or clear it."""
    from .scumm_project import canonical_json

    costume_sound_marker(slot)
    document = parse_document(raw)
    actor = next((item for item in document.actors if item.id == actor_id), None)
    if actor is None:
        raise ValueError("Bitte eine vorhandene Figur auswählen.")
    bindings = tuple(item for item in actor.costume_sounds if item.slot != slot)
    if sound_id is not None:
        bindings = (*bindings, CostumeSoundBinding(slot, sound_id))
    updated = replace(actor, costume_sounds=tuple(sorted(bindings, key=lambda binding: binding.slot)))
    changed = canonical_json(replace(document, actors=tuple(updated if item is actor else item
                                                          for item in document.actors)))
    parse_document(changed)
    return changed


def set_actor_costume(raw: str, actor_id: str, costume_name: str) -> str:
    """Bind an existing Story or native Actor to an authored COST resource."""
    document = parse_document(raw)
    actor = next((actor for actor in document.actors if actor.id == actor_id), None)
    if actor is None:
        raise ValueError("Unbekannter Actor")
    costume = next((item for item in document.costumes if item.name == costume_name), None)
    if costume is None:
        raise ValueError("Bitte eine vorhandene Costume auswählen")
    if (actor.initial_animation is not None
            and actor.initial_animation not in {animation.name for animation in costume.animations}):
        raise ValueError("Die Startanimation des Actors fehlt in der gewählten Costume")
    actors = tuple(replace(item, costume=costume_name) if item.id == actor_id else item
                   for item in document.actors)
    return canonical_json(replace(document, actors=actors))


def set_actor_initial_animation(raw: str, actor_id: str, animation: str | None) -> str:
    """Select a native COST animation to play when the Actor first enters the game."""
    document = parse_document(raw)
    if not any(actor.id == actor_id for actor in document.actors):
        raise ValueError("Unbekannter Actor")
    actors = tuple(replace(actor, initial_animation=animation or None)
                   if actor.id == actor_id else actor for actor in document.actors)
    return canonical_json(replace(document, actors=actors))


def set_actor_initial_zclip(raw: str, actor_id: str, plane: int | float,
                            reset_on_room_entry: bool | None = None) -> str:
    """Set the initial native force-clip; zero keeps walkbox clipping."""
    document = parse_document(raw)
    if type(plane) not in (int, float) or plane not in (0, 1, 2, 3, 4):
        raise ValueError("Z-Ebene muss eine ganze Zahl von 0 bis 4 sein")
    if not any(actor.id == actor_id for actor in document.actors):
        raise ValueError("Unbekannter Actor")
    if reset_on_room_entry is not None and type(reset_on_room_entry) is not bool:
        raise ValueError("Raumwechsel-Z-Verdeckung benötigt eine boolesche Einstellung")
    return canonical_json(replace(document, actors=tuple(
        replace(actor, initial_zclip=int(plane), reset_zclip_on_room_entry=(
            actor.reset_zclip_on_room_entry if reset_on_room_entry is None else reset_on_room_entry))
        if actor.id == actor_id else actor for actor in document.actors)))


def set_actor_room_zclip(raw: str, actor_id: str, room: str, plane: int | float | None,
                         restore_on_entry: bool | None = None) -> str:
    """Configure the destination profile used by a native Actor transfer; None removes it."""
    document = parse_document(raw)
    actor = next((a for a in document.actors if a.id == actor_id), None)
    if actor is None:
        raise ValueError("Actor existiert nicht")
    target = next((r for r in document.rooms if r.name == room), None)
    if target is None or room == actor.room:
        raise ValueError("Bitte einen anderen vorhandenen Actor-Zielraum wählen")
    if restore_on_entry is not None and type(restore_on_entry) is not bool:
        raise ValueError("Raumprofil-Wiederherstellung muss boolesch sein")
    profiles = dict(actor.room_zclips)
    if plane is None:
        profiles.pop(room, None)
    elif type(plane) in (int, float) and plane in range(min(4, len(target.zplanes)) + 1):
        profiles[room] = int(plane)
    else:
        raise ValueError("Z-Ebene muss im Zielraum vorhanden sein")
    updated = canonical_json(replace(document, actors=tuple(
        replace(a, room_zclips=tuple(sorted(profiles.items())),
                restore_profile_on_entry=a.restore_profile_on_entry if restore_on_entry is None else restore_on_entry)
        if a.id == actor_id else a
        for a in document.actors)))
    parse_document(updated)
    return updated
