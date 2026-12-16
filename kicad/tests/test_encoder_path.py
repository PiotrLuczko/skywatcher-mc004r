import unittest

import netlist
import part_numbers
from encoder_path import misrouted_encoder_lines, parse_ohms, wrong_amplifier_gains
from tests.helpers import BOARD_PART_LISTS, net_map


def fitted_resistors(parts):
    return {p['ref']: parse_ohms(p['value']) for p in parts
            if p['lib'] == 'Device:R' and p['ref'] not in part_numbers.DNP}


class EncoderPathTest(unittest.TestCase):
    def test_encoder_lines_through_factory_bridges_match_the_original(self):
        for board, parts in BOARD_PART_LISTS.items():
            with self.subTest(board=board):
                self.assertEqual(misrouted_encoder_lines(net_map(parts)), [])

    def test_crossed_bridges_are_reported(self):
        nets = net_map(netlist.PARTS)
        nets[('JP4', '2')], nets[('JP4', '4')] = nets[('JP4', '4')], nets[('JP4', '2')]
        self.assertEqual({line.split(':')[0] for line in misrouted_encoder_lines(nets)}, {'U5.23', 'U5.24'})

    def test_gain_is_eleven_on_the_definition(self):
        for board, parts in BOARD_PART_LISTS.items():
            with self.subTest(board=board):
                self.assertEqual(wrong_amplifier_gains(net_map(parts), fitted_resistors(parts)), [])


if __name__ == '__main__':
    unittest.main()
