"""Generate a spoken test line for the regular Professor Studio fixture."""

from hashlib import sha256
import json
from pathlib import Path
from struct import iter_unpack
import subprocess
import sys
import tempfile
import wave

from adventure_studio.scumm_raw_pcm_voc import encode_raw_pcm


LINE = "The notebook is ready. This old map still has a secret."


def run(output: Path, speaker: str = "espeak-ng") -> dict:
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "assistant-line.wav"
        subprocess.run([speaker,"-v","en","-s","132","-w",str(path),LINE], check=True)
        with wave.open(str(path), "rb") as wav:
            if wav.getnchannels() != 1 or wav.getsampwidth() != 2 or wav.getcomptype() != "NONE":
                raise ValueError("The test line requires mono signed PCM from the chosen speech engine.")
            rate = wav.getframerate()
            data = wav.readframes(wav.getnframes())
    pcm = bytes((value + 32768) >> 8 for (value,) in iter_unpack("<h",data))
    encoded = encode_raw_pcm(pcm, rate)
    if max(pcm)-min(pcm)<80 or len(pcm)/encoded.native_hz < 3.2:
        raise ValueError("The recorded fixture must include distinct spoken audio across the cue timing.")
    voice = output / "assistant_line.voc"
    voice.write_bytes(encoded.data)
    report = {"subtitle":LINE,"pcm_bytes":len(pcm),"native_hz":encoded.native_hz,
              "native_seconds":len(pcm)/encoded.native_hz,
              "voice_sha256":sha256(voice.read_bytes()).hexdigest()}
    (output / "assistant_voice_fixture.json").write_text(json.dumps(report,indent=2)+"\n")
    return report


if __name__ == "__main__":
    print(run(Path(sys.argv[1]), *(sys.argv[2:3])))
