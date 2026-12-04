"""Existing Station route for a future native current-walkbox rule."""
from dataclasses import replace
from pathlib import Path
import sys

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    author_room_box_connections, author_room_walkbox, author_room_walkbox_zplane,
)
from adventure_studio.studio_walkbox_naming import name_room_walkbox


def prepare(raw):
    before = parse_document(raw)
    service = next(r for r in before.rooms if r.name == "Service")
    assert len(service.walkboxes) == 1
    old = service.walkboxes[0]
    assert old.corners == ((8,75),(311,75),(311,144),(8,144))
    robot = next(a for a in before.actors if a.id == "SpeakerRobot")
    assert (robot.room,robot.x,robot.y) == ("Service",288,135)
    normal_alarm = next(q for q in before.interaction_sequences
                        if (q.room,q.hotspot_id,q.verb)==("Service","AlarmPanel","Push"))
    route = [s for s in normal_alarm.steps if getattr(s,"actor_id",None) == robot.id]
    assert len(route) == 1 and (route[0].x,route[0].y) == (56,135)
    raw = author_room_walkbox(raw, "Service", 1, "8,75;160,75;160,144;8,144")
    raw = author_room_walkbox(raw, "Service", 2, "160,75;311,75;311,144;160,144")
    raw = author_room_walkbox_zplane(raw, "Service", 2, old.mask)
    raw = author_room_box_connections(raw, "Service", "1-2")
    raw = name_room_walkbox(raw, "Service", 1, "ServiceLeft")
    raw = name_room_walkbox(raw, "Service", 2, "ServiceRight")
    after = parse_document(raw)
    new = next(r for r in after.rooms if r.name == "Service")
    assert replace(new, walkboxes=service.walkboxes, box_routes=service.box_routes) == service
    assert replace(after, rooms=tuple(service if r.name=="Service" else r for r in after.rooms)) == before
    for new_box in new.walkboxes:
        assert (new_box.flags,new_box.mask,new_box.scale) == (old.flags,old.mask,old.scale)
    assert new.box_routes[1][2] == 2 and new.box_routes[2][1] == 1
    names = {b.name_bytes for b in new.walkboxes}
    assert names == {b"ServiceLeft", b"ServiceRight"}
    assert not any((q.room,q.hotspot_id,q.verb) in (("Service","StatusPanel","Open"),
                                                       ("Service","AlarmPanel","Close"))
                   for q in after.interaction_sequences)
    return raw


if __name__ == "__main__":
    _, raw = parse_studio_project(Path(sys.argv[1]).read_text())
    prepare(raw)
