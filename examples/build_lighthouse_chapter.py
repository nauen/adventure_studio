"""Build the authored Lighthouse chapter, distinct from the engineering fixture."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from PIL import Image

from adventure_studio.scumm_project import export_document, parse_document
from adventure_studio.studio_actors import (
    add_costume_frame, create_costume, set_actor_costume, set_costume_animation,
    set_ego_costume,
)
from adventure_studio.studio_indexed_object_review import apply_indexed_object, review_indexed_object
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_indexed_room_background import apply_indexed_background, prepare_indexed_background
from examples.build_lighthouse import EXAMPLE, author_project as author_reference
from adventure_studio.studio_raw_pcm_sound import apply_raw_room_sound, preview_raw_room_sound
from adventure_studio.studio_screen_overlay import SCREEN_OVERLAY_KIND
from adventure_studio.studio_sequences import (
    append_selected_sequence_step, append_sequence_step, author_room_camera_plan, author_exit_position, author_room_walkbox, edit_room_cue_action,
    import_object_open_image, save_room_cue,
    sequence_playfield_context, sequence_scene_input_context, set_sequence_condition,
    set_sequence_playfield, set_sequence_scene_input,
)
from examples.lighthouse_chapter.art import character, dress, finale, frame_lighting, harbor, interior, object_image
from examples.lighthouse_chapter.score import RATE, foley, score


def chapter_story():
    document = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    story = document["story"]
    story["chapters"][0]["synopsis"] = "Die letzte Faehre treibt vor den Klippen. Mara Voss kehrt an den Ort zurueck, den sie seit Jahren meidet."
    story["characters"][0].update(name="Fenna", description="Hafenmeisterin und Maras aelteste Komplizin; kennt den Sturm besser als Mara.")
    story["dialogue_nodes"][0].update(
        text="Mara? Siehst du den Punkt hinter der Mole?",
        next_node_id="FennaStakes")
    def line(id, text, next_id=None):
        return {"id": id, "dialogue_id": "HarborTalk", "speaker_id": "HarborMaster",
                "text": text, "next_node_id": next_id, "face_direction": "W"}
    story["dialogue_nodes"].extend([
        line("FennaStakes", "Die letzte Faehre. Tobias ist an Bord."),
        line("Fog", "Das Nebelhorn ist seit Martini kaputt. Der Gemeinderat nennt es jetzt ein Denkmal.", "Work"),
        line("Father", "Sein Oelzeug haengt noch da. Ich wollte es wegraeumen. Nach der letzten Faehre, dachte ich.", "Work"),
        line("Work", "Die Werkstatt ist offen, sobald du den Schluessel hast. Such auf der Bank nach Vaters Ersatzteilen.", "Key"),
        line("Key", "Hier. Mein Junge hat mir versprochen, erst morgen wieder Aerger zu machen."),
    ])
    story["dialogue_choices"] = [
        {"id":"AskFog","node_id":"FennaStakes","text":"Warum hoert man kein Nebelhorn?","next_node_id":"Fog"},
        {"id":"AskFather","node_id":"FennaStakes","text":"Hat jemand Vaters Sachen abgeholt?","next_node_id":"Father"},
        {"id":"AskKey","node_id":"FennaStakes","text":"Gib mir den Schluessel. Ich kuemmere mich darum.","next_node_id":"Key"},
    ]
    item_text = {
        "HarborNote": ("Faehrenzettel", "Tobias: Bitte weck mich nicht, wenn du frueh rausmusst. Ich fahr heute mit der letzten Faehre."),
        "BrokenFuse": ("Verkohlte Sicherung", "Das Glas ist heil. Der Draht sieht aus wie die letzte Seite von Vaters Steuererklaerung."),
        "Wire": ("Kupferspule", "Ein Stueck davon passt genau zwischen die Kontakte. Vater hat sogar die Laenge markiert."),
        "LampCover": ("Blinde Linse", "Im Glas ist nur mein eigenes Gesicht. Ein ganz schlechter Ersatz fuer ein Leuchtfeuer."),
        "LightSwitch": ("Messinghebel", "Ein Stempel: Erst Betriebsstrom. Dann Sturmbremse loesen. Dann Feuer."),
    }
    for item in story["items"]:
        if item["id"] in item_text:
            item["name"],item["description"]=item_text[item["id"]]
    story["recipes"][0]["title"]="Haelt. In Vaters Kiste waere das schon eine Werksgarantie."
    story["items"].extend([
        {"id":"StormBrake","name":"Sturmbremse","scene_id":"MachineRoom","role":"decoration",
         "description":"Die rote Klinke sperrt das Drehwerk. Ohne Strom loesen waere wie eine Handbremse am Hang."},
        {"id":"MaintenanceCard","name":"Vaters Dienstkarte","scene_id":"Workshop","role":"decoration",
         "description":"Bei Sturm: Strom wiederherstellen, unten die rote Bremse ziehen, oben das Feuer an. In dieser Reihenfolge, Mara!"},
    ])
    story["placements"].extend([
        {"item_id":"StormBrake","x":72,"y":88},
        {"item_id":"MaintenanceCard","x":205,"y":101},
    ])
    return json.dumps(document,ensure_ascii=False)


def _direction(raw, final_shot):
    sounds = [("Harbor","Sea",foley("Sea")),("MachineRoom","Brake",foley("Brake")),
              ("LanternRoom","Ignition",foley("Ignition")),("Harbor","Reply",foley("Reply")),
              ("Harbor","FennasWache",score()),("Harbor","AntwortDerFaehre",score(resolved=True))]
    for room,name,data in sounds:
        raw=apply_raw_room_sound(raw,room,name,data,RATE,preview_raw_room_sound(raw,room,name,data,RATE))

    for room in ("Harbor","Workshop","MachineRoom","LanternRoom"):
        raw,trim=save_room_cue(raw,room,None,"Nachtpalette der Bedienleiste",start_on_entry=True)
        for index,color in ((0,"#202a33"),(6,"#d1bf96"),(7,"#938776"),(11,"#ffe2a6"),(15,"#f3dbb7")):
            raw=edit_room_cue_action(raw,room,trim,"steps","append",
                                     kind="Raumfarbe setzen",amount=index,subtitle=color)
    raw,theme=save_room_cue(raw,"Harbor",None,"Fennas Wache",start_on_entry=True)
    raw=edit_room_cue_action(raw,"Harbor",theme,"steps","append",kind="Sound starten",target_id="FennasWache")
    raw,cue=save_room_cue(raw,"Harbor",None,"Brandung an der Mole",start_on_entry=True,repetitions=3)
    raw=edit_room_cue_action(raw,"Harbor",cue,"steps","append",kind="Sound starten",target_id="Sea")
    raw=edit_room_cue_action(raw,"Harbor",cue,"steps","append",kind="Warten",amount=6)

    def start(raw, room, target, verb, kind, value=None, *, sound=None, text=None):
        return append_sequence_step(raw,room,target,verb,kind,
                                    None,None,sound,value,subtitle=text)

    brake="MachineRoom|StormBrake|Pull"
    raw=start(raw,"MachineRoom","StormBrake","Pull","Objektzustand setzen",2,sound="StormBrake")
    raw=start(raw,"MachineRoom","StormBrake","Pull","Sound starten",sound="Brake")
    raw=set_sequence_condition(raw,brake,"Workshop::DoorLocalRestorePower",2,
                               second_target="StormBrake",second_value=1)
    raw=start(raw,"MachineRoom","StormBrake","Pull","Gesprochene Zeile",
              text="Der Motor ist tot. Erst die Sicherung in der Werkstatt.")
    raw=set_sequence_condition(raw,brake,"Workshop::DoorLocalRestorePower",1)

    switch="LanternRoom|LightSwitch|Push"
    raw=start(raw,"LanternRoom","LightSwitch","Push","Sound starten",sound="Ignition")
    raw=start(raw,"LanternRoom","LightSwitch","Push","Objektzustand setzen",0,sound="LampCover")
    raw=start(raw,"LanternRoom","LightSwitch","Push","Objektzustand setzen",2,sound="LightSwitch")
    raw=set_sequence_condition(raw,switch,"MachineRoom::StormBrake",2,
                               second_target="LightSwitch",second_value=1)
    raw=start(raw,"LanternRoom","LightSwitch","Push","Gesprochene Zeile",
              text="Unten haelt die rote Sturmbremse das Drehwerk fest.")
    raw=set_sequence_condition(raw,switch,"MachineRoom::StormBrake",1)

    end="Harbor|HarborMaster|TalkTo|LanternRoom::LampCover|0"
    raw=append_sequence_step(raw,"Harbor","HarborMaster","TalkTo","Gesprochene Zeile",
                             "SpeakerHarborMaster",None,None,None,
                             subtitle="Da! Ein langes Signal und ein kurzes. Genau wie damals, als du noch mitgefahren bist.",
                             condition_target="LanternRoom::LampCover",condition_state=0)
    def closing(raw, kind, target=None, amount=None, **options):
        return append_selected_sequence_step(raw,end,kind,None,None,target,amount,**options)
    raw=closing(raw,"Sound stoppen","FennasWache")
    raw=closing(raw,"Sound stoppen","Sea")
    raw=closing(raw,"Sound starten","AntwortDerFaehre")
    raw=closing(raw,"Sound starten","Reply")
    raw=closing(raw,SCREEN_OVERLAY_KIND,amount=6,x=0,y=0,overlay_path=str(final_shot))
    raw=closing(raw,"Gesprochene Zeile",subtitle="Na los, Tobias. Komm nach Hause.")
    raw=closing(raw,"Spiel beenden")
    raw=set_sequence_playfield(raw,end,0,200,sequence_playfield_context(raw,end))
    return set_sequence_scene_input(raw,end,True,True,sequence_scene_input_context(raw,end))


def _costume(raw, directory, name, keeper=False):
    for direction in ("E","W","N","S"):
        for phase in range(1 if keeper else 5):
            frame = f"{direction}{phase}"
            png = directory / (frame + ".png")
            character(phase,direction,keeper=keeper).save(png)
            if frame=="E0":
                raw=create_costume(raw,str(png),name,playable=not keeper)
            else:
                raw=add_costume_frame(raw,name,str(png),frame)
        if not keeper:
            raw=set_costume_animation(raw,name,"init",4,direction, "Pose0" if direction=="E" else f"{direction}0",True)
            raw=set_costume_animation(raw,name,"walk",8,direction, ",".join(f"{direction}{i}" for i in range(1,5)),True)
        stand="Pose0" if direction=="E" else f"{direction}0"
        mouth=f"{direction}Talk"
        png=directory/(mouth + ".png")
        character(0,direction,keeper=keeper,speaking=True).save(png)
        raw=add_costume_frame(raw,name,str(png),mouth)
        raw=set_costume_animation(raw,name,"stand",12,direction,stand,True)
        raw=set_costume_animation(raw,name,"talk_start",16,direction,f"{mouth},{stand}",True)
        raw=set_costume_animation(raw,name,"talk_stop",20,direction,stand,True)
    return raw


def _indexed_image(im, palette, destination, first_art_slot):
    # The normal indexed-state importer requires the exact native palette.
    colors=palette+((0,0,0),)*(256-len(palette))
    flat=[value for rgb in colors for value in rgb]
    pixels=[]
    lookup={}
    for rgb in im.getdata():
        if rgb not in lookup:
            lookup[rgb]=min(range(first_art_slot,len(palette)), key=lambda i, rgb=rgb: sum((a-b)**2 for a,b in zip(rgb,palette[i])))
        pixels.append(lookup[rgb])
    tile=Image.new("P",im.size)
    tile.putpalette(flat)
    tile.putdata(pixels)
    tile.save(destination)


def build_chapter(directory: Path) -> Path:
    directory.mkdir(parents=True,exist_ok=True)
    story=chapter_story()
    with TemporaryDirectory() as work:
        work=Path(work)
        _,raw=parse_studio_project(author_reference(story,work/"fixture", include_foreground_mask=False, include_native_ending=False))
        rooms = parse_document(raw).rooms
        backgrounds = {room.name: frame_lighting(
            dress(harbor() if room.name == "Harbor" else interior(room.name),room.name),room.name)
            for room in rooms}
        sprites = {(room.name, obj.id, state): object_image(backgrounds[room.name], obj, obj.id, opened=state == 2)
                   for room in rooms for obj in room.hotspots
                   for state in (tuple(n for n, _ in obj.image_states()) + ((2,) if obj.id in {"StormBrake","LightSwitch"} else ()))}
        shot=finale()
        shot_path=work/"die-faehre-antwortet.png"
        shot.save(shot_path)
        # One shared chapter palette retains native COST slots 16–47 and
        # keeps inventory colors consistent in every room.
        first_art_slot = max(48, max(len(room.palette) for room in rooms))
        art_images=(*backgrounds.values(), *sprites.values(), shot)
        atlas=Image.new("RGB",(640,sum(im.height for im in art_images)))
        offset=0
        for im in art_images:
            atlas.paste(im,(0,offset))
            offset+=im.height
        used=atlas.quantize(colors=255-first_art_slot,method=Image.Quantize.MEDIANCUT)
        values=used.getpalette()
        art_colors=tuple(tuple(values[3*i:3*i+3]) for i in sorted(set(used.getdata())))
        for room in rooms:
            room_name = room.name
            im = backgrounds[room_name]
            palette = room.palette + ((0,0,0),) * (first_art_slot - len(room.palette)) + art_colors
            png = work / (room_name + ".png")
            _indexed_image(im, palette, png, first_art_slot)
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
                if obj.id in {"StormBrake","LightSwitch"}:
                    _indexed_image(sprites[room_name,obj.id,2],palette,png,first_art_slot)
                    with Image.open(png) as indexed:
                        rgb=indexed.convert("RGB")
                    rgb.save(png)
                    raw=import_object_open_image(raw,room_name,obj.id,str(png))
            if room_name=="MachineRoom":
                from PIL import ImageDraw
                from adventure_studio.studio_sequences import import_room_zplane,author_room_walkbox_zplane
                mask=Image.new("L", im.size)
                ImageDraw.Draw(mask).polygon([(152,46),(201,46),(215,54),(215,127),(202,141),(152,141)],fill=255)
                mask.save(png)
                raw=import_room_zplane(raw,room_name,1,str(png))
                raw=author_room_walkbox_zplane(raw,room_name,1,1)
        raw=_costume(raw, work, "MaraVoss")
        raw=set_ego_costume(raw, "MaraVoss")
        raw=_costume(raw, work, "Fenna",keeper=True)
        raw=set_actor_costume(raw,"SpeakerHarborMaster","Fenna")

        raw=author_room_camera_plan(raw,"Harbor",60,132,"follow_ego",True)
        for room in rooms:
            for obj in room.hotspots:
                if obj.exit_destination and obj.arrival_position:
                    raw=author_exit_position(raw,room.name,obj.id,obj.x,obj.y,
                                             arrival_position=(obj.arrival_position[0],130))
            right=room.geometry.room_width-24
            raw=author_room_walkbox(raw,room.name,1,f"24,118; {right},118; {right},145; 24,145")
        raw=_direction(raw,shot_path)
        save=canonical_studio_project(story,raw)
        final_story, final_native=parse_studio_project(save)
        assert canonical_studio_project(final_story,final_native)==save
        export_document(parse_document(final_native), work / 'preflight-native')
        target=directory/"das-geheimnis-des-leuchtturms.studio.json"
        target.write_text(save,encoding="utf-8")
        return target


if __name__=="__main__":
    print(build_chapter(Path(sys.argv[1])))
