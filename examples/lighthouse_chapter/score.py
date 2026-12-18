"""Original score and procedural foley for Das Geheimnis des Leuchtturms."""

from math import exp, pi, sin
from random import Random
from struct import pack

RATE = 11025


def _delta(ticks):
    result = [ticks & 127]
    while ticks >> 7:
        ticks >>= 7
        result.insert(0, 128 | (ticks & 127))
    return bytes(result)


def score(resolved=False):
    """Fenna's descending call, answered in the major in the final shot."""
    division = 480
    timeline = [(0, 0, b"\xff\x51\x03" + (770000).to_bytes(3, "big"))]
    for channel, instrument, volume in [(0, 71, 94), (1, 48, 66), (2, 46, 74)]:
        timeline.extend([(0, 0, bytes((0xC0 + channel, instrument))),
                         (0, 0, bytes((0xB0 + channel, 7, volume)))])
    chords = ((45, 52, 57, 60), (41, 48, 53, 57), (43, 50, 55, 59),
              (45, 52, 57, 61 if resolved else 60))
    calls = ((76, 72, 71, 69), (72, 69, 67, 65), (74, 71, 69, 67),
             (69, 71, 73 if resolved else 72, 76 if resolved else 69))

    def note(channel, pitch, start, duration, level):
        timeline.extend([(start, 2, bytes((0x90 + channel, pitch, level))),
                         (start + duration, 1, bytes((0x80 + channel, pitch, 0)))])

    for bar, (chord, call) in enumerate(zip(chords, calls)):
        start = bar * 4 * division
        for pitch in chord[:3]:
            note(1, pitch, start, 1800, 48)
        for i, pitch in enumerate((*chord, *chord[::-1])):
            note(2, pitch + 12, start + i * 240, 190, 53 + (17 if i in (0, 4) else 0))
        for pitch, offset, length in zip(call, (120, 720, 960, 1200), (540, 200, 190, 670)):
            note(0, pitch, start + offset, length, 72)
    cursor = 0
    events = bytearray()
    for tick, _, event in sorted(timeline):
        events.extend(_delta(tick - cursor))
        events.extend(event)
        cursor = tick
    events.extend(b"\x00\xff\x2f\x00")
    return b"MThd" + pack(">IHHH", 6, 0, 1, division) + b"MTrk" + pack(">I", len(events)) + events


def foley(kind):
    seconds = {"Sea": 5.0, "Brake": 0.9, "Ignition": 2.3, "Reply": 3.2}[kind]
    rng = Random(134)
    noise = 0.0
    samples = bytearray()
    for i in range(round(RATE * seconds)):
        t = i / RATE
        noise = .95 * noise + .05 * rng.uniform(-1, 1)
        if kind == "Sea":
            envelope = sin(pi*t/seconds)**2 * (.60 + .40*sin(4*t)**2)
            signal = envelope * (1.4*noise + .13*sin(2*pi*33*t))
        elif kind == "Brake":
            signal = exp(-7*t) * (.48*sin(512*t) + .28*sin(1441*t) + noise)
            if t > .26:
                signal += .28 * exp(-12*(t-.26))*sin(379*t)
        elif kind == "Ignition":
            signal = exp(-5*t)*noise + .35*sin(pi*t/seconds)**2*(
                sin(2*pi*(45*t+12*t*t)) + .15*sin(834*t))
        else:
            local = t if t < 1.12 else t - 1.12
            envelope = min(local*12, 1) * exp(-2.3 * local)
            signal = envelope * (.53*sin(2*pi*108*t) + .16*sin(2*pi*216*t))
        samples.append(max(0, min(255, round(128 + 70*signal))))
    return bytes(samples)
