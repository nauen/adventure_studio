"""Follow the authored Lighthouse solution using only Stock ScummVM input."""
from array import array
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import threading
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageGrab

from adventure_studio.scumm_dialogue_probe import _capture, _click, _push_terminal, _walk_click
from adventure_studio.scumm_project import parse_document


def recorded_voice(voc, data):
    """Distinguish a known voiced line from music in the actual SDL mix."""
    import numpy as np

    source = np.frombuffer(voc[32:-1], "u1").astype(float)
    up = np.interp(np.arange(4*len(source))/4, np.arange(len(source)), source)
    voice = np.diff(up)
    i = max(0, int(np.argmax(abs(voice)))-4000)
    voice = voice[i:i+10000]
    capture = np.diff(np.frombuffer(data,"<i2").reshape(-1,2).mean(axis=1))
    if len(capture) < len(voice):
        return False
    size = 1 << (len(capture)+len(voice)-2).bit_length()
    product = np.fft.irfft(np.fft.rfft(capture,size)*np.conj(np.fft.rfft(voice,size)),size)
    peak = int(np.argmax(product[:len(capture)-len(voice)+1]))
    window = capture[peak:peak+len(voice)]
    return product[peak] > .60*np.linalg.norm(voice)*np.linalg.norm(window)


def play(archive, output):
    output.mkdir(parents=True, exist_ok=True)
    data = output / 'game'
    data.mkdir(exist_ok=True)
    with ZipFile(archive) as source:
        for name in ('tentacle.000', 'tentacle.001', 'project.json'):
            (data / name).write_bytes(source.read(name))
        for name in ('monster.sou','tentacle.sou'):
            if name in source.namelist():
                (data / name).write_bytes(source.read(name))
    model = parse_document((data / 'project.json').read_text())
    assert model.ego_costume == 'MaraVoss'
    room_data = {room.name: room for room in model.rooms}

    def frame(label):
        _capture(output, label)
        return Image.open(output / f'scummvm-{label}.png').convert('RGB')

    def at(x, y):
        return 192+2*x, 184+2*y

    def close(a, b):
        return max(abs(x-y) for x,y in zip(a,b)) <= 9

    def room_rgb(room,x,y):
        return room.palette[room.pixels[y*room.geometry.room_width+x]]

    sites = {}
    for name, room in room_data.items():
        others = [other for other in room_data.values() if other.name != name]
        sites[name] = [(x,y) for x in range(10,310,7) for y in range(17,78,6)
                       if all(not close(room_rgb(room,x,y),room_rgb(other,x,y)) for other in others)]
        assert len(sites[name])>25, name

    def room_is(im,name):
        points=sites[name]
        return sum(close(im.getpixel(at(x,y)),room_rgb(room_data[name],x,y))
                   for x,y in points) >= .78*len(points)

    def undamaged_strips(im,name):
        room=room_data[name]
        # Exclude bottom-of-screen hotspots, actors and cursor. A whole
        # standing room was visually torn by just a few vertical SMAP strips;
        # a room-identification percentage alone would accept that export.
        bad=[]
        for left in range(0,320,8):
            points=[(x,y) for x in range(left,left+8,2) for y in range(18,51,3)]
            if sum(close(im.getpixel(at(x,y)),room_rgb(room,x,y)) for x,y in points) < .75*len(points):
                bad.append(left)
        assert not bad, f"{name}: beschädigte Bildstreifen bei X={bad}"

    def passage(label,source,target,position):
        print(f"Native passage {source} -> {target}",flush=True)
        for attempt in range(2):
            _walk_click(*position)
            end=time.monotonic()+9
            while time.monotonic()<end:
                im=frame(label)
                if room_is(im,target):
                    time.sleep(2.4)
                    if room_is(frame(label),target):
                        return
                time.sleep(.28)
            if not room_is(frame(label),source):
                break
        await_frame(label,lambda im:room_is(im,target))

    def different(a,b,region):
        return sum(1 for c in ImageChops.difference(a.crop(region),b.crop(region)).getdata() if max(c)>15)

    def exact_crop(before, after, bounds):
        return before.crop(bounds).tobytes()==after.crop(bounds).tobytes()

    def clip(label, bounds, count=9):
        """Keep a small animated record of actual consecutive native images."""
        seen=[]
        for i in range(count):
            shot=frame(label+"-phase")
            seen.append(shot.crop(bounds))
            time.sleep(.075+(i%3)*.033)
        seen[0].save(output/(label+".gif"),save_all=True,append_images=seen[1:],
                     duration=145,loop=0,disposal=2)
        return seen

    def moving_color_count(clips,point):
        return len({im.getpixel(point) for im in clips})

    def await_frame(label, predicate, seconds=24):
        until=time.monotonic()+seconds
        while time.monotonic()<until:
            assert process.poll() is None, (label, process.poll())
            im=frame(label)
            if predicate(im):
                return im
            time.sleep(.28)
        raise AssertionError(f'Native milestone absent: {label}')

    def click(xy, delay=.28):
        _click(*xy);time.sleep(delay)

    def talk():
        click((330,560)); click(at(211,109))

    def use(*coords):
        click((408,506))
        for xy in coords: click(xy)

    inv=(536,505,830,580)
    has_card = any(h.id=="SignalCard" for r in model.rooms for h in r.hotspots)
    shift=80 if has_card else 0
    key_pos=(552+shift,520)
    wire_pos=(632+shift,520)
    fuse_pos=(712+shift,520)
    second_slot=(617+shift,505,654+shift,537)
    third_slot=(697+shift,505,734+shift,537)
    workshop_model=room_data['Workshop']
    choices = [h for h in room_data['Harbor'].hotspots if h.id.startswith('AnswerHarborMaster')]
    assert len(choices)==3
    brake=next(h for h in room_data['MachineRoom'].hotspots if h.id=='StormBrake')
    signal=next(h for h in room_data['LanternRoom'].hotspots if h.id=='SignalLever')
    chart=next(h for h in room_data['Harbor'].hotspots if h.id=='ChannelChart')
    ferry=next(h for h in room_data['Harbor'].hotspots if h.id=='FerryLookout')
    note=next(h for h in room_data['Harbor'].hotspots if h.id=='HarborNote')

    actress=next(a for a in model.actors if a.id=='SpeakerHarborMaster')
    costume=next(c for c in model.costumes if c.name==actress.costume)
    fenna_frames={f.id:f for f in costume.frames}
    # The playtest correction intentionally changes the authored COST size and
    # native walkbox scale. Compare the effective visible frame, not the
    # unscaled asset. Allow the engine's one-pixel integer COST scaling step.
    fenna_scale=next(b.scale for b in room_data['Harbor'].walkboxes
                     if min(x for x,y in b.corners)<=actress.x<=max(x for x,y in b.corners)
                     and min(y for x,y in b.corners)<=actress.y<=max(y for x,y in b.corners))
    def fenna_pose(im,name,against='W0'):
        desired, plain=fenna_frames[name],fenna_frames[against]
        samples=[]
        for i,col in enumerate(desired.pixels):
            if not col:
                continue
            rgb=costume.palette[costume.palette_first+col]
            other=plain.pixels[i]
            if other and close(rgb,costume.palette[costume.palette_first+other]):
                continue
            x=actress.x+round((desired.offset_x+i%desired.width)*fenna_scale/255)
            y=actress.y+round((desired.offset_y+i//desired.width)*fenna_scale/255)
            samples.append((x,y,rgb))
        assert len(samples)>10,name
        if fenna_scale==255:
            return sum(close(im.getpixel(at(x,y)),rgb) for x,y,rgb in samples)>=len(samples)*.65
        return sum(any(close(im.getpixel(at(x+dx,y+dy)),rgb)
                       for dx,dy in ((0,0),(-1,0),(1,0),(0,-1),(0,1)))
                   for x,y,rgb in samples)>=len(samples)*.65

    def capture_gesture(label, name, action, seconds, against='W0'):
        """Observe the actual short gesture independently of input helper sleeps."""
        stop = threading.Event()
        found = threading.Event()
        matched = []
        errors = []
        seen = []
        actor = at(actress.x, actress.y)
        def trace():
            try:
                until = time.monotonic() + seconds
                while not stop.is_set() and time.monotonic() < until:
                    im = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
                    if fenna_pose(im,name,against):
                        matched.append(im)
                        found.set()
                        return
                    crop = im.crop((actor[0]-45,actor[1]-95,actor[0]+45,actor[1]+13))
                    if not seen or crop.tobytes() != seen[-1].tobytes():
                        seen.append(crop)
                    stop.wait(.025)
            except BaseException as error:
                errors.append(error)
                found.set()
        worker = threading.Thread(target=trace,daemon=True)
        worker.start()
        try:
            action()
            found.wait(seconds)
        finally:
            stop.set()
            worker.join(timeout=3)
        assert not errors, errors
        if not matched:
            if seen:
                seen[0].save(output/(label+"-actual-trace.gif"),save_all=True,
                             append_images=seen[1:],duration=55,loop=0,disposal=2)
            frame(label)
            raise AssertionError(f'Native milestone absent: {label}')
        matched[0].save(output/f'scummvm-{label}.png')
        print(f"Captured actual native gesture: {name}",flush=True)
        return matched[0]

    def text_bands(before, after, *, limit=313):
        # The fixed subtitle area is above the actors. Count newly drawn
        # pale glyph rows, not scenery or the inventory's changed pixels.
        active = []
        for y in range(218,limit):
            bright = 0
            for x in range(192,832):
                r,g,b = after.getpixel((x,y))
                old = before.getpixel((x,y))
                if r > 167 and g > 137 and b > 110 and max(abs(c-d) for c,d in zip((r,g,b),old)) > 25:
                    bright += 1
            if bright >= 14:
                active.append(y)
        return sum(y-1 not in active and y+1 in active for y in active)

    def look(obj):
        click((335,534))
        click(at(obj.x+8,obj.y+8))

    def pull(obj):
        click((416,562))
        click(at(obj.x+8,obj.y+8))

    def still_running():
        assert process.poll() is None, "A single or wrong signal ended the game"


    def object_matches(im, room, obj, state, *, changed=False, scroll=0):
        bitmap=obj.image_state(state).pixels
        indices=range(len(bitmap))
        if changed:
            before=obj.image_state(3-state).pixels
            indices=[i for i in indices if before[i]!=bitmap[i]]
        samples=[close(im.getpixel(at(obj.x+i%obj.width-scroll,obj.y+i//obj.width)),room.palette[bitmap[i]])
                 for i in indices]
        return bool(samples) and sum(samples) >= len(samples)*.67
    def scroll_position(im,room):
        # The upper cabin painting is unaffected by cursor, actor and objects.
        points=[(x,y) for x in range(13,307,23) for y in (22,36,49)]
        actual=[im.getpixel(at(x,y)) for x,y in points]
        best=max(range(room.geometry.room_width-319),key=lambda off:sum(
            close(pixel,room_rgb(room,x+off,y)) for pixel,(x,y) in zip(actual,points)))
        assert sum(close(pixel,room_rgb(room,x+best,y)) for pixel,(x,y) in zip(actual,points))>=.70*len(points)
        return best

    fusebox=next(h for h in workshop_model.hotspots if h.id=='DoorLocalRestorePower')

    def box_matches(im, state, *, different_only=False):
        bitmap=fusebox.image_state(state).pixels
        correct=0
        candidates = tuple(i for i, pixel in enumerate(bitmap) if not different_only
                           or pixel != fusebox.image_state(3-state).pixels[i])
        for i in candidates:
            col=bitmap[i]
            x,y=i%fusebox.width,i//fusebox.width
            left,top=at(fusebox.x+x,fusebox.y+y)
            if close(im.getpixel((left+1,top+1)),workshop_model.palette[col]):
                correct+=1
        return bool(candidates) and correct >= len(candidates)*.70
    pcm=output/'scummvm-audio.pcm'
    audio_env={**os.environ,"SDL_AUDIODRIVER":"disk","SDL_DISKAUDIOFILE":str(pcm.resolve())}
    muted=os.environ.get("LH_MUTE")== "1"
    with (output/'scummvm.log').open('w') as log:
        command=['scummvm','--subtitles','--no-aspect-ratio','--scale-factor=2',
                 '--config='+str(output.resolve()/'scummvm.ini'), '--path='+str(data.resolve())]
        if muted:
            command.extend(("--music-volume=0","--sfx-volume=0","--speech-volume=0"))
        if renderer:=os.environ.get("LH_SCUMM_RENDERER"):
            command.append('--gfx-mode='+renderer)
        process=subprocess.Popen([*command,'tentacle'],stdout=log,stderr=subprocess.STDOUT,env=audio_env)
        try:
            harbor=await_frame('01-harbor',lambda im:room_is(im,'Harbor'),40)
            time.sleep(2)
            harbor=frame('01-harbor')
            hero=next(c for c in model.costumes if c.name==model.ego_costume)
            if any(f.id=="EContactA" for f in hero.frames):
                # Representative actual walking: its source poses are not
                # sufficient evidence until the stock interpreter draws them.
                _walk_click(*at(150,129))
                steps=clip("Bewegung-Mara",(*at(45,76),*at(174,142)))
                boots=[im.crop((0,2*(120-76),im.width,im.height)) for im in steps]
                assert len({im.tobytes() for im in boots})>=3,"Mara's native walk did not move"
                _walk_click(*at(65,122));time.sleep(2)
                harbor=frame('01-harbor')
            if 'BoatCabin' in room_data:
                entry=next(h for h in room_data['Harbor'].hotspots if h.id=='DoorRouteEnterBoatCabin')
                passage('01-boat-cabin','Harbor','BoatCabin',at(entry.x+8,entry.y+8))
                cabin=frame('01-boat-cabin')
                undamaged_strips(cabin,'BoatCabin')
                if any(a.room=='BoatCabin' and a.id=='BoatCabinWache' for a in model.sound_assets):
                    # Wait beyond the exact original VOC's 11.9 seconds,
                    # then sample another playback span without user input.
                    time.sleep(13)
                    boat_late_start=pcm.stat().st_size
                    time.sleep(13)
                    boat_late_end=pcm.stat().st_size
                telescope=next(h for h in room_data['BoatCabin'].hotspots if h.id=='OldTelescope')
                look(telescope)
                await_frame('01-boat-telescope',lambda im:text_bands(cabin,im)>=1)
                time.sleep(4)
                if has_card:
                    boat=room_data['BoatCabin']
                    drawer=next(h for h in boat.hotspots if h.id=='ChartDrawer')
                    signal_card=next(h for h in boat.hotspots if h.id=='SignalCard')
                    _walk_click(*at(295,129))
                    def drawer_visible(im):
                        off=scroll_position(im,boat)
                        return 20 <= drawer.x-off and drawer.x+drawer.width-off <= 300
                    shut=await_frame('01-closed-drawer',drawer_visible)
                    time.sleep(2.4)
                    shut=frame('01-closed-drawer')
                    scroll=scroll_position(shut,boat)
                    assert object_matches(shut,boat,drawer,1,scroll=scroll)
                    assert not object_matches(shut,boat,signal_card,1,scroll=scroll), "Hidden note already shows"
                    click((220,534))
                    click(at(drawer.x+8-scroll,drawer.y+16))
                    # The card is gated on drawer state 2. Wait for its actual
                    # painted pixels before moving Mara: the newly scaled figure
                    # covers part of the drawer exactly while doing the action.
                    card_pixels=signal_card.image_state(1).pixels
                    opaque=[i for i,v in enumerate(card_pixels) if v!=signal_card.object_background_key]
                    def card_appeared(im):
                        off=scroll_position(im,boat)
                        return drawer_visible(im) and sum(
                            close(im.getpixel(at(signal_card.x+i%signal_card.width-off,signal_card.y+i//signal_card.width)),
                                  boat.palette[card_pixels[i]]) for i in opaque) >= .67*len(opaque)
                    revealed=await_frame('01-drawer-card-appeared',card_appeared)
                    assert different(shut,revealed,inv)<40
                    # A normal walking action clears the actor from the drawer
                    # without changing its state; retain the full old threshold
                    # on the opened graphic rather than lowering it for occlusion.
                    off=scroll_position(revealed,boat)
                    _walk_click(*at(drawer.x-44-off,132))
                    def opened_drawer(im):
                        off=scroll_position(im,boat)
                        return drawer_visible(im) and object_matches(im,boat,drawer,2,scroll=off,changed=True) and card_appeared(im)
                    opened=await_frame('01-open-drawer',opened_drawer)
                    scroll=scroll_position(opened,boat)
                    assert different(shut,opened,inv)<40
                    click((328,506)); click(at(signal_card.x+12-scroll,signal_card.y+8))
                    acquired=await_frame('01-signal-card-picked-up',lambda im:different(opened,im,inv)>65)
                    time.sleep(5)
                    # Pan back to the actual return door before leaving.
                    _walk_click(*at(10,130))
                    await_frame('01-cabin-scroll-back',lambda im:room_is(im,'BoatCabin'),20)
                    time.sleep(2)
                back=next(h for h in room_data['BoatCabin'].hotspots if h.id=='BackRouteEnterBoatCabin')
                passage('01-boat-return','BoatCabin','Harbor',at(back.x+8,back.y+8))
                harbor=frame('01-harbor')
            undamaged_strips(harbor,'Harbor')
            assert different(harbor,Image.new('RGB',harbor.size,(0,0,0)),(192,184,832,450))>30000
            waves=clip("Bewegung-Brandung",(*at(80,85),*at(187,112)))
            model_harbor=room_data['Harbor']
            bank=next(c for c in model_harbor.palette_cycles if c.name=='Brandung')
            water=[(x,y) for x in range(80,187) for y in range(85,112)
                   if bank.first<=model_harbor.pixels[y*model_harbor.geometry.room_width+x]<=bank.last]
            assert len(water)>28
            wave_motion=sum(moving_color_count(waves,(2*(x-80),2*(y-85)))>2 for x,y in water)
            assert wave_motion>=int(len(water)*.7), f"Brandung blieb stehen: {wave_motion}/{len(water)}"
            # The original one-shot score and finite surf foley both finish
            # before this window. Stay idle to hear the repeating music alone.
            time.sleep(19)
            late_music_start=pcm.stat().st_size
            time.sleep(15)
            late_music_end=pcm.stat().st_size
            look(note)
            await_frame('01-ganzer-faehrzettel',lambda im:text_bands(harbor,im)>=2)
            time.sleep(4)
            look(ferry)
            await_frame('01a-faehre-am-riff',lambda im:different(harbor,im,(210,225,805,378))>50000
                        and not room_is(im,'Harbor'),22)
            await_frame('01b-zurueck-von-der-klippe',lambda im:room_is(im,'Harbor'),20)
            time.sleep(2.4)
            look(chart)
            await_frame('01c-hafenkarte',lambda im:different(harbor,im,(330,230,690,400))>28000,25)
            time.sleep(6)
            await_frame('01d-hafenkarte-gelesen',lambda im:room_is(im,'Harbor'),20)
            time.sleep(2.4)
            fenna_before=pcm.stat().st_size
            capture_gesture('02a-fenna-haelt-den-zettel','note1',talk,34)
            displayed=await_frame('02-fennas-fragen',lambda im:all(
                object_matches(im,room_data['Harbor'],h,1) for h in choices),46)
            if choices[2].talk_rewards:
                # The hint is a real choice, not an automatic gift. The
                # inventory must remain unchanged before and after the
                # hint; the same answer menu returns without the key.
                assert different(harbor,displayed,inv)<40, "Key granted before the selected answer"
                _walk_click(*at(choices[0].x+180,choices[0].y+10))
                hint=await_frame('02-hinweis-ohne-schluessel',lambda im:not all(
                    object_matches(im,room_data['Harbor'],h,1) for h in choices),15)
                assert different(harbor,hint,inv)<40, "Hint gave away the key"
                displayed=await_frame('02-hinweis-zurueck-zur-entscheidung',lambda im:all(
                    object_matches(im,room_data['Harbor'],h,1) for h in choices),40)
                assert different(harbor,displayed,inv)<40, "Returning to the choice granted the key"
            answer=choices[2]
            # Do not select Talk To again: the entire answer row is its target.
            key_handoff=capture_gesture('02b-fenna-reicht-den-schluessel','Ekey2',
                                        lambda:_walk_click(*at(answer.x+180,answer.y+10)),45,against='Pose0')
            if model.classic_action_labels:
                # The exact prior accepted screenshot contains 237 native
                # foreground pixels spelling "Walk to Antwort 3". The
                # pointer may now be on empty playfield; a short neutral
                # "Geh zu" is fine, but an internal row name must not remain.
                ink = (246,218,180)
                sentence = [key_handoff.getpixel(at(x,y)) for x in range(80,240)
                            if x < 130 or x >= 190 for y in range(145,155)]
                assert sum(close(pixel,ink) for pixel in sentence) < 10, "Internal dialogue answer shown as a game command"
            # Check Mara's actual lower-leg/foot silhouette in registered
            # room coordinates. The enlarged Fenna handoff extends into the
            # old broad rectangle, while the menu covers the upper landmarks.
            speaker=next(h for h in room_data['Harbor'].hotspots if h.id=='HarborMaster')
            ox,oy=speaker.image_walk_offset(1)
            px,py=speaker.x+ox,speaker.y+oy
            quay=room_data['Harbor']
            static_rows=[(x,y) for x in range(13,307,19) for y in (78,90,103)]
            animated={i for cycle in quay.palette_cycles for i in range(cycle.first,cycle.last+1)}
            def mara_feet(im):
                actual=[im.getpixel(at(x,y)) for x,y in static_rows]
                def landmarks(off):
                    stable=[(p,quay.pixels[y*quay.geometry.room_width+x+off])
                            for p,(x,y) in zip(actual,static_rows)
                            if quay.pixels[y*quay.geometry.room_width+x+off] not in animated]
                    return sum(close(p,quay.palette[i]) for p,i in stable),len(stable)
                off=max(range(0,quay.geometry.room_width-319,8),
                        key=lambda candidate:landmarks(candidate)[0]/max(1,landmarks(candidate)[1]))
                count,total=landmarks(off)
                assert count>=.70*total and total>20,'Cannot register quay landmarks'
                # The actual foot pixels extend left of the sprite's nominal
                # anchor; stop before Fenna's adjacent costume even at handoff.
                region=[(x,y) for x in range(px-18,px+4) for y in range(py-8,py+2)]
                feet={(x,y) for x,y in region if not close(im.getpixel(at(x-off,y)),room_rgb(quay,x,y))}
                assert len(feet)>=40 and max(y for x,y in feet) in (py-1,py,py+1), (
                    'Mara foot silhouette missing at authored approach',len(feet))
                return feet
            before_feet,after_feet=mara_feet(displayed),mara_feet(key_handoff)
            assert before_feet==after_feet, "Selecting a dialogue answer also moved Mara"
            await_frame('02-fenna',lambda im:different(harbor,im,inv)>70,30)
            time.sleep(4)
            fenna_after=pcm.stat().st_size
            use(key_pos,at(248,108))
            harbor_model=room_data['Harbor']
            door=next(h for h in harbor_model.hotspots if h.id=='Door')
            # Mara stands in the opening, so look just at the exposed jamb.
            opened=door.image_state(2).pixels
            if door.authored_image_bounds:
                time.sleep(5)
                _walk_click(*at(190,130))
                time.sleep(2)
                await_frame('02c-werkstatt-offen',lambda im:object_matches(im,harbor_model,door,2,changed=True))
            else:
                await_frame('02c-werkstatt-offen',lambda im:sum(
                    close(im.getpixel(at(door.x+x,door.y+y)),harbor_model.palette[opened[y*door.width+x]])
                    for x in (13,14,15) for y in range(3,14))>=20)
            time.sleep(2.5)
            _walk_click(*at(248,108))
            workshop=await_frame('03-workshop',lambda im:room_is(im,'Workshop'))
            time.sleep(2)
            workshop_clear=frame('03-workshop')
            undamaged_strips(workshop_clear,'Workshop')
            card = next((h for h in workshop_model.hotspots
                         if h.id == "MaintenanceCard" and h.use_miss_text), None)
            if card is not None:
                # The key remains carried; the decorative card has no valid
                # combination. A saved custom response must still run.
                before=frame('dienstkarte-vorher')
                use(key_pos,at(card.x+card.width//2, card.y+card.height//2))
                subprocess.run(["xdotool","mousemove","205","196"],check=True)
                await_frame('03-dienstkarte-falsches-werkzeug',lambda im:text_bands(before,im)>=1
                            and different(before,im,inv)<40)
                await_frame('03-dienstkarte-feedback-finished',lambda im:text_bands(workshop_clear,im)==0)
            for label,obj_id in [('wire','Wire'),('fuse','BrokenFuse')]:
                item=next(h for h in workshop_model.hotspots if h.id==obj_id)
                before=frame(label+'-before')
                click((328,506)); click(at(item.x+item.width//2,item.y+item.height//2))
                await_frame(label,lambda im:different(before,im,inv)>65
                            and text_bands(workshop_clear,im)>=1)
                # The actual failure evidence shows the pickup subtitle still
                # filling three glyph bands when the next Use clicks began.
                # Wait until native feedback has finished, not a guessed delay.
                await_frame(label+'-feedback-finished',lambda im:text_bands(workshop_clear,im)==0)
            before=frame('recipe-before')
            click((408,506)); click(key_pos)
            subprocess.run(["xdotool","mousemove",str(fuse_pos[0]),str(fuse_pos[1])],check=True)
            time.sleep(.28)
            frame('04-key-selected-before-fuse')
            click(fuse_pos)  # key is not a substitute for copper wire
            subprocess.run(["xdotool","mousemove","205","196"],check=True)
            await_frame('04-falsches-werkzeug',lambda im:text_bands(workshop_clear,im)>=1
                        and different(before,im,inv)<40)
            await_frame('04-wrong-tool-feedback-finished',lambda im:text_bands(workshop_clear,im)==0)
            before=frame('recipe-before')
            assert box_matches(before,1), "Closed fuse box initially expected"
            use(wire_pos,fuse_pos)
            await_frame('04-fuse-repaired',lambda im:different(before,im,second_slot)>65
                        and different(before,im,third_slot)>95)
            # Combining displays a full authored line while Ego is busy.
            # Do not let this line turn the next native Use into a dismissal.
            time.sleep(8)
            carried = frame('power-before')
            use(wire_pos,at(32,108))
            await_frame('05-fuse-consumed', lambda im: different(carried,im,second_slot)>100)
            # After installing it, Ego and the pointing cursor cover part of
            # the LED. Walk back and observe only changed box pixels.
            time.sleep(3)
            _walk_click(*at(77,124))
            subprocess.run(['xdotool','mousemove','205','196'],check=True)
            await_frame('05-power',lambda im:box_matches(im,2,different_only=True))
            passage('06-machine','Workshop','MachineRoom',at(288,108))
            undamaged_strips(frame('06-machine'),'MachineRoom')
            passage('07-lantern','MachineRoom','LanternRoom',at(288,108))
            lantern=frame('07-lantern')
            undamaged_strips(lantern,'LanternRoom')
            if has_card:
                click((335,534)); click((552,520))
                await_frame('07-portable-signal-card',lambda im:text_bands(lantern,im)>=1)
                time.sleep(6)
                lantern=frame('07-lantern-after-card')
            _push_terminal(*at(232,108))
            time.sleep(4)
            # Powered, but not safe to light until the brake is released.
            blocked=frame('07-brake-blocked')
            assert different(lantern,blocked,(514,314,542,340))<40
            time.sleep(3)
            passage('return-to-brake','LanternRoom','MachineRoom',at(128,108))
            rotor_bounds=(*at(40,70),*at(73,98))
            locked=frame('07-drehwerk-steht')
            time.sleep(.38)
            assert exact_crop(locked, frame('07-drehwerk-steht'), rotor_bounds)
            # Release the red brake with the normal Pull verb. The new
            # arrival is the painted doorway at x285, rather than the old x240;
            # a fixed three-second wait can interrupt the longer auto-approach.
            pull(brake)
            # Its authored notice is at y18, above the larger actor and moving
            # rotor. Wait for the actual interaction's feedback and its end,
            # then clear the actor and retain the complete open-state witness.
            await_frame('07-brake-action-feedback',
                        lambda im:text_bands(locked,im,limit=270)>=1,30)
            await_frame('07-brake-action-finished',
                        lambda im:text_bands(locked,im,limit=270)==0,30)
            _walk_click(*at(111,128))
            subprocess.run(['xdotool','mousemove','205','196'],check=True)
            await_frame('07-brake-released',lambda im:object_matches(im,room_data['MachineRoom'],brake,2,changed=True))
            spins=clip("Bewegung-Drehwerk",(*at(27,58),*at(88,117)))
            dynamic_patches=sum(different(spins[0],phase,(25,25,97,96))>175 for phase in spins[1:])
            assert dynamic_patches>=4, f"Drehwerk laeuft nicht sichtbar: {dynamic_patches}"
            passage('07-lantern-ready','MachineRoom','LanternRoom',at(288,108))
            lantern=frame('07-lantern-ready')
            _push_terminal(*at(232,108))
            await_frame('08-light',lambda im:different(lantern,im,(512,312,544,344))>85)
            time.sleep(4)
            # A brief signal alone should not be enough, even with working light.
            _push_terminal(*at(signal.x+8,signal.y+8))
            time.sleep(8)
            still_running()
            _walk_click(*at(295,132))
            time.sleep(2.5)
            parked=frame('09a-kurzes-signal-abgewiesen')
            assert room_is(parked,'LanternRoom')
            assert object_matches(parked,room_data['LanternRoom'],signal,1,changed=True)
            pull(signal)
            await_frame('09b-lichtblitz',lambda im:different(parked,im,(540,210,829,324))>4800,22)
            time.sleep(3)
            _walk_click(*at(295,132))
            time.sleep(2.5)
            await_frame('09c-langes-signal',lambda im:object_matches(
                im,room_data['LanternRoom'],signal,2,changed=True),22)
            still_running()
            _push_terminal(*at(signal.x+8,signal.y+8))
            await_frame('10-final-shot',lambda im:different(parked,im,(210,225,805,378))>52000
                        and not room_is(im,'LanternRoom'),40)
            finale_before=pcm.stat().st_size
            finale = await_frame('11-fenna-atmet-auf',lambda im:room_is(im,'Harbor')
                        and fenna_pose(im,'release2'),30)
            if model.classic_action_labels:
                # This part of the full-screen quay has no matching pale
                # pixels in its original painting. The native sentence slot
                # must stay hidden even when mouseWatch updates on return.
                sentence = [finale.getpixel(at(x,y)) for x in range(80,240) for y in range(145,155)]
                assert sum(close(pixel,(246,218,180)) for pixel in sentence) < 10, "Command caption painted over the finale"
            assert process.wait(timeout=45)==0
        except BaseException:
            if process.poll() is None:
                frame('failure')
            print((output/'scummvm.log').read_text(errors='replace')[-3500:],flush=True)
            raise
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=6)
    def audible(f, begin, end):
        f.seek(begin)
        sample=array('h')
        sample.frombytes(f.read(end-begin))
        return len(sample)>4096 and sum(abs(s)>512 for s in sample)>1024

    with pcm.open('rb') as f:
        end=pcm.stat().st_size
        if muted:
            assert not audible(f,0,min(end,1500000)), "The silent replay was not silent"
        else:
            # Check every half-second, not just for some non-silent samples:
            # a theme that stops and restarts many seconds later must fail.
            for start in range(late_music_start, late_music_end - 88200, 88200):
                assert audible(f,start,start+88200), "The music fell silent while waiting on the quay"
            if any(a.room=='BoatCabin' and a.id=='BoatCabinWache' for a in model.sound_assets):
                for start in range(boat_late_start,boat_late_end-88200,88200):
                    assert audible(f,start,start+88200), "The music fell silent while waiting aboard the harbor boat"
                f.seek(boat_late_start)
                cabin_mix=f.read(boat_late_end-boat_late_start)
                voc=next(a.voc for a in model.sound_assets if a.room=='BoatCabin' and a.id=='BoatCabinWache')
                assert recorded_voice(voc,cabin_mix), "The assigned original room track is not heard aboard the harbor boat"
                # The two original tracks have the same tune at different
                # native levels. Compare sustained levels as well as a
                # waveform match: the cabin must not retain the louder quay
                # track, and the quay must recover its own level on return.
                import numpy as np
                f.seek(late_music_start)
                quay_mix=f.read(late_music_end-late_music_start)
                quay_voc=next(a.voc for a in model.sound_assets if a.id=='HarborWache')
                def pcm_level(data):
                    return float(np.std(np.frombuffer(data,"<i2").astype(float)))
                expected_ratio=float(np.std(np.frombuffer(voc[32:-1],"u1"))/np.std(np.frombuffer(quay_voc[32:-1],"u1")))
                actual_ratio=pcm_level(cabin_mix)/pcm_level(quay_mix)
                assert abs(actual_ratio-expected_ratio)<.18, f"Room track did not change cleanly on cabin entry/return: {actual_ratio:.3f}, expected {expected_ratio:.3f}"
            f.seek(fenna_before)
            exchange=f.read(fenna_after-fenna_before)
            for line in ("Tobias ist an Bord.", "Nimm Vaters Schluessel."):
                cue=next(cue for cue in model.dialogue_voice_cues if cue.source_text==line)
                voc=next(sound.voc for sound in model.sound_assets if sound.id==cue.sound_id)
                assert recorded_voice(voc,exchange), f"Fenna is not heard saying: {line}"
            f.seek(finale_before)
            farewell=f.read()
            speech=next(step for sequence in model.interaction_sequences for step in sequence.steps
                        if getattr(step,"text","")=="Du wolltest mit dem Tee warten.")
            voc=next(sound.voc for sound in model.sound_assets if sound.id==speech.sound_id)
            assert recorded_voice(voc,farewell), "Mara's reply is not heard at the end"
            assert audible(f,0,min(end,1500000)), "No native sound in the opening"
            assert audible(f,max(0,end-1400000),end), "No native sound in the finale"
    pcm.unlink()
    (output/'completed.json').write_text(json.dumps({'passed':True,'ending':'ferry answers',
        'classic_direct_dialogue_choice':True,'music_after_wait':not muted,'german_voices_heard':not muted,'tested_locked_brake':True,'tested_wrong_signal':True,
        'animated_surf_pixels':wave_motion,'moving_rotor_frames':dynamic_patches,
        'opening_and_finale_audible':not muted,'muted':muted,
        'fenna_note_handoff_and_reaction':True,
        'continuous_cabin_ambience_and_return':not muted and any(a.room=='BoatCabin' and a.id=='BoatCabinWache' for a in model.sound_assets),
        'original_directional_hero':any(f.id=='EContactA' for f in hero.frames),
        'portable_signal_clue':has_card,'engine':'stock ScummVM'}))


if __name__=='__main__':
    play(Path(sys.argv[1]),Path(sys.argv[2]))



