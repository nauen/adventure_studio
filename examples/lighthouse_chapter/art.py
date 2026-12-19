"""Original 320/640×200 pixel art for the Lighthouse chapter.

Art is drawn on the native pixel grid. Flat colour clusters, line accents and
seeded texture are intentional; no ScummC demo graphics are used for these assets.
"""
from random import Random

from PIL import Image, ImageDraw

INK = '#151d29'
NIGHT = '#233746'
BLUE = '#314a58'
FOG = '#557678'
MIST = '#91a59a'
SEA = '#335b64'
GLINT = '#63938c'
STONE = '#4d5659'
TILE = '#39434b'
WOOD = '#63484b'
PLANK = '#81574d'
WARM = '#be7c54'
GOLD = '#ecb86a'
CREAM = '#f3d9a1'
RUST = '#a64c49'
DARK = '#292a33'
TEAL = '#396b64'


def poly(d, points, fill, edge=None):
    d.polygon(points, fill=fill, outline=edge)


def stone(d, x0, y0, x1, y1, rng):
    d.rectangle((x0, y0, x1, y1), fill=STONE)
    for y in range(y0 + 5, y1, 7):
        d.line((x0, y, x1, y), fill=TILE)
        for x in range(x0 + (y % 3) * 4, x1, 18):
            d.line((x, y-6, x, y), fill=TILE)
            a = min(x1, x+rng.randrange(3, 10))
            d.line((x, y-5, a, y-5), fill='#5c625e')


