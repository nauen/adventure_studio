"""Play downloaded Studio builds without altering or rebuilding the linked bytes."""
import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

from adventure_studio.scumm_inventory_paging_probe import verify_inventory_paging
from adventure_studio.scumm_project import parse_document

browser, output = map(Path, sys.argv[1:3])
name = sys.argv[3]
proof = json.loads((browser / "browser-inventory-layout.json").read_text())
game = output / "game"
game.mkdir(parents=True)
with ZipFile(browser / f"{name}.zip") as archive:
    for file in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
        if file in archive.namelist():
            (game / file).write_bytes(archive.read(file))
assert {file: sha256((game / file).read_bytes()).hexdigest() for file in
        ("tentacle.000", "tentacle.001")} == proof[name]
layout = parse_document((game / "project.json").read_text()).inventory_layout
assert layout == ((4, 2) if name == "lighthouse-classic" else (2, 2))
if name == "paging-compact":
    verify_inventory_paging(game, output / "paging", page_size=layout[0] * layout[1])
else:
    subprocess.run([sys.executable, "-m", "adventure_studio.scumm_dialogue_probe", "--reward",
                    str(game), str(output / "gameplay")], check=True)
(output / "verified-layout.json").write_text(json.dumps({
    "case": name, "layout": layout, "linked_sha256": proof[name], "passed": True,
}, indent=2) + "\n")
