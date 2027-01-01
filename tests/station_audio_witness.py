"""Recognize original Station room tracks, actual role recordings and native signals.

All input here comes from the real stock ScummVM SDL recording. The same
source-matching method accepted in the Professor chapter is used for
room tracks. Short signals and cutscene beds use source correlation
rather than total loudness (the room music is not silence).
"""
import numpy as np
from professor_audio_witness import NativeProfessorAudio, _normalized_coefficient, segment, RATE
from play_lighthouse_chapter import recorded_voice

def mono(voc):
    return np.frombuffer(voc[32:-1],"u1").astype(float)-128

def capture_mono(data):
    return np.frombuffer(data,"<i2").reshape(-1,2).mean(axis=1)[::4]

def ref_rate(voc,source_rate):
    source=mono(voc);return np.interp(np.arange(int(len(source)*RATE/4/source_rate))*source_rate/(RATE/4),
                                    np.arange(len(source)),source)

def prefix_score(voc,data,seconds=.65):
    """Match the audible beginning of a cue that is intentionally stopped early."""
    capture=capture_mono(data);best=0.
    for rate in {11025.,1_000_000/(256-voc[30])}:
        ref=ref_rate(voc,rate)[:round(seconds*RATE/4)]
        if len(capture)<len(ref):continue
        best=max(best,_normalized_coefficient(capture,ref))
    return best

def short_bed_score(voc,data):
    """Reject matching the room loop in the isolated native MIDI phase."""
    capture=capture_mono(data)
    if len(capture)<RATE//5:return 0.
    capture=capture[:RATE//2]
    best=0.
    for rate in {11025.,1_000_000/(256-voc[30])}:
        ref=ref_rate(voc,rate);ref=np.concatenate((ref,ref[:len(capture)]))
        best=max(best,_normalized_coefficient(ref,capture))
    return best

class StationAudio(NativeProfessorAudio):
    def cue(self,label,sound_id,start,end,*,seconds=.65,minimum=.47):
        score=prefix_score(self.sounds[sound_id],segment(self.path,start,end),seconds)
        assert score>minimum,(label,"actual original VOC absent",score)
        self.evidence["cue:"+label]={"sound":sound_id,"source_match":round(score,3)}
    def midi_without_bed(self,start,end):
        data=segment(self.path,start,end)
        bed=short_bed_score(self.sounds["AirlockOriginalmusik"],data)
        rms=float(np.std(np.frombuffer(data,"<i2").astype(float)))
        assert rms>100 and bed<.62,("native MIDI phase inaudible or room bed still playing",rms,bed)
        self.evidence["evacuation:midi"]={"rms":round(rms,2),"room_source_match":round(bed,3)}
