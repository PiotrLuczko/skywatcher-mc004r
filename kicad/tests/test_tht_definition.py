import os
import unittest
from pathlib import Path

import netlist
import part_numbers
from sexpr import find, parse
from tests.helpers import BOARD_PART_LISTS, part

KICAD_FOOTPRINTS = Path(os.environ.get('KICAD9_FOOTPRINT_DIR', '/usr/share/kicad/footprints'))
# body width "A max" in mm, Bourns MF-R datasheet (www.bourns.com/docs/Product-Datasheets/mfr.pdf, read 2026-12-16)
BOURNS_MF_R_BODY_WIDTH = {'MF-R010': 7.4, 'MF-R020': 7.4, 'MF-R050': 7.9, 'MF-R075': 10.4, 'MF-R160': 10.2, 'MF-R185': 12.0}
COURTYARD_CLEARANCE = 0.25    # IPC-7351 nominal, on each side of the body

POWER_JUMPERS = ('J13', 'J14', 'J15', 'J16', 'J17')
SMD_JUMPER_FOOTPRINT = 'Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm'
# footprints of the SMD board before the shared parts moved into netlist.py (2026-12-16): they must not change
SMD_FOOTPRINTS_BEFORE_THE_MOVE = {
    'J2': 'MC004R:BarrelJack_SameSky_PJ-006A_Vertical',
    'J4': 'MC004R:RJ12_OST_PJ012-6P6CX_Vertical',
    'J5': 'Connector_RJ:RJ45_OST_PJ012-8P8CX_Vertical',
    'J9': 'Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical_SMD_Pin1Right',
    **{ref: SMD_JUMPER_FOOTPRINT for ref in POWER_JUMPERS},
}
THT_JACK_FOOTPRINTS = {
    'J2': 'MC004R:BarrelJack_SameSky_PJ-006A_Vertical',
    'J4': 'MC004R:RJ12_OST_PJ012-6P6CX_Vertical',
    'J5': 'Connector_RJ:RJ45_OST_PJ012-8P8CX_Vertical',
}


class ThroughHoleDefinitionTest(unittest.TestCase):
    def setUp(self):
        self.tht_parts = BOARD_PART_LISTS['tht']

    def test_moving_shared_footprints_leaves_the_smd_board_unchanged(self):
        smd_parts = BOARD_PART_LISTS['smd4']
        self.assertEqual({ref: part(smd_parts, ref)['fp'] for ref in SMD_FOOTPRINTS_BEFORE_THE_MOVE},
                         SMD_FOOTPRINTS_BEFORE_THE_MOVE)

    def test_tht_jacks_are_vertical(self):
        self.assertEqual({ref: part(self.tht_parts, ref)['fp'] for ref in THT_JACK_FOOTPRINTS}, THT_JACK_FOOTPRINTS)

    def test_tht_power_jumpers_are_bridged(self):
        for ref in POWER_JUMPERS:
            self.assertEqual((part(self.tht_parts, ref)['lib'], part(self.tht_parts, ref)['fp']),
                             ('Jumper:SolderJumper_2_Bridged', 'MC004R:SolderJumper_1x02_P2.54mm_Bridged_THT'), ref)

    def test_tht_alt_az_header_has_a_parking_pin(self):
        alt_az = part(self.tht_parts, 'J9')
        self.assertEqual(alt_az['lib'], 'Connector_Generic:Conn_01x03')
        self.assertEqual(alt_az['pins'], {'1': 'ALTAZ', '2': 'GND', '3': None})

    def test_tht_board_has_four_more_mounting_holes_for_its_corners(self):
        holes = [p['ref'] for p in self.tht_parts if 'MountingHole' in p['fp']]
        self.assertEqual(holes, ['H1', 'H2', 'H3', 'H4', 'H5', 'H6', 'H7', 'H8'])

    def test_smd_board_keeps_the_four_holes_of_the_original(self):
        holes = [p['ref'] for p in BOARD_PART_LISTS['smd4'] if 'MountingHole' in p['fp']]
        self.assertEqual(holes, ['H1', 'H2', 'H3', 'H4'])

    def test_tht_power_beads_carry_3_amps(self):
        self.assertEqual({part(self.tht_parts, ref)['value'] for ref in netlist.POWER_BEADS}, {'power ferrite 3A axial'})

    def test_every_fitted_tht_part_has_a_manufacturer_part(self):
        fitted = [p for p in self.tht_parts
                  if not any(kind in p['fp'] for kind in part_numbers.NO_PART) and p['ref'] not in part_numbers.DNP]
        self.assertEqual([p['ref'] for p in fitted if not p.get('fields', {}).get('MPN')], [])

    def test_tht_polymer_fuses_are_real_bourns_models(self):
        self.assertEqual([p['value'] for p in self.polymer_fuses() if bourns_model(p) not in BOURNS_MF_R_BODY_WIDTH], [])

    @unittest.skipUnless(KICAD_FOOTPRINTS.is_dir(), 'needs the KiCad 9 footprint library')
    def test_tht_polymer_fuse_footprints_hold_their_bodies(self):
        known = [p for p in self.polymer_fuses() if bourns_model(p) in BOURNS_MF_R_BODY_WIDTH]
        too_small = [(p['ref'], p['value'], p['fp']) for p in known
                     if courtyard_width(p['fp']) < BOURNS_MF_R_BODY_WIDTH[bourns_model(p)] + 2 * COURTYARD_CLEARANCE]
        self.assertEqual(too_small, [])

    def polymer_fuses(self):
        return [p for p in self.tht_parts if p['lib'] == 'Device:Polyfuse']


def bourns_model(fuse):
    return fuse['value'].split()[0]


def courtyard_width(footprint_id):
    """Width of the front courtyard along the row of pads (x), from the KiCad library file."""
    library, name = footprint_id.split(':')
    tree = parse((KICAD_FOOTPRINTS / f'{library}.pretty' / f'{name}.kicad_mod').read_text())[0]
    xs = [float(point[1]) for kind in ('fp_line', 'fp_rect') for item in find(tree, kind)
          if ['layer', 'F.CrtYd'] in item for point in item if isinstance(point, list) and point[0] in ('start', 'end')]
    return max(xs) - min(xs)


if __name__ == '__main__':
    unittest.main()
