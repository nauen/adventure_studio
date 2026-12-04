import unittest

from adventure_studio.localization import CharsetPlan, encode_scumm_literal
from adventure_studio.scumm_assets import _scumm_string


class PlainScummTextTest(unittest.TestCase):
    def test_percent_in_plain_authored_text_is_not_source_markup(self):
        for text, literal in (("Battery at 100%.", '"Battery at 100%%."'),
                              ("Pattern: %s", '"Pattern: %%s"'),
                              ("%", '"%%"')):
            with self.subTest(text=text):
                self.assertEqual(_scumm_string(text), literal)
                self.assertEqual(encode_scumm_literal(text, CharsetPlan(())), literal)
