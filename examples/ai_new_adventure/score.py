"""Original 48-second observatory chamber score; no samples or borrowed music.

Two arrangements of a sparse original motif. Run with the canonical
Adventure Studio PCM/VOC encoder to produce native game-compatible loops.
"""
from pathlib import Path
import math
import wave
import numpy as np
from adventure_studio.scumm_raw_pcm_voc import encode_raw_pcm

RATE=11025
BEAT=.75
BARS=16
DURATION=BARS*4*BEAT
TAU=2*math.pi

# E-minor / suspended luminous harmonies, deliberately spacious.
HARMONY=(
 (40,52,55,59,66),(36,52,55,59,66),(45,52,57,60,64),(35,50,54,57,64),
 (43,55,59,62,69),(38,50,54,57,64),(42,52,57,60,64),(35,51,54,57,62),
 (40,52,55,59,66),(48,55,59,64,67),(45,52,57,60,71),(38,50,54,57,69),
 (43,55,59,62,66),(45,52,57,60,64),(35,51,54,57,64),(40,52,55,59,66),
)
# Original phrase; time is in quarter beats, pitches MIDI, duration in beats.
MOTIF=(
 ((.4,71,.65),(1.6,76,.8),(3.0,74,.45)),
 ((.65,67,.7),(2.15,78,.75)),
 ((.15,76,.85),(1.7,72,.5),(2.9,71,.7)),
 ((.8,66,.7),(2.35,69,.9)),
 ((.5,74,.65),(1.75,79,.75),(3.25,76,.4)),
 ((.3,69,1.1),(2.5,71,.7)),
 ((.8,72,.6),(1.8,76,.65),(3.05,69,.55)),
 ((.4,66,.8),(2.25,75,.9)),
 ((.4,71,.65),(1.6,76,.8),(2.9,74,.6)),
 ((.5,79,.6),(2.05,76,.7)),
 ((.3,72,.9),(1.8,71,.75),(3.15,76,.5)),
 ((.85,69,1.0),(2.5,74,.65)),
 ((.5,76,.7),(1.85,74,.7),(3.15,71,.45)),
 ((.45,72,.8),(2.15,69,.9)),
 ((.25,66,.65),(1.65,75,.65),(2.9,78,.55)),
 ((.45,76,1.0),(2.2,71,.8)),
)

def render(room):
    count=round(DURATION*RATE)
    track=np.zeros(count,dtype=np.float64)
    rng=np.random.default_rng(4137)
    def place(beat,duration,note,gain,voice):
        t=np.arange(round((duration*BEAT+.28)*RATE))/RATE
        f=440*2**((note-69)/12)
        p=TAU*f*t
        if voice=="celesta":
            env=(1-np.exp(-170*t))*np.exp(-2.8*t)*np.minimum(1,np.maximum(0,(duration*BEAT+.28-t)/.28))
            tone=.78*np.sin(p)+.22*np.sin(2.004*p)+.09*np.sin(3.015*p)+.05*np.sin(4.997*p)*np.exp(-5*t)
        elif voice=="pizz":
            env=(1-np.exp(-100*t))*np.exp(-2.5*t)*np.minimum(1,np.maximum(0,(duration*BEAT+.18-t)/.18))
            tone=.84*np.sin(p)+.23*np.sin(2*p)+.10*np.sin(3.012*p)
        else:
            env=np.minimum(1,t/.35)*np.minimum(1,np.maximum(0,(duration*BEAT+.28-t)/.28))
            phase=p+.10*np.sin(TAU*4.1*t)
            tone=.70*np.sin(phase)+.17*np.sin(2.001*phase)+.08*np.sin(3.004*phase)+.045*np.sin(5.002*phase)
        positions=(round(beat*BEAT*RATE)+np.arange(len(t)))%count
        np.add.at(track,positions,env*tone*gain)
    for bar,(chord,phrase) in enumerate(zip(HARMONY,MOTIF)):
        start=bar*4
        if room=="Werkraum":
            place(start,.9,chord[0],8.0,"pizz")
            place(start+2.25,.78,chord[0]+7,5.3,"pizz")
            for off,n in zip((.25,1.55,2.85),chord[1:4]):
                place(start+off,.72,n+12,5.2,"celesta")
            for j,(off,n,dur) in enumerate(phrase):
                place(start+off,dur,n,8.8,"celesta")
            for n in chord[1:4]:place(start+.14,3.8,n,2.4,"strings")
        else:
            place(start,3.7,chord[0],5.6,"strings")
            for n in chord[1:]:place(start+.08,3.7,n,2.65,"strings")
            for off,n,dur in phrase:
                place(start+off,dur*1.35,n,7.8,"celesta")
                if bar%4==0:place(start+off+.25,dur*.62,n-12,2.5,"celesta")
    # Gentle circular reflections make the loop seamless without a hard reset.
    track=track+.13*np.roll(track,823)+.075*np.roll(track,1673)
    white=rng.normal(0,1,count)
    wind=.12*(white+np.roll(white,1)+np.roll(white,2)+np.roll(white,3))
    track+=wind*(.5 if room=="Werkraum" else .75)
    track*= (8.5 if room=="Werkraum" else 8.0)/max(1e-9,np.sqrt(np.mean(track*track)))
    return np.clip(np.round(track+128),0,255).astype(np.uint8).tobytes()

if __name__=="__main__":
    root=Path(__file__).parent
    for room in ("Werkraum","Kuppel"):
        pcm=render(room)
        with wave.open(str(root/f"{room}-Originalmusik.wav"),"wb") as w:
            w.setnchannels(1);w.setsampwidth(1);w.setframerate(RATE);w.writeframes(pcm)
        (root/f"{room}-Originalmusik.voc").write_bytes(encode_raw_pcm(pcm,RATE).data)
        a=np.frombuffer(pcm,dtype=np.uint8).astype(float)-128
        print(room,"duration",len(a)/RATE,"RMS",round(np.sqrt(np.mean(a*a)),2),"peak",int(np.max(np.abs(a))),"seam",abs(int(a[0])-int(a[-1])))