def floor(d, width, rng, start=117, vanishing=175):
    d.rectangle((0, start, width-1, 199), fill=TILE)
    for y in (start, start+10, start+23, start+39, start+58, start+80):
        if y >= 200:
            break
        d.line((0, y, width, y), fill=INK)
        d.line((0, y+1, width, y+1), fill=STONE)
    for x in range(-80, width+90, 43):
        d.line(((vanishing+x)//2, start, x, 199), fill='#2c353f')
    for _ in range(width):
        y = rng.randrange(start+3, 200); x = rng.randrange(width)
        d.line((x, y, min(width-1, x+rng.randrange(1, 6)), y), fill=rng.choice([STONE, '#414d53', '#303944']))
    d.rectangle((0, 170, width-1, 199), fill='#222933')
    d.line((0, 170, width-1, 170), fill='#818071')


def glow(d, x, y):
    for radius, color in [(20, '#635748'), (15, '#79654d'), (10, WARM), (6, GOLD)]:
        d.ellipse((x-radius, y-radius, x+radius, y+radius), fill=color)
    d.rectangle((x-3, y-6, x+3, y+5), fill=CREAM, outline=INK)
    d.line((x-5, y-7, x+5, y-7), fill=INK, width=2)
    d.line((x-5, y+6, x+5, y+6), fill=INK, width=2)


def doorway(d, x, y, w=29, h=53):
    d.rectangle((x-3, y-3, x+w+3, y+h), fill=DARK)
    d.rectangle((x, y, x+w, y+h), fill=WOOD, outline=GOLD)
    for i in range(3, w, 5):
        d.line((x+i, y+1, x+i, y+h-1), fill=PLANK)
    for yy in (y+8, y+h-8):
        d.line((x+1, yy, x+w-1, yy), fill=INK, width=2)
    d.ellipse((x+w-7, y+h//2, x+w-4, y+h//2+2), fill=CREAM)


def harbor():
    rng = Random(324)
    im = Image.new("RGB", (640, 200)); d = ImageDraw.Draw(im)
    for y in range(117):
        d.line((0,y,639,y), fill=[NIGHT, BLUE, '#3c5960', FOG, '#6d8984'][min(y//19,4)])
    for _ in range(94):
        x=rng.randrange(640); y=rng.randrange(9,72); w=rng.randrange(6,64)
        poly(d, [(x,y),(x+w//3,y-2),(x+w,y),(x+w-4,y+2),(x+3,y+3)], rng.choice([NIGHT, BLUE, '#3c5960', FOG]))
    poly(d, [(0,72),(20,52),(47,58),(71,43),(91,47),(112,69),(148,65),(175,73),(211,65),(266,72),(285,64),(310,75),(640,73),(640,103),(0,103)], NIGHT)
    # Distant lighthouse and its dark optic.
    poly(d, [(62,73),(67,32),(78,32),(84,73)], MIST, INK)
    for y in (42,55,66):
        poly(d, [(67,y),(79,y),(80,y+4),(66,y+4)], RUST)
    d.rectangle((65,25,81,34), fill=NIGHT, outline=INK)
    poly(d, [(61,25),(73,16),(85,25)], DARK, INK)
    d.line((61,34,85,34), fill=INK,width=2)
    d.rectangle((0,78,639,113), fill=SEA)
    for _ in range(252):
        y=rng.randrange(79,116); x=rng.randrange(640)
        d.line((x,y,x+rng.randrange(3,20),y),fill=rng.choice([GLINT, FOG, BLUE, '#426b70']))
    # Fishing boat, rigging, breakwater.
    poly(d, [(4,98),(85,96),(74,107),(13,107)], RUST, INK)
    d.line((36,98,36,64), fill=INK, width=2); d.line((37,69,67,97),fill=INK)
    poly(d, [(39,70),(60,94),(40,94)], MIST, INK)
    for x in range(0,640,12):
        d.rectangle((x,109,x+5,119), fill=DARK)
    floor(d,640,rng,119,205)
    # Timber workshop flanked by stacked crates and amber glass.
    stone(d, 197,64,298,114,rng)
    poly(d, [(185,66),(221,42),(269,42),(309,66)], DARK, INK)
    for x in range(194,303,7):
        d.line((x,65,(x+235)//2,49), fill='#51424a')
    doorway(d,229,67,31,53)
    for x in (205,274): glow(d,x,80)
    for x,y in [(175,103),(186,95),(296,104),(313,107),(402,105),(458,100)]:
        poly(d, [(x,y),(x+14,y-4),(x+22,y),(x+21,y+12),(x,y+12)], PLANK, INK)
        d.line((x+2,y+2,x+19,y+10),fill=WARM)
    for x in (16,104,333,431,518):
        d.rectangle((x,103,x+4,131), fill=INK)
        d.line((x+1,106,x+1,126),fill=PLANK)
        d.arc((x,111,x+76,133),0,100,fill=WOOD)
    # Diagonal rain accents outside the walkable strip.
    for _ in range(135):
        x=rng.randrange(640); y=rng.randrange(8,109)
        if not (193 < x < 309 and y>44): d.line((x,y,x+3,y-5), fill=rng.choice([FOG,'#446670',GLINT]))
    return im


def interior(kind):
    rng = Random({'Workshop':103,'MachineRoom':104,'LanternRoom':105}[kind])
    im=Image.new("RGB",(320,200), BLUE); d=ImageDraw.Draw(im)
    stone(d,0,9,319,121,rng)
    poly(d, [(0,0),(319,0),(319,13),(257,29),(61,28),(0,12)], INK)
    for x in (4,77,247,309):
        poly(d,[(x,0),(x+7,0),(x+5,119),(x-2,122)],DARK)
    floor(d,320,rng,120,165)
    if kind=='Workshop':
        doorway(d,107,55,39,65); doorway(d,272,55,29,65)
        d.rectangle((15,47,83,93),fill=WOOD,outline=INK,width=2)
        for x,y in ((22,55),(45,60),(70,58),(34,75),(59,76)):
            d.line((x,y,x+6,y+12),fill=GOLD,width=2); d.ellipse((x-2,y-2,x+2,y+2),outline=WARM)
        glow(d,167,61)
        poly(d,[(177,100),(242,100),(259,108),(249,113),(171,113)],PLANK,INK)
        for x in (177,245): d.rectangle((x,113,x+5,135),fill=WOOD,outline=INK)
        for x in range(180,245,8): d.line((x,108,x+6,108),fill=WARM)
        for x,y in ((30,92),(47,102),(59,99)):
            d.ellipse((x,y,x+12,y+6),fill=WARM,outline=INK); d.rectangle((x,y+3,x+12,y+15),fill=WOOD,outline=INK)
    elif kind=='MachineRoom':
        doorway(d,109,59,30,61); doorway(d,270,54,30,66)
        for points in ([(15,48),(67,48),(67,86),(96,86)],[(174,42),(226,42),(226,103),(250,103)]):
            d.line(points, fill=INK,width=11); d.line(points,fill=WOOD,width=8); d.line(points,fill=WARM,width=2)
        d.ellipse((28,59,87,118),fill=DARK,outline=INK,width=3)
        d.ellipse((33,64,82,113),fill=TEAL,outline=WARM,width=2)
        for a,b in [((57,67),(57,108)),((35,89),(80,89)),((42,74),(73,105)),((42,101),(73,74))]: d.line((*a,*b),fill=GOLD,width=2)
        d.ellipse((49,81,65,97),fill=WOOD,outline=INK,width=2)
        poly(d,[(152,46),(201,46),(215,54),(215,127),(202,141),(152,141)],DARK,INK)
        d.rectangle((159,53,204,127),fill=TEAL,outline=INK,width=3)
        for y in range(61,124,8):
            d.line((164,y,199,y),fill=INK,width=2); d.line((164,y+2,199,y+2),fill=GLINT)
    else:
        for x in (18, 88, 158, 228):
            poly(d,[(x,18),(x+52,14),(x+59,83),(x+8,91)],NIGHT,INK)
            poly(d,[(x+4,24),(x+48,20),(x+53,74),(x+12,82)],BLUE)
            for s in range(8,44,10): d.line((x+s,72,x+s+18,36),fill=FOG)
            d.line((x+27,23,x+33,81),fill=INK,width=3)
        doorway(d,113,89,29,31)
        poly(d,[(149,84),(183,84),(193,116),(182,129),(145,129),(136,117)], WOOD, INK)
        for y,w in ((90,33),(104,40),(121,45)): d.line((165-w//2,y,165+w//2,y),fill=WARM,width=3)
        d.ellipse((146,48,184,85),fill=GOLD,outline=INK,width=3)
        for y, color in [(57,WARM),(62,CREAM),(68,GOLD),(73,'#946440')]:
            d.line((151,y,181,y),fill=color,width=3)
        d.line((166,53,170,78),fill=CREAM,width=2)
        d.rectangle((219,81,244,115),fill=TEAL,outline=INK,width=2)
    return im


# Contact, drop, passing and rise, once on each foot. Standing is index 0.
_STRIDE=((0,0),(-4,4),(-2,3),(0,1),(2,-2),(4,-4),(3,-2),(1,0),(-2,2))
_LIFT=((0,0),(0,1),(0,2),(0,3),(0,1),(1,0),(2,0),(3,0),(1,0))
_BOB=(0,0,1,1,-1,0,1,1,-1)


def _frontal_actor(phase, back, keeper, speaking):
    im=Image.new("RGBA",(30,44),(0,0,0,0)); d=ImageDraw.Draw(im)
    coat,shadow,highlight=(RUST,'#682e38','#c36a5b') if keeper else (GOLD,'#9b6845','#eed197')
    offset=_BOB[phase]
    for i,x in enumerate((10,20)):
        rise=_LIFT[phase][i]
        inset=1 if _STRIDE[phase][i] > 0 else 0
        poly(d,[(x-3,26),(x+3,26),(x+3,39-rise),(x+4,42-rise),
                (x-4,42-rise),(x-4,39-rise+inset)], BLUE if i==1 else NIGHT,INK)
        d.line((x-2,40-rise,x+2,40-rise),fill=PLANK)
    def shape(points,fill,edge=None):
        poly(d,[(x,y+offset) for x,y in points],fill,edge)
    shape([(7,16),(12,13),(19,13),(24,17),(25,24),(23,33),(15,34),(7,32),(5,23)],coat,INK)
    shape([(6,18),(9,17),(10,32),(7,32),(5,24)],shadow)
    shape([(20,17),(23,18),(24,24),(21,31),(20,28)],highlight)
    for i,x in enumerate((5,24)):
        arm=max(-2,min(3,_STRIDE[phase][i]//2))+(1 if speaking and i==1 else 0)
        shape([(x-2,19),(x+1,19),(x+2,26+arm),(x,29+arm),(x-3,28+arm)],shadow,INK)
        d.point((x,27+arm+offset),fill='#d79669')
    scarf=CREAM if keeper else RUST
    shape([(10,14),(20,14),(21,17),(11,18)],scarf,INK)
    if back:
        length=6+(_STRIDE[phase][0]>0)
        d.line((13,16+offset,18,19+offset,19+length//2,20+length+offset),fill=scarf,width=2)
        d.line((15,18+offset,16,30+offset),fill=shadow)
    else:
        d.line((15,18+offset,15,32+offset),fill=shadow)
        for y in (22,26,30):
            d.point((16,y+offset),fill=INK)
    shape([(9,7),(20,7),(21,11),(18,15),(13,15),(9,12)],
          '#80594e' if back else '#d79669',INK)
    shape([(7,6),(9,2),(20,2),(23,5),(23,8),(8,8)], BLUE if keeper else TEAL,INK)
    d.line((10,4+offset,18,4+offset),fill=MIST if keeper else GLINT)
    if not back:
        d.point((12,10+offset),fill=INK); d.point((18,10+offset),fill=INK)
        d.rectangle((14,12+offset,17,12+offset+int(speaking)),fill=INK if speaking else '#9d6151')
    return im


def character(phase=0, facing='E', keeper=False, speaking=False):
    if facing in ('N','S'):
        return _frontal_actor(phase,facing=='N',keeper,speaking)
    im=Image.new("RGBA",(30,44),(0,0,0,0)); d=ImageDraw.Draw(im)
    coat,shade,light = (RUST,'#682e38','#c36a5b') if keeper else (GOLD,'#9b6845','#eed197')
    n=phase
    shifts=_STRIDE[n]
    for i,(x,dx,dark) in enumerate(((11,shifts[0],True),(17,shifts[1],False))):
        rise=_LIFT[n][i]
        poly(d, [(x-3,27),(x+4,27),(x+dx+3,39-rise),(x+dx+3,42-rise),
                 (x+dx-5,42-rise),(x+dx-5,39-rise)], NIGHT if dark else BLUE, INK)
        d.line((x+dx-3,40-rise,x+dx+2,40-rise),fill=PLANK)
    poly(d,[(8,14),(18,13),(23,19),(23,29),(18,33),(8,31),(6,25),(5,20)],coat,INK)
    poly(d,[(8,17),(12,17),(10,28),(12,31),(8,31),(6,24)],shade)
    d.line((16,18,17,29),fill=light,width=2); d.point((18,24),fill=INK); d.point((18,27),fill=INK)
    poly(d,[(8,15),(12,13),(21,15),(19,18),(13,17),(9,20)],RUST if not keeper else CREAM,INK)
    x=4 + _STRIDE[n][1]//2 + int(speaking)
    poly(d,[(x+5,17),(x+8,20),(x+5,27),(x+3,28),(x+1,26),(x+2,21)],shade,INK)
    d.line((x+2,26,x+3,27),fill='#d79669')
    poly(d,[(12,5),(21,5),(24,9),(22,10),(21,14),(15,15),(11,12),(10,9)],'#d79669',INK)
    poly(d,[(9,3),(12,1),(18,1),(22,3),(24,6),(26,7),(13,7),(12,10),(9,10)],TEAL if not keeper else BLUE,INK)
    d.line((12,4,19,3),fill=GLINT); d.point((21,8),fill=INK)
    if keeper:
        poly(d,[(7,6),(7,4),(12,2),(22,2),(24,5),(21,8),(15,8),(10,9)],BLUE,INK)
        d.line((9,4,16,3),fill=MIST)
        d.line((8,21,10,27),fill=GOLD,width=2)
        d.line((18,20,20,28),fill=CREAM)
        d.line((15,10,19,14),fill=MIST)
    if speaking and facing!='N':
        d.rectangle((19,11,21,12),fill=INK)
        d.point((20,11),fill=CREAM)
    if facing=='W': return im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return im


def object_image(background, hotspot, tag, opened=False):
    x,y,w,h=hotspot.x,hotspot.y,hotspot.width,hotspot.height
    im=background.crop((x,y,x+w,y+h)); d=ImageDraw.Draw(im)
    if tag in ('HarborNote',):
        poly(d,[(1,12),(5,2),(13,3),(14,12),(9,14)],CREAM,INK)
        for yy in (6,8,10): d.line((6,yy,11,yy+1),fill=WOOD)
    elif tag=='WorkshopKey':
        d.ellipse((1,3,8,10),outline=INK,width=3); d.ellipse((2,4,7,9),outline=GOLD,width=2)
        d.line((7,8,14,12),fill=GOLD,width=3);d.line((12,10,11,13),fill=GOLD,width=2)
    elif tag=='Wire':
        d.ellipse((1,5,13,13),outline=INK,width=3)
        for off in (0,2,4): d.ellipse((2+off,5,13,12),outline=WARM)
        d.line((10,6,14,2),fill=GOLD)
    elif tag in ('BrokenFuse','RepairedFuse'):
        poly(d,[(1,10),(4,5),(13,5),(14,8),(10,12),(2,12)],BLUE,INK)
        d.line((4,7,9,7),fill=MIST);d.line((10,9,13,7),fill=GOLD)
        if tag=='RepairedFuse': d.line((5,8,12,8),fill=WARM)
    elif tag=='LightSwitch':
        d.ellipse((1,1,14,14),fill=WOOD,outline=INK,width=2)
        d.line((7,8,11,11) if opened else (7,8,10,3),fill=CREAM,width=3)
        d.ellipse((2,3,5,6),fill=GOLD if opened else RUST)
    elif tag=='StormBrake':
        d.ellipse((1,3,14,13),fill=DARK,outline=INK,width=2)
        handle=[(9,8),(3,12)] if opened else [(9,8),(10,2)]
        d.line(handle,fill=RUST,width=4)
        d.line(handle,fill='#dc8f6e',width=1)
        d.ellipse((7,7,10,10),fill=GOLD)
    elif tag=='ChannelChart':
        poly(d,[(1,1),(14,2),(13,14),(0,13)],WOOD,INK)
        poly(d,[(3,3),(12,4),(12,12),(2,11)],CREAM)
        d.line((4,9,7,8,7,6,10,5),fill=TEAL)
        d.point((9,9),fill=RUST)
    elif tag=='SignalLever':
        d.rectangle((1,1,14,14),fill=TEAL,outline=INK,width=2)
        d.rectangle((3,4,11,7),fill=GOLD if opened else DARK)
        d.line((7,10,11,13) if opened else (6,12,10,8),fill=CREAM,width=2)
    elif tag=='MaintenanceCard':
        poly(d,[(2,3),(12,1),(14,11),(3,14)],CREAM,INK)
        d.line((5,5,10,4),fill=RUST)
        for yy in (7,9,11): d.line((5,yy,11,yy-1),fill=PLANK)
    elif tag=='LampCover':
        d.ellipse((0,0,w-1,h-1),fill=BLUE,outline=WOOD)
        for yy in (4,7,10): d.line((2,yy,w-3,yy),fill='#4e635f')
    elif tag=='DoorLocalRestorePower':
        d.rectangle((1,1,w-2,h-2),fill=TEAL,outline=INK)
        d.line((4,5,w-5,5),fill=MIST); d.line((3,h-4,w-4,h-4),fill=WOOD)
        d.ellipse((w-7,7,w-4,10),fill=GOLD if opened else RUST)
    elif tag.startswith("AnswerHarborMaster"):
        # Three small, recognizable speech emblems. Hovering names the
        # exact reply in the normal SCUMM action line.
        d.ellipse((0,0,15,12),fill=DARK,outline=CREAM)
        poly(d,[(5,11),(4,15),(9,11)],CREAM)
        if tag.endswith("1"):
            poly(d,[(3,6),(7,6),(12,3),(12,10),(7,8),(3,8)],GOLD)
            d.line((6,8,7,10),fill=GOLD)
        elif tag.endswith("2"):
            poly(d,[(3,8),(5,4),(10,4),(13,8),(10,7),(10,10),(6,10),(6,7)],RUST)
            d.point((8,5),fill=CREAM)
        else:
            d.ellipse((3,4,8,8),outline=GOLD,width=2)
            d.line((7,7,12,9,13,7),fill=GOLD,width=2)
    elif tag.startswith(('Door','Back')):
        if opened:
            poly(d, [(0,0),(w-1,1),(w-1,h-1),(0,h-1)], INK)
            d.line((1,h-1,w-1,h-1),fill=GOLD)
            d.line((w-2,2,w-2,h-2),fill=WARM)
        # Closed and always-open thresholds continue the painted room.
    return im


def _water(d, rng, width, top, bottom):
    """Foam catches the harbor lights in unequal wave bands."""
    for y in range(top, bottom):
        depth = (y-top) / (bottom-top)
        for _ in range(round(10 + 12*depth)):
            x = rng.randrange(width)
            end = x + rng.randrange(2, round(7+30*depth))
            color = rng.choice(('#253843', '#47656c', '#59777c', '#2d4c55', '#304850'))
            poly(d, [(x,y),(end-4,y),(end,y+1),(x+3,y+1)], color)
            if depth > .35 and rng.randrange(5)==0:
                d.line((x+4, y, (x+end)//2+2, y), fill='#78918c')


def _boat(d, x, y, scale=1, lamp=False):
    """Raised wheelhouse, spray across bow, uneven stanchions and rivets."""
    def shape(points, color, outline=None):
        poly(d, [(x+round(px*scale),y+round(py*scale)) for px,py in points], color, outline)
    shape([(0,2),(22,7),(71,9),(107,-2),(97,21),(13,20)], '#202e3a', INK)
    shape([(3,7),(25,12),(69,14),(101,5),(95,12),(71,19),(15,17)], '#9d4c43')
    shape([(20,5),(28,-11),(67,-12),(76,8)], '#bbb190', INK)
    shape([(28,-11),(31,-16),(65,-17),(70,-12)], '#41474c', INK)
    for dx in (32,45,58):
        shape([(dx,-10),(dx+8,-10),(dx+10,-2),(dx,-1)], GOLD if lamp else '#496066', INK)
    shape([(50,-17),(49,-36),(51,-36),(53,-16)], INK)
    shape([(51,-35),(70,-32),(54,-30)], RUST)
    for yy,l,r in ((10,7,28),(22,6,36),(24,-3,14),(20,90,116),(13,101,110)):
        shape([(l,yy),(r-3,yy),(r,yy+1),(l+2,yy+1)], '#8aa5a0')


def dress(im, room):
    """Room-specific set dressing, painted light and a shared indexed grade."""
    d = ImageDraw.Draw(im)
    rng = Random(271 + len(room))
    w,h = im.size
    if room == 'Harbor':
        # Repaint the distance, then composite the near building back on
        # top so sea spray cannot erase parts of its wall and threshold.
        building=im.copy()
        silhouette=Image.new("L",im.size)
        ImageDraw.Draw(silhouette).polygon([(185,66),(221,42),(269,42),(309,66),(298,67),
                                            (298,114),(261,114),(261,121),(229,121),
                                            (229,114),(197,114),(197,66)],fill=255)
        poly(d, [(0,44),(15,41),(46,62),(61,56),(73,68),(105,64),(157,79),(0,86)], '#2a3948')
        poly(d, [(88,75),(114,64),(140,65),(158,56),(175,61),(197,48),(215,53),(222,73),
                 (283,81),(312,75),(373,63),(390,64),(418,76),(0+w,74),(0+w,81),(0,86)], '#405a61')
        _water(d,rng,w,84,108)
        _boat(d,8,98,.85)
        _boat(d,119,82,.29,True)
        im.paste(building,mask=silhouette)
        poly(d,[(118,113),(133,108),(146,111),(146,122),(120,125)],WOOD,INK)
        d.line((119,113,144,111),fill=WARM)
        d.line((13,108,5,129),fill='#af936c',width=2)
        d.line((62,109,91,123),fill='#af936c')
        for x,y in [(15,132),(113,122),(178,126),(293,128),(317,122)]:
            d.arc((x-10,y-4,x+28,y+3),20,330,fill='#86715b',width=2)
            d.line((x+4,y,x+29,y+2), fill=PLANK)
        for x in (213,271,285):
            d.line((x,67,x,112),fill='#9d7860',width=2)
        d.line((192,66,302,66),fill='#b49b77',width=2)
        for x,y in ((198,135),(250,127),(273,131)):
            for j in range(13):
                yy=y+j//2
                d.line((x-j*2,yy,x+4+j*2,yy),fill=rng.choice((STONE, '#817464', '#8e785b')))
    elif room == 'Workshop':
        poly(d, [(16,39),(85,31),(97,47),(86,97),(14,98)], '#433842', INK)
        poly(d, [(24,45),(86,38),(91,57),(77,86),(27,91),(22,75)], '#b39165', INK)
        poly(d, [(27,47),(58,45),(63,56),(52,59),(58,70),(41,86),(30,77)], '#816955')
        d.line([(39,73),(54,74),(54,67),(70,60),(81,52)], fill='#d7bd85',width=2)
        d.ellipse((66,56,71,61), outline=RUST)
        d.line((20,95,88,95),fill=GOLD)
        poly(d,[(68,111),(101,108),(104,113),(71,118)],WOOD,INK)
        d.line((71,114,101,110),fill=WARM)
        for x,y in [(23,95),(42,94),(65,92),(76,91)]:
            d.line((x,y,x+3,y+12),fill=WARM,width=2)
            d.ellipse((x+2,y+7,x+7,y+11),outline=INK)
        d.line((165,17,168,53),fill=INK,width=2)
        poly(d, [(158,55),(176,54),(179,60),(155,60)], '#ac825d', INK)
        for x,y in ((179,106),(209,106),(235,107)):
            d.line((x,y,x+12,y),fill=GOLD)
            d.line((x+3,y+8,x+13,y+8),fill=INK)
        for x in (181, 244):
            d.line((x,116,x-1,132),fill=PLANK)
        d.rectangle((224,36,258,74),fill='#5c4d48',outline=INK,width=3)
        d.rectangle((230,41,252,67),fill='#456168',outline=WARM)
        for x,y in ((232,61),(234,49),(246,58)):
            d.line((x,y,x+4,y-8),fill=MIST)
        d.line((243,42,243,67),fill=DARK,width=2)
    elif room == 'MachineRoom':
        # Tall boiler ribs occlude Mara, as does the imported Studio mask.
        poly(d,[(151,58),(160,44),(199,44),(215,54),(215,127),(202,141),(152,141)],
             '#24353e',INK)
        for x,c in [(154,'#364c54'),(160,'#527272'),(167,'#486164'),(177,'#3e515c'),
                    (188,'#364a56'),(196,'#2d3e4b'),(204,'#576568'),(211,'#756152')]:
            d.line((x,55+(x<160)*7,x,132-(x>202)*5),fill=c,width=3)
            for y in (58,75,92,109,126):
                d.point((x,y),fill=GOLD if x in (160,204) else INK)
        poly(d,[(158,53),(173,48),(201,48),(206,52),(198,55),(161,57)],WARM,INK)
        for x,y in ((86,49),(83,76),(222,58),(219,91),(256,98)):
            d.ellipse((x-5,y-5,x+5,y+5), fill=WOOD,outline=INK,width=2)
            d.ellipse((x-2,y-2,x+2,y+2), fill=MIST)
        d.line((8,128,100,128,141,148),fill='#758183',width=2)
        for x in range(12,104,8):
            d.line((x,128,x-3,134), fill=INK)
    else:
        d.line((0,91,320,86),fill='#927356',width=2)
        d.line((0,100,320,94),fill=INK,width=3)
        for x in (10,78,112,210,265,300):
            d.line((x,93,x,119),fill=DARK,width=2)
        for x,y in ((25,53),(91,48),(195,53),(272,45)):
            d.line((x,y,x+18,y-12),fill='#68817f')
            d.line((x+9,y+10,x+22,y+3),fill='#80958a')
        _boat(d,254,77,.26,True)
        d.line((230,111,270,111,270,100),fill=WARM,width=2)
        d.rectangle((264,99,283,121),fill=WOOD,outline=INK,width=2)
        for points in [[(141,118),(151,96),(183,97),(194,119),(181,129),(145,129)],
                       [(147,115),(153,105),(181,105),(186,115),(180,121),(152,121)]]:
            poly(d,points,PLANK,INK)
        d.ellipse((140,43,188,88),fill='#69574e',outline=INK,width=3)
        d.ellipse((144,46,184,85),fill='#253c49',outline='#be9a6f',width=2)
        for y in range(51,82,4):
            inset = round(abs(y-66)**1.35/6)
            d.line((147+inset,y,181-inset,y),fill=GLINT if y%8==3 else MIST)
        # Warm core is exposed by the switch, not decorative light in a dead optic.
        poly(d,[(160,72),(160,66),(165,64),(174,64),(175,70),(172,76),(164,78)],GOLD)
        d.line((161,69,174,69),fill=CREAM,width=2)
    return im


def frame_lighting(image, room):
    """Vignette and pools of storm/lamplight, then chapter-wide palette reduction."""
    pools = {
        'Harbor': ((234,87,105,.17),(65,79,80,.11)),
        'Workshop': ((167,64,126,.36),(249,106,82,.12)),
        'MachineRoom': ((66,86,94,.20),(233,94,83,.13)),
        'LanternRoom': ((169,61,97,.20),(267,47,83,.14)),
        'Finale': ((102,61,155,.15),),
    }[room]
    rng = Random(image.width)
    # A shallow horizontal brush grain gives flat-painted walls and sea
    # a shared texture without coloring the animated sprite layers.
    rows=tuple(rng.choice((-7,-4,-1,1,4,7)) for _ in range(image.height))
    def shade():
        for i,(r,g,b) in enumerate(image.getdata()):
            x,y=i%image.width,i//image.width
            light=sum(max(0, 1-((x-px)**2+(y-py)**2)/(radius*radius))**1.5*amount
                      for px,py,radius,amount in pools)
            edge = ((x/image.width-.5)**2+.48*(y/image.height-.54)**2)
            grain = rows[y] + rng.choice((-1,0,0,1))
            yield tuple(min(255,max(0,round(c*(.81+.4*light-.26*edge)+gain*light+grain)))
                        for c,gain in ((r,71),(g,40),(b,3)))
    result=Image.new("RGB",image.size)
    result.putdata(list(shade()))
    return result


def finale():
    """Different scale from the playable harbor, for the ferry's answer."""
    rng=Random(1701)
    im=Image.new('RGB',(320,200)); d=ImageDraw.Draw(im)
    for y in range(90):
        d.line((0,y,319,y),fill=(22+y//3,34+y//3,48+y//3))
    for _ in range(220):
        x,y=rng.randrange(320),rng.randrange(4,86); a=rng.randrange(5,70)
        d.line((x,y,x+a,y),fill=rng.choice((NIGHT,BLUE,'#344e5b','#3e5965')))
    d.rectangle((0,88,319,199),fill=SEA)
    _water(d,rng,320,91,199)
    poly(d,[(0,143),(0,93),(23,81),(50,84),(66,73),(104,79),(120,97),
            (97,112),(63,127),(36,143)], '#162a35', INK)
    poly(d,[(10,113),(35,90),(63,79),(90,84),(75,96),(45,107)], STONE)
    poly(d,[(53,84),(59,34),(74,34),(80,85)], MIST, INK)
    poly(d,[(58,45),(75,45),(77,52),(57,52)], RUST)
    poly(d,[(55,68),(77,66),(79,74),(54,77)], RUST)
    poly(d,[(55,33),(66,21),(78,33)], DARK, INK)
    d.rectangle((58,33,76,41),fill=GOLD,outline=INK)
    # Separate atmospheric layers rather than a solid flashlight triangle.
    beam=Image.new("RGB",im.size)
    bd=ImageDraw.Draw(beam)
    poly(bd,[(68,37),(319,50),(319,99)],'#715439')
    poly(bd,[(68,37),(319,61),(319,87)],'#97784a')
    poly(bd,[(68,37),(319,68),(319,77)],'#bf9e62')
    from PIL import ImageChops
    im=ImageChops.screen(im,beam)
    d=ImageDraw.Draw(im)
    d.line((61,38,73,38),fill=CREAM,width=2)
    for x,y in ((217,108),(241,102),(267,111),(275,108)):
        d.line((x,y,x+13,y),fill='#c5a770')
    _boat(d,200,101,.76,True)
    for y in range(148,200):
        fade=(y-148)/51
        for x in range(320):
            color=im.getpixel((x,y))
            d.point((x,y),fill=tuple(round(c*(1-fade*.84)) for c in color))
    return frame_lighting(im,'Finale')
