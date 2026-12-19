"""The generated through-hole board: where the original's frame, the mounting holes and the parts to rework went."""
import math
import unittest
from pathlib import Path

import fallbacks
from tests.helpers import HAS_KICAD

THT_BOARD_FILE = Path(__file__).resolve().parent.parent / 'mc004r' / 'tht_2layer' / 'mc004r_tht.kicad_pcb'
# what may have to be cut, bridged, rewired or changed after the first tests: the fallbacks, R50 (bypassed by JP6),
# the encoder test points and the encoder filter capacitors of assumed value (README, open issue 2)
SERVICE_PARTS = set(fallbacks.FACTORY_STATE) | {'R50', 'TP12', 'TP13', 'TP14', 'TP15', 'C25', 'C26', 'C29', 'C30'}
SERVICE_STRIP_WIDTH = 17.0
ORIGINAL_HOLES = ('H1', 'H2', 'H3', 'H4')
CORNER_HOLES = ('H5', 'H6', 'H7', 'H8')
CORNER_HOLE_INSET = 5.0
TOLERANCE = 0.01


@unittest.skipUnless(HAS_KICAD, 'reading the board needs KiCad (pcbnew)')
class ThroughHoleLayoutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import pcbnew
        cls.board = pcbnew.LoadBoard(str(THT_BOARD_FILE))
        left, top, right, bottom = outline(cls.board)
        cls.origin = (left, top)
        cls.size = (right - left, bottom - top)
        cls.positions = {fp.GetReference(): cls.on_board(pcbnew.ToMM(fp.GetPosition().x), pcbnew.ToMM(fp.GetPosition().y))
                         for fp in cls.board.GetFootprints()}
        cls.courtyards = dict(courtyard_boxes(cls.board, cls.on_board))

    @classmethod
    def on_board(cls, x, y):
        return x - cls.origin[0], y - cls.origin[1]

    def test_the_original_holes_are_in_the_middle_of_the_board(self):
        holes = [self.positions[ref] for ref in ORIGINAL_HOLES]
        centre = (sum(x for x, _ in holes) / len(holes), sum(y for _, y in holes) / len(holes))
        self.assertLess(math.dist(centre, (self.size[0] / 2, self.size[1] / 2)), TOLERANCE)

    def test_a_mounting_hole_sits_in_each_corner(self):
        width, height = self.size
        corners = {(x, y) for x in (CORNER_HOLE_INSET, width - CORNER_HOLE_INSET)
                   for y in (CORNER_HOLE_INSET, height - CORNER_HOLE_INSET)}
        far_from_a_corner = [ref for ref in CORNER_HOLES
                             if min(math.dist(self.positions[ref], corner) for corner in corners) > TOLERANCE]
        self.assertEqual(far_from_a_corner, [])

    def test_the_parts_to_rework_sit_along_the_right_edge(self):
        strip_left = self.size[0] - SERVICE_STRIP_WIDTH
        self.assertEqual(sorted(ref for ref in SERVICE_PARTS if self.courtyards[ref][0] < strip_left), [])

    def test_no_other_part_sits_between_the_parts_to_rework(self):
        boxes = [self.courtyards[ref] for ref in SERVICE_PARTS]
        strip = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
        intruders = [ref for ref, box in self.courtyards.items() if ref not in SERVICE_PARTS and overlaps(box, strip)]
        self.assertEqual(sorted(intruders), [])


def outline(board):
    """(left, top, right, bottom) of the board in mm, from the ends of the Edge.Cuts lines (the bounding box KiCad gives
    would include half the line width)."""
    import pcbnew
    points = [point for shape in board.GetDrawings() if shape.GetLayer() == pcbnew.Edge_Cuts
              for point in (shape.GetStart(), shape.GetEnd())]
    xs, ys = [pcbnew.ToMM(point.x) for point in points], [pcbnew.ToMM(point.y) for point in points]
    return min(xs), min(ys), max(xs), max(ys)


def courtyard_boxes(board, on_board):
    """(reference, (x0, y0, x1, y1)) of every footprint's courtyard, in mm from the board's top left corner."""
    import pcbnew
    for fp in board.GetFootprints():
        layer = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
        box = fp.GetCourtyard(layer).BBox()
        if box.GetWidth() == 0:
            continue
        yield fp.GetReference(), (*on_board(pcbnew.ToMM(box.GetX()), pcbnew.ToMM(box.GetY())),
                                  *on_board(pcbnew.ToMM(box.GetRight()), pcbnew.ToMM(box.GetBottom())))


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


if __name__ == '__main__':
    unittest.main()
