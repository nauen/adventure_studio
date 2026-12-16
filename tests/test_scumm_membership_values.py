"""Small independent boundary and ambiguity witnesses for membership."""
import unittest

from adventure_studio.scumm_membership import (
    intersect_domains, intersect_ranges, membership_ranges, membership_text, membership_values,
)


class MembershipValuesTest(unittest.TestCase):
    def test_records_author_order_and_signed_values(self):
        self.assertEqual(membership_text(" 41\r\n-9\r\n\r\n7\r\n41\r\n0"), (41, -9, 7, 41, 0))
        self.assertEqual(membership_values([-32768, 32767]), (-32768, 32767))
        self.assertEqual(len(membership_values(list(range(100)))), 100)
        self.assertEqual(membership_text(""), ())
        for items in (list(range(101)), [32768], [-32769], [True], [7.0], "7"):
            with self.subTest(items=items), self.assertRaises(ValueError):
                membership_values(items)

    def test_does_not_close_gaps_or_depend_on_duplicates(self):
        domains = membership_ranges((41, 7, 83, 7, 84))
        self.assertEqual(domains, ((7, 7), (41, 41), (83, 84)))
        self.assertEqual(intersect_ranges(domains, ((12, 12),)), ())
        self.assertEqual(intersect_ranges(domains, ((7, 7), (42, 32767))), ((7, 7), (83, 84)))
        self.assertEqual(intersect_ranges(domains, ((40, 42),)), ((41, 41),))

    def test_multiple_independent_fields_need_no_cartesian_expansion(self):
        sparse = membership_ranges(tuple(range(0, 200, 2)))
        code, slot, score = ("variable", "Code"), ("variable", "Lesefach"), ("variable", "Score")
        left = {code: sparse, slot: ((1, 2),)}
        right = {score: sparse, slot: ((2, 4),)}
        self.assertEqual(intersect_domains(left, right), {code: sparse, score: sparse, slot: ((2, 2),)})
        self.assertIsNone(intersect_domains(left, {slot: ((3, 10),)}))
        self.assertEqual(membership_ranges(()), ())
        self.assertIsNone(intersect_domains({code: ()}, {score: sparse}))
