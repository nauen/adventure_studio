"""Measure marked mouth frames and audible speech in the exact browser-linked Professor game."""

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, run as play_professor
from adventure_studio.scumm_station_probe import activity
from native_text_ink import glyph_ink
from professor_mouth_evidence import SKIN_CONTROL, measure_professor_mouth


# Upper left part of the authored subtitle. Exclude the cursor near the
# right edge and Ego's approach animation at the door: they still differ
# from the initial room screenshot after native speech has finished.
CAPTION_REGION = (508, 280, 704, 322)


def office_voice(output, process, pcm, caption_region=CAPTION_REGION, skin_control=SKIN_CONTROL, *, right_edge=None):
    def frame():
        if process.poll() is not None:
            raise RuntimeError("ScummVM exited during native Professor speech.")
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def read_audio(a,b):
        if not pcm.is_file() or b-a < 4096:
            return 0.0
        with pcm.open("rb") as src:
            src.seek(a)
            bits=src.read(b-a)
        windows=[bits[i:i+4096] for i in range(0,len(bits)-4095,4096)]
        return max(map(activity,windows),default=0.0)

    def cursor():
        subprocess.run(["xdotool","mousemove","813","232"],check=True,timeout=5)

    def trigger():
        # Give SDL a full frame to read hover before each click and up.
        for point in (("402", "563"), ("768", "400")):
            subprocess.run(["xdotool", "mousemove", "--sync", *point], check=True, timeout=5)
            time.sleep(.15)
            subprocess.run(["xdotool", "mousedown", "1", "sleep", "0.12", "mouseup", "1"],
                           check=True, timeout=5)
            time.sleep(.22)
        cursor()

    cursor()
    initial=frame()
    witness=measure_professor_mouth(initial, skin_control=skin_control)
    if witness is None or witness.phase!="closed":
        initial.save(output/"native-voice-baseline-failed.png")
        raise AssertionError("Original closed Assistant mouth was not visible.")
    initial.save(output/"native-voice-start.png")
    background=initial.crop(caption_region)
    quiet_start=pcm.stat().st_size if pcm.is_file() else 0
    time.sleep(0.7)
    baseline_end=pcm.stat().st_size if pcm.is_file() else 0
    quiet=read_audio(quiet_start,baseline_end)

    def observe(label,skip):
        phases=[]
        caption_pixels=0
        first_caption=None
        strongest = None
        sent=None
        final_since=None
        start=time.monotonic()
        last_audio=pcm.stat().st_size if pcm.is_file() else 0
        audio_start=last_audio
        trigger()
        while time.monotonic()-start<13:
            image=frame()
            sample=measure_professor_mouth(image, skin_control=skin_control)
            now=time.monotonic()
            caption=ImageChops.difference(image.crop(caption_region),background)
            difference=sum(max(pixel)>20 for pixel in caption.getdata())
            caption_pixels=max(caption_pixels,difference)
            if right_edge is not None and difference >= 60:
                ink = glyph_ink(initial, image, caption_region)
                if strongest is None or ink["pixels"] > strongest["pixels"]:
                    strongest = ink
            if difference >= 60 and first_caption is None:
                first_caption = now-start
                image.save(output/f"native-voice-{label}-first-ink.png")
            if sample and (not phases or phases[-1]["phase"]!=sample.phase):
                phases.append({"phase":sample.phase,"time":round(now-start,3),
                               "open_pixels":sample.open_pixels,"closed_pixels":sample.closed_pixels})
                image.save(output/f"native-voice-{label}-{len(phases):02d}.png")
                if skip and sample.phase=="open" and sent is None:
                    sent=time.monotonic()
                    subprocess.run(["xdotool","key","Escape"],check=True,timeout=5)
            if sample and sample.phase=="closed" and difference<30:
                final_since=final_since or now
                if any(step["phase"]=="open" for step in phases) and now-final_since>0.85:
                    last_audio=pcm.stat().st_size
                    break
            else:
                final_since=None
            time.sleep(0.075)
        else:
            frame().save(output/f"native-voice-{label}-timeout.png")
            end_audio = pcm.stat().st_size if pcm.is_file() else 0
            raise AssertionError(f"Timed out {label}: mouths={phases}, caption={caption_pixels}, first={first_caption}, audio={read_audio(audio_start,end_audio)}")
        audio=read_audio(audio_start,last_audio)
        if caption_pixels<60 or (not skip and audio < max(0.02,quiet+0.01)):
            raise AssertionError(f"The authored voice or its subtitle was not observed: {caption_pixels}, {audio}.")
        if skip and (sent is None or time.monotonic()-sent>2.2):
            raise AssertionError("Escape did not promptly end the marked native speech.")
        if skip and read_audio(max(audio_start,last_audio-18000),last_audio)>max(0.02,quiet+0.01):
            raise AssertionError("Voice audio continued after the Escape end state.")
        if right_edge is not None and not skip:
            assert strongest and len(strongest["line_starts"]) >= 2 and strongest["right"] <= right_edge + 4, strongest
        return {**({"bounded_ink": strongest} if right_edge is not None else {}), "mouth_phases":phases,"caption_delta_pixels":caption_pixels,"audio_peak":audio,
                "first_caption_seconds":round(first_caption,3)}

    normal=observe("normal",False)
    if [p["phase"] for p in normal["mouth_phases"]].count("open")<2:
        raise AssertionError("The authored VCTL toggles did not reopen the mouth during the spoken line.")
    skip=observe("escape",True)
    return {"quiet_baseline":quiet,"normal":normal,"escape":skip}


