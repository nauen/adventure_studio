"""Finite behavior oracle for assigned-walkbox variants, not a validator implementation."""

# Ambient actor out of room, then ignoring boxes while in room, and two assigned boxes.
LIVE = ((False, None), (True, 0), (True, 1), (True, 2))

def present(state):
    return state[0]

def assigned(state, room_box):
    return state[0] and state[1] == room_box

def selected(predicate):
    return {state for state in LIVE if predicate(state)}

def verify():
    left = selected(lambda state: assigned(state, 1))
    right = selected(lambda state: assigned(state, 2))
    absent = selected(lambda state: not present(state))
    not_right = selected(lambda state: not assigned(state, 2))
    assert left == {(True,1)} and right == {(True,2)}
    assert not left & right and not right & absent
    assert (False,None) in not_right and (True,0) in not_right
    assert not_right | right == set(LIVE) and not not_right & right
    assert left <= not_right
    assert right <= selected(present)
    assert selected(lambda state: not assigned(state,1)) & not_right == {(True,0),(False,None)}

if __name__ == "__main__":
    verify()
