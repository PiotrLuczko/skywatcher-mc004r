"""SMD parts: PARTS4 = the produced board (mc004r/smd_4layer/); PARTS = an intermediate step (unchanged by the 4-layer variant).

The same parts, connections and protection as netlist.py; different footprints (SMD 0805/1206, SOIC, SMA/SMB, DPAK)
and a few changes forced by the lack of space:
- L293D DIP-16 -> L293DD SO-20 (as on the original; different pin numbers, symbol in lib/MC004R.kicad_sym),
- 2N7000 TO-92 -> 2N7002 SOT-23 (different pin numbers),
- replaceable automotive ATO fuse -> 1206 SMD 5 A fuse (Bourns SF-1206F500-2, 32 V, breaks 50 A),
- ferrites in the power path (L1-L4, L6, L12, L13, L22, L24): 120 Ω / 3 A / 30 mΩ instead of 600 Ω / 1.5 A / 250 mΩ,
- lower-resistance PTCs for the ICs (F4-F6 0.2 A, F7 0.5 A): an SMD chip cannot be soldered in backwards,
  and the 15 Ω of a 0.1 A fuse gave an unnecessary voltage drop,
- ALT/AZ (J9): 1x3 SMD header with a removable jumper (1-2 = ALT, 2-3 = AZ / parking),
- power jumpers -> solder jumpers (SolderJumper, closed by default; cut = open),
- P4 (JP1-JP3) -> three solder jumpers, open by default,
- right-angle JST-PH cable connectors on the bottom at the edges, as on the original; RJ/DC jacks on the bottom, VERTICAL
  (On-Shore PJ012-8P8CX and PJ012-6P6CX, Same Sky PJ-006A; own RJ12 and DC footprints: lib/MC004R.pretty),
- SMD ICSP/UART headers (Amphenol 95293, Pin1Right footprint),
- test points as 1 mm SMD pads.
"""
import copy
import netlist as NL

