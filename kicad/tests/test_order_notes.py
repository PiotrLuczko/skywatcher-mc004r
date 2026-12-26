import unittest

import led_labels
import part_numbers
from order_notes import BoardOrder, assembly_notes, order_guide
from variants import VARIANTS

ORDER = BoardOrder(size='150 x 166 mm', unique_parts=40, smd_parts=0, tht_parts=150)
# the shorter the notes, the more likely the factory reads all of them (they take about 1400 characters)
ASSEMBLY_NOTES_LIMIT = 1500
# what the factory must not miss, per board
ESSENTIALS = {
    'smd4': ('DO NOT SUBSTITUTE', 'pins 1-2 (ALT)', 'pins 2-3 (AZ)', 'D3 is fitted', 'JP6', 'BLANK', 'VIPPO',
             'bidirectional'),
    'tht': ('DO NOT SUBSTITUTE', 'pins 1-2 (ALT)', 'pins 2-3 (AZ)', 'D3 is fitted', 'JP6', 'BLANK', 'SOCKETS',
            'free of solder', 'bidirectional', 'tab down'),
}


class OrderNotesTest(unittest.TestCase):
    def test_every_board_has_assembly_notes_and_an_order_guide(self):
        for key in VARIANTS:
            with self.subTest(board=key):
                self.assertIn('ASSEMBLY NOTES', assembly_notes(key, ORDER))
                self.assertIn('PCBWay', order_guide(key, ORDER))

    def test_tht_order_guide_lists_the_parts_whose_numbers_were_not_confirmed(self):
        guide = order_guide('tht', ORDER)
        for value, reason in part_numbers.NOT_CHECKED_THT.items():
            with self.subTest(value=value):
                self.assertIn(f'{value}: {reason}', guide)

    def test_assembly_notes_name_every_empty_pad(self):
        for key in VARIANTS:
            with self.subTest(board=key):
                notes = assembly_notes(key, ORDER)
                self.assertTrue(all(ref in notes for ref in part_numbers.DNP))

    def test_tht_assembly_notes_ask_for_the_chips_in_sockets(self):
        self.assertIn('SOCKET', assembly_notes('tht', ORDER))

    def test_assembly_notes_keep_what_the_factory_must_not_miss(self):
        for key, essentials in ESSENTIALS.items():
            notes = assembly_notes(key, ORDER)
            for essential in essentials:
                with self.subTest(board=key, essential=essential):
                    self.assertIn(essential, notes)

    def test_assembly_notes_point_to_every_accessory_line_of_the_bom(self):
        for key, variant in VARIANTS.items():
            notes = assembly_notes(key, ORDER)
            for name, _, _ in (a for lines in variant.accessories().values() for a in lines):
                with self.subTest(board=key, accessory=name):
                    self.assertIn(name.split(' DIP-')[0], notes)

    def test_assembly_notes_stay_short(self):
        for key in VARIANTS:
            with self.subTest(board=key):
                self.assertLessEqual(len(assembly_notes(key, ORDER)), ASSEMBLY_NOTES_LIMIT)

    def test_every_order_guide_has_the_alt_board_check_its_j9_pin_1_against_ground(self):
        for key in VARIANTS:
            with self.subTest(board=key):
                self.assertIn('pin 1 of header J9 has continuity to ground', ' '.join(order_guide(key, ORDER).split()))

    def test_order_guide_names_the_leds_as_its_board_prints_them(self):
        for key, labels in led_labels.BY_BOARD.items():
            with self.subTest(board=key):
                self.assertIn(f'LEDs {labels["D18"]} / {labels["D10"]} / {labels["D23"]}', order_guide(key, ORDER))

    def test_a_failed_encoder_continuity_check_points_to_jp4_instead_of_stopping_the_order(self):
        for key in VARIANTS:
            with self.subTest(board=key):
                guide = order_guide(key, ORDER)
                self.assertNotIn('do not order', guide)
                self.assertIn('rewire JP4', guide)

    def test_tht_order_guide_warns_that_the_motor_driver_is_not_rated_for_frost(self):
        self.assertIn('U6 (ST L293D) is rated 0..70 C', order_guide('tht', ORDER))

    def test_tht_order_guide_names_the_jacks_not_rated_for_minus_40(self):
        guide = order_guide('tht', ORDER)
        self.assertIn('the DC jack J2 (-25..70 C)', guide)
        self.assertIn('the RJ12 jack J4 (-25..90 C)', guide)

    def test_tht_order_form_counts_the_through_hole_parts(self):
        self.assertIn('Number of Through-Hole Parts | **150**', order_guide('tht', ORDER))

    def test_order_guides_use_english_quotes_only(self):
        for key in VARIANTS:
            with self.subTest(board=key):
                guide = order_guide(key, ORDER)
                self.assertNotIn('„', guide)
                self.assertNotIn('”', guide)

    def test_smd_order_guide_lists_all_five_parts_without_lcsc_numbers(self):
        guide = order_guide('smd4', ORDER)
        self.assertIn('J2, J4, J5 and the headers J7, J9 have no LCSC numbers', guide)


if __name__ == '__main__':
    unittest.main()
