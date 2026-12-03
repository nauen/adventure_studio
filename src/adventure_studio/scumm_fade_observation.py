"""Measure ScummVM fades against a stationary, pre-interaction room image."""

from PIL import Image, ImageChops


def fade_sample(baseline: Image.Image, frame: Image.Image,
                regions: tuple[tuple[int, int, int, int], ...]) -> dict[str, int]:
    """Count background pixels that are black, retained, or changed otherwise."""
    if baseline.size != frame.size or not regions:
        raise ValueError("Fade samples require matching screen dimensions and named room regions")
    result = {"black": 0, "retained": 0, "other": 0}
    for left, top, right, bottom in regions:
        if not (0 <= left < right <= baseline.width and 0 <= top < bottom <= baseline.height):
            raise ValueError("Fade region outside native screen")
        selection = (left, top, right, bottom)
        before, after = (image.crop(selection).convert("RGB") for image in (baseline, frame))
        # Capture background regions that are not black before the effect.
        if sum(before.convert("L").histogram()[32:]) != before.width * before.height:
            raise ValueError("Fade baseline must contain only clearly lit background")
        result["black"] += sum(after.convert("L").histogram()[:12])
        difference = ImageChops.difference(before, after)
        channels = difference.split()
        largest = ImageChops.lighter(ImageChops.lighter(channels[0], channels[1]), channels[2])
        result["retained"] += sum(largest.histogram()[:9])
    pixels = sum((right - left) * (bottom - top) for left, top, right, bottom in regions)
    result["other"] = pixels - result["black"] - result["retained"]
    return result


def fade_phase(sample: dict[str, int]) -> str:
    """Distinguish interim wipes/dissolves from black, lit or unrelated frames."""
    total = sum(sample.values())
    if total < 1:
        raise ValueError("Fade sample contains no pixels")
    black, retained, other = (sample[key] / total for key in ("black", "retained", "other"))
    if retained >= 0.94:
        return "clear"
    if black >= 0.94:
        return "black"
    if black >= 0.1 and retained >= 0.1 and other <= 0.12:
        return "partial"
    return "unrelated"
