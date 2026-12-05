"""Measure the v6 viewport from indexed room art, not from the commanded X."""
from PIL import Image


class HarborViewport:
    def __init__(self, room):
        g = room.geometry
        if (g.room_width, g.viewport_width) != (640, 320):
            raise ValueError("This oracle expects the Lighthouse harbor's 640 / 320 geometry")
        pixels = Image.frombytes("P", (g.room_width, g.room_height), room.pixels)
        pixels.putpalette([c for rgb in room.palette for c in rgb])
        paint = pixels.convert("RGB")
        candidates = tuple(range(0, 321, 8))
        # The right-hand sky is uniform, so include sail-free sea stripes as
        # well as the skyline and roof. The score tolerates Actor pixels.
        rows = (*range(13, 74, 6), 87, 118)
        self.points = [(x, y) for y in rows for x in range(3, 319, 5)
                       if len({paint.getpixel((x + offset, y)) for offset in candidates}) >= 2]
        self.expectations = {
            left: [paint.getpixel((x + left, y)) for x, y in self.points]
            for left in candidates
        }
        if len(self.points) < 70:
            raise ValueError("Not enough distinctive static Harbor pixels to measure the native camera")

    def read(self, image):
        frame = image.convert("RGB")
        actual = [frame.getpixel((192 + 2*x, 184 + 2*y)) for x, y in self.points]
        scores = sorted((sum(max(abs(a-b) for a,b in zip(u,v)) <= 8
                             for u,v in zip(actual, expected)), left)
                        for left, expected in self.expectations.items())
        (runnerup, _), (score, best) = scores[-2:]
        if score < len(self.points) * 0.85 or score - runnerup < 4:
            return None
        return best + 160
