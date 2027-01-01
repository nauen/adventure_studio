"""Audio witness for ordinary Professor play in unchanged stock ScummVM.

Use SDL_DISKAUDIOFILE produced by the real interpreter, not an audio file
rendered by the editor. Call begin/end around the existing gameplay milestones.
"""
from pathlib import Path
import numpy as np
from play_lighthouse_chapter import recorded_voice

RATE=44100
FRAME=4
HALF_SECOND=RATE//2*FRAME

def size(path):
    return path.stat().st_size//FRAME*FRAME if path.is_file() else 0

def segment(path,start,end=None):
    with path.open("rb") as f:
        f.seek(start)
        return f.read((size(path) if end is None else end)-start)

def assert_continuous(data):
    """Detect silence on every half-second, not just some nonzero samples."""
    for begin in range(0,len(data)-HALF_SECOND,HALF_SECOND):
        samples=np.frombuffer(data[begin:begin+HALF_SECOND],"<i2").astype(float)
        assert np.std(samples)>200, "Native room track became silent"
    assert len(data)>=4*HALF_SECOND, "Missing native audio witness"

def _normalized_coefficient(capture,voice):
    voice=np.asarray(voice,dtype=float)
    capture=np.asarray(capture,dtype=float)
    if len(capture)<len(voice):return 0.
    voice=voice-voice.mean()
    csum=np.concatenate(([0.],np.cumsum(capture)))
    squared=np.concatenate(([0.],np.cumsum(capture*capture)))
    count=len(voice)
    norm=np.sqrt(np.clip(squared[count:]-squared[:-count]-(csum[count:]-csum[:-count])**2/count,1,None))
    size=1 << (len(capture)+count-2).bit_length()
    product=np.fft.irfft(np.fft.rfft(capture,size)*np.conj(np.fft.rfft(voice,size)),size)
    return float(np.max(product[:len(norm)]/(norm*max(np.linalg.norm(voice),1.))))

def track_score(voc,data):
    """Match a contiguous several-second recording to the actual original.

    The tracks share a motif. Short waveform windows would falsely identify
    another arrangement; correlate a longer uninterrupted excerpt against
    the complete loop, including wraparound. VOC uses an integer time
    constant, so support that rate or the nominal 11025 Hz.
    """
    source=np.frombuffer(voc[32:-1],"u1").astype(float)-128
    capture=np.frombuffer(data,"<i2").reshape(-1,2).mean(axis=1)
    if len(capture)<RATE*2:return 0.
    # Limit the matching window to six seconds; continuity is checked on
    # the complete capture independently.
    capture=capture[:RATE*6:4]
    rate=RATE/4
    nominal=1_000_000/(256-voc[30])
    best=0.
    for source_rate in {11025.,nominal}:
        ref=np.interp(np.arange(int(len(source)*rate/source_rate))*source_rate/rate,
                      np.arange(len(source)),source)
        ref=np.concatenate((ref,ref[:len(capture)]))
        best=max(best,_normalized_coefficient(ref,capture))
    return best

def assert_source(data,wanted,others):
    """A previous room's continuing music must not masquerade as the new track."""
    assert_continuous(data)
    scores={name:track_score(voc,data) for name,voc in (wanted,*others)}
    target=scores[wanted[0]]
    max_other=max((scores[name] for name,_ in others),default=0.)
    assert target>.67 and target>max_other+.15,(wanted[0],scores)
    return {name:round(score,3) for name,score in scores.items()}

class NativeProfessorAudio:
    def __init__(self,model,path):
        self.path=path
        self.sounds={a.id:a.voc for a in model.sound_assets}
        self.room_ids=tuple(r.name+"Originalmusik" for r in model.rooms)
        self.evidence={}
    def start(self):
        return size(self.path)
    def room(self,room,begin,end=None):
        data=segment(self.path,begin,end)
        key=room+"Originalmusik"
        self.evidence[f"room:{room}"]=assert_source(data,(key,self.sounds[key]),
                tuple((name,self.sounds[name]) for name in self.room_ids if name!=key))
    def voice(self,label,sound_id,begin,end=None):
        vocal=segment(self.path,begin,end)
        assert recorded_voice(self.sounds[sound_id],vocal), f"Actual dialogue recording missing: {label}"
        self.evidence[f"voice:{label}"]=sound_id
