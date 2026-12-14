#!/usr/bin/env python3
"""Wariant D: płytka SMD 4 warstwy w rozmiarze oryginału (mc004r/smd_4layer/). Uruchom: python3 board_smd.py
(wariant C, 2 warstwy 75 x 65 mm, usunięty 2026-11-23; parametry [W H warstwy] zostały do eksperymentów)

Widok od strony elementów; dolna krawędź = krawędź z gniazdami. Gniazda RJ/DC i kątowe złącza JST-PH od spodu,
na krawędziach jak w oryginale (obudowy złączy wystają poza płytkę). Elementy SMD po obu stronach.
"""
import os, sys
from pathlib import Path
import pcbnew
import netlist_smd as N
import pcbgen
import orig

BW, BH = (float(sys.argv[1]), float(sys.argv[2])) if len(sys.argv) > 2 else (orig.W, orig.H)
LAYERS = int(sys.argv[3]) if len(sys.argv) > 3 else 4              # 4 warstwy miedzi (2 nie mieszczą się)
VARIANT = 'smd' if LAYERS == 2 else 'smd_4layer'
PROJECT = 'mc004r_smd' if LAYERS == 2 else 'mc004r_smd4'
PARTS = N.PARTS if LAYERS == 2 else N.PARTS4
X0, HOLES, ORIG_L, ORIG_T = orig.frame(BW, BH)
EDGE_IN = 2.0                                     # rząd pinów złącza kątowego od krawędzi płytki


def opening_rot_bottom(fpid, direction):
    """Obrót złącza kątowego po stronie spodniej, przy którym otwór na wtyk patrzy w podanym kierunku."""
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
LABELS.update({p['ref']: p['value'] for p in PARTS if p['ref'].startswith('TP')})     # TP: nazwa sygnału
LABELS.update({'J13': '5V', 'J14': 'MOT', 'J15': 'OUT', 'J16': 'ENC', 'J17': 'PIC', 'J9': 'ALT/AZ', 'J6': 'ICSP',
               'J7': 'UART', 'JP1': 'JP1', 'JP2': 'JP2', 'JP3': 'JP3'})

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
    # tor 12 V / silnik: 0,8 mm i przelotki 1,0/0,5 (do 2 A; warstwy wewnętrzne zamawiać 1 oz); masa osobno.
    # Przy szerszych ścieżkach autorouter nie kończy kilku połączeń (D12V, GND).
    netclasses={'Power': (float(os.environ.get('PWRW', '0.8')), [n for n in pcbgen.NETCLASSES['Power'][1] if n != 'GND'], (1.0, 0.5)),
                'Ground': (0.6, ['GND']),
                'Supply5V': (0.4, pcbgen.NETCLASSES['Supply5V'][1])},
    thermal_pads=[('U1', '2', 0.9)],          # pod radiatorem U1: tylko wylewka GND i przelotki
    # PTC z dala od grzejącego się stabilizatora U1 (ciepło obniża prąd zadziałania)
    min_dist={r: ('U1', float(os.environ.get('PTCD', '6.0'))) for r in ('F1', 'F3')},
)

# Bez podziału na sekcje (od 2026-11-26): element trafia jak najbliżej pinów, z którymi się łączy; najpierw na wierzch
# (w promieniu REACH), dopiero potem na spód. Krótsze połączenia, mniej elementów od spodu (łatwiejszy montaż).
# Diody LED, punkty testowe i zworki lutowane w miarę możliwości na wierzchu (widoczne i dostępne przy uruchamianiu).
if LAYERS == 4:
    CFG['reach'] = float(os.environ.get('REACH', '9'))
    CFG['top_first'] = {r for r, _ in LEDS} | {p['ref'] for p in PARTS if p['ref'].startswith(('TP', 'JP'))} | \
                       {'J13', 'J14', 'J15', 'J16', 'J17'}
    # UART i zworka ALT/AZ od spodu (strona gniazd: pokrywa 16 mm od płytki). ICSP J6 na wierzchu: od spodu się nie
    # mieści (autorouter nie kończy); wolna wysokość po stronie układów scalonych NIE jest zmierzona (J6 ma ok. 6 mm)
    CFG['bottom_only'] = set(os.environ.get('BOTTOM', 'J7,J9').split(','))
    CFG['top_first'] |= set(os.environ.get('TOPFIRST', 'J6').split(','))
    CFG['fixed'] = {'U5': (32.0, 17.5, 90, 'F'), 'U6': (11.0, 21.0, 90, 'F'),
                    'U7': (51.5, 9.5, 0, 'F'), 'U8': (51.5, 23.5, 0, 'F')}
    ux, uy, ur, us = os.environ.get('U1POS', '12,34,0,F').split(',')
    CFG['fixed']['U1'] = (float(ux), float(uy), int(ur), us)
    dx, dy, dr, ds = os.environ.get('D4POS', '10.5,39.0,0,B').split(',')
    CFG['fixed']['D4'] = (float(dx), float(dy), int(dr), ds)
    CFG['texts'] = []


if __name__ == '__main__':
    un = pcbgen.build(CFG)
    print(f'{BW} x {BH} mm, {LAYERS} warstwy, zapisano {CFG["out"]}')
    print('nierozmieszczone:', len(un), un)
