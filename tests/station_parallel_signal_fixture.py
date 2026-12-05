"""Research fixture for the stock native script lifetime, not a Studio export path.

Only this fixture transforms generated ScummC source. The eventual acceptance
must build the same behavior from normal persisted Studio actions.
"""


COMPLETION_RGB = (222, 80, 170)


def research_service_source(source):
    start = "            startSound(StationSiren);\n"
    acknowledgement = "            ASGameVar_AlarmAcknowledged = 1;\n"
    # Place the helper immediately after the room's authored sound and
    # before verb bodies that call it. Its rendered panel is declared
    # early, so the script may safely resolve the existing object.
    alarm_sound = '    sound StationSiren = "StationSiren.soun";\n'
    helper = (
        "    local script S02ParallelSignal() {\n"
        "        startSound(StationSiren);\n"
        "        delaySeconds(3);\n"
        "        stopSound(StationSiren);\n"
        "        setObjectState(AlarmPanel,1);\n"
        f"        setRoomColor({','.join(map(str, COMPLETION_RGB))},9);\n"
        "    }\n"
    )
    for marker in (start, acknowledgement, alarm_sound):
        if source.count(marker) != 1:
            raise ValueError(f"Unexpected Station source layout at {marker.strip()!r}")
    # Resolve both declarations before parsing the helper. The real source
    # already forward-declares the panel above this sound declaration.
    forward = "    object AlarmPanel;\n"
    if source.count(forward) != 1 or source.index(forward) > source.index(alarm_sound):
        raise ValueError("Unexpected Station forward declaration order")
    source = source.replace(alarm_sound, alarm_sound + helper, 1)
    source = source.replace(start, "            if (!isScriptRunning(S02ParallelSignal)) S02ParallelSignal();\n", 1)
    source = source.replace(acknowledgement, acknowledgement + (
        "            if (isScriptRunning(S02ParallelSignal)) {\n"
        "                stopScript(S02ParallelSignal);\n"
        "                stopSound(StationSiren);\n"
        "                setObjectState(AlarmPanel,1);\n"
        "            }\n"
    ), 1)
    return source
