"""Two independent music resources plus a vocal-style PCM control."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.scumm_project import MusicAsset, SoundAsset, canonical_json, parse_document
from adventure_studio.scumm_voc_fixture import original_voc_effect
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project
from station_named_music_pcm import LAYER, midi_track

ROOM, PANEL = "Service", "StatusPanel"
PLAYER_A, PLAYER_B, EFFECT = "BusToneA", "BusToneB", "SeparateRoomEffect"
FREQUENCIES = (440 * 2 ** ((65 - 69) / 12), 440 * 2 ** ((79 - 69) / 12), 1141)


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    doc = parse_document(raw)
    music = (MusicAsset(PLAYER_A, midi_track(((65, 9600),), 0)),
             MusicAsset(PLAYER_B, midi_track(LAYER, 1)))
    vocal = SoundAsset(EFFECT, ROOM, original_voc_effect(1141, 5000))
    raw = canonical_json(replace(doc, music_assets=(*doc.music_assets, *music), sound_assets=(*doc.sound_assets, vocal)))
    for track in (PLAYER_A, PLAYER_B):
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Musik starten", None, None, track, None)
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Sound starten", None, None, EFFECT, None)
    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Musik stoppen", None, None, None, None)
    return story, raw
