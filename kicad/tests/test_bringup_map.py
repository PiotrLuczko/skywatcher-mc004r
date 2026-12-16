import importlib.util
import unittest

import led_labels

HAS_KICAD = importlib.util.find_spec('pcbnew') is not None


@unittest.skipUnless(HAS_KICAD, 'bringup_map needs KiCad (pcbnew)')
class BringUpTextTest(unittest.TestCase):
    def setUp(self):
        import bringup_map
        self.bringup_map = bringup_map

    def test_the_through_hole_steps_name_the_leds_as_printed_on_that_board(self):
        steps = '\n'.join(self.bringup_map.bringup_steps(led_labels.THT))
        self.assertIn('LEDs 12V IN, 5V, 5V PIC, 5V ENC, 12V MOT, 12V OUT light up', steps)
        self.assertIn('ENC1 and ENC4 blink (axis)', steps)
        self.assertIn('MOT > or MOT < lights', steps)

    def test_the_smd_steps_name_the_leds_as_printed_on_that_board(self):
        steps = '\n'.join(self.bringup_map.bringup_steps(led_labels.SMD))
        self.assertIn('LEDs IN, 5V, PIC, ENC, MOT, OUT light up', steps)

    def test_each_led_description_starts_with_its_label_on_the_board(self):
        for board, labels in led_labels.BY_BOARD.items():
            descriptions = self.bringup_map.led_descriptions(labels)
            for ref, label in labels.items():
                with self.subTest(board=board, led=ref):
                    self.assertTrue(descriptions[ref].startswith(f'{label}: '), descriptions[ref])


if __name__ == '__main__':
    unittest.main()
