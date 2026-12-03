"""Measure ScummVM fades against a stationary, pre-interaction room image."""

from PIL import Image, ImageChops


def _distance(before: Image.Image, after: Image.Image) -> Image.Image:
    r, g, b = ImageChops.difference(before, after).split()
    return ImageChops.lighter(ImageChops.lighter(r, g), b)


def fade_sample(baseline: Image.Image, frame: Image.Image,
                regions: tuple[tuple[int, int, int, int], ...],
                *, fill_rgb: tuple[int, int, int] = (0, 0, 0)) -> dict[str, int]:
    """Distinguish retained background from native palette index 0 and other changes."""
    if baseline.size != frame.size or not regions:
        raise ValueError("Fade samples require matching screen dimensions and named room regions")
    result = {"covered": 0, "retained": 0, "other": 0}
    for left, top, right, bottom in regions:
        if not (0 <= left < right <= baseline.width and 0 <= top < bottom <= baseline.height):
            raise ValueError("Fade region outside native screen")
        selection = (left, top, right, bottom)
        before, after = (image.crop(selection).convert("RGB") for image in (baseline, frame))
        fill = Image.new("RGB", before.size, fill_rgb)
        # Native rendering may quantize colors. Keep the two 8-unit
        # tolerances disjoint, or the same pixel could satisfy both controls.
        if sum(_distance(before, fill).histogram()[:17]):
            raise ValueError("Fade baseline must contrast with the room's fill color")
        covered = sum(_distance(after, fill).histogram()[:9])
        retained = sum(_distance(before, after).histogram()[:9])
        result["covered"] += covered
        result["retained"] += retained
        result["other"] += before.width * before.height - covered - retained
    return result


def fade_phase(sample: dict[str, int]) -> str:
    """Distinguish interim wipes/dissolves from filled, restored or unrelated frames."""
    total = sum(sample.values())
    if total < 1:
        raise ValueError("Fade sample contains no pixels")
    covered, retained, other = (sample[key] / total for key in ("covered", "retained", "other"))
    if retained >= 0.94:
        return "clear"
    if covered >= 0.94:
        return "covered"
    if covered >= 0.1 and retained >= 0.1 and other <= 0.12:
        return "partial"
    return "unrelated"
