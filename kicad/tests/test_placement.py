import unittest

from tests.helpers import HAS_KICAD

STRIP = (133.0, 13.0, 149.0, 155.0)
SERVICE_PARTS = {'JP4', 'C25'}
INSIDE_THE_STRIP = (135.0, 20.0, 145.0, 30.0)
ACROSS_THE_STRIP_EDGE = (125.0, 20.0, 135.0, 30.0)
AWAY_FROM_THE_STRIP = (100.0, 20.0, 110.0, 30.0)


@unittest.skipUnless(HAS_KICAD, 'pcbgen needs KiCad (pcbnew)')
class ReservedAreaTest(unittest.TestCase):
    def setUp(self):
        import pcbgen
        self.respects = pcbgen.respects_reserved_area
        self.area = (STRIP, SERVICE_PARTS)

    def test_a_part_the_area_is_reserved_for_goes_inside_it(self):
        self.assertTrue(self.respects(INSIDE_THE_STRIP, 'JP4', self.area))

    def test_a_part_the_area_is_reserved_for_may_not_stick_out_of_it(self):
        self.assertFalse(self.respects(ACROSS_THE_STRIP_EDGE, 'JP4', self.area))
        self.assertFalse(self.respects(AWAY_FROM_THE_STRIP, 'C25', self.area))

    def test_any_other_part_stays_out_of_the_area(self):
        self.assertTrue(self.respects(AWAY_FROM_THE_STRIP, 'U7', self.area))
        self.assertFalse(self.respects(ACROSS_THE_STRIP_EDGE, 'U7', self.area))

    def test_without_a_reserved_area_every_place_is_allowed(self):
        self.assertTrue(self.respects(ACROSS_THE_STRIP_EDGE, 'U7', None))


if __name__ == '__main__':
    unittest.main()
