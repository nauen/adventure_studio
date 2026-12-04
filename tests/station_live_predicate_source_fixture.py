"""Generate the source-only trial to isolate the native live predicate behavior."""

from adventure_studio.scumm_assets import scummc_room_source
from station_live_predicate_fixture import CHECK, ROOM, SOUND, START, station_live_predicate_fixture


def _pull(source, object_id, statements):
    marker=f"    object {object_id} {{\n"
    if source.count(marker)!=1:
        raise ValueError(f"Exact Station object is missing or ambiguous: {object_id}")
    start=source.index(marker)
    stop=source.find("\n    object ",start+len(marker))
    segment=source[start:stop] if stop>=0 else source[start:]
    header="        verb(int vrb, int objA, int objB) {\n"
    if segment.count(header)!=1 or "case Pull:" in segment:
        raise ValueError(f"Exact Station object must have an unused Pull verb: {object_id}")
    insertion="        case Pull:\n"+statements+"            return;\n"
    amended=segment.replace(header,header+insertion,1)
    return source[:start]+amended+(source[stop:] if stop>=0 else ""),insertion


def station_trial_source(studio):
    _,doc,active,quiet=station_live_predicate_fixture(studio)
    room=next(r for r in doc.rooms if r.name==ROOM)
    source=scummc_room_source(room)
    modified,started=_pull(source,START[1],f"            startSound({SOUND});\n")
    modified,checked=_pull(
        modified,CHECK[1],
        f"            if ({active}) setObjectState({START[1]},2);\n"
        f"            if ({quiet}) setObjectState({START[1]},1);\n",
    )
    if modified.replace(started,"",1).replace(checked,"",1)!=source:
        raise ValueError("Source trial must not alter other objects or verbs.")
    return modified
