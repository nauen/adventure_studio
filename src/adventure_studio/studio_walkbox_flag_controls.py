"""Selection-safe controls for the five native boxedit flag properties."""

from dataclasses import dataclass
from math import isfinite

from .scumm_assets import Walkbox
from .scumm_project import parse_document
from .studio_walkbox_history_controls import tracked_walkbox_event
from .studio_walkbox_lifecycle import WALKBOX_FLAGS, author_room_walkbox_flag


_FLAG_LABELS = {
    "x_flip": "X-Spiegelung",
    "y_flip": "Y-Spiegelung",
    "player_or_scale": "Nur Spieler / Skalierung ignorieren",
    "locked": "Gesperrt (Originalbit)",
    "invisible": "Unsichtbar",
}
_HELP = {
    "x_flip": "Spiegelt die Figurenrichtung auf der X-Achse.",
    "y_flip": "Spiegelt die Figurenrichtung auf der Y-Achse.",
    "player_or_scale": "Ein Originalbit mit spielabhängiger Bedeutung; Skalierung ignorieren ist kein allgemeiner v6-Effekt.",
    "locked": "Das Originalbit bleibt im Export erhalten, blockiert hier keinen Laufweg. Für ein Rätsel eine Walkbox-Sperre mit Öffnungsregel verwenden.",
    "invisible": "Unsichtbare Boxen werden als Zielbereich übersprungen; dies sperrt nicht pauschal jede explizite Verbindung.",
}


@dataclass(frozen=True)
class FlagSelection:
    room: str
    index: int
    flag: str
    box: Walkbox
    gate_targets: tuple[str, ...]

    @property
    def enabled(self) -> bool:
        return bool(self.box.flags & WALKBOX_FLAGS[self.flag])


def read_flag_selection(raw, room, index, flag) -> FlagSelection | None:
    if (not raw or not room or not isinstance(flag, str) or flag not in WALKBOX_FLAGS
            or type(index) not in (int, float) or not isfinite(index) or index != int(index)):
        return None
    selected_room = next((item for item in parse_document(raw).rooms if item.name == room), None)
    if selected_room is None or not 1 <= index <= len(selected_room.walkboxes):
        return None
    number = int(index)
    return FlagSelection(room, number, flag, selected_room.walkboxes[number - 1],
                         tuple(rule.target_id for rule in selected_room.use_rules
                               if rule.unlock_walkbox == number))


def save_flag_selection(raw, room, index, flag, enabled, loaded):
    current = read_flag_selection(raw, room, index, flag)
    if current is None or current != loaded:
        raise ValueError("Bitte die ausgewählte gespeicherte Walkbox und Eigenschaft abwarten.")
    updated = author_room_walkbox_flag(raw, room, current.index, flag, enabled)
    return updated, read_flag_selection(updated, room, current.index, flag)


def build_walkbox_flag_controls(gr):
    """Build controls; bind them once to the existing native room workspace."""
    with gr.Row():
        flag = gr.Dropdown(label="Eigenschaft der Walkbox", value="locked",
                           choices=[(label, name) for name, label in _FLAG_LABELS.items()],
                           elem_id="native-walkbox-flag")
        enabled = gr.Checkbox(label="Aktiv", value=False, interactive=False,
                              elem_id="native-walkbox-flag-state")
        save = gr.Button("Walkbox-Eigenschaft speichern", interactive=False,
                         elem_id="native-walkbox-flag-save")
    info = gr.Markdown(_HELP["locked"], elem_id="native-walkbox-flag-info")
    selection = gr.State(None)

    def bind(raw, room, index, report, history=None):
        def read(current_raw, picked_room, number, key, previous):
            current = read_flag_selection(current_raw, picked_room, number, key)
            if current is None:
                return None, gr.update(value=False, interactive=False), gr.update(interactive=False), _HELP.get(key, "")
            if current == previous:
                return gr.skip(), gr.skip(), gr.skip(), _HELP[key]
            return current, gr.update(value=current.enabled, interactive=True), gr.update(interactive=True), _HELP[key]

        def write(current_raw, picked_room, number, key, checked, previous):
            try:
                changed, current = save_flag_selection(current_raw, picked_room, number, key, checked, previous)
            except ValueError as error:
                raise gr.Error(str(error)) from error
            return changed, f"Walkbox {current.index}: {_FLAG_LABELS[key]} gespeichert.", current, current.enabled

        gr.on([raw.change, room.change, index.change, flag.change],
              read, [raw, room, index, flag, selection], [selection, enabled, save, info],
              concurrency_id="box-routes-editor", concurrency_limit=1,
              trigger_mode="always_last", show_progress="hidden")
        tracked_walkbox_event(save.click, history)(write, [raw, room, index, flag, enabled, selection],
                   [raw, report, selection, enabled],
                   concurrency_id="box-routes-editor", concurrency_limit=1)

    return bind
