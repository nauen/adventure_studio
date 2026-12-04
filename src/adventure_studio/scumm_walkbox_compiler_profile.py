"""Verify the ScummC v6 geometric command before compiling an authored game."""

import subprocess
import tempfile
from itertools import product
from pathlib import Path


_PROBE_SOURCE = """\
room WalkboxABI {
    local script check() {
        if (isActorInBox(3,241)) { return; }
    }
}
"""


def _chunks(payload):
    index = 0
    while index < len(payload):
        if len(payload) - index < 8:
            raise ValueError("Unvollständiger Compiler-Chunk")
        size = int.from_bytes(payload[index+4:index+8], "big")
        end = index+size
        if size < 8 or end > len(payload):
            raise ValueError("Ungültige Compiler-Chunkgröße")
        yield payload[index:index+4], payload[index+8:end]
        index = end


def check_geometric_walkbox_object(blob):
    (tag, room), = tuple(_chunks(blob))
    if tag != b"room" or room[:1] != b"\x06":
        raise ValueError("Kein einzelnes SCUMM-v6-Raumobjekt")
    local, = (data for kind, data in _chunks(room[1:]) if kind == b"lscr")
    code, = (data for kind, data in _chunks(local[2:]) if kind == b"scob")

    def push(value):
        return (bytes((0, value)), bytes((1, value, 0)))

    for actor, box in product(push(3), push(241)):
        if code.startswith(actor+box+b"\xaf"):
            return
    raise ValueError("Das v6-Skript enthält nicht beide Operanden und Opcode 0xAF")


def verify_geometric_walkbox_compiler(compiler: Path, runner=subprocess.run):
    with tempfile.TemporaryDirectory(prefix="scummc-walkbox-abi-") as work:
        source = Path(work) / "probe.scc"
        obj = Path(work) / "probe.roobj"
        source.write_text(_PROBE_SOURCE, encoding="ascii")
        try:
            runner([str(compiler), "-V", "6", "-o", str(obj), str(source)],
                   check=True, capture_output=True, text=True, timeout=15, cwd=work)
        except subprocess.CalledProcessError as error:
            diagnostic = (error.stderr or "").strip()
            if "isActorInBox needs 1 args" in diagnostic:
                raise ValueError("Geometrische Laufbox benötigt das Studio-v6-Compilerprofil "
                                 "oder ScummC mit isActorInBox(Figur, Box).") from error
            raise RuntimeError(f"Die Laufbox-Compilerprüfung ist fehlgeschlagen: {diagnostic}") from error
        except subprocess.TimeoutExpired as error:
            raise RuntimeError("Die Laufbox-Compilerprüfung wurde nicht abgeschlossen.") from error
        except OSError as error:
            raise RuntimeError("Die Laufbox-Compilerprüfung konnte nicht gestartet werden.") from error
        try:
            check_geometric_walkbox_object(obj.read_bytes())
        except (OSError, ValueError) as error:
            raise ValueError(f"Geometrische Laufbox: ScummC v6 erzeugt keinen passenden Opcode: {error}") from error
