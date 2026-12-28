"""Accessible, relative-time scene track preview, independent of editor framework."""
from html import escape

from .studio_cutscene_view import cutscene_tracks


WAIT_LABELS = {
    "wait_actor": "Wartet auf die Figur",
    "wait_camera": "Wartet auf die Kamera",
    "wait_script_updates": "Spielbilder abwarten",
    "voice_line": "Wartet bis zum Ende der gesprochenen Zeile",
}


def _seconds(value):
    return f"{format(value.normalize(), 'f').replace('.', ',')} s"


def cutscene_preview(raw, selection):
    """Use a wrapping list per track, retaining the action's original step index."""
    tracks = cutscene_tracks(raw, selection) if raw else ()
    if not tracks:
        return '<p>Wähle eine vorhandene Interaktion für die Ablaufvorschau.</p>'
    html = ['<div class="studio-scene-tracks" aria-label="Spuren des ausgewählten Ablaufs">']
    html.append('<p>Zeiten gelten ab Beginn des jeweiligen Abschnitts. Ein Wartepunkt hat keine feste Dauer.</p>')
    for track in tracks:
        html.append(f'<section aria-label="{escape(track.label)}"><h4>{escape(track.label)}</h4><ol>')
        for card in track.cards:
            t = card.timing
            duration = f" · Dauer: {_seconds(t.duration)}" if t.duration is not None else ""
            wait = f" · {WAIT_LABELS.get(t.waits_for, 'Wartet auf das Ereignis')}" if t.waits_for else ""
            html.append(f'<li value="{t.step_index + 1}" data-step-index="{t.step_index}">'
                        f'<strong>{escape(card.label)}</strong> '
                        f'<span>Abschnitt {t.epoch + 1}, +{_seconds(t.offset)}{duration}{wait}</span></li>')
        html.append('</ol></section>')
    return "".join((*html, '</div>'))
