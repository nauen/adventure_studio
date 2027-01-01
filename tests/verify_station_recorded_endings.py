"""Re-evaluate actual native captures, not reconstructed game audio.

The old signal window ended during the player's walk to the control, before
the actual sound started. The native normal/Escape runs completed the same
game and saved-state routes. Locate their actual MIDI witness bytes inside
the full real recording, then require a long source-identical pre-MIDI signal.
"""
import json, sys, wave
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from adventure_studio.scumm_project import parse_document
from station_audio_witness import prefix_score, short_bed_score, RATE
from professor_audio_witness import assert_source
import numpy as np

def pcm(path):
    with wave.open(str(path),"rb") as f:
        assert (f.getnchannels(),f.getsampwidth(),f.getframerate())==(2,2,RATE)
        return f.readframes(f.getnframes())

def verify(game, project, evidence, output):
    assert sha256(game.read_bytes()).hexdigest()=="57cafb51af204364999903c4e3cfed678af99ce053281863abdd2ae8bdc24c2c"
    assert sha256(project.read_bytes()).hexdigest()=="3f93c5443e6940a2c688ff77eb0e33696495cd574fda161a1099db4c4655c4db"
    with ZipFile(game) as z: model=parse_document(z.read("project.json").decode())
    sounds={a.id:a.voc for a in model.sound_assets}
    report=json.loads((evidence/"completed.json").read_text())
    first=report["previous_real_route"];normal,escape=report["normal"],report["escape"]
    assert first["opening_notice_visible"] and first["native_ordered_repair_and_inventory"] and first["native_window_expiry_retry_and_persistence"]
    assert first["native_independent_actors_and_foreground"]==["robot","tech"]
    assert first["audio"]["control_beyond_48_second_source"]
    for room in ("Control","Service","Reactor","Airlock"):assert first["audio"]["room:"+room][room+"Originalmusik"]>.67
    for line in ("Ada-acknowledgement","Ada-greeting","K4-greeting","Nika-power","Nika-cooling"):assert "voice:"+line in first["audio"]
    assert normal["pilot_caption_visible"] and normal["pilot_voice_match"]
    assert normal["audio"]["voice:Liv-greeting"]=="Speech08617ba36293534c"
    assert normal["final_signature"]==escape["final_signature"]=={"camera_center":160,"pilot_x":216,"window_idle":True,"hatch_open":True,"evacuation_ready":True,"tool_preserved":True}
    assert normal["ending_caption_shape"]==escape["ending_caption_shape"] and len(normal["ending_caption_shape"])==997
    assert (evidence/"normal"/"scummvm-launch-consequence.png").read_bytes()==(evidence/"escape"/"scummvm-launch-consequence.png").read_bytes()
    checks={}
    for mode,run in (("normal",normal),("escape",escape)):
        p=evidence/mode
        saved_sha=sha256((p/"saves"/"tentacle.s01").read_bytes()).hexdigest()
        assert saved_sha==run["checkpoint_sha256"]==first["checkpoint_sha256"]=="b5156ccfaa12689730acc5eef5c8cc60a2eee8fb2e65e06c5d48884e432ebec7"
        assert run["passed"] and run["window_solution_from_proven_checkpoint"]
        assert run["audio"]["voice:Liv-ending"]=="Speech2d1adeafa00306bc"
        assert run["audio"]["airlock_bed_restored_after_"+mode]
        whole, midi=pcm(p/"evacuation.wav"),pcm(p/"evacuation-midi.wav")
        # These are actual bytes from the same SDL recording. The observed
        # gesture/MIDI slice has one exact position, not a guessed delay.
        assert whole.count(midi)==1
        offset=whole.index(midi)
        earlier=whole[:offset]
        score=prefix_score(sounds["EvacuationSignal"],earlier,seconds=1.5)
        assert score>.67,(mode,score)
        bed=short_bed_score(sounds["AirlockOriginalmusik"],midi)
        rms=float(np.std(np.frombuffer(midi,"<i2").astype(float)))
        assert rms>100 and bed<.62,(mode,rms,bed)
        # Longer second room sample is the actual post-cut source witness.
        post=max(p.glob("musik-Airlock-*.wav"),key=lambda f:f.stat().st_size)
        room=assert_source(pcm(post),("AirlockOriginalmusik",sounds["AirlockOriginalmusik"]),
                           tuple((name,sounds[name]) for name in ("ControlOriginalmusik","ServiceOriginalmusik","ReactorOriginalmusik")))
        checks[mode]={"native_end_passed":True,"signal_source_match":round(score,4),"signal_pre_midi_seconds":round(offset/(RATE*4),3),"midi_rms":round(rms,2),"midi_room_source_match":round(bed,3),"post_cut_room_source_match":room["AirlockOriginalmusik"],"native_save_sha256":saved_sha}
    result={"passed":True,"native_recording_run":53132101303,"first_route_run":53129868220,"studio_export_run":53128610642,"checks":checks,"identical_ending_caption_pixels":997}
    output.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2),flush=True)

if __name__=="__main__":verify(*(Path(arg) for arg in sys.argv[1:]))
