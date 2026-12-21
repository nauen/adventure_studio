"""Palette bands and moving hardware authored for the lighthouse rescue."""
from math import cos, sin, tau
from random import Random

from PIL import Image, ImageDraw

from .art import CREAM, DARK, GLINT, GOLD, INK, NIGHT, PLANK, WOOD, poly

# Shared artwork stops before these indices. In the Harbor these colors
# belong only to the reflection ribbons, never to costumes or object art.
SURF_FIRST = 247
SURF_COLORS = ((45,63,92),(48,68,101),(55,76,108),(65,86,118),
               (78,100,130),(69,91,123),(58,81,113),(50,70,101))
SURF_CYCLE = "Brandung"


def surf_indices(image):
    """Cycle only existing blue foam brushstrokes, not new painted shapes."""
    from PIL import ImageFilter

    result = Image.new("L", image.size)
    water = Image.new("L", image.size)
    ImageDraw.Draw(water).polygon(
        [(0,80),(117,76),(121,81),(155,78),(178,81),(188,78),
         (187,94),(179,94),(149,101),(103,106),(105,94),
         (72,93),(55,85),(33,86),(27,94),(0,100)], fill=1)
    local = image.filter(ImageFilter.BoxBlur(2))
    bounds = water.getbbox()
    for y in range(bounds[1], bounds[3]):
        for x in range(bounds[0], bounds[2]):
            if not water.getpixel((x,y)):
                continue
            r,g,b = image.getpixel((x,y))
            if b < 72 or b-g < 12 or g-r < 3 or b-local.getpixel((x,y))[2] < 9:
                continue
            phase = (x//6 + y//2 + (x//25)*2) % len(SURF_COLORS)
            result.putpixel((x,y), SURF_FIRST+phase)
    return result


def flywheel(phase):
    """Eight pictured orientations of a riveted cast rotor, not a blinking decal."""
    size = 42
    im = Image.new("RGBA",(size,size),(0,0,0,0))
    d = ImageDraw.Draw(im)
    c = (size-1)/2
    d.ellipse((1,1,size-2,size-2), fill=INK, outline=DARK,width=2)
    d.ellipse((4,4,size-5,size-5), outline='#9b6845',width=2)
    d.ellipse((7,7,size-8,size-8), fill=NIGHT, outline=WOOD,width=2)

    def xy(radius, angle):
        return round(c+cos(angle)*radius), round(c+sin(angle)*radius)

    angle = phase*tau/12
    # Uneven material marks and a bright gear tooth make direction readable.
    for arm in range(4):
        a = angle+arm*tau/4
        poly(d,[xy(5,a-.32),xy(16,a-.17),xy(17,a+.15),xy(5,a+.39)],
             '#9b6845' if arm%2==0 else PLANK,INK)
        d.line((xy(8,a),xy(16,a)),fill=GOLD,width=1)
    for bolt in range(12):
        a = angle+bolt*tau/12
        x,y = xy(17.5,a)
        d.ellipse((x-1,y-1,x+1,y+1),fill=GOLD if bolt==0 else WOOD)
    d.ellipse((14,14,27,27),fill=WOOD,outline=INK,width=2)
    d.arc((16,16,24,24),190,285, fill=CREAM)
    d.point(xy(4,angle),fill=GLINT)
    return im


def extended_lever(background_piece):
    """Held spring: silhouette and indicator differ from both resting states."""
    d = ImageDraw.Draw(background_piece)
    d.rectangle((1,1,14,14),fill='#364952',outline=INK,width=2)
    d.rectangle((3,4,11,7),fill=CREAM)
    d.line([(6,11),(9,9),(13,8)],fill='#f0bd74',width=3)
    d.point((11,12),fill=DARK)
    return background_piece


def optic(phase):
    """The silent bulb warms through amber to white, inside the actual lens."""
    from math import sqrt

    im=Image.new("RGBA",(36,36))
    if phase==0:
        ImageDraw.Draw(im).point((17,21),fill=NIGHT)
        return im
    radius=(0,4,8,11,14,16)[phase]
    colors=(WOOD,'#9b6845',GOLD,'#eed197',CREAM)
    d=ImageDraw.Draw(im)
    for y in range(3,34):
        for x in range(3,34):
            distance=sqrt(((x-17)*1.13)**2+((y-20)*.87)**2)
            if distance>radius:
                continue
            if (x+y)%2 and distance>radius*.78:
                continue
            band=min(4,int((1-distance/(radius+1))*6))
            rib=1 if y%5==1 else 0
            d.point((x,y),fill=colors[min(4,band+rib)])
    return im


def native_brush_rows(plate):
    """Fine horizontal paint grain for the native strip compressor.

    Long, straight RGB columns invite a vertical ScummC strip mode that can
    tear these detailed plates in stock ScummVM. The authored grain also
    ties them to the chapter's original hand-drawn rooms.
    """
    rng=Random(601)
    out=Image.new("RGB",plate.size)
    offsets=[rng.choice((-7,-4,-1,1,4,7)) for _ in range(plate.height)]
    out.putdata([tuple(max(0,min(255,c+offsets[i//plate.width])) for c in rgb)
                 for i,rgb in enumerate(plate.getdata())])
    return out
