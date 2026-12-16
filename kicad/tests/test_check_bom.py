import unittest

import part_numbers
from check_bom import accessory_errors, mpn_value

SOCKETED_PIC = [{'ref': 'U5', 'value': 'PIC16F886-I/SP', 'dnp': False}]
PIC_SOCKET = {'PIC16F886-I/SP': [('IC socket DIP-28', 'C2874014', 'XFCN IC254V-12-28-0743 DIP-28 IC socket')]}


def accessory_line(designators, value):
    return {'Designator': designators, 'Value': value}


class PartNumberValueTest(unittest.TestCase):
    def test_smd_resistor_value_comes_from_its_part_number(self):
        self.assertEqual(mpn_value('0805W8F4701T5E'), ('R', 4700))

    def test_through_hole_resistor_value_comes_from_its_part_number(self):
        self.assertEqual(mpn_value('MFR0W4F4701A50'), ('R', 4700))

    def test_part_number_without_an_encoded_value_is_not_checked(self):
        self.assertEqual(mpn_value('L7805ABV'), (None, None))

    def test_through_hole_resistor_values_written_out_in_the_part_number(self):
        for mpn, ohms in (('MF1/4W-100K', 100_000), ('RN1/4W-47K', 47_000), ('MFR-25JT-52-2K2', 2200)):
            with self.subTest(mpn=mpn):
                self.assertEqual(mpn_value(mpn), ('R', ohms))

    def test_through_hole_capacitor_values_coded_in_the_part_number(self):
        for mpn, farads in (('C322C220J2G5TA', 22e-12), ('FG20X7R1H106KRT06', 10e-6), ('CT4-0805B104K500F3', 100e-9),
                            ('UHE1H101MPD', 100e-6), ('10UF50VC110GL', 10e-6)):
            with self.subTest(mpn=mpn):
                kind, value = mpn_value(mpn)
                self.assertEqual(kind, 'C')
                self.assertAlmostEqual(value, farads, delta=farads * 1e-9)


class AccessoryLinesTest(unittest.TestCase):
    def test_a_socketed_chip_without_its_socket_line_is_an_error(self):
        self.assertEqual(accessory_errors([], SOCKETED_PIC, PIC_SOCKET), ['U5: no "IC socket DIP-28" line in the BOM'])

    def test_a_socket_line_for_the_socketed_chip_passes(self):
        self.assertEqual(accessory_errors([accessory_line('U5', 'IC socket DIP-28')], SOCKETED_PIC, PIC_SOCKET), [])

    def test_an_accessory_line_without_the_part_that_needs_it_is_an_error(self):
        errors = accessory_errors([accessory_line('U5,U6', 'IC socket DIP-28')], SOCKETED_PIC, PIC_SOCKET)
        self.assertEqual(errors, ['U6: "IC socket DIP-28" line without a part that needs it'])


class ThroughHoleAccessoriesTest(unittest.TestCase):
    def test_every_accessory_line_names_its_manufacturer_first(self):
        """The BOM takes Manufacturer and Mfr Part Number from the first two words of the description."""
        for name, _, description in (a for lines in part_numbers.ACCESSORIES_THT.values() for a in lines):
            with self.subTest(accessory=name):
                self.assertFalse(any(c.isdigit() for c in description.split()[0]), description)

    def test_pcbway_buys_a_socket_for_each_chip_the_blade_fuse_and_the_alt_az_shunt(self):
        self.assertEqual(set(part_numbers.ACCESSORIES_THT),
                         {'PIC16F886-I/SP', 'L293D', 'LM2902N', '74HC14', 'ATO 5A', 'ALT/AZ'})


if __name__ == '__main__':
    unittest.main()
