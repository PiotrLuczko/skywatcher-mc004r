import math
import unittest
from pathlib import Path

from encoder_path import ORIGINAL_ENCODER_SOURCES
from sexpr import find, first, parse

LIBRARY = Path(__file__).resolve().parent.parent / 'lib' / 'MC004R.pretty'
BRIDGED_FOOTPRINTS = {
    'SolderJumper_2x04_P2.54mm_Bridged_THT': ['1, 2', '3, 4', '5, 6', '7, 8'],
    'SolderJumper_2x04_P2.54mm_Bridged_SMD': ['1, 2', '3, 4', '5, 6', '7, 8'],
    'SolderJumper_1x02_P2.54mm_Bridged_THT': ['1, 2'],
}
THT_FOOTPRINTS = ('SolderJumper_2x04_P2.54mm_Bridged_THT', 'SolderJumper_1x02_P2.54mm_Bridged_THT')
ENCODER_SELECTORS = ('SolderJumper_2x04_P2.54mm_Bridged_THT', 'SolderJumper_2x04_P2.54mm_Bridged_SMD')
MAX_BRIDGE_WIDTH = 0.4        # a narrow copper strip, easy to cut with a knife
MIN_PAIR_GAP = 0.5            # room for the blade between the two pads of a pair
GOLDPIN_PITCH = 2.54
GOLDPIN_DRILL = 1.0
MIN_TEXT_HEIGHT = 0.8         # board design rule (min_text_height in the .kicad_pro)
PIC_PIN_LABELS = ['RB2', 'RB3', 'RB4', 'RB5']
SENSOR_OF_CONNECTOR_PIN = {'J12.3': 'AXA', 'J12.4': 'AXB', 'J11.3': 'MOA', 'J11.4': 'MOB'}    # J12 AXIS-IR, J11 MOTOR-IR
PIC_PINS_RB2_TO_RB5 = ('23', '24', '25', '26')


def footprint(name):
    return parse((LIBRARY / f'{name}.kicad_mod').read_text())[0]


def pads(tree):
    return {p[1]: p for p in find(tree, 'pad')}


def pad_xy(pad):
    at = first(pad, 'at')
    return float(at[1]), float(at[2])


def pad_size(pad):
    size = first(pad, 'size')
    return float(size[1]), float(size[2])


def silk_labels(tree):
    """(text, x, y) of the footprint's own texts on the silkscreen."""
    return [(text[2], *map(float, first(text, 'at')[1:3])) for text in find(tree, 'fp_text')
            if first(text, 'layer')[1] == 'F.SilkS']


def bridge_polygons(tree):
    return [[(float(xy[1]), float(xy[2])) for xy in find(first(poly, 'pts'), 'xy')]
            for poly in find(tree, 'fp_poly') if first(poly, 'layer')[1] == 'F.Cu']


class SolderJumperFootprintTest(unittest.TestCase):
    def test_bridges_are_net_ties_of_each_pair(self):
        for name, groups in BRIDGED_FOOTPRINTS.items():
            with self.subTest(footprint=name):
                self.assertEqual(list(first(footprint(name), 'net_tie_pad_groups')[1:]), groups)
                self.assertEqual(len(bridge_polygons(footprint(name))), len(groups))

    def test_bridge_is_narrow_enough_to_cut(self):
        for name in BRIDGED_FOOTPRINTS:
            with self.subTest(footprint=name):
                for polygon in bridge_polygons(footprint(name)):
                    xs, ys = [x for x, _ in polygon], [y for _, y in polygon]
                    self.assertLessEqual(min(max(xs) - min(xs), max(ys) - min(ys)), MAX_BRIDGE_WIDTH)

    def test_pair_pads_leave_room_for_the_knife(self):
        for name, groups in BRIDGED_FOOTPRINTS.items():
            with self.subTest(footprint=name):
                by_number = pads(footprint(name))
                for group in groups:
                    a, b = (by_number[number.strip()] for number in group.split(','))
                    (ax, ay), (bx, by) = pad_xy(a), pad_xy(b)
                    centre_distance = math.dist((ax, ay), (bx, by))
                    along = 1 if abs(by - ay) > abs(bx - ax) else 0
                    copper_gap = centre_distance - pad_size(a)[along] / 2 - pad_size(b)[along] / 2
                    self.assertGreaterEqual(copper_gap, MIN_PAIR_GAP)

    def test_pair_labels_are_readable_on_the_silkscreen(self):
        for name in ENCODER_SELECTORS:
            with self.subTest(footprint=name):
                silk_texts = [text for text in find(footprint(name), 'fp_text') if first(text, 'layer')[1] == 'F.SilkS']
                self.assertEqual(sorted(text[2] for text in silk_texts), sorted(PIC_PIN_LABELS + expected_sensor_labels()))
                for text in silk_texts:
                    self.assertGreaterEqual(float(first(first(first(text, 'effects'), 'font'), 'size')[1]), MIN_TEXT_HEIGHT)

    def test_each_pair_names_its_sensor_over_the_74hc14_pad_and_its_pic_pin_under_the_other(self):
        for name in ENCODER_SELECTORS:
            with self.subTest(footprint=name):
                labels = silk_labels(footprint(name))
                sensor_row = [(text, x) for text, x, y in labels if y < 0]
                pin_row = [(text, x) for text, x, y in labels if y > 0]
                self.assertEqual([text for text, _ in sensor_row], expected_sensor_labels())
                self.assertEqual([text for text, _ in pin_row], PIC_PIN_LABELS)
                self.assertEqual([x for _, x in sensor_row], [x for _, x in pin_row])

    def test_tht_holes_take_a_goldpin_on_a_2_54_grid(self):
        for name in THT_FOOTPRINTS:
            with self.subTest(footprint=name):
                positions = sorted(pad_xy(p) for p in pads(footprint(name)).values())
                xs, ys = sorted({x for x, _ in positions}), sorted({y for _, y in positions})
                for axis in (xs, ys):
                    self.assertTrue(all(abs(b - a - GOLDPIN_PITCH) < 1e-6 for a, b in zip(axis, axis[1:])), axis)
                self.assertTrue(all(float(first(p, 'drill')[1]) == GOLDPIN_DRILL for p in pads(footprint(name)).values()))


def expected_sensor_labels():
    """The sensor of each pair, RB2..RB5, as wired on the original (encoder_path.py)."""
    return [SENSOR_OF_CONNECTOR_PIN[ORIGINAL_ENCODER_SOURCES[pin]] for pin in PIC_PINS_RB2_TO_RB5]


if __name__ == '__main__':
    unittest.main()
