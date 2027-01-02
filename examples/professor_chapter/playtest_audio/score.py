"""Original chamber score for the Professor. Render with local FluidSynth.

No existing song, recording, or melody is used. Standard GM instrumental
samples: Debian timgm6mb-soundfont, GPL-2 (see README). 16 bars at 96 BPM,
D minor, understated 2/2 pulse, purposeful harmonic cadence and variations.
"""
from pathlib import Path
import ctypes as C
import hashlib
import math
import sys
import wave
import numpy as np

RATE=22050
BEAT=60/96
BARS=16
ROOMS=('Office','Archive','Cafe','Labor')
# Dm / Bbmaj7 / Gm / A7 // Dm / C(add9) / Bb / A7. The leading C#
# occurs only with A7, never across a minor-third harmony. All top notes
# below are chord tones or deliberately resolved passing tones.
HARMONY=(
 (38,(53,57,62,65)), (34,(53,57,58,62)), (43,(55,58,62,67)), (45,(55,57,61,64)),
 (38,(53,57,62,65)), (36,(52,55,60,62)), (34,(53,57,58,62)), (45,(55,57,61,64)),
)*2
# Own motif: restrained 2-bar call/response, varying cadence in second phrase.
MELODY=(
 ((.35,69,1.30),(2,65,1.65)), ((0,65,1.1),(1.4,62,2.0)),
 ((.45,67,.85),(1.55,70,1.25),(3,67,.7)), ((0,64,1.6),(2,61,1.6)),
 ((.35,62,1.30),(2,65,1.65)), ((0,67,1.5),(2,64,1.4)),
 ((.45,65,.9),(1.6,62,1.8)), ((.5,64,.85),(2,61,1.7)),
 ((0,69,1.35),(1.8,72,.72),(2.65,69,.9)), ((0,65,1.15),(1.7,62,1.7)),
 ((.4,67,1.3),(2,70,1.3)), ((0,69,.9),(.95,64,1.3),(2.65,61,.9)),
 ((.35,65,1.1),(2,62,1.45)), ((.2,64,1.25),(2,67,1.6)),
 ((.45,65,1.8),(2.65,62,.9)), ((.0,64,1.5),(2.0,61,1.55)),
)
# Program and channel: piano (0), acoustic bass (32), cello (42), clarinet (71).
STYLES={
 'Office':dict(program=(0,32,42),lead=2,density='theme',rms=.085),
 'Archive':dict(program=(0,32,42),lead=2,density='quiet',rms=.069),
 'Cafe':dict(program=(0,32,71),lead=2,density='jazz',rms=.084),
 'Labor':dict(program=(0,32,42),lead=2,density='tension',rms=.073),
}

def notes(room):
    style=STYLES[room];out=[]
    def n(beat,ch,pitch,dur,velocity):
        assert 0<=beat<64 and 0<dur and pitch in range(128)
        # The laboratory transforms the same motif into A minor, not an
        # unrelated atonal underscore.
        out.append((beat,ch,pitch-5 if room=='Labor' else pitch,min(dur,63.95-beat),velocity))
    for bar,((root,chord),phrase) in enumerate(zip(HARMONY,MELODY)):
        q=bar*4
        # Connected, stable bass line; no abrupt register jumps or boomy attacks.
        if room=='Cafe':
            for i,(pitch,velocity) in enumerate(((root,57),(root+7,51),(root+12,49),(root+7,49))):n(q+i,1,pitch,.78,velocity)
        else:
            n(q,1,root,1.8,50 if room=='Archive' else 55)
            if room!='Archive' or bar%2==0:n(q+2,1,root+7,1.72,44)
        # Voiced piano chords. Slow pulse, not a random arpeggio.
        voicing=chord if room=='Cafe' else chord[:3]
        if room=='Archive':
            for p in voicing:n(q+.12,0,p,2.8,42)
        elif room=='Labor':
            for p in voicing:n(q+.18,0,p-12,2.85,44)
        elif room=='Cafe':
            for p in voicing:
                n(q+.4,0,p,1.15,47);n(q+2.35,0,p,1.4,44)
        else:
            for p in voicing:n(q+.08,0,p,2.75,46)
        # The cello/clarinet line retains the same recognisable melody and
        # cadence; quiet rooms give space to clues and spoken dialogue.
        for k,(offset,pitch,dur) in enumerate(phrase):
            if room=='Archive' and (bar in (1,5,9,13) or k==1):continue
            if room=='Labor' and k==1 and not bar%2:continue
            register=-12 if room in ('Office','Archive','Labor') else 0
            n(q+offset,2,pitch+register,dur*(.87 if room=='Cafe' else 1),42 if room=='Archive' else 55)
    return out

