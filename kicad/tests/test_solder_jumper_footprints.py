import math
import unittest
from pathlib import Path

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
                self.assertEqual([text[2] for text in silk_texts], ['RB2', 'RB3', 'RB4', 'RB5'])
                for text in silk_texts:
                    self.assertGreaterEqual(float(first(first(first(text, 'effects'), 'font'), 'size')[1]), MIN_TEXT_HEIGHT)

    def test_tht_holes_take_a_goldpin_on_a_2_54_grid(self):
        for name in THT_FOOTPRINTS:
            with self.subTest(footprint=name):
                positions = sorted(pad_xy(p) for p in pads(footprint(name)).values())
                xs, ys = sorted({x for x, _ in positions}), sorted({y for _, y in positions})
                for axis in (xs, ys):
                    self.assertTrue(all(abs(b - a - GOLDPIN_PITCH) < 1e-6 for a, b in zip(axis, axis[1:])), axis)
                self.assertTrue(all(float(first(p, 'drill')[1]) == GOLDPIN_DRILL for p in pads(footprint(name)).values()))


if __name__ == '__main__':
    unittest.main()
