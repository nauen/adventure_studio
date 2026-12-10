"""A native action bar whose live positions can disagree with project defaults."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.scumm_project import InteractionSequence, SetGameVariableStep, canonical_json, parse_document
from adventure_studio.scumm_room_notice import RoomNoticeStep
from adventure_studio.scumm_custom_verbs import ActionBarSlotStep
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import save_custom_verb
from examples.build_station import EXAMPLE, author_project


ROOM, PANEL = "Service", "StatusPanel"
FIRST_LABEL, SECOND_LABEL = "Scannen", "Messen"
FIRST, SECOND = "ASCustomVerb0", "ASCustomVerb1"
MOMENT = (
    (FIRST_LABEL, FIRST, "x", "ScanActionX", 75),
    (FIRST_LABEL, FIRST, "y", "ScanActionY", 192),
    (SECOND_LABEL, SECOND, "x", "MeasureActionX", 152),
    (SECOND_LABEL, SECOND, "y", "MeasureActionY", 184),
)


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, a = save_custom_verb(raw, None, FIRST_LABEL, 75, 192, ord("z"))
    raw, b = save_custom_verb(raw, None, SECOND_LABEL, 152, 184, ord("v"))
    assert (a, b) == (FIRST, SECOND)
    doc = parse_document(raw)
    assert not any(
        item.room == ROOM and item.hotspot_id == PANEL and item.verb in {"Open", "Pull", "Close", "LookAt"}
        and not item.story_generated for item in doc.interaction_sequences
    )
    visible = InteractionSequence(
        ROOM, PANEL, "LookAt", (RoomNoticeStep("AKTIONEN AN IHREM PLATZ", 120, 55),),
        condition_variable=MOMENT[0][3], condition_state=MOMENT[0][4],
        condition_second_target="var:" + MOMENT[1][3], condition_second_value=MOMENT[1][4],
        condition_join="and",
        additional_conditions=tuple(("and", "var:" + v, "==", value) for _, _, _, v, value in MOMENT[2:]),
    )
    # Reset samples when removing the first verb. An incorrectly skipped
    # native read cannot accidentally reuse the earlier successful values.
    reset = tuple(SetGameVariableStep(v, -258) for _, _, _, v, _ in MOMENT)
    removed = InteractionSequence(
        ROOM, PANEL, "LookAt", (RoomNoticeStep("SCANNEN HAT KEINEN PLATZ", 120, 55),),
        condition_variable=MOMENT[0][3], condition_state=0,
        condition_second_target="var:" + MOMENT[1][3], condition_second_value=0,
        condition_join="and",
        additional_conditions=tuple(("and", "var:" + v, "==", value) for _, _, _, v, value in MOMENT[2:]),
    )
    pull = InteractionSequence(ROOM, PANEL, "Pull", (ActionBarSlotStep("remove", FIRST), *reset))
    close = InteractionSequence(ROOM, PANEL, "Close", (ActionBarSlotStep("restore", FIRST), *reset))
    raw = canonical_json(replace(doc, interaction_sequences=(*doc.interaction_sequences, visible, removed, pull, close)))
    parse_document(raw)
    return story, raw
