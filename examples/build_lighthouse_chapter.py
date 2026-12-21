"""Build the authored Lighthouse chapter, distinct from the engineering fixture."""
from dataclasses import replace
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from PIL import Image

from adventure_studio.scumm_project import canonical_json, export_document, parse_document
from adventure_studio.scumm_room_notice import ROOM_NOTICE_KIND
from adventure_studio.scumm_speech_placement import SpeechPlacement
from adventure_studio.studio_actors import (
    add_actor, add_costume_frame, create_costume, costume_layout_context, move_actor, set_actor_costume, set_costume_animation,
    set_costume_layout, set_actor_initial_animation,
    set_ego_costume,
)
from adventure_studio.studio_indexed_object_review import apply_indexed_object, review_indexed_object
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_indexed_room_background import apply_indexed_background, prepare_indexed_background
from examples.build_lighthouse import EXAMPLE, author_project as author_reference
from adventure_studio.studio_raw_pcm_sound import apply_raw_room_sound, preview_raw_room_sound
from adventure_studio.studio_screen_overlay import SCREEN_OVERLAY_KIND
from adventure_studio.studio_sequences import (
    THOUGHT_KIND, append_selected_sequence_step, append_sequence_step, author_room_camera_plan, author_exit_position, author_room_walkbox, edit_room_cue_action,
    dialogue_animation_lines, edit_dialogue_animation,
    import_object_state_image, save_room_cue,
    sequence_playfield_context, sequence_scene_input_context, set_sequence_condition,
    set_sequence_playfield, set_sequence_scene_input,
)
from examples.lighthouse_chapter.art import character, object_image
from examples.lighthouse_chapter.score import RATE, foley, score
from examples.lighthouse_chapter.rescue import chart, signal_flash
from examples.lighthouse_chapter.motion import (
    SURF_COLORS, SURF_CYCLE, SURF_FIRST, extended_lever, flywheel, native_brush_rows, optic, surf_indices,
)
from adventure_studio.studio_room_palette_cycles import author_palette_cycle
from adventure_studio.scumm_frame_wait import FRAME_WAIT_KIND
from adventure_studio.scumm_cue_condition import BRANCH_CUE_KIND, CONTINUE_CUE_KIND
from adventure_studio.scumm_queued_game_actions import AUTHORED_PLAYER_COMMAND_KIND
from examples.lighthouse_chapter.acting import fenna
from examples.lighthouse_chapter.dialogue import answer_image
from examples.lighthouse_chapter.voices import author_voices


