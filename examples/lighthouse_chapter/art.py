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


def character(phase=0, facing='E', keeper=False):
    im=Image.new("RGBA",(30,44),(0,0,0,0)); d=ImageDraw.Draw(im)
    coat,shade,light = (RUST,'#682e38','#c36a5b') if keeper else (GOLD,'#9b6845','#eed197')
    n=phase
    shifts=[(0,0),(-3,4),(-1,2),(4,-3),(2,-1)][n]
    for x,dx,dark in ((11,shifts[0],True),(17,shifts[1],False)):
        poly(d, [(x-3,27),(x+4,27),(x+dx+3,39),(x+dx+3,42),(x+dx-5,42),(x+dx-5,39)], NIGHT if dark else BLUE, INK)
        d.line((x+dx-3,40,x+dx+2,40),fill=PLANK)
    poly(d,[(8,14),(18,13),(23,19),(23,29),(18,33),(8,31),(6,25),(5,20)],coat,INK)
    poly(d,[(8,17),(12,17),(10,28),(12,31),(8,31),(6,24)],shade)
    d.line((16,18,17,29),fill=light,width=2); d.point((18,24),fill=INK); d.point((18,27),fill=INK)
    poly(d,[(8,15),(12,13),(21,15),(19,18),(13,17),(9,20)],RUST if not keeper else CREAM,INK)
    x=4 + [-0,-1,0,3,1][n]
    poly(d,[(x+5,17),(x+8,20),(x+5,27),(x+3,28),(x+1,26),(x+2,21)],shade,INK)
    d.line((x+2,26,x+3,27),fill='#d79669')
    poly(d,[(12,5),(21,5),(24,9),(22,10),(21,14),(15,15),(11,12),(10,9)],'#d79669',INK)
    poly(d,[(9,3),(12,1),(18,1),(22,3),(24,6),(26,7),(13,7),(12,10),(9,10)],TEAL if not keeper else BLUE,INK)
    d.line((12,4,19,3),fill=GLINT); d.point((21,8),fill=INK)
    if facing=='W': return im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if facing=='N':
        d.rectangle((12,7,22,12),fill=INK)
        d.line((12,15,20,16),fill=shade,width=2)
    if facing=='S':
        d.point((15,9),fill=INK)
        d.line((16,12,20,12),fill='#9d6151')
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
        d.line((7,8,10,3),fill=CREAM,width=3)
        d.point((7,11),fill=RUST)
    elif tag=='LampCover':
        d.ellipse((0,0,w-1,h-1),fill=BLUE,outline=WOOD)
        for yy in (4,7,10): d.line((2,yy,w-3,yy),fill='#4e635f')
    elif tag=='DoorLocalRestorePower':
        d.rectangle((1,1,w-2,h-2),fill=TEAL,outline=INK)
        d.line((4,5,w-5,5),fill=MIST); d.line((3,h-4,w-4,h-4),fill=WOOD)
        d.ellipse((w-7,7,w-4,10),fill=GOLD if opened else RUST)
    elif tag.startswith(('Door','Back')):
        if opened:
            poly(d, [(0,0),(w-1,1),(w-1,h-1),(0,h-1)], INK)
            d.line((1,h-1,w-1,h-1),fill=GOLD)
            d.line((w-2,2,w-2,h-2),fill=WARM)
        # Closed and always-open thresholds continue the painted room.
    return im
