#!/usr/bin/env python3
"""Variant D: 4-layer SMD board at the size of the original (mc004r/smd_4layer/). Run: python3 board_smd.py
(variant C, 2 layers 75 x 65 mm, removed 2026-11-23; the [W H layers] arguments remain for experiments)

Viewed from the component side; bottom edge = the edge with the jacks. RJ/DC jacks and right-angle JST-PH connectors on the bottom,
at the edges as on the original (connector bodies stick out past the board). SMD parts on both sides.
"""
import os, sys
from pathlib import Path
import pcbnew
import netlist_smd as N
import pcbgen
import orig
import fallbacks

BW, BH = (float(sys.argv[1]), float(sys.argv[2])) if len(sys.argv) > 2 else (orig.W, orig.H)
LAYERS = int(sys.argv[3]) if len(sys.argv) > 3 else 4              # 4 copper layers (2 do not fit)
VARIANT = 'smd' if LAYERS == 2 else 'smd_4layer'
PROJECT = 'mc004r_smd' if LAYERS == 2 else 'mc004r_smd4'
PARTS = N.PARTS if LAYERS == 2 else N.PARTS4
X0, HOLES, ORIG_L, ORIG_T = orig.frame(BW, BH)
EDGE_IN = 2.0                                     # pin row of a right-angle connector from the board edge


def opening_rot_bottom(fpid, direction):
    """Rotation of a right-angle connector on the bottom side at which the plug opening faces the given direction."""
    want = {'up': (0, -1), 'down': (0, 1), 'left': (-1, 0), 'right': (1, 0)}[direction]
    best = None
    for rot in (0, 90, 180, 270):
        fp = pcbgen.fp_load(fpid); tmp = pcbnew.BOARD(); tmp.Add(fp)
        pcbgen.place_center(fp, 0, 0, rot, 'B')
        x0, y0, x1, y1 = pcbgen.crt_bbox(fp)
        pads = [pcbgen.pad_xy(fp, p.GetNumber()) for p in fp.Pads() if p.HasHole()]
        px = sum(p[0] for p in pads) / len(pads); py = sum(p[1] for p in pads) / len(pads)
        reach = {(1, 0): x1 - px, (-1, 0): px - x0, (0, 1): y1 - py, (0, -1): py - y0}
        score = reach[want] - max(v for k, v in reach.items() if k != want)
        if best is None or score > best[0]:
            best = (score, rot)
    return best[1]


fpid = {p['ref']: p['fp'] for p in PARTS}
LEDS = [('D18', 'IN'), ('D10', '5V'), ('D11', 'COM'), ('D12', 'RC4'), ('D21', 'MOT'), ('D22', 'OUT'),
        ('D23', 'PIC'), ('D24', 'ENC'), ('D25', 'M>'), ('D26', 'M<'), ('D27', 'E1'), ('D28', 'E2'),
        ('D29', 'E3'), ('D30', 'E4')]
LABELS = dict(LEDS)
LABELS.update({p['ref']: p['value'] for p in PARTS if p['ref'].startswith('TP')})     # TP: signal name
LABELS.update({'J13': '5V', 'J14': 'MOT', 'J15': 'OUT', 'J16': 'ENC', 'J17': 'PIC', 'J9': 'ALT/AZ', 'J6': 'ICSP',
               'J7': 'UART', 'JP1': 'JP1', 'JP2': 'JP2', 'JP3': 'JP3'})
LABELS.update(fallbacks.LABELS)
REVISION_TEXT = 'MC004-R rev D'

