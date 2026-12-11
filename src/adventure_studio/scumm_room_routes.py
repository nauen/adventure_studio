"""Compiler-side identifiers for v6 shared room destinations."""


def room_route_aliases(routes):
    # ScummVM 2.9.0 script_v6.cpp: o6_pseudoRoom uses aliases 128–255.
    # limit: native: o6_putActorAtXY reserves 255 for the actor's current room.
    if len(routes) > 127:
        raise ValueError("SCUMM v6 bietet 127 gemeinsame Raumziele mit Figuren.")
    return {route.id: index for index, route in enumerate(routes, 128)}


def room_route_symbol(route_id):
    return "ASRoomRouteTarget_" + route_id


def remap_room_route(route_id, room, aliases):
    return f"{room_route_symbol(route_id)} = {room}; setPseudoRooms({room},[{aliases[route_id]}]);"


def install_room_routes(bootstrap, header, start_room, routes, aliases):
    if not routes:
        return bootstrap, header
    marker = f"startRoom({start_room});"
    if bootstrap.count(marker) != 1:
        raise ValueError("Start-Raum für gemeinsame Ziele nicht gefunden.")
    declarations = "".join(f"int {room_route_symbol(route.id)};\n" for route in routes)
    for room in sorted({route.initial_room for route in routes}):
        if f"room {room};" not in bootstrap + header:
            declarations += f"room {room};\n"
    commands = "".join(remap_room_route(route.id, route.initial_room, aliases) + "\n        "
                       for route in routes)
    return bootstrap.replace(marker, commands + marker, 1), header + "\n" + declarations


def retain_room_route_actors(source, actors):
    """Keep authored actors with the active resource, rehomed exactly once."""
    if not actors:
        return source

    def transfers(origin, destination):
        return ("        if (VAR_ROOM != VAR_ROOM_RESOURCE) {\n"
                + "".join(f"            if (getActorRoom({actor}) == {origin}) {{\n"
                          f"                putActorAt({actor},getObjectX({actor}),"
                          f"getObjectY({actor}),{destination});\n"
                          "            }\n" for actor in actors)
                + "        }\n")

    entry, exit_ = ("    local script " + name + "() {\n" for name in ("entry", "exit"))
    if source.count(entry) != 1 or source.count(exit_) > 1:
        raise ValueError("Ein gemeinsames Raumziel benötigt eindeutige Raumskripte.")
    source = source.replace(entry, entry + transfers("VAR_ROOM_RESOURCE", "VAR_ROOM"), 1)
    restore = transfers("VAR_ROOM", "VAR_ROOM_RESOURCE")
    if exit_ in source:
        offset = source.index(exit_) + len(exit_)
        end = source.index("    }\n", offset) if source.startswith("    }\n", offset) else source.index("\n    }\n", offset) + 1
        return source[:end] + restore + source[end:]
    end = source.index("\n}", source.index(entry)) + 1
    return source[:end] + exit_ + restore + "    }\n" + source[end:]