def run(evidence: Path):
    browser=json.loads((evidence/"browser-professor-voice.json").read_text())
    output=evidence/"game"
    output.mkdir(exist_ok=True)
    names=("tentacle.000","tentacle.001","tentacle.sou")
    with ZipFile(evidence/"adventure.zip") as bundle:
        for name in (*names,"project.json","story.json","game-goal.json"):
            (output/name).write_bytes(bundle.read(name))
    hashes={name:sha256((output/name).read_bytes()).hexdigest() for name in names}
    if not browser["passed"] or hashes != browser["linked_sha256"]:
        raise ValueError("The exact browser-linked Professor game and its native SOU are required.")
    observer = office_voice
    if "placement" in browser:
        x, y, alignment = browser["placement"]
        assert browser["mobile_export_identical"] and alignment == "left"
        # The unchanged ScummVM window shows the 320x200 game at scale two.
        left, top = 192 + 2*x, 184 + 2*y
        right_edge = 192 + 2 * browser["right_edge"] if "right_edge" in browser else None
        region = (left - 3, top - 4, left + 240, top + (68 if right_edge is not None else 36))
        def observer(path, process, pcm):
            # This fixed subtitle runs over the upper cheek, but not the
            # mouth, lower chin, or coat. Keep all three exact-color controls.
            proof = office_voice(path, process, pcm, region, skin_control=(506, 386, 518, 388), right_edge=right_edge)
            return {"fixed_caption_region": region, **proof}
    outcome=play_professor(output,evidence/"gameplay",professor=True,professor_notebook=True,
                           professor_added_route=True, bound_actor_rgb=(195,40,45),
                           bound_actor_region=(192,184,832,472),professor_office_observer=observer)
    codes=[outcome.get("uninterrupted_ending_exit_code"),outcome.get("loaded_ending_exit_code")]
    if not outcome["passed"] or codes!=[0,0]:
        raise AssertionError(f"The existing Professor endings did not both pass: {codes}")
    (evidence/"native-professor-voice.json").write_text(json.dumps({
        "passed":True,"linked_sha256":hashes,"ending_exit_codes":codes,**outcome["office_native_voice"],
    },indent=2)+"\n")


if __name__=="__main__":
    run(Path(sys.argv[1]))
