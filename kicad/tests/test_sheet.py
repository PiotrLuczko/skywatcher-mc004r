import importlib.util
import unittest

HAS_KICAD = importlib.util.find_spec('pcbnew') is not None


@unittest.skipUnless(HAS_KICAD, 'pcbgen needs KiCad (pcbnew)')
class SheetTest(unittest.TestCase):
    def setUp(self):
        import pcbgen
        self.sheet_for = pcbgen.sheet_for

    def test_a_board_of_the_original_size_is_drawn_on_a4(self):
        self.assertEqual(self.sheet_for(63.8, 53.3), 'A4')

    def test_the_through_hole_board_is_drawn_on_a3_so_its_print_is_whole(self):
        self.assertEqual(self.sheet_for(150.0, 166.0), 'A3')


if __name__ == '__main__':
    unittest.main()
