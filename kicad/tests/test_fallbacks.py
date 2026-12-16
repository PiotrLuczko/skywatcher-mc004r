import unittest

import part_numbers
from fallbacks import LABEL_REACH, LABELS, PartBox, SilkText, factory_state_errors, misplaced_labels
from tests.helpers import BOARD_PART_LISTS, part, with_changed_part

ENCODER_PINS = ('RB2', 'RB3', 'RB4', 'RB5')
# the fallback parts side by side on the top, 10 mm apart
PART_BOXES = {ref: PartBox(side='F', x0=10.0 * i, y0=0.0, x1=10.0 * i + 4, y1=3.0) for i, ref in enumerate(LABELS)}


def labels_below_their_parts():
    """Each fallback label 1 mm under its part, where the board generator puts it."""
    return [SilkText(text=LABELS[ref], side=box.side, x=(box.x0 + box.x1) / 2, y=box.y1 + 1.0)
            for ref, box in PART_BOXES.items()] + [SilkText(text='5V', side='F', x=50.0, y=50.0)]


class FallbacksOfABoard:
    """The fallback tests, run once for each board by the subclasses below."""
    board = ''
    d3_value = ''

    def setUp(self):
        self.parts = BOARD_PART_LISTS[self.board]

    def test_encoder_selector_pairs_each_gate_output_with_its_pic_resistor(self):
        expected_pins = {}
        for pair, pin in enumerate(ENCODER_PINS):
            expected_pins[str(2 * pair + 1)] = f'ENC_{pin}'
            expected_pins[str(2 * pair + 2)] = f'ENC_SEL_{pin}'
        self.assertEqual(part(self.parts, 'JP4')['pins'], expected_pins)
        self.assertEqual([part(self.parts, f'R{64 + i}')['pins'] for i in range(4)],
                         [{'1': f'ENC_SEL_{pin}', '2': f'{pin}_PIN'} for pin in ENCODER_PINS])

    def test_encoder_leds_watch_the_sensor_side(self):
        self.assertEqual([part(self.parts, f'R{85 + i}')['pins']['1'] for i in range(4)],
                         [f'ENC_{pin}' for pin in ENCODER_PINS])

    def test_transmit_selector_bridges_the_new_path_by_default(self):
        selector = part(self.parts, 'JP5')
        self.assertEqual(selector['lib'], 'Jumper:SolderJumper_3_Bridged12')
        self.assertEqual(selector['pins'], {'1': 'TX_Q1', '2': 'TXRX_BUS', '3': 'TX_D3'})
        self.assertEqual(part(self.parts, 'R77')['pins'], {'1': 'TX_Q1', '2': 'Q1_D'})

    def test_d3_is_fitted_with_its_cathode_on_the_tx_pin_as_on_the_original(self):
        self.assertEqual(part(self.parts, 'D3')['pins'], {'1': 'TX_PIC', '2': 'TX_D3'})
        self.assertEqual(part(self.parts, 'D3')['value'], self.d3_value)
        self.assertNotIn('D3', part_numbers.DNP)
        self.assertEqual(part(self.parts, 'R69')['pins'], {'1': 'TX_PIC', '2': 'TX_SRC'})

    def test_receive_bypass_is_open_across_r50(self):
        bypass = part(self.parts, 'JP6')
        self.assertEqual(bypass['lib'], 'Jumper:SolderJumper_2_Open')
        self.assertEqual(bypass['pins'], {'1': 'TXRX_BUS', '2': 'RX_PIC'})
        self.assertEqual(part(self.parts, 'R50')['pins'], {'1': 'TXRX_BUS', '2': 'RX_PIC'})

    def test_ra5_reaches_tp17_through_1k(self):
        self.assertEqual(part(self.parts, 'U5')['pins']['7'], 'RA5_PIN')
        self.assertEqual((part(self.parts, 'R89')['value'], part(self.parts, 'R89')['pins']),
                         ('1k', {'1': 'RA5_PIN', '2': 'RA5_PAD'}))
        self.assertEqual((part(self.parts, 'TP17')['value'], part(self.parts, 'TP17')['pins']), ('RA5', {'1': 'RA5_PAD'}))

    def test_factory_state_is_as_designed(self):
        self.assertEqual(factory_state_errors(self.parts), [])

    def test_open_transmit_bridge_is_reported(self):
        errors = factory_state_errors(with_changed_part(self.parts, 'JP5', lib='Jumper:SolderJumper_3_Open'))
        self.assertTrue(any('JP5' in error for error in errors), errors)

    def test_unfitted_d3_is_reported(self):
        errors = factory_state_errors(self.parts, unfitted={**part_numbers.DNP, 'D3': 'left out'})
        self.assertTrue(any('D3' in error for error in errors), errors)

    def test_new_jumpers_are_bare_copper(self):
        for ref in ('JP4', 'JP5', 'JP6'):
            self.assertTrue(any(kind in part(self.parts, ref)['fp'] for kind in part_numbers.NO_PART), ref)


class FallbackMarksTest(unittest.TestCase):
    def test_each_fallback_has_its_own_label(self):
        self.assertEqual(set(LABELS), {'JP4', 'JP5', 'JP6', 'TP17'})
        self.assertEqual(len(set(LABELS.values())), len(LABELS))

    def test_fallback_labels_differ_from_the_test_point_names(self):
        test_point_names = {p['value'] for p in BOARD_PART_LISTS['tht'] if p['ref'].startswith('TP') and p['ref'] != 'TP17'}
        self.assertFalse(set(LABELS.values()) & test_point_names)

    def test_labels_next_to_their_parts_are_fine(self):
        self.assertEqual(misplaced_labels(labels_below_their_parts(), PART_BOXES), [])

    def test_a_missing_label_is_reported(self):
        texts = [t for t in labels_below_their_parts() if t.text != LABELS['JP6']]
        self.assertEqual(misplaced_labels(texts, PART_BOXES), [f'JP6 label "{LABELS["JP6"]}"'])

    def test_a_label_far_from_its_part_is_reported(self):
        texts = [t._replace(y=PART_BOXES['JP5'].y1 + LABEL_REACH + 1) if t.text == LABELS['JP5'] else t
                 for t in labels_below_their_parts()]
        self.assertEqual(misplaced_labels(texts, PART_BOXES), [f'JP5 label "{LABELS["JP5"]}"'])

    def test_a_label_on_the_other_side_of_the_board_is_reported(self):
        texts = [t._replace(side='B') if t.text == LABELS['JP4'] else t for t in labels_below_their_parts()]
        self.assertEqual(misplaced_labels(texts, PART_BOXES), [f'JP4 label "{LABELS["JP4"]}"'])


class ThroughHoleBoardFallbacksTest(FallbacksOfABoard, unittest.TestCase):
    board, d3_value = 'tht', '1N4148'


class SmdBoardFallbacksTest(FallbacksOfABoard, unittest.TestCase):
    board, d3_value = 'smd4', '1N4148W'


if __name__ == '__main__':
    unittest.main()
