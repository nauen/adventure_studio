"""Station Seven, original retro-futurist score for the Studio room editor.
Original notes and synthesis only; no external music or samples.
Render a family of four native VOC room loops, with different arrangements.
"""
from pathlib import Path
import math
import wave
import numpy as np

RATE=11025
BEAT=60/80
DURATION=16*4*BEAT
COUNT=round(RATE*DURATION)
T=2*math.pi
# Original extended-chord progression, orbiting around E flat minor with
# a warmer final approach. Each tuple contains bass / four upper pitches.
HARMONY=(
 (39,58,65,66,70),(35,54,61,65,68),(42,61,63,68,71),(38,57,62,65,69),
 (39,58,63,66,72),(34,53,60,65,68),(41,56,60,63,68),(37,56,61,64,69),
 (36,55,60,63,67),(40,59,61,66,71),(42,58,63,65,70),(39,58,63,66,70),
 (32,56,60,63,70),(34,53,58,62,67),(38,57,62,65,70),(39,58,65,66,70))
# Distinctive dotted motif: a rising minor third then wide descending
# answer. Room settings change the actual orchestration and melody.
THEME=(
 ((.35,70,1.15),(1.85,73,.63),(2.7,66,.87)),
 ((.5,65,.93),(1.8,68,.58),(2.55,61,1.25)),
 ((.18,68,1.4),(2.05,71,.75),(3.1,63,.58)),
 ((.7,69,.85),(1.87,65,1.65)),
 ((.35,70,1.05),(1.85,73,.59),(2.7,66,.82)),
 ((.3,72,.72),(1.28,68,1.22),(2.9,65,.68)),
 ((.56,68,1.25),(2.2,63,.55),(3.06,60,.75)),
 ((.25,69,.94),(1.55,64,1.30)),
 ((.1,67,1.4),(1.9,70,.63),(2.8,63,.94)),
 ((.45,71,.82),(1.6,66,1.52)),
 ((.3,70,.8),(1.4,65,.7),(2.46,63,1.15)),
 ((.9,66,.52),(1.64,70,1.55)),
 ((.12,68,.9),(1.35,72,.73),(2.3,75,1.28)),
 ((.25,70,1.4),(2.17,67,.8)),
 ((.34,69,.72),(1.35,74,.64),(2.25,70,1.18)),
 ((.18,66,1),(1.6,70,1.8)))
ROOMS={"Control":(8.9,.72,.88,.25,.12),
       "Service":(9.8,.60,.50,.92,.72),
       "Reactor":(8.7,.96,.40,.48,.28),
       "Airlock":(9.3,.55,1.02,.37,.11)}
 
