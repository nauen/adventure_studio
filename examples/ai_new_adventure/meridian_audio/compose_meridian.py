"""Original observatory chamber score; independent chamber-noir composition."""
from pathlib import Path
import math
import wave
import numpy as np

RATE = 44100
BEAT = .625
BARS = 8
DURATION = BARS * 3 * BEAT
N = round(RATE * DURATION)
rng = np.random.default_rng(1086)
mix=np.zeros((N,2),dtype=np.float64)

def pitch(note):return 440*2**((note-69)/12)

def add(start, duration, note, instrument, gain, pan):
    t=np.arange(round(duration*RATE))/RATE
    f=pitch(note)
    p=2*np.pi*f*t
    if instrument=="glass":
        envelope=(1-np.exp(-t*145))*np.exp(-t*3)
        tone=(np.sin(p)+.25*np.sin(2.006*p+.18)+.11*np.sin(3.008*p+.3)+.09*np.sin(4.17*p))*envelope
    elif instrument=="bow":
        envelope=np.minimum(1,t/.27)*np.minimum(1,np.maximum(0,(duration-t)/.33))
        vibrato=.11*np.sin(2*np.pi*4.6*t)
        tone=(np.sin(p+vibrato)+.25*np.sin(2*p+vibrato)+.10*np.sin(3*p+vibrato)+.07*np.sin(4*p+vibrato))*envelope
    else:
        envelope=(1-np.exp(-t*200))*np.exp(-t*5.0)
        tone=(np.sin(p)+.43*np.sin(2*p)+.14*np.sin(3.01*p)+.06*np.sin(5.03*p))*envelope
    # Soft stereo chamber reflection; wrap tails naturally across loop boundary.
    for delay,level,side in ((0.,1.,pan),(.083,.18,-pan),(.157,.09,pan*.5),(.231,.05,-pan*.5)):
        idx=(round((start+delay)*RATE)+np.arange(len(t)))%N
        signal=tone*gain*level
        mix[idx,0]+=signal*math.sqrt((1-side)/2)
        mix[idx,1]+=signal*math.sqrt((1+side)/2)

# Unhurried 3/4 phrasing, beyond the existing workshop/archive theme.
harmonies=[(38,53,57,64),(34,53,57,62),(43,53,58,69),(45,55,59,64),
           (41,52,57,65),(40,55,60,67),(38,53,57,64),(45,55,60,64)]
melody=[(0.5,74),(1.5,76),(2.3,69),(3.75,72),(5.,70),(6.1,74),(7.5,79),
        (9.1,76),(10.8,71),(12.3,72),(13.1,77),(14.6,76),(16.0,72),
        (17.35,69),(18.3,74),(19.75,76),(21.0,71),(22.5,69)]
for b,chord in enumerate(harmonies):
    start=b*3*BEAT
    for j,note in enumerate(chord):
        add(start,.625*3.4,note,"bow",.025 if j else .050,(-.23,-.52,.40,.12)[j])
    for beat,note in enumerate((chord[0]+12,chord[2],chord[1]+12)):
        add(start+beat*BEAT,1.05,note,"pluck",.055,.33 if beat==1 else -.25)
for beat,note in melody:
    add(beat*BEAT,1.7,note,"glass",.115 if beat%3<1 else .087,.21)

# Quiet periodic optical mechanism/wind undertone, not an external sample.
t=np.arange(N)/RATE
for ch,offset in ((0,0.),(1,.7)):
    air=np.zeros(N)
    for k in range(24,128):
        amp=.00035/(1+k/72)
        air+=amp*np.sin(2*np.pi*k*t/DURATION+rng.uniform(0,2*np.pi)+offset)
    mix[:,ch]+=air*(.75+.25*np.sin(2*np.pi*2*t/DURATION+offset))
mix=np.tanh(mix*2.15)*.78
out=Path(__file__).with_name("meridian-original.wav")
with wave.open(str(out),"wb") as file:
    file.setnchannels(2);file.setsampwidth(2);file.setframerate(RATE)
    file.writeframes(np.rint(mix*32767).astype("<i2").tobytes())
print(f"Original chamber cue: {DURATION:.2f} s, peak {np.max(np.abs(mix)):.3f}, stereo {RATE} Hz")
