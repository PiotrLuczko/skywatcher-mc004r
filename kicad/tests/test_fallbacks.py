import unittest

import part_numbers
from fallbacks import factory_state_errors
from tests.helpers import BOARD_PART_LISTS, part, with_changed_part

ENCODER_PINS = ('RB2', 'RB3', 'RB4', 'RB5')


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

    def test_d3_is_fitted_with_its_cathode_behind_r69(self):
        self.assertEqual(part(self.parts, 'D3')['pins'], {'1': 'TX_SRC', '2': 'TX_D3'})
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


class ThroughHoleBoardFallbacksTest(FallbacksOfABoard, unittest.TestCase):
    board, d3_value = 'tht', '1N4148'


class SmdBoardFallbacksTest(FallbacksOfABoard, unittest.TestCase):
    board, d3_value = 'smd4', '1N4148W'


if __name__ == '__main__':
    unittest.main()