def chapter_story():
    document = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    story = document["story"]
    story["chapters"][0]["synopsis"] = "Die letzte Faehre treibt vor den Klippen. Mara Voss kehrt an den Ort zurueck, den sie seit Jahren meidet."
    story["characters"][0].update(name="Fenna", description="Hafenmeisterin und Maras aelteste Komplizin; kennt den Sturm besser als Mara.")
    story["dialogues"][0]["answer_list"] = True
    story["dialogue_nodes"][0].update(
        text="Da. Sie haelt auf Weiss zu.",
        next_node_id="FennaStakes")
    def line(id, text, next_id=None, facing="W"):
        return {"id": id, "dialogue_id": "HarborTalk", "speaker_id": "HarborMaster",
                "text": text, "next_node_id": next_id, "face_direction": facing}
    story["dialogue_nodes"].extend([
        line("FennaStakes", "Tobias ist an Bord.", "FennaPromise"),
        line("FennaPromise", "Ich hab ihm Licht versprochen.", "FennaPlan"),
        line("FennaPlan", "Bei Weiss liegt das Riff. Rot ist frei.", "FennaChart"),
        line("FennaChart", "Die Karte haengt am Kai."),
        line("Fog", "Das Horn ist jetzt ein Denkmal.", "FogSignal"),
        line("FogSignal", "Sie kennt noch Vaters Lichtzeichen.", "Work"),
        line("Father", "Sein Oelzeug haengt noch da.", "Work"),
        line("Work", "Der Sicherungskasten spuckt Funken.", "Key"),
        line("Key", "Nimm Vaters Schluessel.",facing="E"),
    ])
    story["dialogue_choices"] = [
        {"id":"AskFog","node_id":"FennaChart","text":"Warum hoert man kein Nebelhorn?","next_node_id":"Fog"},
        {"id":"AskFather","node_id":"FennaChart","text":"Hat jemand Vaters Sachen abgeholt?","next_node_id":"Father"},
        {"id":"AskKey","node_id":"FennaChart","text":"Gib mir Vaters Schluessel. Ich bringe das Leuchtfeuer wieder in Gang, bevor die Faehre das Riff erreicht.","next_node_id":"Key"},
    ]
    item_text = {
        "WorkshopKey": ("Schluessel", "Vaters Schluessel passt zur Werkstatt."),
        "RepairedFuse": ("Neue Sicherung", "Die Sicherung hat wieder einen Draht."),
        "HarborNote": ("Faehrenzettel", "Tobias: Bitte weck mich nicht, wenn du frueh rausmusst. Ich fahr heute mit der letzten Faehre."),
        "BrokenFuse": ("Alte Sicherung", "Das Glas ist heil. Der Draht sieht aus wie die letzte Seite von Vaters Steuererklaerung."),
        "Wire": ("Kupferspule", "Ein Stueck davon passt genau zwischen die Kontakte. Vater hat sogar die Laenge markiert."),
        "LampCover": ("Blinde Linse", "Im Glas ist nur mein eigenes Gesicht. Ein ganz schlechter Ersatz fuer ein Leuchtfeuer."),
        "LightSwitch": ("Messinghebel", "Unter dem Hebel sind zwei Kontrollfenster: ein Blitz und ein Zahnrad."),
    }
    for item in story["items"]:
        if item["id"] in item_text:
            item["name"],item["description"]=item_text[item["id"]]
    story["recipes"][0]["title"]="Haelt. In Vaters Kiste waere das schon eine Werksgarantie."
    for puzzle in story["puzzles"]:
        if puzzle["id"]=="EnterLanternRoom":
            puzzle["title"]="Zum Laternenraum"
    story["items"].extend([
        {"id":"StormBrake","name":"Sturmbremse","scene_id":"MachineRoom","role":"decoration",
         "description":"Die rote Klinke sperrt das Drehwerk. Ohne Strom loesen waere wie eine Handbremse am Hang."},
        {"id":"MaintenanceCard","name":"Dienstkarte","scene_id":"Workshop","role":"decoration",
         "description":"Vaters Schrift: Ich habe das Ersatzteil beschriftet. Ich weiss, du findest es auch ohne. Lass mir doch den Spass."},
        {"id":"ChannelChart","name":"Hafenkarte","scene_id":"Harbor","role":"decoration",
         "description":"Vaters Karte mit den Lichtzeichen fuer beide Fahrrinnen."},
        {"id":"FerryLookout","name":"Faehre","scene_id":"Harbor","role":"decoration",
         "description":"Ein kaum sichtbares Schiffslicht auf der falschen Seite des Riffs."},
        {"id":"SignalLever","name":"Signalblende","scene_id":"LanternRoom","role":"decoration",
         "description":"Ziehen haelt die Blende lange offen. Druecken gibt nur einen kurzen Blitz. Daneben sitzt die Signalanzeige."},
    ])
    story["placements"].extend([
        {"item_id":"StormBrake","x":72,"y":88},
        {"item_id":"MaintenanceCard","x":205,"y":101},
        {"item_id":"ChannelChart","x":159,"y":94},
        {"item_id":"FerryLookout","x":128,"y":73},
        {"item_id":"SignalLever","x":265,"y":102},
    ])
    return json.dumps(document,ensure_ascii=False)


