"""Link the frozen, browser-saved project; compare its exact native font."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_native_charset import parse_scummc_charset
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project


def build(project, upstream, output):
    story, native = parse_studio_project(project.read_text(encoding="utf-8"))
    export_native_project(native, upstream, output, story_raw=story)
    with ZipFile(output) as linked:
        assert linked.read("story.json").decode("utf-8") == story
        assert parse_document(linked.read("project.json").decode("utf-8")) == parse_document(native)
        binaries = {name: linked.read(name) for name in ("tentacle.000", "tentacle.001")}
    return story, parse_document(native), binaries


def run(browser, upstream, baseline, evidence):
    evidence.mkdir(parents=True, exist_ok=True)
    artifact = json.loads((browser / "browser-char-assignment.json").read_text())
    font = (browser / "custom-lighthouse.char").read_bytes()
    assert artifact["passed"] and artifact["removed_without_other_changes"] and not artifact["exported"]
    assert artifact["char_sha256"] == sha256(font).hexdigest()
    custom = browser / "lighthouse-custom-font.studio.json"
    default = browser / "lighthouse-standard-font.studio.json"
    story, assigned, linked = build(custom, upstream, evidence / "adventure.zip")
    plain_story, plain, vanilla = build(default, upstream, evidence / "standard-adventure.zip")
    assert story == plain_story and replace(assigned, custom_charset=None) == plain
    assert assigned.custom_charset.char_bytes == font and plain.custom_charset is None
    with ZipFile(baseline) as original:
        original_binaries = {name: original.read(name) for name in ("tentacle.000", "tentacle.001")}
    assert vanilla == original_binaries, "Restoring the default must reproduce the accepted Lighthouse link"
    custom_chunks = bytes(byte ^ 0x69 for byte in linked["tentacle.001"]).count(font)
    default_chunks = bytes(byte ^ 0x69 for byte in vanilla["tentacle.001"]).count(font)
    assert custom_chunks > default_chunks and linked != vanilla, (custom_chunks, default_chunks)
    (evidence / "custom-lighthouse.char").write_bytes(font)
    (evidence / "lighthouse-custom-font.studio.json").write_bytes(custom.read_bytes())
    summary = {"passed": True, "browser_source": "47219219163", "compiler_only": True,
               "char_sha256": sha256(font).hexdigest(), "char_height": parse_scummc_charset(font).height,
               "linked_sha256": {name: sha256(value).hexdigest() for name, value in linked.items()},
               "default_link_matches_accepted_reference": True, "custom_and_default_char_count": [custom_chunks, default_chunks]}
    (evidence / "compiler-char-assignment.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary))


if __name__ == "__main__":
    run(*(Path(path) for path in sys.argv[1:]))