CFG = dict(
    project=PROJECT, out=Path(__file__).parent / 'mc004r' / VARIANT / f'{PROJECT}.kicad_pcb', parts=PARTS, layers=LAYERS,
    BW=BW, BH=BH, holes=HOLES, hole_keepout=float(os.environ.get('HOLEK', '3.6')), hole_copper_keepout=3.8, gap=0.5 if LAYERS == 2 else 0.4, section_margin=0.0, edge_margin=0.6,
    allow_bottom=True, overflow=True, jacks=orig.jacks(BW, BH),
    fixed_padc={
        'J10': (ORIG_L + orig.CONN['J10'][0], ORIG_T + EDGE_IN, opening_rot_bottom(fpid['J10'], 'up'), 'B'),
        'J3': (ORIG_L + EDGE_IN, ORIG_T + orig.CONN['J3'][1], opening_rot_bottom(fpid['J3'], 'left'), 'B'),
        'J11': (ORIG_L + orig.W - EDGE_IN, ORIG_T + orig.CONN['J11'][1], opening_rot_bottom(fpid['J11'], 'right'), 'B'),
        'J12': (ORIG_L + orig.W - EDGE_IN, ORIG_T + orig.CONN['J12'][1], opening_rot_bottom(fpid['J12'], 'right'), 'B'),
    },
    fixed={'U5': (BW / 2 + 2, BH / 2 - 9, 90, 'F'), 'U6': (BW / 2 - 17, BH / 2 - 4, 90, 'F'),
           'U7': (BW / 2 + 15, BH / 2 + 2, 0, 'F'), 'U8': (BW / 2 - 2, BH / 2 + 3, 90, 'F'),
           'U1': (BW / 2 + 12, BH / 2 - 6, 0, 'B')},
    labels=LABELS, labels_no_space=('TP',),
    anchors={'C6': ('U5', '20'), 'C11': ('U6', '20'), 'C21': ('U7', '4'), 'C27': ('U8', '14'),
             'C22': ('J11', '1'), 'C23': ('J12', '1'), 'C2': ('U1', '1'), 'C3': ('U1', '3'), 'C4': ('U1', '3'),
             'C1': ('U1', '1'), 'C32': ('J5', '1'), 'C33': ('J4', '3'), 'C9': ('U6', '10'), 'C10': ('U6', '10'),
             'L2': ('U6', '10'), 'D16': ('U1', '3'), 'D17': ('U1', '1'), 'J13': ('U1', '3'),
             'TP1': ('U1', '1'), 'TP2': ('U1', '3'), 'TP3': ('U1', '2'), 'TP4': ('U5', '19'), 'TP16': ('U6', '10'),
             'D10': ('U1', '3'), 'D21': ('U6', '10')},
    sections={}, group_section={},
    texts=[('MC004-R SMD', BW / 2, BH / 2 + 12, 1.0, 'F')],
    edge_keepout=0.4,
    rules={'track': 0.25, 'clearance': 0.2, 'via': 0.6, 'via_drill': 0.3, 'min_track': 0.15, 'min_clearance': 0.15,
           'power_clearance': 0.2, 'power_via': 0.8, 'power_via_drill': 0.4},
    # 12 V / motor path: 0.8 mm and 1.0/0.5 vias (up to 2 A; order 1 oz inner layers); ground separately.
    # With wider tracks the autorouter does not finish a few connections (D12V, GND).
    netclasses={'Power': (float(os.environ.get('PWRW', '0.8')), [n for n in pcbgen.NETCLASSES['Power'][1] if n != 'GND'], (1.0, 0.5)),
                'Ground': (0.6, ['GND']),
                'Supply5V': (0.4, pcbgen.NETCLASSES['Supply5V'][1])},
    thermal_pads=[('U1', '2', 0.9)],          # under the U1 tab: only GND pour and vias
    # PTCs away from the warm regulator U1 (heat lowers the trip current)
    min_dist={r: ('U1', float(os.environ.get('PTCD', '6.0'))) for r in ('F1', 'F3')},
)

# No sections (since 2026-11-26): a part goes as close as possible to the pins it connects to; top side first
# (within REACH), only then the bottom. Shorter connections, fewer parts on the bottom (easier assembly).
# LEDs, test points and solder jumpers on the top where possible (visible and reachable during bring-up).
if LAYERS == 4:
    CFG['reach'] = float(os.environ.get('REACH', '9'))
    CFG['top_first'] = {r for r, _ in LEDS} | {p['ref'] for p in PARTS if p['ref'].startswith(('TP', 'JP'))} | \
                       {'J13', 'J14', 'J15', 'J16', 'J17'}
    # UART and the ALT/AZ jumper on the bottom (jack side: the cover is 16 mm from the board). ICSP J6 on the top: it does not
    # fit on the bottom (the autorouter does not finish); the free height on the IC side is NOT measured (J6 is about 6 mm)
    CFG['bottom_only'] = set(os.environ.get('BOTTOM', 'J7,J9').split(','))
    CFG['top_first'] |= set(os.environ.get('TOPFIRST', 'J6').split(','))
    CFG['fixed'] = {'U5': (32.0, 17.5, 90, 'F'), 'U6': (11.0, 21.0, 90, 'F'),
                    'U7': (51.5, 9.5, 0, 'F'), 'U8': (51.5, 23.5, 0, 'F')}
    ux, uy, ur, us = os.environ.get('U1POS', '12,34,0,F').split(',')
    CFG['fixed']['U1'] = (float(ux), float(uy), int(ur), us)
    dx, dy, dr, ds = os.environ.get('D4POS', '10.5,39.0,0,B').split(',')
    CFG['fixed']['D4'] = (float(dx), float(dy), int(dr), ds)
    CFG['texts'] = [(REVISION_TEXT, 37.0, 42.4, 1.0, 'F')]       # free strip under the JST pin rows (rev D placement)


if __name__ == '__main__':
    un = pcbgen.build(CFG)
    print(f'{BW} x {BH} mm, {LAYERS} layers, saved {CFG["out"]}')
    print('unplaced:', len(un), un)