def _direction(raw, final_shot, danger_shot, chart_shot, flash_shot):
    sounds = [("Harbor","Sea",foley("Sea")),("MachineRoom","Brake",foley("Brake")),
              ("LanternRoom","Ignition",foley("Ignition")),("LanternRoom","Reply",foley("Reply")),
              ("LanternRoom","AntwortDerFaehre",score(resolved=True)),
              ("Harbor","DreiTassen",score(resolved=True)),
              ("LanternRoom","LongFlash",foley("LongFlash")),("LanternRoom","ShortFlash",foley("ShortFlash"))]
    rooms = ("Harbor","Workshop","MachineRoom","LanternRoom")
    for room in rooms:
        theme = score(loop=True)
        if room != "Harbor":
            theme = bytes(128 + (value-128)*3//5 for value in theme)
        sounds.append((room,room+"Wache",theme))
    for room,name,data in sounds:
        raw=apply_raw_room_sound(raw,room,name,data,RATE,preview_raw_room_sound(raw,room,name,data,RATE))

    for room in ("Harbor","Workshop","MachineRoom","LanternRoom"):
        raw,trim=save_room_cue(raw,room,None,"Nachtpalette der Bedienleiste",start_on_entry=True)
        for index,color in ((0,"#202a33"),(6,"#f3dbb7"),(7,"#c5b394"),(11,"#ffe2a6"),(15,"#f3dbb7")):
            raw=edit_room_cue_action(raw,room,trim,"steps","append",
                                     kind="Raumfarbe setzen",amount=index,subtitle=color)
    for room in rooms:
        track=room+"Wache"
        raw,theme=save_room_cue(raw,room,None,"Nachtwache",start_on_entry=True,
                                repeat_until_stopped=True,continue_during_scene=True)
        if room in ("Harbor", "LanternRoom"):
            raw=edit_room_cue_action(raw,room,theme,"steps","append",
                                     kind=CONTINUE_CUE_KIND,target_id="var:RescueArrival",amount=0)
        raw=edit_room_cue_action(raw,room,theme,"steps","append",kind=BRANCH_CUE_KIND,
                                 target_id="sound-active:"+track,amount=0)
        raw=edit_room_cue_action(raw,room,theme,"steps","append",kind="Sound starten",target_id=track,
                                 branch_path=((int(room in ("Harbor","LanternRoom")), "when_true"),))
        raw=edit_room_cue_action(raw,room,theme,"steps","append",kind=FRAME_WAIT_KIND,amount=2)
        raw,depart=save_room_cue(raw,room,None,"Nachtwache beim Verlassen aus",start_on_exit=True)
        raw=edit_room_cue_action(raw,room,depart,"steps","append",kind="Sound stoppen",target_id=track)
    raw,cue=save_room_cue(raw,"Harbor",None,"Brandung an der Mole",start_on_entry=True,repetitions=3)
    raw=edit_room_cue_action(raw,"Harbor",cue,"steps","append",kind="Sound starten",target_id="Sea")
    raw=edit_room_cue_action(raw,"Harbor",cue,"steps","append",kind="Warten",amount=6)

    def start(raw, room, target, verb, kind, value=None, *, sound=None, text=None):
        return append_sequence_step(raw,room,target,verb,kind,
                                    None,None,sound,value,subtitle=text,
                                    **({"x":160,"y":18,"direction":"center","text_right":304}
                                       if kind in (ROOM_NOTICE_KIND,THOUGHT_KIND,"Gesprochene Zeile") else {}))

    def animate(raw, room, target, verb, actor, clip):
        return append_sequence_step(raw,room,target,verb,"Actor animieren",actor,clip,None,None)

    brake="MachineRoom|StormBrake|Pull"
    raw=start(raw,"MachineRoom","StormBrake","Pull","Objektzustand setzen",2,sound="StormBrake")
    raw=start(raw,"MachineRoom","StormBrake","Pull","Sound starten",sound="Brake")
    raw=append_sequence_step(raw,"MachineRoom","StormBrake","Pull",
                             "Actor Animationsrhythmus","Flywheel",None,None,5)
    raw=animate(raw,"MachineRoom","StormBrake","Pull","Flywheel","Turn")
    raw=start(raw,"MachineRoom","StormBrake","Pull",FRAME_WAIT_KIND,16)
    raw=append_sequence_step(raw,"MachineRoom","StormBrake","Pull",
                             "Actor Animationsrhythmus","Flywheel",None,None,2)
    raw=start(raw,"MachineRoom","StormBrake","Pull",ROOM_NOTICE_KIND,
              text="Bremse geloest. Das Drehwerk laeuft.")
    raw=set_sequence_condition(raw,brake,"Workshop::DoorLocalRestorePower",2,
                               second_target="StormBrake",second_value=1)
    raw=start(raw,"MachineRoom","StormBrake","Pull","Gesprochene Zeile",
              text="Der Motor ist tot. Erst die Sicherung in der Werkstatt.")
    raw=set_sequence_condition(raw,brake,"Workshop::DoorLocalRestorePower",1)
    raw=start(raw,"MachineRoom","StormBrake","Pull",ROOM_NOTICE_KIND,
              text="Die Bremse ist schon geloest.")
    raw=set_sequence_condition(raw,brake,"Workshop::DoorLocalRestorePower",2,second_target="StormBrake",second_value=2)

    switch="LanternRoom|LightSwitch|Push"
    raw=start(raw,"LanternRoom","LightSwitch","Push","Sound starten",sound="Ignition")
    raw=append_sequence_step(raw,"LanternRoom","LightSwitch","Push",
                             "Actor Animationsrhythmus","OpticalCore",None,None,2)
    raw=append_sequence_step(raw,"LanternRoom","LightSwitch","Push",
                             "Actor Größe festlegen","OpticalCore",None,None,255)
    raw=animate(raw,"LanternRoom","LightSwitch","Push","OpticalCore","Ignite")
    raw=start(raw,"LanternRoom","LightSwitch","Push","Objektzustand setzen",0,sound="LampCover")
    raw=start(raw,"LanternRoom","LightSwitch","Push","Objektzustand setzen",2,sound="LightSwitch")
    raw=start(raw,"LanternRoom","LightSwitch","Push",ROOM_NOTICE_KIND,
              text="Das Leuchtfeuer brennt. Jetzt fehlt das Zeichen.")
    raw=set_sequence_condition(raw,switch,"MachineRoom::StormBrake",2,
                               second_target="LightSwitch",second_value=1)
    raw=start(raw,"LanternRoom","LightSwitch","Push","Gesprochene Zeile",
              text="Unten haelt die rote Sturmbremse das Drehwerk fest.")
    raw=set_sequence_condition(raw,switch,"MachineRoom::StormBrake",1)
    raw=start(raw,"LanternRoom","LightSwitch","Push",ROOM_NOTICE_KIND,
              text="Das Leuchtfeuer brennt schon.")
    raw=set_sequence_condition(raw,switch,"MachineRoom::StormBrake",2,second_target="LightSwitch",second_value=2)

    def image(raw, room, target, verb, path, seconds, x=0, y=0):
        return append_sequence_step(raw,room,target,verb,SCREEN_OVERLAY_KIND,
                                    None,None,None,seconds,x=x,y=y,overlay_path=str(path))

    def movie(raw, identity, top=0, bottom=200):
        raw=set_sequence_playfield(raw,identity,top,bottom,sequence_playfield_context(raw,identity))
        return set_sequence_scene_input(raw,identity,True,True,sequence_scene_input_context(raw,identity))

    raw=start(raw,"Harbor","FerryLookout","LookAt",ROOM_NOTICE_KIND,
              text="Das Licht der Faehre treibt direkt aufs Riff zu.")
    raw=image(raw,"Harbor","FerryLookout","LookAt",danger_shot,4)
    raw=movie(raw,"Harbor|FerryLookout|LookAt")
    raw=start(raw,"Harbor","ChannelChart","LookAt",ROOM_NOTICE_KIND,
              text="Vaters Hafenkarte zeigt die Zeichen fuer beide Fahrrinnen.")
    raw=image(raw,"Harbor","ChannelChart","LookAt",chart_shot,7,x=64,y=15)
    raw=set_sequence_scene_input(raw,"Harbor|ChannelChart|LookAt",True,True,
                                 sequence_scene_input_context(raw,"Harbor|ChannelChart|LookAt"))
    raw=set_sequence_condition(raw,"Harbor|ChannelChart|LookAt","var:RescueArrival",0)

    # After the successful signal we land on the same quay, not a new
    # cinematic room. Entry schedules a native look action once to stage
    # Fenna's reaction without asking for an extra click.
    farewell="Harbor|ChannelChart|LookAt"

    def shore(raw, kind, value=None, *, target=None, text=None):
        return start(raw,"Harbor","ChannelChart","LookAt",kind,value,sound=target,text=text)

    def fennas_line(raw,text):
        return append_sequence_step(raw,"Harbor","ChannelChart","LookAt","Gesprochene Zeile",
                                    "SpeakerHarborMaster",None,None,None,x=160,y=33,
                                    direction="center",text_right=306,subtitle=text)

    raw=shore(raw,"Spielvariable setzen",2,target="var:RescueArrival")
    raw=shore(raw,"Sound stoppen",target="HarborWache")
    raw=shore(raw,"Sound starten",target="DreiTassen")
    raw=append_sequence_step(raw,"Harbor","ChannelChart","LookAt","Actor drehen",
                             "SpeakerHarborMaster",None,None,None,direction="W")
    raw=animate(raw,"Harbor","ChannelChart","LookAt","SpeakerHarborMaster","Listen")
    raw=shore(raw,FRAME_WAIT_KIND,21)
    raw=animate(raw,"Harbor","ChannelChart","LookAt","SpeakerHarborMaster","Release")
    raw=shore(raw,FRAME_WAIT_KIND,26)
    raw=fennas_line(raw,"Da. Er ist an Deck.")
    raw=append_sequence_step(raw,"Harbor","ChannelChart","LookAt","Gesprochene Zeile",
                             None,None,None,None,x=160,y=33,direction="center",text_right=306,
                             subtitle="Du wolltest mit dem Tee warten.")
    raw=fennas_line(raw,"Fuer drei, wenn du bleibst.")
    raw=shore(raw,FRAME_WAIT_KIND,18)
    raw=shore(raw,"Spiel beenden")
    raw=movie(raw,farewell)
    raw=set_sequence_condition(raw,farewell,"var:RescueArrival",1)
    raw,land=save_room_cue(raw,"Harbor",None,"Nach der Rettung",start_on_entry=True)
    raw=edit_room_cue_action(raw,"Harbor",land,"steps","append",
                             kind=CONTINUE_CUE_KIND,target_id="var:RescueArrival",amount=1)
    raw=edit_room_cue_action(raw,"Harbor",land,"steps","append",kind=FRAME_WAIT_KIND,amount=10)
    raw=edit_room_cue_action(raw,"Harbor",land,"steps","append",
                             kind=AUTHORED_PLAYER_COMMAND_KIND,source="LookAt",target_id="ChannelChart")


    def signal(raw, verb, kind, value=None, *, target=None, text=None):
        return start(raw,"LanternRoom","SignalLever",verb,kind,value,sound=target,text=text)

    def pulse(raw, verb, length, next_state):
        raw=signal(raw,verb,"Objektzustand setzen",3,target="SignalLever")
        raw=signal(raw,verb,FRAME_WAIT_KIND,4)
        raw=signal(raw,verb,"Sound starten",target="LongFlash" if length==2 else "ShortFlash")
        raw=image(raw,"LanternRoom","SignalLever",verb,flash_shot,length,x=160,y=0)
        return signal(raw,verb,"Objektzustand setzen",next_state,target="SignalLever")

    def guard(raw, verb, lamp, lever=None):
        identity=f"LanternRoom|SignalLever|{verb}"
        raw=set_sequence_scene_input(raw,identity,True,True,sequence_scene_input_context(raw,identity))
        return set_sequence_condition(raw,f"LanternRoom|SignalLever|{verb}",
                                      "LightSwitch",lamp,second_target="SignalLever" if lever else None,
                                      second_value=lever or 0)

    raw=pulse(raw,"Pull",2,2)
    raw=signal(raw,"Pull",THOUGHT_KIND,text="Ein langes Zeichen. Die Faehre wartet.")
    raw=guard(raw,"Pull",2,1)
    raw=pulse(raw,"Pull",2,1)
    raw=signal(raw,"Pull","Gesprochene Zeile",text="Zweimal lang. Kein Licht antwortet. Ich fange noch einmal an.")
    raw=guard(raw,"Pull",2,2)

    raw=pulse(raw,"Push",1,1)
    raw=signal(raw,"Push","Gesprochene Zeile",text="Ein kurzer Blitz allein. Die Faehre dreht nicht bei.")
    raw=guard(raw,"Push",2,1)
    for verb in ("Pull","Push"):
        raw=signal(raw,verb,"Gesprochene Zeile",text="Ohne Feuer bleibt die Blende dunkel.")
        raw=guard(raw,verb,1)

    end="LanternRoom|SignalLever|Push"
    raw=pulse(raw,"Push",1,2)
    raw=signal(raw,"Push","Spielvariable setzen",1,target="var:RescueArrival")
    raw=signal(raw,"Push","Sound stoppen",target="LanternRoomWache")
    raw=signal(raw,"Push","Sound starten",target="AntwortDerFaehre")
    raw=signal(raw,"Push","Sound starten",target="Reply")
    raw=image(raw,"LanternRoom","SignalLever","Push",final_shot,6)
    raw=signal(raw,"Push","Sound stoppen",target="AntwortDerFaehre")
    raw=signal(raw,"Push","Raum wechseln",target="Harbor")
    raw=movie(raw,end)
    return guard(raw,"Push",2,2)


def _costume(raw, directory, name, keeper=False):
    for direction in ("E","W","N","S"):
        for phase in range(1 if keeper else 9):
            frame = f"{direction}{phase}"
            png = directory / (frame + ".png")
            character(phase,direction,keeper=keeper).save(png)
            if frame=="E0":
                raw=create_costume(raw,str(png),name,playable=not keeper)
            else:
                raw=add_costume_frame(raw,name,str(png),frame)
        if not keeper:
            raw=set_costume_animation(raw,name,"init",4,direction, "Pose0" if direction=="E" else f"{direction}0",True)
            raw=set_costume_animation(raw,name,"walk",8,direction, ",".join(f"{direction}{i}" for i in range(1,9)),True)
        stand="Pose0" if direction=="E" else f"{direction}0"
        mouth=f"{direction}Talk"
        png=directory/(mouth + ".png")
        character(0,direction,keeper=keeper,speaking=True).save(png)
        raw=add_costume_frame(raw,name,str(png),mouth)
        raw=set_costume_animation(raw,name,"stand",12,direction,stand,True)
        raw=set_costume_animation(raw,name,"talk_start",16,direction,f"{mouth},{stand}",True)
        raw=set_costume_animation(raw,name,"talk_stop",20,direction,stand,True)
    return raw


def _fenna_direction(raw, directory):
    # Holds, reaches and changes of silhouette are more legible than
    # a constantly moving idle. The author can edit these named COST clips.
    for beat, phases in (("watch",2),("note",2),("key",3),("release",3)):
        for phase in range(phases):
            for talking in (False,True):
                clip=f"{beat}{phase}"+("M" if talking else "")
                path=directory/(clip+".png")
                fenna(beat,phase,talking).save(path)
                raw=add_costume_frame(raw,"Fenna",str(path),clip)
                if beat=="key":
                    path=directory/("E"+clip+".png")
                    fenna(beat,phase,talking).transpose(Image.Transpose.FLIP_LEFT_RIGHT).save(path)
                    raw=add_costume_frame(raw,"Fenna",str(path),"E"+clip)
    directions={
        "WatchTalk":(28,"watch0,watch0M,watch1,watch1M",True),
        "NoteTalk":(32,"note0,note0,note0M,note1,note1M,note1",True),
        "KeyTalk":(36,"key0,key1,key1,key2,key2,key2M,key2,key2,key2,key2",False),
        "Listen":(44,"watch0,watch0,watch0,watch1,watch1,watch1,note0",False),
        "Release":(48,"release0,release0,release1,release1,release2,release2,release2",False),
        "Watch":(52,"watch0,watch0,watch0,watch0,watch1,watch1,watch0,watch0",True),
    }
    for name,(index,frames,loop) in directions.items():
        raw=set_costume_animation(raw,"Fenna",name,index,"W",frames,loop)
    index,frames,loop=directions["KeyTalk"]
    raw=set_costume_animation(raw,"Fenna","KeyTalk",index,"E",",".join(
        "E"+frame for frame in frames.split(",")),loop)
    raw=set_actor_initial_animation(raw,"SpeakerHarborMaster","Watch")
    lines=dialogue_animation_lines(raw)
    for phrase,clip in (("Da. Sie haelt","WatchTalk"),("Tobias ist an Bord.","NoteTalk"),
                        ("Ich hab ihm Licht versprochen.","NoteTalk"),("Nimm Vaters Schluessel.","KeyTalk")):
        selected=[line_id for display,line_id in lines if phrase in display]
        if not selected:
            raise ValueError(f"Missing authored Fenna line: {phrase}")
        for line_id in selected:
            raw=edit_dialogue_animation(raw,line_id,clip)

    return raw


def _pin_mechanism(raw, costume, frames, screen_top):
    # The actor's foot stands on the nearest walk box. Offset the picture
    # to the mount, rather than putting the actor outside that walk box.
    for frame in frames:
        _, current=costume_layout_context(raw,costume,frame)
        _,_,x,_,dx,dy,mirror=current
        raw=set_costume_layout(raw,costume,frame,x,screen_top-118,dx,dy,mirror,current)
    return raw


def _wheel_costume(raw, directory):
    path=directory/"Rotor.png"
    flywheel(0).save(path)
    raw=create_costume(raw,str(path),"Rotor")
    frames=["Pose0"]
    for phase in range(1,12):
        name=f"Turn{phase}"
        path=directory/(name+".png")
        flywheel(phase).save(path)
        raw=add_costume_frame(raw,"Rotor",str(path),name)
        frames.append(name)
    raw=set_costume_animation(raw,"Rotor","Turn",28,"S",",".join(frames),True)
    raw=_pin_mechanism(raw,"Rotor",frames,67)
    return add_actor(raw,"Flywheel","Rotor","MachineRoom",56,118,"S","Drehwerk")


def _optic_costume(raw, directory):
    path=directory/"Lichtkern.png"
    optic(0).save(path)
    raw=create_costume(raw,str(path),"Lichtkern")
    frames=[]
    for phase in range(1,6):
        name=f"Warm{phase}"
        path=directory/(name+".png")
        optic(phase).save(path)
        raw=add_costume_frame(raw,"Lichtkern",str(path),name)
        frames.append(name)
    # The last COST frame remains visible, including after walking away.
    raw=set_costume_animation(raw,"Lichtkern","Ignite",28,"S",",".join(
        name for name in frames for _ in range(4)),False)
    raw=_pin_mechanism(raw,"Lichtkern",["Pose0",*frames],46)
    return add_actor(raw,"OpticalCore","Lichtkern","LanternRoom",162,118,"S","Glut im Linsenkern")


def _indexed_image(im, palette, destination, first_art_slot, *, surf=None):
    # The normal indexed-state importer requires the exact native palette.
    colors=palette+((0,0,0),)*(256-len(palette))
    flat=[value for rgb in colors for value in rgb]
    pixels=[]
    lookup={}
    art_end=min(SURF_FIRST,len(palette))
    for rgb in im.getdata():
        if rgb not in lookup:
            lookup[rgb]=min(range(first_art_slot,art_end), key=lambda i, rgb=rgb: sum((a-b)**2 for a,b in zip(rgb,palette[i])))
        pixels.append(lookup[rgb])
    tile=Image.new("P",im.size)
    tile.putpalette(flat)
    tile.putdata(pixels)
    if surf is not None:
        mask=surf.tobytes()
        tile.putdata([phase or pixel for phase,pixel in zip(mask,pixels)])
    tile.save(destination)


def build_chapter(directory: Path) -> Path:
    directory.mkdir(parents=True,exist_ok=True)
    story=chapter_story()
    with TemporaryDirectory() as work:
        work=Path(work)
        _,raw=parse_studio_project(author_reference(story,work/"fixture", include_foreground_mask=False, include_native_ending=False))
        rooms = parse_document(raw).rooms
        assets=Path(__file__).with_name("lighthouse_chapter")
        backgrounds={}
        for room_name, filename in (("Harbor","hafen.png"),("Workshop","werkstatt.png"),
                                    ("MachineRoom","maschinenraum.png"),("LanternRoom","laternenraum.png")):
            with Image.open(assets/filename) as art:
                backgrounds[room_name]=native_brush_rows(art.convert("RGB"))
        sprites = {(room.name, obj.id, state): object_image(backgrounds[room.name], obj, obj.id, opened=state == 2)
                   for room in rooms for obj in room.hotspots
                   for state in (tuple(n for n, _ in obj.image_states()) + ((2,) if obj.id in {"StormBrake","LightSwitch","SignalLever"} else ()))}
        harbor = next(room for room in rooms if room.name == "Harbor")
        for choice in harbor.talk_rules[0].choices:
            obj = next(obj for obj in harbor.hotspots if obj.id == choice.object_id)
            sprites["Harbor",obj.id,1] = answer_image(choice.caption,obj.width,obj.height)
        shot_path=assets/"rote-rinne.png"
        danger_path=assets/"am-riff.png"
        with Image.open(shot_path) as source:
            shot=source.convert("RGB")
        with Image.open(danger_path) as source:
            danger=source.convert("RGB")
        chart_image=chart()
        flash_image=signal_flash(backgrounds["LanternRoom"])
        chart_path=work/"hafenzeichen.png"
        flash_path=work/"signalblitz.png"
        chart_image.save(chart_path)
        flash_image.save(flash_path)
        # One shared chapter palette retains native COST slots 16–47 and
        # keeps inventory colors consistent in every room.
        first_art_slot = max(48, max(len(room.palette) for room in rooms))
        chart_prop=next(obj for room in rooms for obj in room.hotspots if obj.id=="ChannelChart")
        sprites["Harbor","ChannelChart",1]=backgrounds["Harbor"].crop(
            (chart_prop.x,chart_prop.y,chart_prop.x+chart_prop.width,chart_prop.y+chart_prop.height))
        lever=next(obj for room in rooms for obj in room.hotspots if obj.id=="SignalLever")
        lantern=backgrounds["LanternRoom"]
        sprites["LanternRoom","SignalLever",3]=extended_lever(lantern.crop(
            (lever.x,lever.y,lever.x+lever.width,lever.y+lever.height)))
        art_images=(*backgrounds.values(), *sprites.values(), shot, danger, chart_image.convert('RGB'), flash_image.convert('RGB'))
        atlas=Image.new("RGB",(640,sum(im.height for im in art_images)))
        offset=0
        for im in art_images:
            atlas.paste(im,(0,offset))
            offset+=im.height
        used=atlas.quantize(colors=SURF_FIRST-first_art_slot,method=Image.Quantize.MEDIANCUT)
        values=used.getpalette()
        art_colors=tuple(tuple(values[3*i:3*i+3]) for i in sorted(set(used.getdata())))
        for room in rooms:
            room_name = room.name
            im = backgrounds[room_name]
            palette = room.palette + ((0,0,0),) * (first_art_slot - len(room.palette)) + art_colors
            palette += ((0,0,0),) * (SURF_FIRST-len(palette))
            if room_name=="Harbor":
                palette += SURF_COLORS
            png = work / (room_name + ".png")
            surf=surf_indices(im) if room_name=="Harbor" else None
            _indexed_image(im,palette,png,first_art_slot,surf=surf)
            data = png.read_bytes()
            review = prepare_indexed_background(raw, room_name, data)
            raw = apply_indexed_background(raw, room_name, data, False, review.ticket)
            for obj in room.hotspots:
                for state, _ in obj.image_states():
                    sprite = sprites[room_name, obj.id, state]
                    _indexed_image(sprite, palette, png, first_art_slot)
                    data=png.read_bytes()
                    review=review_indexed_object(raw,data,room_name,obj.id,state)
                    raw=apply_indexed_object(raw,data,room_name,obj.id,state,review.ticket)
                extra=(2,3) if obj.id=="SignalLever" else (2,) if obj.id in {"StormBrake","LightSwitch"} else ()
                for state in extra:
                    _indexed_image(sprites[room_name,obj.id,state],palette,png,first_art_slot)
                    with Image.open(png) as indexed:
                        rgb=indexed.convert("RGB")
                    rgb.save(png)
                    raw=import_object_state_image(raw,room_name,obj.id,str(png),state)
            if room_name=="Harbor":
                raw=author_palette_cycle(raw,room_name,None,SURF_CYCLE,SURF_FIRST,
                                         SURF_FIRST+len(SURF_COLORS)-1,7,False)
            if room_name=="MachineRoom":
                from PIL import ImageDraw
                from adventure_studio.studio_sequences import import_room_zplane,author_room_walkbox_zplane
                mask=Image.new("L", im.size)
                ImageDraw.Draw(mask).polygon([(152,46),(201,46),(215,54),(215,127),(202,141),(152,141)],fill=255)
                mask.save(png)
                raw=import_room_zplane(raw,room_name,1,str(png))
                raw=author_room_walkbox_zplane(raw,room_name,1,1)
        raw=_wheel_costume(raw,work)
        raw=_optic_costume(raw,work)
        raw=_costume(raw, work, "MaraVoss")
        raw=set_ego_costume(raw, "MaraVoss")
        raw=_costume(raw, work, "Fenna",keeper=True)
        raw=set_actor_costume(raw,"SpeakerHarborMaster","Fenna")
        raw=move_actor(raw,"SpeakerHarborMaster","Harbor",211,134,"W")
        raw=_fenna_direction(raw,work)

        raw=author_room_camera_plan(raw,"Harbor",60,132,"follow_ego",True)
        for room in rooms:
            for obj in room.hotspots:
                if obj.exit_destination and obj.arrival_position:
                    raw=author_exit_position(raw,room.name,obj.id,obj.x,obj.y,
                                             arrival_position=(obj.arrival_position[0],130))
            right=room.geometry.room_width-24
            raw=author_room_walkbox(raw,room.name,1,f"24,118; {right},118; {right},145; 24,145")
        raw=_direction(raw,shot_path,danger_path,chart_path,flash_path)
        raw=author_voices(raw)
        native = parse_document(raw)
        pickups = {
            "HarborNote": "Tobias' Zettel. Den nehme ich mit.",
            "Wire": "Kupferdraht. Den kann ich fuer die Sicherung brauchen.",
            "BrokenFuse": "Die Sicherung ist durch. Ich brauche einen neuen Draht.",
        }
        use_misses = {
            "Door": "Das Schloss braucht Vaters Schluessel.",
            "DoorLocalRestorePower": "So bekomme ich keinen Strom. Die Sicherung muss heil sein.",
            "BrokenFuse": "Ich brauche Kupferdraht fuer die kaputte Sicherung.",
            "Wire": "Der Draht hilft mir bei der kaputten Sicherung.",
        }
        raw = canonical_json(replace(native, rooms=tuple(
            replace(room, story_subtitles=SpeechPlacement(160,18,"center",304),
                    hotspots=tuple(replace(obj, pickup_text=pickups.get(obj.id),
                                           use_miss_text=use_misses.get(obj.id))
                                   for obj in room.hotspots))
            for room in native.rooms)))
        save=canonical_studio_project(story,raw)
        final_story, final_native=parse_studio_project(save)
        assert canonical_studio_project(final_story,final_native)==save
        export_document(parse_document(final_native), work / 'preflight-native')
        target=directory/"das-geheimnis-des-leuchtturms.studio.json"
        target.write_text(save,encoding="utf-8")
        return target


if __name__=="__main__":
    print(build_chapter(Path(sys.argv[1])))