R0805 = 'Resistor_SMD:R_0805_2012Metric'
C0805 = 'Capacitor_SMD:C_0805_2012Metric'
L0805 = 'Inductor_SMD:L_0805_2012Metric'
FP = {
    'Device:R': R0805, 'Device:C': C0805, 'Device:FerriteBead': L0805,
    'Device:LED': 'LED_SMD:LED_0805_2012Metric',
    'Connector:TestPoint': 'TestPoint:TestPoint_Pad_D1.0mm',
}
BY_REF = {
    'U5': 'Package_SO:SOIC-28W_7.5x17.9mm_P1.27mm',
    'U7': 'Package_SO:SOIC-14_3.9x8.7mm_P1.27mm', 'U8': 'Package_SO:SOIC-14_3.9x8.7mm_P1.27mm',
    'U1': 'Package_TO_SOT_SMD:TO-252-2',
    'Y1': 'Crystal:Crystal_SMD_HC49-SD',
    'C1': 'Capacitor_SMD:CP_Elec_6.3x7.7', 'C9': 'Capacitor_SMD:CP_Elec_8x10',
    'C3': 'Capacitor_SMD:C_1206_3216Metric',
    'D1': 'Diode_SMD:D_SMB', 'D4': 'Diode_SMD:D_SMB', 'D16': 'Diode_SMD:D_SMA', 'D17': 'Diode_SMD:D_SMA',
    'D5': 'Diode_SMD:D_SMA', 'D6': 'Diode_SMD:D_SMA',
    'F1': 'Fuse:Fuse_1812_4532Metric', 'F3': 'Fuse:Fuse_1812_4532Metric', 'F8': 'Fuse:Fuse_1812_4532Metric',
    'F10': 'Fuse:Fuse_1206_3216Metric',
    # VERTICAL jacks (opening perpendicular to the board) as on the original; RJ pads identical to the horizontal versions
    'J2': 'MC004R:BarrelJack_SameSky_PJ-006A_Vertical',
    'J4': 'MC004R:RJ12_OST_PJ012-6P6CX_Vertical',
    'J5': 'Connector_RJ:RJ45_OST_PJ012-8P8CX_Vertical',
    'J10': 'Connector_JST:JST_PH_S3B-PH-K_1x03_P2.00mm_Horizontal',
    'J3': 'Connector_JST:JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal',
    'J11': 'Connector_JST:JST_PH_S4B-PH-K_1x04_P2.00mm_Horizontal',
    'J12': 'Connector_JST:JST_PH_S4B-PH-K_1x04_P2.00mm_Horizontal',
    # Amphenol 95293-401AxxLF: alternating pads, the first on the RIGHT looking down along the header (manufacturer drawing)
    'J6': 'Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical_SMD_Pin1Right',   # ICSP (PICkit)
    'J7': 'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical_SMD_Pin1Right',   # UART
    'JP4': 'MC004R:SolderJumper_2x04_P2.54mm_Bridged_SMD',
    'TP17': 'TestPoint:TestPoint_Pad_D1.5mm',     # a wire is soldered to it, so larger than the probe points
}
POWER_BEADS = ('L1', 'L2', 'L3', 'L4', 'L6', 'L12', 'L13', 'L22', 'L24')     # 12 V path, motor and ground return
VALUE = {'D1': 'SS34', 'D4': 'SMBJ18A', 'D16': 'SMAJ6.0A', 'D17': 'S1M', 'D5': 'SMAJ18CA', 'D6': 'SMAJ18CA',
         'D15': 'BAT54', 'D9': '1N4148W', 'D3': '1N4148W',
         'C1': '47u/50V', 'C9': '100u/50V', 'C3': '10u/50V 1206', 'F10': 'SF-1206F500 (5 A)',
         'F1': 'PTC 1812 2,0 A', 'F3': 'PTC 1812 1,5 A', 'F8': 'PTC 1812 0,75 A', 'U7': 'LM2902D', 'U8': '74HC14D',
         'F4': 'PTC 1206 0,2 A', 'F5': 'PTC 1206 0,2 A', 'F6': 'PTC 1206 0,2 A', 'F7': 'PTC 1206 0,5 A',
         **{r: 'power ferrite 120R 0805' for r in POWER_BEADS},
         'U5': 'PIC16F886-I/SO', 'U1': 'L78M05ABDT (-40 C)'}
BY_VALUE = {'green 3mm': 'green 0805', 'yellow 3mm': 'yellow 0805', 'red 3mm': 'red 0805',
            'axial ferrite': 'ferrite 600R 0805', 'MF-R010 (0,1 A)': 'PTC 1206 0,1 A', 'MF-R020 (0,2 A)': 'PTC 1206 0,2 A',
            'MF-R050 (0,5 A)': 'PTC 1206 0,5 A'}
SOLDER_JUMPERS = {'J13', 'J14', 'J15', 'J16', 'J17'}      # J9 (ALT/AZ) = 1x2 header with a removable jumper


