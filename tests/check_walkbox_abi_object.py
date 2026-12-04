"""Plan-only reader for the one-script compiler capability probe."""

from itertools import product
from pathlib import Path
import sys


def chunks(payload):
    index = 0
    while index < len(payload):
        if len(payload) - index < 8:
            raise ValueError("Truncated compiled chunk header")
        size = int.from_bytes(payload[index+4:index+8], "big")
        end = index+size
        if size < 8 or end > len(payload):
            raise ValueError("Invalid compiled chunk size")
        yield payload[index:index+4], payload[index+8:end]
        index = end


def probe_operands(blob):
    (tag, room), = tuple(chunks(blob))
    if tag != b"room" or room[:1] != b"\x06":
        raise ValueError("Expected one classic-v6 compiler room object")
    local, = (data for kind, data in chunks(room[1:]) if kind == b"lscr")
    code, = (data for kind, data in chunks(local[2:]) if kind == b"scob")
    def push(value):
        return (bytes((0, value)), bytes((1, value, 0)))
    for actor, box in product(push(3), push(241)):
        sequence = actor+box+b"\xaf"
        if code.startswith(sequence):
            return sequence.hex()
    raise ValueError("Compiled probe does not supply both inputs to the geometric opcode")


if __name__ == "__main__":
    print(probe_operands(Path(sys.argv[1]).read_bytes()))
