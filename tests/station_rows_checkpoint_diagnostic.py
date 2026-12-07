from pathlib import Path
from hashlib import sha256
import os, shutil, subprocess as sub, sys, time
from PIL import ImageGrab
from adventure_studio.scumm_station_probe import (
    _push_terminal, _walk_click, WINDOW_CLICK, HATCH_CLICK, PANELS, window_indicators_visible, observation, in_room)
from replay_station_look_at import glyph_pixels, ORIGINAL_TEXT, CLUE, SECOND_HINT, park, click

out=Path(sys.argv[2])
out.mkdir(exist_ok=True)
original=Path(sys.argv[1])
game=original/'game'
slot = next(original.glob('both-endings/station-saves-*/tentacle.s01'))
assert sha256(slot.read_bytes()).hexdigest() == 'c02f8433b2ac725b0c49aae6d0c2252debbc7dcaeee3a2d823098db6bf797062'
for name, digest in (
        ('tentacle.000', 'ef7a094817e69cd92fc130faf38d7338a5cceb14c07ab22034016520d0afcb96'),
        ('tentacle.001', '4267962d2cc03d91b4b87aea019e7c66fc8e0b515b85e938f558e5520e7c9c55')):
    assert sha256((game/name).read_bytes()).hexdigest() == digest
shutil.copy(slot, out/'tentacle.s01')
def snap(n):
    img=ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert('RGB')
    img.save(out/f'scummvm-{n}.png')
    return img
def until(n, predicate, timeout=16):
    t=time.monotonic()
    while time.monotonic()<t+timeout:
        snap(n)
        row=observation(out,n)
        if predicate(row):
            print(n, round(time.monotonic()-t,2), flush=True); time.sleep(.8); return
        time.sleep(.09)
    raise RuntimeError(f'{n}: {row}')
def nav(name, loc, room):
    _walk_click(*loc)
    until(name, lambda x: in_room(x,room))
def text_witness(label, kind, expected):
    target=PANELS["status"][2]
    base=snap(label+'-baseline')
    areas=(ORIGINAL_TEXT,CLUE,SECOND_HINT)
    counts=[glyph_pixels(base,a) for a in areas]
    if kind=='right':
        sub.run(['xdotool','mousemove',*map(str,target)],check=True)
        time.sleep(.24)
        sub.run(['xdotool','click','3'],check=True)
    else:
        click((335,534))
        time.sleep(.33)
        snap(label+'-verb')
        click(target)
    park()
    peak=[0,0,0]
    for i in range(140):
        im=ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert('RGB')
        v=[glyph_pixels(im,a)-b for a,b in zip(areas,counts)]
        if any(x>y for x,y in zip(v,peak)): im.save(out/f'{label}-new-peak-{i:03}.png')
        peak=list(map(max,peak,v))
        if v[expected]>=200:
            print(label, v, flush=True)
            time.sleep(3)
            return
        time.sleep(.045)
    print(label, peak, flush=True)
    snap(label+'-missing')
    raise AssertionError(label)
with (out/'vm.log').open('w') as log:
    p=sub.Popen(['scummvm',f'--path={game}',f'--savepath={out}',f'--config={out}/scummvm.ini',
                  '--save-slot=1','--music-driver=fluidsynth','--soundfont=/usr/share/sounds/sf2/TimGM6mb.sf2',
                  'tentacle'], stdout=log, stderr=sub.STDOUT, env={**os.environ,'SDL_AUDIODRIVER':'disk','SDL_DISKAUDIOFILE':str(out/'game.raw')})
    try:
        until('loaded-airlock', lambda f: in_room(f,'airlock'))
        time.sleep(3)
        _push_terminal(*WINDOW_CLICK)
        until('window',lambda f: in_room(f,'airlock') and window_indicators_visible(f['window'],'active',components=f['window_components']))
        _push_terminal(*HATCH_CLICK)
        until('hatch',lambda f: in_room(f,'airlock') and window_indicators_visible(f['window'],'idle',True,components=f['window_components']))
        nav('reactor-initial',(448,400),'reactor')
        nav('airlock-again',(768,400),'airlock')
        nav('reactor-again',(448,400),'reactor')
        nav('service',(448,400),'service')
        # Don't alter the running verb by issuing a competing WalkTo.
        passed = []
        for method in ('right', 'bar'):
            try:
                text_witness(method + '-look-open', method, 2)
            except AssertionError as error:
                print(f'Missed: {error}', flush=True)
            else:
                passed.append(method)
        assert passed, 'No genuine input triggered the third-condition hint'
    finally:
        if p.poll() is None: p.terminate()
        p.wait(timeout=10)