def render(room):
    target,pad_gain,bell_gain,pulse_gain,drum_gain=ROOMS[room]
    rng=np.random.default_rng(710017)
    track=np.zeros(COUNT,dtype=np.float64)
    def event(beat,duration,midi,gain,voice):
        length=duration*BEAT
        release=.28 if voice in ("pad","lead") else .13
        t=np.arange(round((length+release)*RATE))/RATE
        f=440*2**((midi-69)/12); ph=T*f*t
        tail=np.minimum(1,np.maximum(0,(length+release-t)/release))
        if voice=="pad":
            a=np.minimum(1,t/.42)**1.5*tail
            wave=.53*np.sin(ph+.07*np.sin(T*.37*t))+.22*np.sin(T*f*1.003*t)+.18*np.sin(T*f*.997*t)+.07*np.sin(2*ph)
            wave*=.88+.12*np.sin(T*.22*t+.7)
        elif voice=="lead":
            a=(1-np.exp(-18*t))*tail
            wave=np.sin(ph+.12*np.sin(T*3.1*t))+.21*np.sin(2*ph)+.045*np.sin(3*ph)
        elif voice=="glass":
            a=(1-np.exp(-175*t))*np.exp(-2.6*t)*tail
            wave=.84*np.sin(ph+.9*np.exp(-4*t)*np.sin(2.005*ph))+.13*np.sin(2.998*ph)
        else:
            a=(1-np.exp(-85*t))*np.exp(-2.05*t)*tail
            wave=.82*np.sin(ph)+.25*np.sin(2*ph)+.11*np.sin(3*ph)
        inds=(round(beat*BEAT*RATE)+np.arange(len(t)))%COUNT
        np.add.at(track,inds,wave*a*gain)
    def tick(beat,gain,kick=False):
        t=np.arange(round((.22 if kick else .095)*RATE))/RATE
        if kick:
            v=np.sin(T*(45*t+16*(1-np.exp(-14*t))/14))*np.exp(-20*t)
        else:
            n=rng.normal(0,1,len(t));v=np.r_[0,np.diff(n)]*np.exp(-37*t)*.48
        inds=(round(beat*BEAT*RATE)+np.arange(len(t)))%COUNT
        np.add.at(track,inds,v*gain)
    for bar,(chord,phrase) in enumerate(zip(HARMONY,THEME)):
        start=bar*4
        for note in chord[1:]:
            event(start-.12,3.8,note-(12 if room=="Reactor" else 0),1.9*pad_gain,"pad")
        if room=="Control":
            bass=((0,chord[0],2.65),(3.0,chord[0]+7,.65))
            arp=((.15,chord[1]+12,.8),(1.7,chord[3]+12,.9),(3.1,chord[2]+12,.55))
        elif room=="Service":
            bass=tuple((off,chord[0]+(12 if i%4==3 else 0),.32) for i,off in enumerate(np.arange(0,4,.5)))
            arp=tuple((off,chord[1+i%4]+12,.27) for i,off in enumerate((.25,.78,1.28,1.8,2.25,2.8,3.32,3.74)))
        elif room=="Reactor":
            bass=((0,chord[0]-5,1.8),(2.25,chord[0],1.2))
            arp=((.18,chord[2],.55),(2.6,chord[3],.48))
        else:
            bass=((0,chord[0],1.5),(2,chord[0]+7,.85),(3.1,chord[0]+12,.55))
            arp=((.2,chord[1]+12,.65),(1.3,chord[2]+12,.58),(2.4,chord[3]+12,.62),(3.2,chord[4]+12,.55))
        for off,note,dur in bass:event(start+off,dur,note,7.3*(.58+pulse_gain),"bass")
        for off,note,dur in arp:event(start+off,dur,note,3.8*bell_gain,"glass")
        for i,(off,note,dur) in enumerate(phrase):
            if room=="Service":
                if bar%2==1 and i==1:continue
                event(start+off,dur*.64,note,5.1*bell_gain,"glass")
            elif room=="Reactor":
                if i==1:continue
                event(start+off,dur*1.22,note-12,5.7*bell_gain,"lead")
            elif room=="Airlock":
                event(start+off,dur,note+(12 if bar>=12 else 0),5.5*bell_gain,"lead")
            else:event(start+off,dur,note,5.3*bell_gain,"lead")
        if room=="Service":
            for off in (0,2):tick(start+off,3.4*drum_gain,True)
            for off in (.5,1,1.5,2.5,3,3.5):tick(start+off,1.2*drum_gain)
        elif room=="Reactor":
            for off in (0,2.5):tick(start+off,2.8*drum_gain,True)
    # Circular short reflections; no discontinuity at the loop boundary.
    track=track+.14*np.roll(track,round(.13*RATE))+.08*np.roll(track,round(.29*RATE))
    track*=target/max(1e-9,np.sqrt(np.mean(track*track)))
    return np.clip(np.round(track+128),0,255).astype(np.uint8).tobytes()

def wav(path,pcm):
    with wave.open(str(path),"wb") as w:
        w.setnchannels(1);w.setsampwidth(1);w.setframerate(RATE);w.writeframes(pcm)

if __name__=="__main__":
    from adventure_studio.scumm_raw_pcm_voc import encode_raw_pcm
    root=Path(__file__).parent
    for room in ROOMS:
        pcm=render(room);wav(root/f"{room}-Originalmusik.wav",pcm)
        (root/f"{room}-Originalmusik.voc").write_bytes(encode_raw_pcm(pcm,RATE).data)
        a=np.frombuffer(pcm,np.uint8).astype(float)-128
        print(room,round(len(a)/RATE,3),"seconds","RMS",round(np.sqrt(np.mean(a*a)),2),"peak",int(np.max(np.abs(a))),"seam",abs(int(a[0])-int(a[-1])))
