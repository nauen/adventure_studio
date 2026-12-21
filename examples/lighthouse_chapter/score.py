"""Original score and procedural foley for Das Geheimnis des Leuchtturms."""

from math import exp, pi, sin
from random import Random
RATE = 11025


def score(resolved=False, loop=False):
    """Fenna's descending call, answered in the major in the final shot.

    Render the music to Studio PCM so the original orchestration plays on
    unmodified ScummVM even on a machine without a configured MIDI synth.
    """
    beat = .75
    length = round((16*beat + (0 if loop else .65))*RATE)
    track = [0.] * length
    chords = ((45, 52, 57, 60), (41, 48, 53, 57), (43, 50, 55, 59),
              (45, 52, 57, 61 if resolved else 60))
    calls = ((76, 72, 71, 69), (72, 69, 67, 65), (74, 71, 69, 67),
             (69, 71, 73 if resolved else 72, 76 if resolved else 69))

    def note(pitch, start, duration, level, voice):
        w = (2*pi*440) * 2**((pitch-69)/12)
        i0 = round(start*beat*RATE)
        length_s = duration*beat
        for i in range(min(round((length_s+.18)*RATE), length-i0)):
            t = i/RATE
            if voice == "plucked":
                envelope = min(1.,t*320)*exp(-9*t)
                sample = sin(w*t)+.34*sin(2.011*w*t)+.13*sin(3.017*w*t)
            elif voice == "reed":
                envelope = min(1.,t*62)*exp(-1.3*t)
                phase = w*t+.29*sin(2*pi*4.4*t)
                sample = sin(phase)+.27*sin(2*phase)+.20*sin(3*phase)
            else:
                envelope = min(1.,t*9)*exp(-.30*t)
                sample = .55*(sin(w*t)+sin(.997*w*t))+.23*sin(2*w*t)
            release = min(1.,max(0.,(length_s+.18-t)/.18))
            track[i+i0] += sample*envelope*release*level

    for bar, (chord, call) in enumerate(zip(chords, calls)):
        start = bar*4
        for pitch in chord[:3]:
            note(pitch,start,3.8,7,"low")
        for i,pitch in enumerate((*chord,*chord[::-1])):
            note(pitch+12,start+i*.5,.41,12,"plucked")
        for pitch,offset,duration in zip(call,(.25,1.5,2,2.5),(1.1,.42,.40,1.35)):
            note(pitch,start+offset,duration,17,"reed")
    # Gentle hall reflection, with no external samples or plug-ins.
    for i in range(length-1, 1450, -1):
        track[i] += .19*track[i-1450] + .10*track[i-999]
    if loop:
        for i in range(round(.035*RATE)):
            gain = i/(.035*RATE)
            track[i] *= gain
            track[-1-i] *= gain
    return bytes(max(0,min(255,round(value+128))) for value in track)


def foley(kind):
    seconds = {"Sea": 5.0, "Brake": 0.9, "Ignition": 2.3, "Reply": 3.2, "LongFlash": 1.65, "ShortFlash": .38}[kind]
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
        elif kind in ("LongFlash","ShortFlash"):
            signal = .52 * min(t*95,1) * min((seconds-t)*22,1) * (
                .75*sin(2*pi*302*t) + .22*sin(2*pi*453*t) + noise*.2)
        else:
            local = t if t < 1.12 else t - 1.12
            envelope = min(local*12, 1) * exp(-2.3 * local)
            signal = envelope * (.53*sin(2*pi*108*t) + .16*sin(2*pi*216*t))
        samples.append(max(0, min(255, round(128 + 70*signal))))
    return bytes(samples)
