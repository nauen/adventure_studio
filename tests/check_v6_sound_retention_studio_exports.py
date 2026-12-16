"""Gate native playback on two exact, otherwise-identical browser exports."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from test_v6_sound_retention_fixture import ROOM, TARGET


EDIT = {"type": "sound_effect", "operation": "lock", "sound_id": TARGET}


def remove_one_lock(project):
    native = project.get("native", project)
    sequence, = (item for item in native["interaction_sequences"]
                 if (item["room"], item["hotspot_id"], item["verb"]) == (ROOM, "AlarmPanel", "Pull"))
    assert sequence["steps"].count(EDIT) == 1
    sequence["steps"].remove(EDIT)
    return project


def run(root):
    desktop = root / "desktop"
    mobile = root / "mobile"
    evidence = json.loads((desktop / "browser-v6-sound-retention.json").read_text())
    for name in ("locked.studio.json", "locked.zip"):
        assert (desktop / name).read_bytes() == (mobile / name).read_bytes(), name
    saved, linked = {}, {}
    for case in ("locked", "unprotected"):
        path = desktop / f"{case}.studio.json"
        archive = desktop / f"{case}.zip"
        claim = evidence[case]
        assert sha256(path.read_bytes()).hexdigest() == claim["project_sha256"]
        assert sha256(archive.read_bytes()).hexdigest() == claim["archive_sha256"]
        saved[case] = json.loads(path.read_text())
        with ZipFile(archive) as game:
            hashes = {name: sha256(game.read(name)).hexdigest()
                      for name in ("project.json", "tentacle.000", "tentacle.001")}
            assert hashes == claim["linked_sha256"]
            linked[case] = json.loads(game.read("project.json"))
    assert remove_one_lock(saved["locked"]) == saved["unprotected"], "Projects differ outside explicit locking"
    assert remove_one_lock(linked["locked"]) == linked["unprotected"], "Exports differ outside explicit locking"
    print("Both exact browser exports verified; only the explicit sound lock differs.")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