def render(room, sf):
    lib=C.CDLL('libfluidsynth.so.3')
    def bind(name,restype,*args):
        f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f
    P=C.c_void_p;I=C.c_int;S=C.c_char_p;D=C.c_double
    new_settings=bind('new_fluid_settings',P)
    settings_num=bind('fluid_settings_setnum',I,P,S,D)
    settings_int=bind('fluid_settings_setint',I,P,S,I)
    delete_settings=bind('delete_fluid_settings',None,P)
    new_synth=bind('new_fluid_synth',P,P)
    delete_synth=bind('delete_fluid_synth',None,P)
    sfload=bind('fluid_synth_sfload',I,P,S,I)
    program=bind('fluid_synth_program_select',I,P,I,I,I,I)
    note_on=bind('fluid_synth_noteon',I,P,I,I,I)
    note_off=bind('fluid_synth_noteoff',I,P,I,I)
    cc=bind('fluid_synth_cc',I,P,I,I,I)
    write=bind('fluid_synth_write_float',I,P,I,P,I,I,P,I,I)
    settings=new_settings();synth=None
    try:
        settings_num(settings,b'synth.sample-rate',RATE)
        settings_num(settings,b'synth.gain',0.35)
        settings_int(settings,b'synth.reverb.active',1)
        settings_int(settings,b'synth.chorus.active',0)
        synth=new_synth(settings);fid=sfload(synth,str(sf).encode(),1);assert fid>=0
        for ch,prog in enumerate(STYLES[room]['program']):
            assert program(synth,ch,fid,0,prog)==0
            cc(synth,ch,7,(80,80,74)[ch]);cc(synth,ch,91,(26,12,33)[ch]);cc(synth,ch,10,(58,64,70)[ch])
        events=[]
        for b,ch,p,d,v in notes(room):
            events += [(round((b+0.0)*BEAT*RATE),1,ch,p,v),(round((b+d)*BEAT*RATE),0,ch,p,0)]
        length=round(64*BEAT*RATE);tail=round(RATE*2)
        out=np.zeros(length+tail,dtype=np.float32)
        def segment(i,j):
            if j<=i:return
            left=np.zeros(j-i,np.float32);right=np.zeros(j-i,np.float32)
            assert write(synth,j-i,left.ctypes.data,0,1,right.ctypes.data,0,1)==0
            out[i:j]=(left+right)*.5
        pos=0
        for frame,on,ch,p,v in sorted(events):
            segment(pos,frame);pos=frame
            assert (note_on(synth,ch,p,v) if on else note_off(synth,ch,p))==0
        segment(pos,length+tail)
        # Tail is part of the continuous loop ambience. Fold it into the
        # next musical downbeat, then equalise the single-sample seam.
        out[:tail]+=out[length:];track=out[:length].astype(np.float64)
        track-=track.mean();track*=STYLES[room]['rms']/max(1e-8,np.sqrt(np.mean(track*track)))
        peak=float(np.max(np.abs(track)));track*=min(1,.43/max(1e-9,peak))
        # Align the final few ms with the first sample, for a click-free loop.
        n=round(.018*RATE);fade=np.linspace(0,1,n);track[-n:]=track[-n:]*(1-fade)+track[0]*fade
        return np.round(track*32767).astype('<i2')
    finally:
        if synth:delete_synth(synth)
        delete_settings(settings)

def main(root,sf):
    root.mkdir(exist_ok=True,parents=True)
    for room in ROOMS:
        pcm=render(room,sf);path=root/(room+'-NeueOriginalmusik.wav')
        with wave.open(str(path),'wb') as w:
            w.setnchannels(1);w.setsampwidth(2);w.setframerate(RATE);w.writeframes(pcm.tobytes())
        print(path.name,hashlib.sha256(path.read_bytes()).hexdigest(),len(pcm)/RATE,'seconds',round(np.sqrt(np.mean((pcm.astype(float)/32768)**2)),4),'RMS',int(np.max(np.abs(pcm.astype(int)))), 'peak')

if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
