"""Contract-first Station snapshot for the extended native condition proof."""

from hashlib import sha256

from adventure_studio.scumm_native_predicates import NativePredicate, native_predicate_source
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project

SOURCE="ec2a4fc58c0f6060767ab9d50bbe36940818000611a1db201fcbb8baf85b999c"
ROOM="Airlock"
START=("Airlock","WindowPanel","Pull")
CHECK=("Airlock","HatchPanel","Pull")
SOUND="EvacuationSignal"


def station_live_predicate_fixture(studio):
    assert sha256(studio.encode()).hexdigest()==SOURCE
    story,raw=parse_studio_project(studio)
    doc=parse_document(raw)
    room=next(r for r in doc.rooms if r.name==ROOM)
    assert {START[1],CHECK[1]} <= {h.id for h in room.hotspots}
    verbs={(seq.room,seq.hotspot_id,seq.verb) for seq in doc.interaction_sequences}
    assert START not in verbs and CHECK not in verbs
    for target in ("WindowPanel","HatchPanel","EvacuationPanel","LaunchPanel"):
        assert (ROOM,target,"Push") in verbs
    sounds={item.id for item in doc.sound_assets if item.room==ROOM}
    assert SOUND in sounds
    positive=native_predicate_source(NativePredicate("sound-playing",SOUND,True),{"sound":sounds})
    negative=native_predicate_source(NativePredicate("sound-playing",SOUND,False),{"sound":sounds})
    # This fixture does not instantiate a native sequence or repair any compiled output.
    return story,doc,positive,negative
