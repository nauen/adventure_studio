"""Review a normal original PCM WAV as native room audio, without manual conversion."""
from dataclasses import dataclass, replace
from hashlib import sha256
from io import BytesIO
import subprocess
import wave

from .scumm_project import SoundAsset, parse_document
from .scumm_raw_pcm_voc import encode_raw_pcm
from .studio_room_ambience import _preview_wav
from .studio_sequences import _checked

# A VOC time constant of 50 microseconds represents 20 kHz exactly.
RATE = 20_000


@dataclass(frozen=True)
class OriginalAudioReview:
    project_sha256: str
    source_sha256: str
    room: str
    sound_id: str
    replace_existing: bool
    voc: bytes
    audio: bytes
    description: str


def _digest(data):
    return sha256(data).hexdigest()


def prepare_original_wav(data):
    """Decode only a local PCM WAV; mix/resample using the existing local FFmpeg dependency."""
    if not isinstance(data, bytes) or not data:
        raise ValueError("Bitte eine Original-WAV-Datei wählen.")
    try:
        with wave.open(BytesIO(data), "rb") as wav:
            channels, width, rate, frames = wav.getnchannels(), wav.getsampwidth(), wav.getframerate(), wav.getnframes()
            if not frames or channels not in (1, 2) or width not in (1, 2, 3, 4):
                raise ValueError("Bitte eine hörbare PCM-WAV-Datei in Mono oder Stereo wählen.")
            if (frames * RATE + rate - 1) // rate + 2 >= 1 << 24:
                raise ValueError("Der Ton überschreitet die native 24-Bit-VOC-Blockgröße.")
            if len(wav.readframes(frames)) != frames * channels * width:
                raise ValueError("Die WAV-Datei ist unvollständig.")
    except (wave.Error, EOFError) as exc:
        raise ValueError("Bitte eine gültige unkomprimierte PCM-WAV-Datei wählen.") from exc
    try:
        result = subprocess.run(
            ["ffmpeg", "-v", "error", "-nostdin", "-f", "wav", "-i", "pipe:0",
             "-map", "0:a:0", "-ac", "1", "-ar", str(RATE), "-f", "u8", "pipe:1"],
            input=data, capture_output=True, check=True, timeout=120)
    except FileNotFoundError as exc:
        raise ValueError("FFmpeg fehlt. Installiere FFmpeg wie für die lokale Rollenvertonung.") from exc
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError("Die lokale WAV-Aufbereitung konnte nicht abgeschlossen werden.") from exc
    native = encode_raw_pcm(result.stdout, RATE).data
    return native, f"{rate} Hz, {channels} Kanal/Kanäle, {frames/rate:.2f} s → native {RATE} Hz, 8 Bit, Mono"


def _assign(raw, room, identity, replacing, voc):
    doc = parse_document(raw)
    if room not in {r.name for r in doc.rooms}:
        raise ValueError("Bitte einen vorhandenen Zielraum wählen.")
    if type(replacing) is not bool:
        raise ValueError("Bitte die Übernahme eindeutig wählen.")
    old = next((a for a in doc.sound_assets if a.id == identity), None)
    if old is not None and (not replacing or old.room != room):
        raise ValueError("Diese Sound-ID ist bereits belegt. Nur einen Ton des gewählten Raums ausdrücklich ersetzen.")
    if old is None and replacing:
        raise ValueError("Zum Ersetzen einen vorhandenen Ton dieses Raums wählen.")
    asset = SoundAsset(identity, room, voc)
    sounds = (tuple(asset if a == old else a for a in doc.sound_assets)
              if old else (*doc.sound_assets, asset))
    return _checked(replace(doc, sound_assets=sounds))


def review_original_audio(raw, room, identity, data, replacing):
    voc, format_details = prepare_original_wav(data)
    _assign(raw, room, identity, replacing, voc)
    choice = ("Bestehender Ton wird ersetzt; sämtliche bisherigen Verwendungen derselben Sound-ID hören danach den neuen Ton."
              if replacing else "Neuer Ton wird im Zielraum angelegt; bestehende Töne bleiben unverändert.")
    return OriginalAudioReview(_digest(raw.encode()), _digest(data), room, identity, replacing,
                               voc, _preview_wav(voc),
                               f"{room} / {identity}: {format_details}.\n{choice}\nOriginal SHA256: {_digest(data)}\nNoch nicht übernommen.")


def adopt_original_audio(raw, room, identity, data, replacing, review):
    if (not isinstance(review, OriginalAudioReview) or not isinstance(data, bytes)
            or (_digest(raw.encode()), _digest(data), room, identity, replacing)
            != (review.project_sha256, review.source_sha256, review.room, review.sound_id, review.replace_existing)):
        raise ValueError("Die Auswahl, WAV-Datei oder das Projekt wurde geändert. Bitte nochmals prüfen.")
    return _assign(raw, room, identity, replacing, review.voc)
