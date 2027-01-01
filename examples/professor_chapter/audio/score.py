"""Original 16-bar chamber-noir score for Ida Falk's university mystery.

No external music or samples. Each room uses a separately orchestrated
variation of an original theme; PCM rendering is native SCUMM-friendly.
"""
from pathlib import Path
import math
import wave
import numpy as np

RATE=11025
BEAT=60/92
BARS=16
DURATION=BARS*4*BEAT
TONE=2*math.pi

# Original harmonic plan and irregular, deliberately spacious motif.
# (bass, three upper notes). No borrowed melody, recording or sample.
HARMONY=(
 (38,53,60,64),(35,50,57,62),(43,53,58,62),(40,53,59,64),
 (38,53,60,65),(46,57,60,65),(37,52,55,61),(38,53,60,64),
 (41,52,57,60),(43,53,58,62),(44,55,60,63),(45,55,61,64),
 (38,53,60,64),(34,50,55,62),(33,49,55,60),(38,53,57,64))
# Explicit original phrase: offset in quarter beats, pitch, duration.
THEME=(
 ((.75,69,.65),(1.6,72,.72),(2.65,66,1.05)),
 ((0.15,65,1.5),(2.1,69,.48),(2.85,71,.65)),
 ((.5,70,1.15),(2.05,67,.52),(3,72,.68)),
 ((.45,64,.55),(1.28,67,.65),(2.35,61,1.35)),
 ((.25,69,.75),(1.5,65,.60),(2.35,64,1.30)),
 ((.9,70,.7),(2.1,74,.68),(3.25,69,.50)),
 ((.35,67,.65),(1.5,61,1.2),(3.05,64,.6)),
 ((.45,65,.6),(1.45,69,1.35)),
 ((.7,69,.7),(1.8,73,.5),(2.75,72,1.0)),
 ((.2,70,.75),(1.55,67,.85),(3.0,65,.55)),
 ((.5,63,.7),(1.7,67,.5),(2.5,72,1.15)),
 ((.4,73,.7),(1.4,69,.85),(2.6,64,.85)),
 ((.7,69,.65),(1.5,72,.6),(2.65,66,.85)),
 ((.2,67,.7),(1.15,70,.55),(2.5,65,1.0)),
 ((.55,64,.6),(1.4,61,.8),(2.9,60,.55)),
 ((.15,65,1.15),(1.6,69,.7),(2.6,64,.85)),
)
ROOMS={
 "Office":dict(piano=.84,bass=.78,reed=.72,brush=.22,rain=.33),
 "Archive":dict(piano=.60,bass=.52,reed=.45,brush=.07,rain=.25),
 "Cafe":dict(piano=.94,bass=.92,reed=.42,brush=.66,rain=.18),
 "Labor":dict(piano=.62,bass=.64,reed=.55,brush=.09,rain=.11),
}

