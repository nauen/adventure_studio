"""Small, held acting poses for Fenna's handoff and release of tension."""
from PIL import Image, ImageDraw

from .art import CREAM, GOLD, INK, MIST, RUST, TEAL, character, poly

SLEEVE = '#682e38'
HAND = '#d79669'
TRIM = '#c36a5b'


def fenna(beat, phase=0, speaking=False):
    """Reuse the established costume's ink, anchors and palette."""
    pose = character(0, "W", keeper=True, speaking=speaking)
    draw = ImageDraw.Draw(pose)
    if beat == "watch":
        # The hand shields her eyes: even in rain she keeps the buoys in view.
        dy = phase
        poly(draw, [(13,18),(9,17),(5,12+dy),(4,7+dy),(8,6+dy),(9,10+dy),(14,13)],
             SLEEVE,INK)
        draw.line((5,7+dy,10,7+dy),fill=HAND,width=2)
        draw.line((9,13+dy,13,16),fill=TRIM)
    elif beat == "note":
        # Head down, both elbows close. Don't wave the note while she weighs it.
        head=pose.crop((2,0,26,15))
        pose.paste(Image.new("RGBA",head.size),(2,0))
        pose.alpha_composite(head,(2,2))
        draw=ImageDraw.Draw(pose)
        y=23-phase
        poly(draw,[(10,17),(7,20),(5,y),(10,y+6),(16,y+5),(16,y+1),(11,24)],
             SLEEVE,INK)
        poly(draw,[(4,y),(15,y-2),(17,y+5),(6,y+7)],CREAM,INK)
        draw.line((7,y+2,13,y+1),fill=RUST)
        draw.point((9,y+5),fill=HAND)
    elif beat == "key":
        # Pause near her body, then offer the key along her sightline.
        x=(8,5,1)[phase]
        elbow=(9,8,6)[phase]
        poly(draw,[(15,17),(12,17),(elbow,20),(x+3,19),(x+2,22),
                   (elbow,25),(15,24)],SLEEVE,INK)
        draw.line((x+3,20,elbow,22),fill=TRIM,width=2)
        draw.point((x+2,21),fill=HAND)
        draw.ellipse((max(0,x-1),18,x+2,21),outline=GOLD)
        draw.line((x,21,x,25,x+2,25),fill=GOLD)
    elif beat == "release":
        # She first searches the horizon, then drops the paper and opens a hand.
        drop=phase
        poly(draw,[(13,17),(10,18),(7,21+drop),(4,20+2*drop),(3,23+2*drop),
                   (8,26+drop),(13,24)],SLEEVE,INK)
        draw.line((4,22+2*drop,7,23+2*drop),fill=HAND,width=2)
        if phase < 2:
            poly(draw,[(2,23+drop),(8,25+drop),(7,29+drop),(2,27+drop)],CREAM,INK)
        if phase == 2:
            draw.line((11,13,15,12),fill=MIST)
            draw.point((12,13),fill=TEAL)
    else:
        raise ValueError(f"Unknown Fenna acting beat: {beat}")
    return pose
