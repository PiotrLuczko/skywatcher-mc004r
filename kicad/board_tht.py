#!/usr/bin/env python3
"""THT board: one 2-layer through-hole board, 150 x 166 mm (mc004r/tht_2layer/). Run: python3 board_tht.py

Viewed from the component side. The original's mounting holes, the vertical RJ/DC jacks (on the bottom, the plug goes
in from below) and the vertical JST-PH cable connectors (on the top) keep their places relative to each other
(orig.py) in the middle of the board, so that the board reaches equally far past the original on each side and can be
screwed into the original's holes; four more holes in the corners hold it in its own enclosure.
The parts one may have to rework after the first tests sit in one strip along the right edge, next to the encoder
chips. Elsewhere, as on the SMD board, a part goes as close as possible to the pins it connects to.
(Formerly board_single.py: retired on 2026-11-26, rebuilt on 2026-12-16; the old files are in the git history.)
"""
import netlist_tht
import orig
import pcbgen
import fallbacks
import led_labels
from variants import VARIANTS

VARIANT = VARIANTS['tht']
BW, BH = 150.0, 166.0
_, ORIGINAL_HOLES, ORIG_L, ORIG_T = orig.frame(BW, BH)    # holes and outline of the original (measurements: orig.py)
JST_INSET = 3.5                                    # vertical JST-PH centre from the original's edge
HOLE_KEEPOUT = 4.0                                 # M3 washer radius 3.5 mm + 0.5 mm
CORNER_HOLE_INSET = 5.0                            # H5..H8: hole centre from both edges of the corner
CORNER_HOLES = [(x, y) for y in (CORNER_HOLE_INSET, BH - CORNER_HOLE_INSET)
                for x in (CORNER_HOLE_INSET, BW - CORNER_HOLE_INSET)]
# what may have to be cut, bridged, rewired or changed after the first tests: the fallbacks, R50 (bypassed by JP6),
# the encoder test points and the encoder filter capacitors of assumed value (README, open issue 2)
SERVICE_PARTS = (*fallbacks.FACTORY_STATE, 'R50', 'TP12', 'TP13', 'TP14', 'TP15', 'C25', 'C26', 'C29', 'C30')
SERVICE_STRIP_WIDTH = 17.0
SERVICE_STRIP = (BW - SERVICE_STRIP_WIDTH, 13.0, BW - 1.0, BH - 11.0)     # between the corner holes
PART_GAP = 1.5                                     # between courtyards: room for the iron on a hand repair

# diagnostic LEDs in one labelled row across the DIAGNOSTICS strip
LED_ROW = list(led_labels.THT.items())
LED_PITCH, LED_ROW_START, LED_ROW_Y = 9.5, 13.5, 7.0     # between the corner holes
LABELS = dict(LED_ROW)
LABELS.update({p['ref']: p['value'] for p in netlist_tht.PARTS_THT if p['ref'].startswith('TP')})   # TP: signal name
LABELS.update({'J13': 'JMP 5V', 'J14': 'JMP MOTOR', 'J15': 'JMP 12V OUT', 'J16': 'JMP 5V ENC', 'J17': 'JMP 5V PIC',
               'J9': 'ALT/AZ', 'J8': 'P4', 'J6': 'ICSP PICkit', 'J7': 'UART 5V', 'F10': 'ATO 5A',
               'J2': '12V DC (+ center)', 'J4': 'HC', 'J5': 'AZ MOTOR'})
LABELS.update(fallbacks.LABELS)
REVISION_TEXT = 'MC004-R THT rev D'

CFG = dict(
    project=VARIANT.project, out=VARIANT.pcb, parts=netlist_tht.PARTS_THT, layers=2,
    BW=BW, BH=BH, holes=ORIGINAL_HOLES + CORNER_HOLES, hole_keepout=HOLE_KEEPOUT, gap=PART_GAP,
    jacks=orig.jacks(BW, BH),
    fixed={
        # cable connectors at the same places relative to the holes as on the original
        'J10': (ORIG_L + orig.CONN['J10'][0], ORIG_T + JST_INSET, 0, 'F'),                 # MOTOR
        'J3': (ORIG_L + JST_INSET, ORIG_T + orig.CONN['J3'][1], 90, 'F'),                  # ON/OFF switch
        'J11': (ORIG_L + orig.W - JST_INSET, ORIG_T + orig.CONN['J11'][1], 90, 'F'),       # MOTOR-IR
        'J12': (ORIG_L + orig.W - JST_INSET, ORIG_T + orig.CONN['J12'][1], 90, 'F'),       # AXIS-IR
        'U5': (75, 40, 90, 'F'), 'J6': (14, 29, 90, 'F'), 'J7': (14, 70, 90, 'F'),
        'U6': (75, 78, 90, 'F'),
        'U7': (122, 72, 90, 'F'), 'U8': (122, 100, 90, 'F'),     # encoder chips next to the service strip
        'U1': (14, 104, 90, 'F'),
    },
    fixed_point={ref: (LED_ROW_START + LED_PITCH * i, LED_ROW_Y) for i, (ref, _) in enumerate(LED_ROW)},
    labels=LABELS, labels_no_space=('TP',),
    anchors={'C6': ('U5', '20'), 'C11': ('U6', '16'), 'C21': ('U7', '4'), 'C27': ('U8', '14'),
             'C22': ('J11', '1'), 'C23': ('J12', '1'), 'C2': ('U1', '1'), 'C3': ('U1', '3'), 'C4': ('U1', '3'),
             'C1': ('U1', '1'), 'C32': ('J5', '1'), 'C33': ('J4', '3'), 'C9': ('U6', '8'), 'C10': ('U6', '8'),
             'L2': ('U6', '8'), 'D16': ('U1', '3'), 'D17': ('U1', '1'), 'D4': ('U1', '1'), 'J13': ('U1', '3'),
             'TP1': ('U1', '1'), 'TP2': ('U1', '3'), 'TP3': ('U1', '2'), 'TP4': ('U5', '19'), 'TP16': ('U6', '8')},
    texts=[(REVISION_TEXT, BW / 2, BH - 5, 1.4, 'B')],      # bottom side, along the bottom edge
    netclasses=pcbgen.NETCLASSES,
    # JP5/JP6 (SMD solder jumpers, 0.3 mm gap, the same on both boards) and C3 (2 mm pitch) are closer than the
    # 0.4/0.5 mm net class clearances of this board
    close_pads=(('JP5', 'JP6', 'C3'), 0.2),
    # PTCs away from the warm regulator U1 (heat lowers the trip current), as on the SMD board
    min_dist={ref: ('U1', 6.0) for ref in ('F1', 'F3')},
    reserved_area=(SERVICE_STRIP, SERVICE_PARTS),
)

if __name__ == '__main__':
    unplaced = pcbgen.build(CFG)
    print(f'{BW} x {BH} mm, 2 layers, saved {CFG["out"]}')
    print('unplaced:', len(unplaced), unplaced)
