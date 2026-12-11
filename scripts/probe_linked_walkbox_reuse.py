"""Reproduce the two native walkbox shapes in the verified Station 7 export."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_assets import _effective_box_routes
from adventure_studio.scumm_boxedit_companions import assemble_walkbox_resources
from adventure_studio.scumm_boxedit_io import read_boxedit, write_boxedit
from adventure_studio.scumm_export_inspection import inspect_export
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_walkbox_exchange import (
    apply_room_walkbox_exchange, export_room_walkbox_exchange, preview_room_walkbox_exchange,
)

BASELINE = "2db75b9690869568218596256900cc90b30773356b3f7b737e282f013a08f0a7"
COMPLETE = "99a41396bfb1004931a0bf514399c0f65edd9d5aeea07daf8790bf1d8fcd1138"


def run(path):
    assert sha256(path.read_bytes()).hexdigest() == BASELINE, "Use the known recorded-baseline.zip"
    with ZipFile(path) as archive:
        raw = archive.read("project.json").decode()
    document = parse_document(raw)
    assert [room.name for room in document.rooms if room.walkboxes] == ["Service"]
    pools = defaultdict(dict)
    for row in inspect_export(path):
        if row.in_room and row.tag in ("BOXD", "BOXM", "SCAL"):
            assert row.tag not in pools[row.room]
            pools[row.room][row.tag] = row.data
    assert set(pools) == {1, 2, 3, 4, 5}
    for room, parts in sorted(pools.items()):
        scal = parts["SCAL"]
        if room != 3:
            assert scal[8:] == bytes(20), (room, scal.hex())
        try:
            bundle = assemble_walkbox_resources(parts["BOXD"], route_file=parts["BOXM"], scale_file=scal)
        except ValueError as error:
            assert room != 3 and "32 Nutzdatenbytes" in str(error), (room, error)
            print(f"room {room}: 20 zero bytes in ScummC default SCAL; rejected by current importer")
        else:
            assert room == 3 and sha256(bundle).hexdigest() == COMPLETE
            assert bundle == write_boxedit(read_boxedit(bundle))
            preview = preview_room_walkbox_exchange(raw, "Service", bundle)
            reopened = apply_room_walkbox_exchange(raw, "Service", preview)
            before = next(room for room in document.rooms if room.name == "Service")
            after = next(room for room in parse_document(reopened).rooms if room.name == "Service")
            assert not preview.changed_boxes and not preview.scales_changed
            assert _effective_box_routes(before) == _effective_box_routes(after)
            assert export_room_walkbox_exchange(reopened, "Service") == bundle
            print(f"room {room}: original BOXD/BOXM/SCAL, {len(bundle)} bytes, verified {COMPLETE}")
            print("Service: verified the existing project's preview, apply and exact re-export")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
