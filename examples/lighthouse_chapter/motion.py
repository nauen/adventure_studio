"""Palette bands and moving hardware authored for the lighthouse rescue."""
from math import cos, sin, tau
from random import Random

from PIL import Image, ImageDraw

from .art import CREAM, DARK, GLINT, GOLD, INK, NIGHT, PLANK, WOOD, poly

# Shared artwork stops before these indices. In the Harbor these colors
# belong only to the reflection ribbons, never to costumes or object art.
SURF_FIRST = 247
SURF_COLORS = ((28,49,74),(34,58,87),(42,70,102),(59,91,122),
               (112,142,163),(84,114,141),(51,82,117),(37,64,96))
SURF_CYCLE = "Brandung"


def surf_indices(image):
    """Mark the leading crests of advancing waves on the native pixel grid."""
    rng = Random(506)
    width, height = image.size
    result = Image.new("L", (width,height))
    d = ImageDraw.Draw(result)
    # Concentrate on open water and avoid the boat, chart, props and doorway.
    spans = ((96, 123, 106), (149, 181, 96), (315, 339, 105), (348, 617, 105))
    for left,right,bottom in spans:
        for index in range((right-left)//2):
            x = rng.randrange(left,right-6)
            y = rng.randrange(88,bottom)
            length = min(right-x,rng.randrange(4,17))
            shift = rng.randrange(8)
            for dx in range(length):
                phase = (shift + dx//3 + (y//3)) % len(SURF_COLORS)
                d.point((x+dx,y+(dx>length*2//3)),fill=SURF_FIRST+phase)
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