def convert():
    out = []
    for p in NL.PARTS:
        q = copy.deepcopy(p)
        if q['ref'] in BY_REF:
            q['fp'] = BY_REF[q['ref']]
        elif q['lib'] in FP:
            q['fp'] = FP[q['lib']]
        elif q['lib'] == 'Device:Polyfuse':
            q['fp'] = 'Fuse:Fuse_1206_3216Metric'
        elif q['lib'] in ('Device:D', 'Device:D_Schottky'):
            q['fp'] = 'Diode_SMD:D_SOD-123'
        q['value'] = VALUE.get(q['ref'], BY_VALUE.get(q['value'], q['value']))
        if q['ref'] in SOLDER_JUMPERS:
            q['lib'] = 'Jumper:SolderJumper_2_Bridged'
            q['fp'] = 'Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm'
            q['note'] = (q['note'] + '; solder jumper: closed at the factory, cut the track = open').strip('; ')
            if q['ref'] == 'J9_nieuzywane':
                q['note'] = 'ALT/AZ: closed (at the factory) = RA3 low = axis 2 = ALT (like the board with R4); cut = axis 1 = AZ'
        if q['ref'] == 'J9':                       # 1x3 SMD header (the same series as J6/J7), pin 3 unused = jumper parking
            q['lib'] = 'Connector_Generic:Conn_01x03'
            q['fp'] = 'Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical_SMD_Pin1Right'
            q['pins'] = {'1': p['pins']['1'], '2': p['pins']['2'], '3': None}
            q['note'] = ('ALT/AZ: 1x3 SMD header with a removable jumper. Jumper on pins 1-2 = RA3 low = axis 2 = ALT; '
                         'jumper on pins 2-3 (pin 3 unused, a place to park it) or removed = axis 1 = AZ')
        if q['ref'] in ('Q1', 'Q2'):               # 2N7002: 1 G, 2 S, 3 D
            q['lib'], q['value'], q['fp'] = 'Transistor_FET:2N7002', '2N7002', 'Package_TO_SOT_SMD:SOT-23'
            q['pins'] = {'1': p['pins']['2'], '2': p['pins']['1'], '3': p['pins']['3']}
        if q['ref'] == 'U6':                       # L293DD SO-20 (pins per the ST datasheet)
            q['lib'], q['value'], q['fp'] = 'MC004R:L293DD', 'L293DD', 'Package_SO:SOIC-20W_7.5x12.8mm_P1.27mm'
            q['note'] = 'L293DD SO-20 as on the original; GND pins 4-7 and 14-17 carry heat into the copper'
            o = p['pins']
            q['pins'] = {'1': o['1'], '2': o['2'], '3': o['3'], '4': 'GND', '5': 'GND', '6': 'GND', '7': 'GND',
                         '8': o['6'], '9': o['7'], '10': o['8'], '11': 'GND', '12': 'GND', '13': None,
                         '14': 'GND', '15': 'GND', '16': 'GND', '17': 'GND', '18': None, '19': 'GND', '20': o['16']}
        if q['ref'] == 'J8':                       # P4 (JP1-JP3) -> 3 solder jumpers, open by default
            for ref, pin, jp in (('JP1', '1', 'JP1 (RA0)'), ('JP2', '3', 'JP2 (RA1)'), ('JP3', '5', 'JP3 (RA2)')):
                out.append(dict(ref=ref, lib='Jumper:SolderJumper_2_Open',
                                value=jp, fp='Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm',
                                pins={'1': p['pins'][pin], '2': 'GND'}, group=p['group'],
                                note=f'P4 jumper {jp}: solder it = jumper fitted; changes the mount model (gear ratios, direction)'))
            continue
        out.append(q)
    return out


PARTS = convert()
PWR_FLAGS = NL.PWR_FLAGS


def convert4():
    """4-layer variant (the size of the original): C1 6.3 mm electrolytic -> 1210 ceramic (less space,
    better in frost; the 7805 needs only 0.33 uF at its input)."""
    out = copy.deepcopy(PARTS)
    for q in out:
        if q['ref'] == 'C1':
            q['lib'], q['value'], q['fp'] = 'Device:C', '10u/50V X7R', 'Capacitor_SMD:C_1210_3225Metric'
            q['note'] = (q.get('note', '') + '; 4-layer variant: 1210 ceramic instead of an electrolytic').strip('; ')
            q['pins'] = {'1': q['pins']['1'], '2': q['pins']['2']}
    return out


def add_order_fields(parts):
    """LCSC and MPN fields (parts from part_numbers.py, PCBWay order) + marking of pads deliberately left empty (DNP)."""
    import part_numbers as J
    for q in parts:
        q['dnp'] = q['ref'] in J.DNP
        if q['dnp']:
            q['fields'] = {'LCSC': '', 'MPN': '', 'Assembly': 'DNP: ' + J.ascii_only(J.DNP[q['ref']])}
        elif q['value'] in J.LCSC:
            lc, mpn = J.LCSC[q['value']]
            q['fields'] = {'LCSC': lc, 'MPN': mpn, 'Assembly': 'PCBWay'}
    return parts


PARTS4 = add_order_fields(convert4())
