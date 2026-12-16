import unittest

from check_bom import mpn_value


class PartNumberValueTest(unittest.TestCase):
    def test_smd_resistor_value_comes_from_its_part_number(self):
        self.assertEqual(mpn_value('0805W8F4701T5E'), ('R', 4700))

    def test_through_hole_resistor_value_comes_from_its_part_number(self):
        self.assertEqual(mpn_value('MFR0W4F4701A50'), ('R', 4700))

    def test_part_number_without_an_encoded_value_is_not_checked(self):
        self.assertEqual(mpn_value('L7805ABV'), (None, None))


if __name__ == '__main__':
    unittest.main()
