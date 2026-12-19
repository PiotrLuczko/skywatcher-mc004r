import unittest

import orig

THT_BOARD = (150.0, 166.0)
PRECISION = 6


class OriginalFrameTest(unittest.TestCase):
    def test_the_original_sits_in_the_middle_of_a_larger_board(self):
        _, holes, _, _ = orig.frame(*THT_BOARD)
        self.assertEqual(rounded(centre_of(holes)), (75.0, 83.0))

    def test_a_board_of_the_original_size_is_the_original(self):
        _, holes, left, top = orig.frame(orig.W, orig.H)
        self.assertEqual(rounded((left, top)), (0.0, 0.0))
        self.assertEqual(rounded(min(holes)), rounded((orig.HOLE_EDGE_X, orig.HOLE_EDGE_Y)))


class JackTest(unittest.TestCase):
    def test_on_a_board_of_the_original_size_the_jacks_reach_past_the_board_edge(self):
        self.assertEqual(jack_bottoms(orig.W, orig.H),
                         {ref: round(orig.H + overhang, PRECISION) for ref, overhang in orig.JACK_OVERHANG.items()})

    def test_on_a_larger_board_the_jacks_stand_at_the_bottom_edge_of_the_original(self):
        original_bottom_edge = (THT_BOARD[1] + orig.H) / 2
        self.assertEqual(jack_bottoms(*THT_BOARD),
                         {ref: round(original_bottom_edge + overhang, PRECISION)
                          for ref, overhang in orig.JACK_OVERHANG.items()})

    def test_the_jacks_keep_their_distance_from_the_left_hole(self):
        left_hole_x, _, _, _ = orig.frame(*THT_BOARD)
        self.assertEqual({ref: round(x - left_hole_x, PRECISION) for ref, (x, _) in orig.jacks(*THT_BOARD).items()},
                         orig.JACK_DX)


def jack_bottoms(width, height):
    """Bottom edge (y) of each jack's courtyard."""
    return {ref: round(bottom, PRECISION) for ref, (_, bottom) in orig.jacks(width, height).items()}


def centre_of(points):
    return sum(x for x, _ in points) / len(points), sum(y for _, y in points) / len(points)


def rounded(point):
    return tuple(round(value, PRECISION) for value in point)


if __name__ == '__main__':
    unittest.main()
