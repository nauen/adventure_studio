"""Session-local Undo/Redo for committed edits in the selected walkbox room."""
from functools import partial
from math import isfinite

from .scumm_project import parse_document
from .studio_walkbox_history import (WalkboxHistory, record_walkbox_edit, redo_walkbox_edit,
                                      undo_walkbox_edit)


_GROUP = {"concurrency_id": "box-routes-editor", "concurrency_limit": 1}


def tracked_walkbox_event(event, history=None):
    """Keep control factories usable without the history component."""
    return event if history is None else partial(history.track, event)


def selected_index_after_history(raw, room_name, index):
    room = next(item for item in parse_document(raw).rooms if item.name == room_name)
    number = int(index) if type(index) in (int, float) and isfinite(index) else 1
    return max(1, min(number, len(room.walkboxes)))


class WalkboxHistoryControls:
    def __init__(self, gr):
        self.gr = gr
        with gr.Row():
            self.undo = gr.Button("Laufzonen-Änderung rückgängig", interactive=False,
                                  elem_id="native-walkbox-history-undo")
            self.redo = gr.Button("Laufzonen-Änderung wiederholen", interactive=False,
                                  elem_id="native-walkbox-history-redo")
        self.state = gr.State(WalkboxHistory())

    def track(self, event, change, inputs, outputs, **kwargs):
        """Keep the original callback, committing its project and history together."""
        gr = self.gr

        def commit(*args):
            raw, room = args[:2]
            history = args[-1]
            result = change(*args[:-1])
            try:
                updated = (record_walkbox_edit(history, raw, result[0], room)
                           if isinstance(raw, str) and isinstance(result[0], str) else history)
            except ValueError as error:
                raise gr.Error(str(error)) from error
            return (*result, updated if updated != history else gr.skip())

        event(commit, [*inputs, self.state], [*outputs, self.state], **{**kwargs, **_GROUP})

    def reset_on_load(self, event, load, inputs, outputs, project, **kwargs):
        """Reset only after a successful file load, never after a discarded prompt."""
        gr = self.gr
        index = outputs.index(project)

        def activate(*args):
            if not args[0]:
                return (gr.skip(),) * (len(outputs) + 1)
            result = load(*args)
            return (*result, WalkboxHistory() if isinstance(result[index], str) else gr.skip())

        event(activate, inputs, [*outputs, self.state], **{**kwargs, **_GROUP})

    def bind(self, raw, room, report, index):
        gr = self.gr

        def refresh(selected, history):
            return (gr.update(interactive=any(action.room == selected for action in history.past)),
                    gr.update(interactive=any(action.room == selected for action in history.future)))

        def step(operation, explanation, current, selected, number, history):
            try:
                if not current or not selected:
                    raise ValueError("Bitte zuerst einen Raum im aktiven Projekt wählen.")
                updated, next_history = operation(history, current, selected)
                return updated, f"{selected}: Laufzonen-Änderung {explanation}.", (
                    selected_index_after_history(updated, selected, number)), next_history
            except ValueError as error:
                raise gr.Error(str(error)) from error

        inputs, outputs = [raw, room, index, self.state], [raw, report, index, self.state]
        self.undo.click(partial(step, undo_walkbox_edit, "rückgängig gemacht"), inputs, outputs, **_GROUP)
        self.redo.click(partial(step, redo_walkbox_edit, "wiederholt"), inputs, outputs, **_GROUP)
        gr.on([room.change, self.state.change], refresh, [room, self.state], [self.undo, self.redo],
              trigger_mode="always_last", show_progress="hidden", **_GROUP)
