"""Station 7 fixture: a foreign prop is actually loaded, then lost on reentry."""
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_condition
from test_reusable_room_prop import KIND, ROOM, TARGET, station

PANEL = "StatusPanel"
QUERY = "Close"
OPEN_MARK = "#55cd96"
LOADED, ABSENT = "LAMP LOADED", "LAMP ABSENT"
LABEL_Y = {False: 28, True: 54}


def membership_fixture():
    story, raw = station()
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Raumfarbe setzen",
                               None, None, None, 9, subtitle=OPEN_MARK)
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", KIND,
                               None, None, TARGET, None, 112, 80)
    raw = append_sequence_step(raw, ROOM, PANEL, QUERY, "Raummeldung anzeigen",
                               None, None, None, None, 120, LABEL_Y[False], subtitle=ABSENT)
    raw = with_room_membership(raw, False)
    raw = append_sequence_step(raw, ROOM, PANEL, QUERY, "Raummeldung anzeigen",
                               None, None, None, None, 120, LABEL_Y[True], subtitle=LOADED)
    # The author will choose the positive condition for the second
    # variant in the real editor, leaving the prepared negative intact.
    return story, raw, with_room_membership(raw, True)


def with_room_membership(raw, loaded):
    expected = "loaded" if loaded else "absent"
    return set_sequence_condition(raw, f"{ROOM}|{PANEL}|{QUERY}",
                                  f"native:room-object-loaded:{TARGET}:{expected}", None)
