"""Measure the pinned soun writer on normal inputs; no game playback claim."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from adventure_studio.scumm_native_soun import NativeSoundVariant, pack_native_soun, unpack_native_soun
from test_scumm_native_soun import SMF, VOC_DATA, VOC_HEAD, chunk


def run(upstream, work):
    work.mkdir(parents=True, exist_ok=True)
    inputs = {
        "midi": SMF, "gmd": SMF, "adl": b"normal test ADL payload", "rol": b"normal test ROL payload",
        "voc": VOC_HEAD + VOC_DATA, "spk": b"distinct PC speaker test payload",
    }
    out = {}
    for kind, body in inputs.items():
        (work / f"source.{kind}").write_bytes(body)

    def invoke(case, kinds):
        path = work / f"{case}.soun"
        args = [str(upstream / "soun"), "-o", str(path)]
        for kind in kinds:
            args.extend((f"-{kind}", str(work / f"source.{kind}")))
        subprocess.run(args, check=True)
        return path.read_bytes()

    normal_cases = {
        "direct_midi": ("midi",),
        "general_midi": ("gmd",),
        "voice": ("voc",),
        "four_devices": ("adl", "rol", "gmd", "voc"),
    }
    for case, kinds in normal_cases.items():
        result = invoke(case, kinds)
        declared = tuple(NativeSoundVariant(kind, inputs[kind]) for kind in kinds)
        assert pack_native_soun(declared) == result and unpack_native_soun(result) == declared
        out[case] = sha256(result).hexdigest()

    # With real source paths for both flags, the versioned upstream writer
    # stores the VOC file, including its whole header, in SPK. Confirm the
    # authored speaker bytes are distinct and never copied from the other input.
    mistaken = invoke("voc_and_speaker_pinned", ("voc", "spk"))
    declared = (NativeSoundVariant("voc", inputs["voc"]), NativeSoundVariant("spk", inputs["spk"]))
    studio = pack_native_soun(declared)
    assert mistaken.endswith(chunk(b"SPK ", inputs["voc"])) and studio.endswith(chunk(b"SPK ", inputs["spk"]))
    assert studio != mistaken and unpack_native_soun(studio) == declared
    (work / "voc_and_speaker_studio.soun").write_bytes(studio)

    report = {"passed": True, "scope": "binary containers only, no device playback",
              "byte_exact_pinned_cases": out, "speaker_upstream_copies_voice": True,
              "speaker_studio_preserves_declared_bytes": True}
    (work / "native-soun-comparison.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))
    return report


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
