#!/usr/bin/env python3
"""THT board: one 2-layer through-hole board with sections, 150 x 166 mm (mc004r/tht_2layer/). Run: python3 board_tht.py

Viewed from the component side; bottom edge = the edge with the jacks, as on the original. The mounting holes, the
vertical RJ/DC jacks (on the bottom) and the vertical JST-PH cable connectors (on the top) sit where they are on the
original (orig.py), so the board can be screwed into the original's holes if the cover has room for it.
(Formerly board_single.py: retired on 2026-11-26, rebuilt on 2026-12-16; the old files are in the git history.)
"""
import netlist_tht
import orig
import pcbgen
import fallbacks
from variants import VARIANTS

VARIANT = VARIANTS['tht']
BW, BH = 150.0, 166.0
X0, HOLES, ORIG_L, ORIG_T = orig.frame(BW, BH)     # holes and outline of the original (measurements: orig.py)
JST_INSET = 3.5                                    # vertical JST-PH centre from the original's edge
HOLE_KEEPOUT = 4.0                                 # M3 washer radius 3.5 mm + 0.5 mm
PART_GAP = 1.5                                     # between courtyards: room for the iron on a hand repair

# The archived sections, redrawn on 2026-12-16 for the standing 3 A ferrites (bigger than the old small axial ones):
# MICROCONTROLLER and MOTOR reach into the half-empty ENCODERS strip, MOTOR and COMMS start higher. The ENCODERS strip
# keeps x >= 99 below y = 122, where J11/J12 stand.
SECTIONS = {
    'DIAGNOSTICS': dict(rects=[(1, 1, 149, 22)], outline=[(1, 1), (149, 1), (149, 22), (1, 22)]),
    'MICROCONTROLLER': dict(rects=[(1, 23, 104, 81)], outline=[(1, 23), (104, 23), (104, 81), (1, 81)]),
    'POWER': dict(rects=[(1, 82, 33, 165), (33, 144, 52, 165)],
                  outline=[(1, 82), (33, 82), (33, 144), (52, 144), (52, 165), (1, 165)]),
    'MOTOR': dict(rects=[(34, 82, 104, 118)], outline=[(34, 82), (104, 82), (104, 118), (34, 118)]),
    'COMMS': dict(rects=[(34, 119, 98, 143.5), (52.5, 143.5, 98, 165)],
                  outline=[(34, 119), (98, 119), (98, 165), (52.5, 165), (52.5, 143.5), (34, 143.5)]),
    'ENCODERS': dict(rects=[(105, 23, 149, 121), (99, 122, 149, 165)],
                     outline=[(105, 23), (149, 23), (149, 165), (99, 165), (99, 122), (105, 122)]),
}
GROUP_SECTION = {'power': 'POWER', 'bus': 'COMMS', 'protect': 'MICROCONTROLLER', 'service': 'MICROCONTROLLER',
                 'mcu': 'MICROCONTROLLER', 'motor': 'MOTOR', 'encoder': 'ENCODERS', 'diag': 'DIAGNOSTICS'}

# diagnostic LEDs in one labelled row across the DIAGNOSTICS strip
LED_ROW = [('D18', '12V IN'), ('D10', '5V'), ('D11', 'COM'), ('D12', 'RC4'), ('D21', '12V MOT'), ('D22', '12V OUT'),
           ('D23', '5V PIC'), ('D24', '5V ENC'), ('D25', 'MOT >'), ('D26', 'MOT <'),
           ('D27', 'ENC1'), ('D28', 'ENC2'), ('D29', 'ENC3'), ('D30', 'ENC4')]
LED_PITCH, LED_ROW_START, LED_ROW_Y = 9.5, 9.0, 7.0
LABELS = dict(LED_ROW)
LABELS.update({p['ref']: p['value'] for p in netlist_tht.PARTS_THT if p['ref'].startswith('TP')})   # TP: signal name
LABELS.update({'J13': 'JMP 5V', 'J14': 'JMP MOTOR', 'J15': 'JMP 12V OUT', 'J16': 'JMP 5V ENC', 'J17': 'JMP 5V PIC',
               'J9': 'ALT/AZ', 'J8': 'P4', 'J6': 'ICSP PICkit', 'J7': 'UART 5V', 'F10': 'ATO 5A'})
