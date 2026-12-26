import unittest
from pathlib import Path

import netlist_smd
import netlist_tht
import part_numbers
from variants import VARIANTS, parse_build_args

KICAD = Path(__file__).resolve().parent.parent


class BuildArgumentsTest(unittest.TestCase):
    def test_no_arguments_build_the_smd_board(self):
        self.assertEqual(parse_build_args([]), ([VARIANTS['smd4']], ''))

    def test_old_route_call_still_routes_the_smd_board(self):
        self.assertEqual(parse_build_args(['route']), ([VARIANTS['smd4']], 'route'))

    def test_all_selects_every_board(self):
        self.assertEqual(parse_build_args(['all', 'check']), (list(VARIANTS.values()), 'check'))

    def test_unknown_word_is_refused(self):
        with self.assertRaises(SystemExit):
            parse_build_args(['rout'])


class SmdVariantTest(unittest.TestCase):
    def test_smd_files_stay_where_they_were(self):
        smd = VARIANTS['smd4']
        self.assertEqual(smd.pcb, KICAD / 'mc004r' / 'smd_4layer' / 'mc004r_smd4.kicad_pcb')
        self.assertEqual(smd.order_directory, KICAD / 'mc004r' / 'orders' / 'pcbway' / 'smd_4layer')

    def test_smd_parts_are_the_4_layer_list(self):
        self.assertIs(VARIANTS['smd4'].parts(), netlist_smd.PARTS4)

    def test_smd_order_uses_the_smd_part_numbers(self):
        self.assertIs(VARIANTS['smd4'].part_numbers(), part_numbers.LCSC)

    def test_smd_order_buys_the_alt_az_shunt_on_its_own_line(self):
        self.assertEqual(set(VARIANTS['smd4'].accessories()), {'ALT/AZ'})

    def test_smd_ceramic_c3_uses_unpolarized_symbol(self):
        c3 = next(p for p in netlist_smd.PARTS4 if p['ref'] == 'C3')
        self.assertEqual(c3['lib'], 'Device:C')


class ThroughHoleVariantTest(unittest.TestCase):
    def test_tht_files_have_their_own_folder(self):
        tht = VARIANTS['tht']
        self.assertEqual(tht.pcb, KICAD / 'mc004r' / 'tht_2layer' / 'mc004r_tht.kicad_pcb')
        self.assertEqual(tht.order_directory, KICAD / 'mc004r' / 'orders' / 'pcbway' / 'tht_2layer')

    def test_tht_parts_are_the_through_hole_list(self):
        self.assertIs(VARIANTS['tht'].parts(), netlist_tht.PARTS_THT)

    def test_tht_order_uses_the_through_hole_part_numbers(self):
        self.assertIs(VARIANTS['tht'].part_numbers(), part_numbers.LCSC_THT)

    def test_tht_order_buys_the_through_hole_accessories(self):
        self.assertIs(VARIANTS['tht'].accessories(), part_numbers.ACCESSORIES_THT)

    def test_tht_electrolytic_c3_uses_polarized_symbol(self):
        c3 = next(p for p in netlist_tht.PARTS_THT if p['ref'] == 'C3')
        self.assertEqual(c3['lib'], 'Device:C_Polarized')


if __name__ == '__main__':
    unittest.main()
