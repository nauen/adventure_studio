"""Probe the classic COST ABI only for exports using authored sound cues."""

import subprocess
import tempfile
from pathlib import Path

from .scumm_assets import _indexed_bmp
from .scumm_costume_tracks import costume_animation_slots, read_costume_tracks

_PROBE = """\
palette([16-47]);
picture first = { path = "first.bmp", position = { 0, 0 } };
picture second = { path = "second.bmp", position = { 0, 0 } };
limb body;
anim sample @ 0 = { E = { body(first, SOUND(1), second, SOUND(8), first) }; };
"""


def check_classic_costume_sound_resource(blob):
    tracks = tuple(track for slot in costume_animation_slots(blob) for track in read_costume_tracks(blob, slot))
    if len(tracks) == 1:
        commands = tracks[0].commands
        if (len(commands) == 5 and commands[0] == commands[4] and commands[0] != commands[2]
                and 0 <= commands[0] <= 0x70 and 0 <= commands[2] <= 0x70
                and commands[1] == 0x71 and commands[3] == 0x78):
            return
    raise ValueError("Der klassische COST-Befehlsstrom enthält keine gültigen Ein-Byte-Tonmarken.")


def verify_classic_costume_sound_compiler(compiler: Path, runner=subprocess.run):
    try:
        with tempfile.TemporaryDirectory(prefix="scummc-cost-sound-abi-") as work:
            root = Path(work)
            script, obj = root / "probe.scost", root / "probe.cost"
            script.write_text(_PROBE, encoding="ascii")
            palette = tuple((n, n, n) for n in range(32))
            for name, pixels in (("first", bytes((1, 0, 0, 1))), ("second", bytes((2, 2, 0, 0)))):
                (root / f"{name}.bmp").write_bytes(_indexed_bmp(2, 2, pixels, palette))
            runner([str(compiler), "-o", str(obj), "-I", str(root), str(script)],
                   cwd=root, check=True, capture_output=True, timeout=15)
            check_classic_costume_sound_resource(obj.read_bytes())
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise ValueError("Kostüm-Tonmarken benötigen das kompatible Studio-v6-ScummC-Profil "
                         "(klassische COST-Töne 1 bis 8).") from error
