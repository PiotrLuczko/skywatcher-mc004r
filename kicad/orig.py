"""Dimensions of the original MC004 board (../analysis/ORIGINAL_MEASUREMENTS.md): outline and RJ12 from a caliper, the rest from photos
of the board straightened to that outline (±0.3 mm).

Viewed from the IC side, the jack edge at the bottom. The board takes the positions of the holes, jacks
and cable connectors from here, so that it fits the cover and the existing cables.
"""
W, H = 63.8, 53.3                    # outline of the original
HOLE_DX, HOLE_DY = 55.9, 45.6        # mounting hole spacing
HOLE_EDGE_X, HOLE_EDGE_Y = (W - HOLE_DX) / 2, (H - HOLE_DY) / 2      # hole centre from the edge
# jack centres from the LEFT hole (the DC jack side)
JACK_DX = {'J2': 11.05, 'J5': 28.0, 'J4': 43.2}
# how far the courtyard (about 0.5 mm larger than the body) sticks out past the bottom edge: RJ bodies flush with the edge
JACK_OVERHANG = {'J2': 0.65, 'J5': 0.5, 'J4': 0.5}
# cable connector centres relative to the top left corner of the original (edge: top / left / right)
CONN = {'J10': (17.2, 0.0), 'J3': (0.0, 37.5), 'J11': (W, 13.4), 'J12': (W, 28.45)}
SIZE_TEXT = f'{W} x {H} mm'


def frame(BW, BH):
    """Position of the original within a BW x BH board: common bottom edge, centred horizontally.
    Returns (x of the left hole, list of 4 holes, left edge of the original, top edge of the original)."""
    x0 = (BW - HOLE_DX) / 2
    holes = [(x0, BH - HOLE_EDGE_Y - HOLE_DY), (x0 + HOLE_DX, BH - HOLE_EDGE_Y - HOLE_DY),
             (x0, BH - HOLE_EDGE_Y), (x0 + HOLE_DX, BH - HOLE_EDGE_Y)]
    return x0, holes, x0 - HOLE_EDGE_X, BH - H


def jacks(BW, BH):
    x0 = (BW - HOLE_DX) / 2
    return {ref: (x0 + dx, JACK_OVERHANG[ref]) for ref, dx in JACK_DX.items()}