LABELS.update(fallbacks.LABELS)
REVISION_TEXT = 'MC004-R THT rev D'

CFG = dict(
    project=VARIANT.project, out=VARIANT.pcb, parts=netlist_tht.PARTS_THT, layers=2,
    BW=BW, BH=BH, holes=HOLES, hole_keepout=HOLE_KEEPOUT, gap=PART_GAP, section_margin=0.8,
    jacks=orig.jacks(BW, BH),
    fixed={
        # cable connectors at the same places relative to the holes as on the original
        'J10': (ORIG_L + orig.CONN['J10'][0], ORIG_T + JST_INSET, 0, 'F'),                 # MOTOR
        'J3': (ORIG_L + JST_INSET, ORIG_T + orig.CONN['J3'][1], 90, 'F'),                  # ON/OFF switch
        'J11': (ORIG_L + orig.W - JST_INSET, ORIG_T + orig.CONN['J11'][1], 90, 'F'),       # MOTOR-IR
        'J12': (ORIG_L + orig.W - JST_INSET, ORIG_T + orig.CONN['J12'][1], 90, 'F'),       # AXIS-IR
        'U5': (55, 45, 90, 'F'), 'J6': (14, 29, 90, 'F'), 'J7': (14, 70, 90, 'F'),
        'J8': (90, 36, 0, 'F'), 'J9': (90, 52, 0, 'F'),
        'U6': (68, 96, 90, 'F'),
        'U7': (128, 82, 90, 'F'), 'U8': (128, 112, 90, 'F'),
        'U1': (14, 104, 90, 'F'),
    },
    fixed_point={ref: (LED_ROW_START + LED_PITCH * i, LED_ROW_Y) for i, (ref, _) in enumerate(LED_ROW)},
    labels=LABELS, labels_no_space=('TP',),
    anchors={'C6': ('U5', '20'), 'C11': ('U6', '16'), 'C21': ('U7', '4'), 'C27': ('U8', '14'),
             'C22': ('J11', '1'), 'C23': ('J12', '1'), 'C2': ('U1', '1'), 'C3': ('U1', '3'), 'C4': ('U1', '3'),
             'C1': ('U1', '1'), 'C32': ('J5', '1'), 'C33': ('J4', '3'), 'C9': ('U6', '8'), 'C10': ('U6', '8'),
             'L2': ('U6', '8'), 'D16': ('U1', '3'), 'D17': ('U1', '1'), 'D4': ('U1', '1'), 'J13': ('U1', '3'),
             'TP1': ('U1', '1'), 'TP2': ('U1', '3'), 'TP3': ('U1', '2'), 'TP4': ('U5', '19'), 'TP16': ('U6', '8')},
    sections=SECTIONS, group_section=GROUP_SECTION,
    texts=[('HC', X0 + 44.9, BH - 2.5, 1.6, 'B'), ('AZ MOTOR', X0 + 28.6, BH - 2.5, 1.6, 'B'),
           ('12V DC (+ center)', X0 + 10.9, BH - 2.5, 1.2, 'B'),
           (REVISION_TEXT, BW / 2, BH - 10, 1.4, 'B')],
    netclasses=pcbgen.NETCLASSES,
    # JP5/JP6 (SMD solder jumpers, 0.3 mm gap, the same on both boards) and C3 (2 mm pitch) are closer than the
    # 0.4/0.5 mm net class clearances of this board
    same_part_pad_clearance=0.2,
    # PTCs away from the warm regulator U1 (heat lowers the trip current), as on the SMD board
    min_dist={ref: ('U1', 6.0) for ref in ('F1', 'F3')},
)

if __name__ == '__main__':
    unplaced = pcbgen.build(CFG)
    print(f'{BW} x {BH} mm, 2 layers, saved {CFG["out"]}')
    print('unplaced:', len(unplaced), unplaced)
