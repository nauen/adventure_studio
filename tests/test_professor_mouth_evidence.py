import unittest

from PIL import Image, ImageDraw

from professor_mouth_evidence import CLOSED, COAT, COAT_CONTROL, MOUTH, OPEN, SKIN_CONTROL, measure_professor_mouth


def frame(color):
    result = Image.new("RGB", (1024,768), (0,0,0))
    draw = ImageDraw.Draw(result)
    for (x0,y0,x1,y1), fill in ((MOUTH,color),(SKIN_CONTROL,CLOSED),(COAT_CONTROL,COAT)):
        draw.rectangle((x0,y0,x1-1,y1-1), fill=fill)
    return result


class ProfessorMouthWitnessTest(unittest.TestCase):
    def test_detects_close_and_open_without_accepting_dialogue_or_scene_mismatch(self):
        self.assertEqual(measure_professor_mouth(frame(CLOSED)).phase,"closed")
        result = frame(OPEN)
        witness = measure_professor_mouth(result)
        self.assertEqual((witness.phase,witness.open_pixels),("open",48))
        ImageDraw.Draw(result).rectangle((506,374,518,380), fill=(0,0,0))
        self.assertIsNone(measure_professor_mouth(result))
        self.assertIsNone(measure_professor_mouth(frame((255,128,64))))
        self.assertIsNone(measure_professor_mouth(Image.new("RGB",(320,200))))
