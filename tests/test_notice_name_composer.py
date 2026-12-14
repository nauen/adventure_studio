from unittest import TestCase

from adventure_studio.studio_notice_composer import complete_notice_parts, notice_name_choices, part_label
from check_v6_linked_notice_names import fixture, ROOM


class NoticeNameComposerTest(TestCase):
    def test_existing_composer_resolves_friendly_target_names_and_roundtrips_typed_parts(self):
        from adventure_studio.studio_notice_composer import notice_part_from_choice

        raw = fixture()
        options = {value: label for label, value in notice_name_choices(raw, ROOM)}
        selected = ("verb-name:Open", "object-name:StatusPanel", "actor-name:Ego")
        expected = ("[Aktionsname: Öffnen]", "[Objektname: Alarm quittieren]", "[Figurenname: Spielfigur]")
        parts = tuple(notice_part_from_choice(ref) for ref in selected)
        self.assertEqual(tuple(part_label(part, options) for part in parts), expected)
        self.assertEqual(complete_notice_parts("", None, "", parts), parts)
        self.assertNotIn("object-name:StatusPanel", {v for _, v in notice_name_choices(raw, "Control")})
