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
from examples.lighthouse_chapter.art import character, harbor, interior, object_image


def chapter_story():
    document = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    story = document["story"]
    story["chapters"][0]["synopsis"] = "Die letzte Faehre treibt vor den Klippen. Mara Voss muss das Leuchtfeuer vor der Flut wieder anwerfen."
    story["characters"][0].update(name="Hafenmeisterin Fenna", description="Fenna zaehlt die Sekunden zwischen Donner und Brandung.")
    story["dialogue_nodes"][0].update(
        text="Siehst du das Blinklicht da draussen? Die letzte Faehre. Ohne unser Feuer findet sie nur Felsen.",
        next_node_id="FuseClue")
    story["dialogue_nodes"].extend([
        {"id":"FuseClue", "dialogue_id":"HarborTalk", "speaker_id":"HarborMaster",
         "text":"Die Sicherung ist durch. Dein Vater wickelte Kupferdraht darum. Nannte es vorlaeufig. Hielt zwanzig Jahre.",
         "next_node_id":"KeeperKey", "face_direction":"W"},
        {"id":"KeeperKey", "dialogue_id":"HarborTalk", "speaker_id":"HarborMaster",
         "text":"Hier ist der Werkstattschluessel, Mara. Bring uns ein Licht. Ich halte die Faehre vom Riff fern.",
         "next_node_id":None, "face_direction":"W"},
    ])
    item_text = {
        "HarborNote": ("Faehrenzettel", "Letzte Ueberfahrt: bei Flut. Darunter hat Fenna geschrieben: Nicht ohne Licht."),
        "BrokenFuse": ("Verkohlte Sicherung", "Das Glas ist heil. Nur der duenne Draht ist verbrannt."),
        "Wire": ("Kupferspule", "Ein Stueck davon passt genau zwischen die Kontakte der Sicherung."),
        "LampCover": ("Blinde Linse", "Im Glas ist nur mein eigenes Gesicht. Der Turm hat noch keinen Strom."),
        "LightSwitch": ("Messinghebel", "Ein Schild darueber: Erst die Sicherung, dann das Feuer."),
    }
    for item in story["items"]:
        if item["id"] in item_text:
            item["name"],item["description"]=item_text[item["id"]]
    story["recipes"][0]["title"]="Kupfer ueberbrueckt die verbrannte Stelle. Jetzt zurueck in den Sicherungskasten."
    return json.dumps(document,ensure_ascii=False)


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
        for anim,index in (("stand",12),("talk_start",16),("talk_stop",20)):
            raw=set_costume_animation(raw,name,anim,index,direction,"Pose0" if direction=="E" else f"{direction}0",True)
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
        _,raw=parse_studio_project(author_reference(story,work/"fixture", include_foreground_mask=False))
        rooms = parse_document(raw).rooms
        backgrounds = {room.name: (harbor() if room.name == "Harbor" else interior(room.name))
                       for room in rooms}
        sprites = {(room.name, obj.id, state): object_image(backgrounds[room.name], obj, obj.id, opened=state == 2)
                   for room in rooms for obj in room.hotspots for state, _ in obj.image_states()}
        # ScummC COSTs refer to room palette slots 16..47. Keep those
        # slots free and put the illustration colors at the same indices
        # in every room so inventory icons need no export-only remapping.
        first_art_slot = max(48, max(len(room.palette) for room in rooms))
        art_colors = tuple(sorted({rgb for art in (*backgrounds.values(), *sprites.values()) for rgb in art.getdata()}))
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

        # Both authored ends remain: light the optic, or bring news back to Fenna.
        save=canonical_studio_project(story,raw)
        final_story, final_native=parse_studio_project(save)
        assert canonical_studio_project(final_story,final_native)==save
        export_document(parse_document(final_native), work / 'preflight-native')
        target=directory/"das-geheimnis-des-leuchtturms.studio.json"
        target.write_text(save,encoding="utf-8")
        return target


if __name__=="__main__":
    print(build_chapter(Path(sys.argv[1])))
