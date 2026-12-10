"""Offline Phase 4 fixture; the provider sees metadata, not PNG bytes."""
from io import BytesIO
import json

from PIL import Image

from adventure_studio.scumm_launch import close_rgb
from adventure_studio.scumm_project import parse_document
from adventure_studio.story_ai import propose_story_change
from adventure_studio.studio_sequences import compose_story_project
from replay_v6_ai_review_and_play import SCENE, marker
from test_v6_ai_review_and_play_contract import REQUEST, STORY, response

IMAGE_ID = "ReviewedCopperKeyImage"
KEY_SLOTS = (6, 8)
KEY_COLORS = ((120, 70, 180), (160, 230, 55))


def provider(system, user):
    """Reply with the normal story proposal plus the selected file reference."""
    original = json.loads(user)
    image = original["local_object_image"]
    data = json.loads(response(system, user))
    data["operations"].append({"op": "put", "kind": "asset", "entity": {
        "id": IMAGE_ID, "target_id": "CopperKey",
        **{key: image[key] for key in ("target_kind", "asset_kind", "source_id", "digest")},
    }})
    return json.dumps(data)


def pixels(width, height):
    return bytes(KEY_SLOTS[int(4 <= x < width - 4 and 4 <= y < height - 4)]
                 for y in range(height) for x in range(width))


def png():
    raw = STORY.read_text()
    ordinary = propose_story_change(raw, REQUEST, response).edit.story_json
    room = next(r for r in parse_document(compose_story_project(ordinary)).rooms if r.name == "Harbor")
    key = next(h for h in room.hotspots if h.id == "CopperKey")
    assert tuple(room.palette[i] for i in KEY_SLOTS) == KEY_COLORS
    image = Image.frombytes("P", (key.width, key.height), pixels(key.width, key.height))
    image.putpalette([component for color in room.palette for component in color])
    with BytesIO() as data:
        image.save(data, format="PNG")
        return data.getvalue()


def assert_native_picture(output):
    """Use the independently observed first ground frame, not export JSON."""
    with Image.open(output / "CopperKey-visible.png") as screen:
        screenshot = screen.convert("RGB")
    outside = marker(screenshot, SCENE, KEY_COLORS[0])
    inside = marker(screenshot, SCENE, KEY_COLORS[1])
    assert outside and inside and all(abs(a - b) <= 2 for a, b in zip(outside, inside))
    assert close_rgb(screenshot.getpixel(inside), KEY_COLORS[1], 12)
