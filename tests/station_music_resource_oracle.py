"""Read the actual linked MIDI IDs for fixture guards, not compiler-order guesses."""
from adventure_studio.scumm_export_inspection import inspect_export
from adventure_studio.scumm_music_queue import plan_queued_music
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project


def source_ids(studio, archive, tracks):
    _, raw = parse_studio_project(studio.read_text())
    project = parse_document(raw)
    _, adjusted = plan_queued_music(project.interaction_sequences, project.music_assets)
    assets = {a.id: adjusted.get(a.id, a.midi) for a in project.music_assets}
    sound_resources = [r for r in inspect_export(archive) if r.tag == "SOUN"]
    result = {}
    for track in tracks:
        data = assets[track]
        matches = [r.number for r in sound_resources if data in r.data]
        if len(matches) != 1:
            raise AssertionError((track, matches))
        result[track], = matches
    if len(set(result.values())) != len(result):
        raise AssertionError(result)
    return result