def render(room):
    style=ROOMS[room]
    count=round(DURATION*RATE)
    track=np.zeros(count,dtype=np.float64)
    rng=np.random.default_rng(5910)
    def place(beat,duration,pitch,gain,voice):
        t=np.arange(round((duration*BEAT+.16)*RATE))/RATE
        f=440*2**((pitch-69)/12)
        w=TONE*f
        if voice=="piano":
            env=(1-np.exp(-170*t))*np.exp(-3.9*t)*np.minimum(1,np.maximum(0,(duration*BEAT+.16-t)/.16))
            tone=np.sin(w*t)+.27*np.sin(2.003*w*t)+.10*np.sin(3.008*w*t)+.045*np.sin(4.022*w*t)
        elif voice=="bass":
            env=(1-np.exp(-112*t))*np.exp(-2.2*t)*np.minimum(1,np.maximum(0,(duration*BEAT+.11-t)/.11))
            tone=.86*np.sin(w*t)+.30*np.sin(2*w*t)+.13*np.sin(3.005*w*t)
        else:
            env=(1-np.exp(-28*t))*np.minimum(1,np.maximum(0,(duration*BEAT+.13-t)/.13))
            phase=w*t+.16*np.sin(TONE*4.8*t)
            tone=.78*np.sin(phase)+.17*np.sin(3*phase)+.065*np.sin(5*phase)
        positions=(round(beat*BEAT*RATE)+np.arange(len(t)))%count
        np.add.at(track,positions,env*tone*gain)
    def brush(beat,gain):
        t=np.arange(round(.16*RATE))/RATE
        noise=rng.normal(0,1,len(t))
        noise=np.r_[0,np.diff(noise)]
        env=np.sin(np.minimum(1,t/.025)*math.pi/2)*np.exp(-19*t)
        ix=(round(beat*BEAT*RATE)+np.arange(len(t)))%count
        np.add.at(track,ix,noise*env*gain)
    for bar,(chord,phrase) in enumerate(zip(HARMONY,THEME)):
        start=bar*4
        # Distinct arrangements, not just level changes: the office carries
        # the complete chamber theme, archive leaves space, cafe adds a
        # walking bass and offbeats, laboratory puts the motif in a low
        # register over long, unsettled notes.
        if room=="Archive":
            bass=((0,chord[0],1.65),(2.45,chord[0]+7,.9))
            shell=((.48,chord[1]+12,1.05),(2.5,chord[3]+12,1.15))
        elif room=="Cafe":
            bass=((0,chord[0],.52),(.95,chord[0]+7,.49),
                  (1.9,chord[0]+12,.5),(2.9,chord[0]+7,.57))
            shell=((.3,chord[1]+12,.62),(1.2,chord[2]+12,.62),
                   (2.12,chord[3]+12,.62),(3.1,chord[1]+12,.55))
        elif room=="Labor":
            bass=((0,chord[0]-5,1.7),(2.1,chord[0],1.45))
            shell=((.12,chord[1],1.55),(2.15,chord[3],1.35))
        else:
            bass=((0,chord[0],.85),(1.5,chord[0]+7,.58),(2.7,chord[0]+12,.62))
            offsets=(.38,1.72,3.04) if bar%2==0 else (.15,1.35,2.85)
            shell=tuple((offset,note+12,.84) for offset,note in zip(offsets,chord[1:]))
        for off,pitch,dur in bass:
            place(start+off,dur,pitch,8.5*style["bass"],"bass")
        for off,pitch,dur in shell:
            place(start+off,dur,pitch,7*style["piano"],"piano")
        for index,(offset,pitch,dur) in enumerate(phrase):
            if room=="Archive":
                if bar in (1,5,9,13) or index==1:continue
                place(start+offset,min(1.7,dur*1.35),pitch,8.3*style["reed"],"reed")
            elif room=="Cafe":
                place(start+offset,dur*.78,pitch,9.3*style["piano"],"piano")
            elif room=="Labor":
                # Slow, lower answer to the main phrase; the mystery's
                # familiar motif sounds altered when she reaches Kern.
                if index==1 and bar%2==0:continue
                place(start+offset,min(1.9,dur*1.35),pitch-12,9.2*style["reed"],"reed")
            else:
                place(start+offset,dur,pitch,9.2*style["reed"],"reed")
        if room=="Cafe":
            for off in (1.1,3.2):brush(start+off,1.45*style["brush"])
        elif room=="Office":
            brush(start+3.1,.65*style["brush"])
    # Circular short reflection preserves a smooth loop boundary.
    track=track+.10*np.roll(track,635)+.07*np.roll(track,1127)
    white=rng.normal(0,1,count)
    rain=.21*(white+np.roll(white,1)+np.roll(white,2))+np.diff(np.r_[white[-1],white])*.065
    track+=style["rain"]*rain
    if room=="Labor":
        t=np.arange(count)/RATE
        track+=.65*np.sin(TONE*36*t)+.31*np.sin(TONE*72*t)
    # Dialogue-priority, modest peaks. Native 8-bit PCM, no clipping.
    target_rms={"Office":9.4,"Archive":7.6,"Cafe":10.2,"Labor":8.4}[room]
    track*=target_rms/max(1e-9,np.sqrt(np.mean(track*track)))
    return np.clip(np.round(track+128),0,255).astype(np.uint8).tobytes()

def wav(path,pcm):
    with wave.open(str(path),"wb") as w:
        w.setnchannels(1);w.setsampwidth(1);w.setframerate(RATE);w.writeframes(pcm)

if __name__=="__main__":
    root=Path(__file__).parent
    for room in ROOMS:
        from adventure_studio.scumm_raw_pcm_voc import encode_raw_pcm
        pcm=render(room);wav(root/f"{room}-Originalmusik.wav",pcm)
        (root/f"{room}-Originalmusik.voc").write_bytes(encode_raw_pcm(pcm,RATE).data)
        a=np.frombuffer(pcm,dtype=np.uint8).astype(float)-128
        print(room,round(len(a)/RATE,3),"seconds","RMS",round(np.sqrt(np.mean(a*a)),2),"peak",int(np.max(np.abs(a))),"seam",abs(int(a[0])-int(a[-1])))
