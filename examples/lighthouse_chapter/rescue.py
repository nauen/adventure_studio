"""Diegetic harbour chart and readable light pulse."""
from PIL import Image, ImageDraw

from .art import CREAM, DARK, GOLD, INK, RUST, WOOD, poly

_GLYPHS = {
    "A": (2,5,7,5,5), "B": (6,5,6,5,6), "C": (3,4,4,4,3), "E": (7,4,6,4,7),
    "F": (7,4,6,4,4), "H": (5,5,7,5,5), "I": (7,2,2,2,7),
    "N": (5,7,7,7,5), "O": (2,5,5,5,2), "R": (6,5,6,5,5),
    "S": (3,4,2,1,6), "T": (7,2,2,2,2), "W": (5,5,7,7,5),
    "Z": (7,1,2,4,7), " ": (0,0,0,0,0),
}


def _lettering(draw, x, y, text, color, size=1):
    for char in text:
        for dy, row in enumerate(_GLYPHS[char]):
            for dx in range(3):
                if row & (4 >> dx):
                    left, top = x+dx*size, y+dy*size
                    draw.rectangle((left,top,left+size-1,top+size-1),fill=color)
        x += 4*size


def chart():
    """Both official signals, with non-color labels and recognizably different routes."""
    im=Image.new("RGBA",(192,118),(0,0,0,0))
    d=ImageDraw.Draw(im)
    poly(d,[(4,1),(190,7),(186,115),(1,117)],DARK,INK)
    poly(d,[(7,6),(184,10),(181,109),(5,112)],'#c0a27a',WOOD)
    d.rectangle((19,27,168,83),fill='#587473',outline=WOOD)
    poly(d,[(19,27),(57,27),(66,41),(50,47),(64,56),(56,64),(30,70),(19,76)],WOOD)
    d.line([(28,73),(63,70),(74,59),(109,54),(156,49)],fill=CREAM,width=2)
    d.line([(28,77),(67,75),(85,70),(116,72),(159,77)],fill=GOLD,width=2)
    for x,y in ((70,69),(113,70),(143,76)):
        poly(d,[(x,y-5),(x+3,y),(x,y+5),(x-3,y)],RUST,INK)
    for x,y in ((73,57),(110,53),(142,50)):
        d.ellipse((x-3,y-3,x+3,y+3),fill=CREAM,outline=INK)
    _lettering(d,53,14,"FAHRTZEICHEN",INK,2)
    _lettering(d,21,92,"WEISS",INK,2)
    _lettering(d,102,92,"ROT",INK,2)
    d.ellipse((70,95,76,101),fill=INK)
    d.rectangle((82,96,98,100),fill=INK)
    d.rectangle((132,96,148,100),fill=INK)
    d.ellipse((154,95,160,101),fill=INK)
    return im


def signal_flash():
    """Light visibly crosses the upper landing as the painted shutter moves."""
    im=Image.new("RGBA",(152,65))
    d=ImageDraw.Draw(im)
    poly(d,[(4,55),(151,8),(151,57),(4,60)],(188,129,73,255))
    poly(d,[(4,55),(151,17),(151,46),(4,59)],(224,171,105,255))
    poly(d,[(4,55),(151,26),(151,35),(4,58)],(244,215,164,255))
    d.ellipse((0,48,13,63),fill=(251,224,175,255))
    return im
