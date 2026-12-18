"""Follow the authored Lighthouse solution using only Stock ScummVM input."""
import json
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import Image, ImageChops

from adventure_studio.scumm_dialogue_probe import _capture, _click, _push_terminal, _walk_click
from adventure_studio.scumm_project import parse_document


def play(archive, output):
    output.mkdir(parents=True, exist_ok=True)
    data = output / 'game'
    data.mkdir(exist_ok=True)
    with ZipFile(archive) as source:
        for name in ('tentacle.000', 'tentacle.001', 'project.json'):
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

    def room_is(im, name):
        room=room_data[name]; w=room.geometry.room_width
        points=[(x,y) for x in (8,30,68,109,184,223,277,309) for y in (16,29,59,80)]
        return sum(close(im.getpixel(at(x,y)), room.palette[room.pixels[y*w+x]]) for x,y in points)>=22

    def different(a,b,region):
        return sum(1 for c in ImageChops.difference(a.crop(region),b.crop(region)).getdata() if max(c)>15)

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
        click((330,560)); click(at(160,105))

    def use(*coords):
        click((408,506))
        for xy in coords: click(xy)

    inv=(528,500,830,581)
    with (output/'scummvm.log').open('w') as log:
        process=subprocess.Popen(['scummvm','--subtitles','--path='+str(data.resolve()),'tentacle'],
                                 stdout=log, stderr=subprocess.STDOUT)
        try:
            harbor=await_frame('01-harbor',lambda im:room_is(im,'Harbor'),40)
            assert different(harbor,Image.new('RGB',harbor.size,(0,0,0)),(192,184,832,450))>30000
            talk()
            await_frame('02-fenna',lambda im:different(harbor,im,inv)>70,40)
            use((552,520),at(248,108))
            time.sleep(2.5)
            _walk_click(*at(248,108))
            workshop=await_frame('03-workshop',lambda im:room_is(im,'Workshop'))
            for label,point in [('wire',(93,108)),('fuse',(198,108))]:
                before=frame(label+'-before')
                click((328,506)); click(at(*point))
                await_frame(label,lambda im:different(before,im,inv)>65)
            before=frame('recipe-before')
            use((632,520),(712,520))
            # The stock inventory has two columns: if the three icons occupy
            # two rows, slots two and three are the second column and next row.
            if different(before,frame('recipe-probe'), inv)<65:
                use((632,520),(552,552))
            await_frame('04-fuse-repaired',lambda im:different(before,im,inv)>120)
            before=frame('power-before')
            use((632,520),at(32,108))
            await_frame('05-power',lambda im:different(before,im,inv)>65)
            _walk_click(*at(288,108))
            await_frame('06-machine',lambda im:room_is(im,'MachineRoom'))
            _walk_click(*at(288,108))
            lantern=await_frame('07-lantern',lambda im:room_is(im,'LanternRoom'))
            _push_terminal(*at(232,108))
            await_frame('08-light',lambda im:different(lantern,im,(512,312,544,344))>85)
            for name in ('MachineRoom','Workshop','Harbor'):
                _walk_click(*at(128,108))
                await_frame('return-'+name,lambda im:room_is(im,name))
            talk()
            assert process.wait(timeout=45)==0
        except BaseException:
            if process.poll() is None: frame('failure')
            raise
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=6)
    (output/'completed.json').write_text(json.dumps({'passed':True,'ending':'Fenna','engine':'stock ScummVM'}))


if __name__=='__main__':
    play(Path(sys.argv[1]),Path(sys.argv[2]))
