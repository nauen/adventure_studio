"""Re-record the chapter with local Piper models; no service gets the script."""
from gzip import compress
from io import BytesIO
from pathlib import Path
import json
import subprocess
import sys
import wave

from adventure_studio.studio_project import parse_studio_project
from .score import RATE
from .voices import speech_manifest


def render(project, models):
    from piper_tts import PiperVoice, SynthesisConfig

    _, raw = parse_studio_project(project.read_text(encoding="utf-8"))
    voices = {}
    for speaker, name, pace in (("Fenna", "eva_k-x_low", 1.02), ("Mara", "ramona-low", .98)):
        voice = PiperVoice.load(models / f"de_DE-{name}.onnx")
        voices[speaker] = (voice, SynthesisConfig(length_scale=pace, noise_scale=.45, noise_w_scale=.55))
    result = {name: {} for name in voices}
    for _, _, speaker, line in speech_manifest(raw):
        if line in result[speaker]:
            continue
        spoken = line
        for a,b in (("Faehre","Fähre"), ("haelt","hält"), ("weiss","weiß"), ("Weiss","Weiß"),
                    ("hoert","hört"), ("Schluessel","Schlüssel"), ("Oelzeug","Ölzeug"),
                    ("Fuer","Für"), ("kuemmere","kümmere"), ("zurueck","zurück"),
                    ("loes","lös"), ("haeng","häng"),
                    ("gehoert","gehört"), ("Kuerze","Kürze")):
            spoken = spoken.replace(a,b)
        voice, config = voices[speaker]
        wav_data = BytesIO()
        with wave.open(wav_data,"wb") as file:
            voice.synthesize_wav(spoken,file,syn_config=config)
        # Leave space for the music and soften the native 8-bit downsample.
        pcm = subprocess.run(["ffmpeg","-v","error","-f","wav","-i","pipe:0","-ac","1","-ar",str(RATE),
                              "-af","highpass=f=75,volume=1.28","-f","u8","pipe:1"],
                             input=wav_data.getvalue(),check=True,capture_output=True).stdout
        if not pcm or max(pcm)-min(pcm)<35:
            raise ValueError(f"No audible reading: {line}")
        result[speaker][line] = pcm.hex()
    return compress(json.dumps(result,ensure_ascii=False,sort_keys=True).encode("utf-8"),mtime=0)


if __name__ == "__main__":
    Path(__file__).with_name("stimmen.json.gz").write_bytes(render(Path(sys.argv[1]), Path(sys.argv[2])))
