"""Measure the bytes the pinned COST compiler emits for SOUND, not the parser token alone."""

from hashlib import sha256
import json
import os
from pathlib import Path
from subprocess import run
import sys

from adventure_studio.scumm_costume_tracks import costume_animation_slots, read_costume_tracks

PINNED = "2f61ce0f7b5051e920876dc4b71935dc99f38fff"
OLD = """          case COST_CMD_SOUND:
            if(anim->len+2 > COST_MAX_LIMB_CMDS) goto too_many_cmd;
            anim->cmd[anim->len] = cmd->type;       anim->len++;
            anim->cmd[anim->len] = cmd->arg[0].i;   anim->len++;
            break;"""
FIX = """          case COST_CMD_SOUND:
            if(anim->len+1 > COST_MAX_LIMB_CMDS) goto too_many_cmd;
            /* Classic ScummVM COST uses 0x71..0x78 as complete commands. */
            anim->cmd[anim->len] = cmd->type + cmd->arg[0].i; anim->len++;
            break;"""


def tracks(asset):
    blob = asset.read_bytes()
    return {
        f"{slot}:{track.limb}": (list(track.commands), track.loop)
        for slot in costume_animation_slots(blob)
        for track in read_costume_tracks(blob, slot)
    }


def compile_variant(upstream, name, source, output):
    road = upstream / "examples/road"
    fixture = road / ("studio-probe-" + name + ".scost")
    fixture.write_text(source)
    target = output / (name + ".cost")
    executables = sorted(p for p in upstream.rglob("cost") if p.is_file() and os.access(p, os.X_OK))
    assert len(executables) == 1, executables
    run([str(executables[0]), "-o", str(target), "-I", str(road), "-header",
         str(output / (name + ".sch")), "-prefix", "probe_", str(fixture)], cwd=road, check=True)
    return target


def check(upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    head = run(["git", "rev-parse", "HEAD"], cwd=upstream, check=True, text=True, capture_output=True)
    assert head.stdout.strip() == PINNED
    source = (upstream / "examples/road/devil.scost").read_text()
    segment = "walkE00, walkE01, walkE02"
    assert source.count(segment) == 1
    marked = source.replace(segment, "walkE00, SOUND(1), walkE01, SOUND(8), walkE02")
    normal = compile_variant(upstream, "normal", source, output)
    original = compile_variant(upstream, "original-marked", marked, output)
    normals, originals = tracks(normal), tracks(original)
    assert normals.keys() == originals.keys()
    [changed] = [k for k in normals if normals[k] != originals[k]]
    frames, loop = normals[changed]
    encoded, marked_loop = originals[changed]
    assert len(frames) >= 3 and loop == marked_loop
    assert encoded == [frames[0], 0x70, 1, frames[1], 0x70, 8, *frames[2:]], encoded

    compiler = upstream / "cost_parse.y"
    pristine = compiler.read_text()
    assert pristine.count(OLD) == 1
    compiler.write_text(pristine.replace(OLD, FIX))
    run(["make", "-j2"], cwd=upstream, check=True)
    corrected = compile_variant(upstream, "corrected-marked", marked, output)
    res = tracks(corrected)
    assert normals.keys() == res.keys()
    assert [k for k in normals if normals[k] != res[k]] == [changed]
    assert res[changed] == ([frames[0], 0x71, frames[1], 0x78, *frames[2:]], loop)
    assert compile_variant(upstream, "corrected-control", source, output).read_bytes() == normal.read_bytes()

    (output / "costume-sound-byte-proof.json").write_text(json.dumps({
        "compiler_revision": PINNED, "changed_track": changed,
        "pristine_commands": encoded, "corrected_commands": res[changed][0],
        "normal_unchanged": True, "audio_playback_proven": False,
        "sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in (normal, original, corrected)},
    }, indent=2) + "\n")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
