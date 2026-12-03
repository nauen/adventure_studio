"""Compare Studio's prepared PCM conversion directly with ScummC raw2voc."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from adventure_studio.scumm_raw_pcm_voc import encode_raw_pcm
from adventure_studio.scumm_toolchain import _tool


def run(upstream: Path, output: Path) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    raw = bytes((0, 40, 128, 200, 255, 128)) * 300
    source = output / "fixture-unsigned-mono-8bit.pcm"
    source.write_bytes(raw)
    tool = _tool(upstream, "raw2voc")
    report = {}
    for rate in (8000, 11025, 22050, 44100):
        expected = encode_raw_pcm(raw, rate)
        target = output / f"native-{rate}.voc"
        subprocess.run([str(tool), "-r", str(rate), "-o", str(target), str(source)],
                       check=True, timeout=30)
        native = target.read_bytes()
        if expected.data != native:
            raise AssertionError(f"raw2voc disagrees with the prepared Studio encoder at {rate} Hz")
        report[rate] = {"native_hz": expected.native_hz, "sha256": sha256(native).hexdigest()}
    (output / "raw2voc-compatibility.json").write_text(json.dumps(report, indent=2) + "\n",
                                                        encoding="utf-8")
    return report


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
