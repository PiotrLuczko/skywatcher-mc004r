import unittest

import part_numbers
from order_notes import BoardOrder, assembly_notes, order_guide
from variants import VARIANTS

ORDER = BoardOrder(size='150 x 166 mm', unique_parts=40, smd_parts=0, tht_parts=150)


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

    def test_tht_order_form_counts_the_through_hole_parts(self):
        self.assertIn('Number of Through-Hole Parts | **150**', order_guide('tht', ORDER))


if __name__ == '__main__':
    unittest.main()
