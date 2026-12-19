"""MC004-R: the full list of parts and connections (single source of truth for the schematic and the PCB).

This file holds the CONNECTIONS and part descriptions; the footprints here are through-hole: the THT board
(netlist_tht.py -> PARTS_THT, mc004r/tht_2layer/). The SMD board is made
from this list by netlist_smd.py (footprints and values swapped for SMD -> PARTS4).

PIC16F886 connections read from the ozarchie schematic (Schematic_MC004V1_2025-09-29.pdf) and checked against
the disassembly of the MC004d.hex firmware (../analysis/FIRMWARE_VS_SCHEMATIC.md). Exception: the encoder path (U7, U8 ->
RB2-RB5) follows the tracks on photos of the original and the firmware, because the schematic is wrong there. Changes from
the original are marked in the `note` field with NEW or CHANGED.

Net names (power, in order from the jack):
  PWR_IN → [F10 fuse 5 A] → PWR_FUSED → [F1 PTC about 2 A] → 12V_F → [D1] → 12V_P (LED "IN")
  → switch in the cover → 12V_SW → [L1] → D12V (TVS D4) → 7805 → VCC_REG → [J13] → VCC (5 V)
  D12V → [J15] → D12V_OUT → [F2] → hand controller;  D12V_OUT → [F3] → other board;  D12V → [J14] → [F8] → [L2] → VMOT (motor)
  VCC → [J17] → [F4] → VCC_U5 (PIC + its pull-ups);  VCC → [F6] → VCC_U8 (74HC14, transmitting too)
  VCC → [F7] → VCC_U6 (L293);  VCC → [J16] → VCC_ENCS → [F5] → VCC_U7 (LM2902), → [F9] → VCC_ENC (sensors)
Komunikacja:
  TXRX_BUS / DROP_BUS: shared lines of the hand controller, the other board and the UART connector (TVS D5/D6, pull-ups R2/R1).
  receive:  TXRX_BUS → [R50 100k] → RX_PIC;   DROP_BUS → [R51 100k] → DROP_PIC (RA4, ignored by the firmware)
  transmit: TX_PIC → [R69] → TX_SRC → [Q2, gate on VCC_U5] → TX_BUF (R52 to VCC) → 74HC14 → TX_INV → Q1 →
             Q1_D → [R77 100R] → TXRX_BUS.  An unpowered PIC does not load the line and cannot pull it low.
"""

FP_R = 'Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal'
FP_C = 'Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm'
# ZE ZER6H-6*10-2.5T: 6-hole bead D6 x L10 mm, 2.5 turns, axial leads; standing, one lead bent back along the body
FP_FERRITE = 'Inductor_THT:L_Axial_L16.0mm_D6.3mm_P5.08mm_Vertical_Fastron_VHBCC'
FP_LED = 'LED_THT:LED_D3.0mm'
FP_DO35 = 'Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal'
FP_DO41 = 'Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal'
FP_DO15 = 'Diode_THT:D_DO-15_P12.70mm_Horizontal'
FP_DO15_STANDING = 'Diode_THT:D_DO-15_P5.08mm_Vertical_KathodeUp'
FP_DO201 = 'Diode_THT:D_DO-201AD_P15.24mm_Horizontal'
# Bourns MF-R radial PTCs (5.1 mm pitch): KiCad draws only the MF-RHT series, so each model takes the smallest MF-RHT
# footprint whose courtyard holds the MF-R body ("A max" in the MF-R datasheet) with 0.25 mm on each side
PTC_FOOTPRINTS = {
    'MF-R010': 'Fuse:Fuse_Bourns_MF-RHT050', 'MF-R020': 'Fuse:Fuse_Bourns_MF-RHT050',      # 7.4 mm
    'MF-R050': 'Fuse:Fuse_Bourns_MF-RHT100',                                               # 7.9 mm
    'MF-R075': 'Fuse:Fuse_Bourns_MF-RHT500', 'MF-R160': 'Fuse:Fuse_Bourns_MF-RHT500',      # 10.4 / 10.2 mm
    'MF-R185': 'Fuse:Fuse_Bourns_MF-RHT650',                                               # 12.0 mm
}
FP_SECTION_JUMPER = 'MC004R:SolderJumper_1x02_P2.54mm_Bridged_THT'   # holes on 2.54 mm: a header fits after a cut
FP_TO92 = 'Package_TO_SOT_THT:TO-92_Inline_Wide'
FP_TP = 'TestPoint:TestPoint_THTPad_D1.5mm_Drill0.7mm'

# ferrites in the 12 V path, the motor and the ground return: they carry the whole current, so they are rated 3 A
POWER_BEADS = ('L1', 'L2', 'L3', 'L4', 'L6', 'L12', 'L13', 'L22', 'L24')

PARTS = []


def P(ref, lib, value, fp, pins, note='', group='misc'):
    PARTS.append(new_part(ref, lib, value, fp, pins, note, group))


def new_part(ref, lib, value, fp, pins, note='', group='misc'):
    return dict(ref=ref, lib=lib, value=value, fp=fp, pins=pins, note=note, group=group)


def mounting_hole(ref):
    return new_part(ref, 'Mechanical:MountingHole', 'M3', 'MountingHole:MountingHole_3.2mm_M3', {}, 'mounting hole', 'mech')


def R(ref, value, a, b, note='', group='misc'):
    P(ref, 'Device:R', value, FP_R, {'1': a, '2': b}, note, group)


def C(ref, value, a, b, note='', group='misc'):
    P(ref, 'Device:C', value, FP_C, {'1': a, '2': b}, note, group)


def FB(ref, a, b, note='', group='misc'):
    value = 'power ferrite 3A axial' if ref in POWER_BEADS else 'axial ferrite'
    P(ref, 'Device:FerriteBead', value, FP_FERRITE, {'1': a, '2': b}, note, group)


def PTC(ref, value, a, b, note='', group='misc'):
    """value: 'MF-Rxxx (hold current)', a Bourns MF-R model."""
    P(ref, 'Device:Polyfuse', value, PTC_FOOTPRINTS[value.split()[0]], {'1': a, '2': b}, note, group)


def SJ(ref, value, a, b, note, group):
    """Section jumper: a solder bridge closed at the factory."""
    P(ref, 'Jumper:SolderJumper_2_Bridged', value, FP_SECTION_JUMPER, {'1': a, '2': b},
      note + '; solder jumper: closed at the factory, cut the track = open', group)


def D(ref, value, fp, k, a, note='', group='misc', lib='Device:D'):
    P(ref, lib, value, fp, {'1': k, '2': a}, note, group)


# ---------------------------------------------------------------- power
g = 'power'
P('J2', 'Connector:Barrel_Jack_Switch', 'DC 12V 5.5/2.1', 'MC004R:BarrelJack_SameSky_PJ-006A_Vertical',
  {'1': 'PWR_IN', '2': 'PWR_RET2', '3': 'PWR_RET3'}, '"Power DC 12V" jack, on the bottom of the board', g)
FB('L3', 'PWR_RET2', 'GND', group=g)
FB('L22', 'PWR_RET3', 'GND', group=g)
P('F10', 'Device:Fuse', 'ATO 5A', 'Fuse:FuseHolder_Blade_ATO_Littelfuse_FLR_178.6165',
  {'1': 'PWR_IN', '2': 'PWR_FUSED'},
  'NEW: replaceable automotive fuse (ATO 5 A blade); last-resort protection when powered from a car; '
  '5 A so that the PTC F1 (trips at about 4 A) acts first', g)
PTC('F1', 'MF-R185 (1,85 A)', 'PWR_FUSED', '12V_F',
    'NEW: polymer fuse, resets itself after cooling down. The current of the WHOLE telescope flows through it (both boards, '
    'both motors, the hand controller), hence about 2 A; confirm the value by measuring the draw with both axes moving', g)
D('D1', '1N5822', FP_DO201, '12V_P', '12V_F',
  'CHANGED: at the input; blocks reverse polarity at any current (3 A, 40 V)', g, 'Device:D_Schottky')
D('D4', 'P6KE22A', FP_DO15, 'D12V', 'GND',
  'NEW: TVS with an 18.8 V stand-off (conducts from about 21 V, like the SMBJ18A of the SMD board) on the main D12V rail (after the switch J3), so it also protects '
  'the other board (AZ), powered only through RJ45 (and trips F3 when 12 V is applied to RJ45 the wrong way round). '
  'A 19 V supply does NOT trigger the protection; at 24 V the diode fails short and trips F1/F10 (or F3)', g,
  'Device:D_TVS')
R('R70', '4k7', '12V_P', 'LED_IN_A', 'NEW', g)
D('D18', 'green 3mm', FP_LED, 'GND', 'LED_IN_A',
  'NEW: "12V IN" LED (voltage from this board\'s DC jack, before the switch); off = no supply from the jack, '
  'reverse polarity, or a board powered only through RJ45 (normal then)', g, 'Device:LED')
P('J3', 'Connector_Generic:Conn_01x02', 'ON/OFF', 'Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical',
  {'1': '12V_P', '2': '12V_SW'}, 'ON/OFF switch in the cover; JST-PH 2.0 mm as on the original', g)
C('C12', '100n/50V', '12V_SW', 'GND', group=g)
FB('L1', '12V_SW', 'D12V', group=g)
P('C1', 'Device:C', '10u/50V X7R', 'Capacitor_THT:C_Rect_L7.0mm_W4.5mm_P5.00mm', {'1': 'D12V', '2': 'GND'},
  'CHANGED: 50 V instead of 25 V; X7R ceramic instead of an electrolytic: keeps its capacitance in frost '
  '(the 7805 needs only 0.33 uF at its input)', g)
C('C2', '100n/50V', 'D12V', 'GND', group=g)
P('U1', 'Regulator_Linear:L7805', 'L7805', 'Package_TO_SOT_THT:TO-220-3_Horizontal_TabDown',
  {'1': 'D12V', '2': 'GND', '3': 'VCC_REG'}, 'CHANGED: TO-220 lying flat (was DPAK); has internal current and thermal limiting', g)
D('D17', '1N4007', FP_DO41, 'D12V', 'VCC_REG', 'NEW: protects the 7805 when 5 V is higher than its input', g)
P('C3', 'Device:C_Polarized', '10u/50V', 'Capacitor_THT:CP_Radial_D5.0mm_P2.00mm', {'1': 'VCC_REG', '2': 'GND'}, group=g)
C('C4', '100n', 'VCC_REG', 'GND', group=g)
SJ('J13', 'JMP 5V', 'VCC_REG', 'VCC',
   'NEW: section jumper; removed = 5 V from the 7805 disconnected from the rest of the board (regulator test)', g)
D('D16', 'P6KE6.8A', FP_DO15, 'VCC', 'GND',
  'NEW: clamps 5 V if the 7805 fails short (partial protection: until F1/F10 trip the voltage can reach 8-10 V; '
  'the diode then usually fails short and has to be replaced)', g, 'Device:D_TVS')

# ---------------------------------------------------------------- hand controller and other board jacks
g = 'bus'
P('J4', 'Connector:RJ12', 'HC', 'MC004R:RJ12_OST_PJ012-6P6CX_Vertical',
  {'1': None, '2': 'HC_TXRX', '3': 'HC_12V', '4': 'HC_TXRX', '5': 'HC_GND', '6': 'HC_DROP'},
  'hand controller "HC" jack, on the bottom of the board', g)
SJ('J15', 'JMP 12V OUT', 'D12V', 'D12V_OUT',
   'NEW: section jumper; removed = no 12 V to the hand controller and the AZ board', 'power')
PTC('F2', 'MF-R050 (0,5 A)', 'D12V_OUT', 'D12V_HC', 'NEW: 12 V to the hand controller; a short in a badly plugged cable will not burn the board', 'power')
FB('L8', 'D12V_HC', 'HC_12V', group=g)
FB('L9', 'HC_TXRX', 'TXRX_BUS', group=g)
FB('L10', 'HC_GND', 'GND', group=g)
FB('L23', 'HC_GND', 'GND', group=g)
FB('L11', 'HC_DROP', 'DROP_BUS', group=g)
C('C33', '100n/50V', 'D12V', 'GND', group=g)
P('J5', 'Connector:RJ45', 'AZ MOTOR', 'Connector_RJ:RJ45_OST_PJ012-8P8CX_Vertical',
  {'1': 'J1_12V', '2': None, '3': 'J1_TXRX', '4': 'J1_12V', '5': 'J1_TXRX', '6': 'J1_GND', '7': 'J1_DROP',
   '8': 'J1_GND'}, '"AZ MOTOR" jack to the AZ axis board, on the bottom of the board', g)
PTC('F3', 'MF-R160 (1,6 A)', 'D12V_OUT', 'D12V_J1',
    'NEW: 12 V to the AZ board (also powers its motor); 1.6 A (SMD 1.5 A), below F1', 'power')
FB('L4', 'D12V_J1', 'J1_12V', group=g)
FB('L5', 'J1_TXRX', 'TXRX_BUS', group=g)
FB('L6', 'J1_GND', 'GND', group=g)
FB('L24', 'J1_GND', 'GND', group=g)
FB('L7', 'J1_DROP', 'DROP_BUS', group=g)
C('C28', '100p', 'TXRX_BUS', 'GND', 'empty pad as on the original (part_numbers.DNP); room for a TxRxD line filter', g)
C('C31', '100p', 'DROP_BUS', 'GND', 'empty pad as on the original (part_numbers.DNP); room for a DROP line filter', g)
C('C32', '100n/50V', 'D12V', 'GND', group=g)
R('R2', '10k', 'VCC', 'TXRX_BUS', 'TxRxD line pull-up', g)
R('R1', '10k', 'VCC', 'DROP_BUS', 'DROP line pull-up', 'protect')

# ---------------------------------------------------------------- communication line protection
g = 'protect'
D('D5', 'P4KE22CA', FP_DO15_STANDING, 'TXRX_BUS', 'GND',
  'NEW: bidirectional TVS on TxRxD (ESD, spikes). 18 V working voltage (conducts from about 20 V), so that 12-15 V '
  'from a battery applied to the line by mistake does not burn the diode', 'protect', 'Device:D_TVS')
D('D6', 'P4KE22CA', FP_DO15_STANDING, 'DROP_BUS', 'GND',
  'NEW: bidirectional TVS on DROP (like D5)', 'protect', 'Device:D_TVS')
R('R50', '100k', 'TXRX_BUS', 'RX_PIC',
  'NEW: limits the current into RX (with 30 V on the line 0.3 mA into the PIC protection diodes, 20 mA allowed). 100 kΩ so that '
  'an unpowered PIC (J17, F4) does not load the data line', g)
R('R51', '100k', 'DROP_BUS', 'DROP_PIC', 'NEW: like R50, for the DROP line (RA4)', g)
P('Q1', 'Transistor_FET:2N7000', '2N7000', FP_TO92, {'1': 'GND', '2': 'TX_INV', '3': 'Q1_D'},
  'CHANGED: transmitting through a 60 V transistor instead of the diode D3 straight from the TX pin (D3 stays as a fallback, JP5)', g)
R('R77', '100R', 'TX_Q1', 'Q1_D',
  'NEW: limits the Q1 current to about 0.14 A when the line has 12 V on it (badly plugged cable) while transmitting; '
  'low level on the line 0.1-0.45 V (depends on the pull-up in the hand controller, unknown; the original with diode D3 gave about 0.7 V)', g)
R('R71', '100k', 'TX_INV', 'GND', 'NEW: transistor off when there is no 74HC14 in the socket', g)
R('R52', '10k', 'VCC', 'TX_BUF', 'NEW: transmit gate input high at rest (reset, no PIC, unpowered PIC)', g)
P('Q2', 'Transistor_FET:2N7000', '2N7000', FP_TO92, {'1': 'TX_SRC', '2': 'VCC_U5', '3': 'TX_BUF'},
  'NEW: switch as in a level shifter (gate on the PIC supply): TX low pulls the gate input down; '
  'an unpowered PIC (jumper J17, F4) cannot pull the data line low', g)
R('R69', '220R', 'TX_PIC', 'TX_SRC', 'NEW: TX pin protection', g)
P('JP5', 'Jumper:SolderJumper_3_Bridged12', 'TX SEL', 'Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm',
  {'1': 'TX_Q1', '2': 'TXRX_BUS', '3': 'TX_D3'},
  'FALLBACK: transmit path. Bridged 1-2 at the factory = through Q1; if the hand controller does not answer, cut 1-2 and '
  'solder 2-3 = the original path through diode D3 (the TX pin pulls the line down)', g)
D('D3', '1N4148', FP_DO35, 'TX_PIC', 'TX_D3',
  'FALLBACK: the original transmit diode (K straight to the TX pin, A to the line), used only with JP5 on 2-3. '
  'Not behind R69: its drop would lift the low level of the line to about 1 V instead of the original 0.7 V', g)
P('JP6', 'Jumper:SolderJumper_2_Open', 'RX BYPASS', 'Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm',
  {'1': 'TXRX_BUS', '2': 'RX_PIC'},
  'FALLBACK: open at the factory = RX through R50 100k; soldered = RX straight from the line as on the original '
  '(if R50 with the pin capacitance slows the edges too much)', g)
R('R53', '100k', 'TXRX_BUS', 'COM_SENSE',
  'NEW: CMOS 74HC14 input of the activity LED (100 kΩ minimises the line load when the board is off)', g)

# ---------------------------------------------------------------- service
g = 'service'
P('J6', 'Connector_Generic:Conn_01x06', 'ICSP', 'Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical',
  {'1': 'MCLR', '2': 'VCC', '3': 'GND', '4': 'PGD', '5': 'PGC', '6': None}, 'NEW: PICkit programming', g)
P('J7', 'Connector_Generic:Conn_01x04', 'UART 5V', 'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical',
  {'1': 'GND', '2': 'TXRX_BUS', '3': 'UART_TXIN', '4': 'DROP_BUS'},
  'NEW: 1 GND, 2 to the adapter RX, 3 adapter TX, 4 DROP', g)
D('D9', '1N4148', FP_DO35, 'UART_TXIN', 'TXRX_BUS', 'NEW: K to the adapter TX, A to the line (as in the forum thread)', g)
R('R54', '2k2', 'VCC', 'LED_PWR_A', 'NEW', g)
D('D10', 'green 3mm', FP_LED, 'GND', 'LED_PWR_A', 'NEW: "5V" LED', g, 'Device:LED')
R('R55', '4k7', 'COM_LED', 'LED_COM_A', 'NEW', g)
D('D11', 'yellow 3mm', FP_LED, 'GND', 'LED_COM_A', 'NEW: "COM" LED, blinks while talking to the hand controller', g, 'Device:LED')
R('R56', '4k7', 'RC4_LED', 'LED_RC4_A', 'NEW (optional)', g)
D('D12', 'red 3mm', FP_LED, 'GND', 'LED_RC4_A', 'NEW (optional): LED on RC4', g, 'Device:LED')
for i, (net, name) in enumerate([('D12V', '12V'), ('VCC', '5V'), ('GND', 'GND'), ('GND', 'GND'),
                                 ('TXRX_BUS', 'TxRxD'), ('RX_PIC', 'RX'), ('TX_PIC', 'TX'), ('MCLR', 'MCLR'),
                                 ('MOT_EN', 'EN'), ('PWM_A', 'PWM-A'), ('PWM_B', 'PWM-B'),
                                 ('ENC_RB2', 'ENC-RB2'), ('ENC_RB3', 'ENC-RB3'), ('ENC_RB4', 'ENC-RB4'),
                                 ('ENC_RB5', 'ENC-RB5'), ('VMOT', 'VMOT')]):
    P(f'TP{i+1}', 'Connector:TestPoint', name, FP_TP, {'1': net}, 'NEW: test point', g)

# ---------------------------------------------------------------- microcontroller
g = 'mcu'
P('U5', 'MCU_Microchip_PIC16:PIC16F886-IP', 'PIC16F886-I/SP', 'Package_DIP:DIP-28_W7.62mm_Socket',
  {'1': 'MCLR', '2': 'RA0_PIN', '3': 'RA1_PIN', '4': 'RA2_PIN', '5': 'RA3_PIN', '6': 'DROP_PIC', '7': 'RA5_PIN',
   '8': 'GND', '9': 'OSC1', '10': 'OSC2', '11': 'MOT_EN', '12': 'PWM_B', '13': 'PWM_A', '14': None,
   '15': 'RC4_LED', '16': None, '17': 'TX_PIC', '18': 'RX_PIC', '19': 'GND', '20': 'VCC_U5', '21': 'RB0_PD',
   '22': 'RB1_PD', '23': 'RB2_PIN', '24': 'RB3_PIN', '25': 'RB4_PIN', '26': 'RB5_PIN', '27': 'PGC', '28': 'PGD'},
  'CHANGED: DIP-28 in a socket; pin assignment 1:1 with the original', g)
SJ('J17', 'JMP 5V PIC', 'VCC', 'VCC_MCU',
   'NEW: section jumper; removed = unpowered PIC (the data line stays free: Q2, R50, R64-R67, R76)', g)
PTC('F4', 'MF-R010 (0,1 A)', 'VCC_MCU', 'VCC_U5', 'NEW: protects a PIC inserted backwards into the socket', g)
C('C6', '100n', 'VCC_U5', 'GND', group=g)
R('R76', '2k2', 'VCC_U5', 'GND',
  'NEW: discharges the PIC supply after cutting J17 / tripping F4 (the maximum parasitic current from the inputs, 0.46 mA, '
  'gives < 1 V across 2.2 kΩ, and a lower current draw relieves the regulator U1)', g)
D('D15', 'BAT85', FP_DO35, 'MCLR_PU', 'VCC_U5',
  'NEW: the programming voltage (12 V) from the PICkit does not get back into the 5 V line', g, 'Device:D_Schottky')
R('R20', '10k', 'MCLR_PU', 'MCLR', group=g)
P('Y1', 'Device:Crystal', '20MHz', 'Crystal:Crystal_HC49-4H_Vertical', {'1': 'OSC1', '2': 'OSC2'},
  'CHANGED: through-hole HC-49', g)
C('C7', '22p', 'OSC1', 'GND', group=g)
C('C8', '22p', 'OSC2', 'GND', group=g)
P('J8', 'Connector_Generic:Conn_02x03_Odd_Even', 'P4 JP1-JP3',
  'Connector_PinHeader_2.54mm:PinHeader_2x03_P2.54mm_Vertical',
  {'1': 'RA0_JP1', '2': 'GND', '3': 'RA1_JP2', '4': 'GND', '5': 'RA2_JP3', '6': 'GND'},
  'jumpers like P4 on the original (JP1 = RA0, JP2 = RA1, JP3 = RA2). The firmware (0x1185) uses them to select the mount model: '
  'gear ratios, ticks per revolution and motor direction (open 0x98, JP1 0x99, JP2 0x9A, JP3 0x9B); '
  'all OPEN on both original boards of this telescope', g)
R('R10', '47k', 'VCC_U5', 'RA0_JP1', group=g)
R('R9', '47k', 'VCC_U5', 'RA1_JP2', group=g)
R('R8', '47k', 'VCC_U5', 'RA2_JP3', group=g)
R('R60', '1k', 'RA0_PIN', 'RA0_JP1', 'NEW: protection if a wrong firmware makes the pin an output with the jumper fitted', g)
R('R61', '1k', 'RA1_PIN', 'RA1_JP2', 'NEW', g)
R('R62', '1k', 'RA2_PIN', 'RA2_JP3', 'NEW', g)
R('R63', '1k', 'RA3_PIN', 'ALTAZ', 'NEW', g)
R('R3', '10k', 'VCC_U5', 'ALTAZ', group=g)
P('J9', 'Connector_Generic:Conn_01x03', 'ALT/AZ', 'Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical',
  {'1': 'ALTAZ', '2': 'GND', '3': None},
  'ALT/AZ: 1x3 header with a removable jumper. Jumper on pins 1-2 = RA3 low = axis 2 = ALT; '
  'jumper on pins 2-3 (pin 3 unused, a place to park it) or removed = axis 1 = AZ', g)
# the firmware does not set TRISB: RB0, RB1, RB6, RB7 are unconnected inputs (floating on the original)
R('R90', '100k', 'RB0_PD', 'GND', 'NEW: the unused RB0 input does not float (less noise and current draw)', g)
R('R91', '100k', 'RB1_PD', 'GND', 'NEW: the unused RB1 input does not float', g)
R('R92', '100k', 'PGC', 'GND', 'NEW: RB6/PGC does not float without a programmer (the PICkit has its own 4.7 kΩ, no conflict)', g)
R('R93', '100k', 'PGD', 'GND', 'NEW: RB7/PGD does not float without a programmer', g)
R('R64', '47k', 'ENC_SEL_RB2', 'RB2_PIN',
  'NEW: protection against a wrong firmware (pin as an output); 47 kΩ so that the 74HC14 does not power the PIC through its inputs', g)
R('R65', '47k', 'ENC_SEL_RB3', 'RB3_PIN', 'NEW', g)
R('R66', '47k', 'ENC_SEL_RB4', 'RB4_PIN', 'NEW', g)
R('R67', '47k', 'ENC_SEL_RB5', 'RB5_PIN', 'NEW', g)
P('JP4', 'MC004R:SolderJumper_4x2_Bridged', 'ENC SEL', 'MC004R:SolderJumper_2x04_P2.54mm_Bridged_THT',
  {'1': 'ENC_RB2', '2': 'ENC_SEL_RB2', '3': 'ENC_RB3', '4': 'ENC_SEL_RB3',
   '5': 'ENC_RB4', '6': 'ENC_SEL_RB4', '7': 'ENC_RB5', '8': 'ENC_SEL_RB5'},
  'FALLBACK: encoder line selector, 74HC14 side on the odd pads, PIC side (R64-R67) on the even ones. All bridged at the '
  'factory as the photos and the firmware say; if a sensor line turns out swapped, cut the bridges and wire the pads '
  'in the right order', g)
R('R89', '1k', 'RA5_PIN', 'RA5_PAD',
  'FALLBACK: RA5 (the firmware drives it, the forum schematic leaves it unconnected) to pad TP17; 1k protects the pin', g)
P('TP17', 'Connector:TestPoint', 'RA5', FP_TP, {'1': 'RA5_PAD'}, 'FALLBACK: RA5 pad, for a wire if the original used RA5', g)

# ---------------------------------------------------------------- motor driver
g = 'motor'
P('U6', 'Driver_Motor:L293D', 'L293D', 'Package_DIP:DIP-16_W7.62mm_Socket',
  {'1': 'L293_EN', '2': 'IN1', '3': 'MOT_A', '4': 'GND', '5': 'GND', '6': 'MOT_B', '7': 'IN2', '8': 'VMOT',
   '9': 'GND', '10': 'GND', '11': None, '12': 'GND', '13': 'GND', '14': None, '15': 'GND', '16': 'VCC_U6'},
  'CHANGED: L293D DIP-16 (built-in diodes and thermal protection); EN2, IN3, IN4 to GND as on the original', g)
PTC('F7', 'MF-R020 (0,2 A)', 'VCC', 'VCC_U6', 'NEW', g)
C('C11', '100n', 'VCC_U6', 'GND', group=g)
R('R68', '220R', 'MOT_EN', 'L293_EN', 'NEW: RC0 pin protection', g)
R('R72', '10k', 'L293_EN', 'GND', 'NEW: motor off while the PIC is in reset, missing, or running a wrong firmware', g)
R('R45', '220R', 'PWM_B', 'IN1', 'CHANGED: 220 Ω instead of 0 Ω (protects the RC1/CCP2 pin)', g)
R('R73', '10k', 'IN1', 'GND', 'NEW', g)
R('R44', '220R', 'PWM_A', 'IN2', 'CHANGED: 220 Ω instead of 0 Ω (protects the RC2/CCP1 pin)', g)
R('R74', '10k', 'IN2', 'GND', 'NEW', g)
SJ('J14', 'JMP MOTOR', 'D12V', 'D12V_MOT',
   'NEW: section jumper; removed = motor unpowered (safe tests of the rest)', g)
PTC('F8', 'MF-R075 (0,75 A)', 'D12V_MOT', 'VMOT_F',
  'NEW: shorted motor wires or a stalled motor; choose the value after measuring the motor current', g)
FB('L2', 'VMOT_F', 'VMOT', group=g)
P('C9', 'Device:C_Polarized', '100u/50V', 'Capacitor_THT:CP_Radial_D8.0mm_P3.50mm', {'1': 'VMOT', '2': 'GND'},
  'CHANGED: 50 V', g)
C('C10', '100n/50V', 'VMOT', 'GND', group=g)
C('C18', '100n/50V', 'MOT_A', 'MOT_B', 'empty pad as on the original (part_numbers.DNP)', g)
FB('L13', 'MOT_B', 'MOTOR_1', group=g)
FB('L12', 'MOT_A', 'MOTOR_2', group=g)
P('J10', 'Connector_Generic:Conn_01x03', 'MOTOR', 'Connector_JST:JST_PH_B3B-PH-K_1x03_P2.00mm_Vertical',
  {'1': 'MOTOR_1', '2': None, '3': 'MOTOR_2'},
  'JST-PH 3-pin as on the original (confirmed from photos IMG_1089/1094): pin 1 (square, black) = L13/OUT2, '
  'pin 3 (round, red) = L12/OUT1', g)

# ---------------------------------------------------------------- encoders
g = 'encoder'
SJ('J16', 'JMP 5V ENC', 'VCC', 'VCC_ENCS',
   'NEW: section jumper; removed = encoders (sensors, LM2902) unpowered; the 74HC14 stays powered (transmitting)', g)
PTC('F9', 'MF-R020 (0,2 A)', 'VCC_ENCS', 'VCC_ENC',
  'NEW: sensor supply; a short in a sensor cable or the motor plug in the wrong connector will not take down the 5 V', g)
P('J11', 'Connector_Generic:Conn_01x04', 'MOTOR-IR', 'Connector_JST:JST_PH_B4B-PH-K_1x04_P2.00mm_Vertical',
  {'1': 'MIR_1', '2': 'MIR_2', '3': 'MIR_3', '4': 'MIR_4'}, 'motor encoder', g)
FB('L18', 'MIR_1', 'VCC_ENC', group=g)
FB('L19', 'MIR_2', 'GND', group=g)
FB('L20', 'MIR_3', 'ENC_M_A', group=g)
FB('L21', 'MIR_4', 'ENC_M_B', group=g)
C('C22', '100n', 'VCC_ENC', 'GND', group=g)
P('J12', 'Connector_Generic:Conn_01x04', 'AXIS-IR', 'Connector_JST:JST_PH_B4B-PH-K_1x04_P2.00mm_Vertical',
  {'1': 'AIR_1', '2': 'AIR_2', '3': 'AIR_3', '4': 'AIR_4'}, 'axis encoder (DOBGT-F00-034 board)', g)
FB('L14', 'AIR_1', 'VCC_ENC', group=g)
FB('L15', 'AIR_2', 'GND', group=g)
FB('L16', 'AIR_3', 'ENC_A_A', group=g)
FB('L17', 'AIR_4', 'ENC_A_B', group=g)
C('C23', '100n', 'VCC_ENC', 'GND', group=g)
R('R30', '1k', 'ENC_M_A', 'GND', group=g)
C('C25', '1n', 'ENC_M_A', 'GND', 'value on the original unknown – measure it!', g)
R('R36', '1k', 'ENC_M_B', 'GND', group=g)
C('C26', '1n', 'ENC_M_B', 'GND', 'value on the original unknown – measure it!', g)
R('R39', '1k', 'ENC_A_A', 'GND', group=g)
C('C29', '1n', 'ENC_A_A', 'GND', 'value on the original unknown – measure it!', g)
R('R33', '1k', 'ENC_A_B', 'GND', group=g)
C('C30', '1n', 'ENC_A_B', 'GND', 'value on the original unknown – measure it!', g)
# LM2902: non-inverting ×11 amplifiers as on the original: 10k from the output to the (−) input, 1k from the (−) input to ground
# (the forum schematic has 1k from the output to ground, i.e. a gain of 1; verify.py checks this).
# R5, R6, R7, R11 (amplifier bypasses in case U7 were missing) unpopulated as on the original (part_numbers.DNP).
# Channels and gates as on the original board: MOTOR-IR 3 -> B -> RB4, MOTOR-IR 4 -> A -> RB3,
# AXIS-IR 3 -> D -> RB2, AXIS-IR 4 -> C -> RB5 (verify.py checks this)
P('U7', 'Amplifier_Operational:LM2902', 'LM2902N', 'Package_DIP:DIP-14_W7.62mm_Socket',
  {'1': 'OUTA', '2': 'INA_N', '3': 'ENC_M_B',
   '7': 'OUTB', '6': 'INB_N', '5': 'ENC_M_A',
   '8': 'OUTC', '9': 'INC_N', '10': 'ENC_A_B',
   '14': 'OUTD', '13': 'IND_N', '12': 'ENC_A_A',
   '4': 'VCC_U7', '11': 'GND'}, 'CHANGED: LM2902 (−40…125 °C, the same pinout as the LM324; the telescope works in frost), DIP-14 in a socket', g)
PTC('F5', 'MF-R010 (0,1 A)', 'VCC_ENCS', 'VCC_U7', 'NEW: protects an LM324 inserted backwards', g)
R('R32', '10k', 'INA_N', 'OUTA', group=g); R('R31', '1k', 'INA_N', 'GND', group=g); R('R5', '1k', 'OUTA', 'ENC_M_B', group=g)
R('R38', '10k', 'INB_N', 'OUTB', group=g); R('R37', '1k', 'INB_N', 'GND', group=g); R('R7', '1k', 'OUTB', 'ENC_M_A', group=g)
R('R35', '10k', 'INC_N', 'OUTC', group=g); R('R34', '1k', 'INC_N', 'GND', group=g); R('R6', '1k', 'OUTC', 'ENC_A_B', group=g)
R('R41', '10k', 'IND_N', 'OUTD', group=g); R('R40', '1k', 'IND_N', 'GND', group=g); R('R11', '1k', 'OUTD', 'ENC_A_A', group=g)
C('C21', '100n', 'VCC_U7', 'GND', group=g)
# 74HC14: 4 encoder gates as on the original + 2 spare ones (A2, A3) for transmitting and the activity LED
P('U8', '74xx:74HC14', '74HC14', 'Package_DIP:DIP-14_W7.62mm_Socket',
  {'1': 'OUTB', '2': 'ENC_RB4', '9': 'OUTD', '8': 'ENC_RB2', '11': 'OUTA', '10': 'ENC_RB3',
   '13': 'OUTC', '12': 'ENC_RB5', '3': 'TX_BUF', '4': 'TX_INV', '5': 'COM_SENSE', '6': 'COM_LED',
   '14': 'VCC_U8', '7': 'GND'}, 'CHANGED: DIP-14; gates 2 and 3 (unused on the original, inputs 3 and 5 tied to RB5 and RB3) used for TX and the LED', g)
PTC('F6', 'MF-R010 (0,1 A)', 'VCC', 'VCC_U8',
    'NEW: protects a 74HC14 inserted backwards; powered straight from 5 V (not through J16), because transmitting goes through U8', g)
C('C27', '100n', 'VCC_U8', 'GND', group=g)

# ---------------------------------------------------------------- diagnostics (NEW)
g = 'diag'
# (net, label, when the LED is off). 12V OUT and 5V ENC sit before a branch into two fuses, so they show only the jumper;
# a tripped fuse there shows elsewhere.
SECTION_LEDS = [
    ('VMOT', '12V MOTOR', 'J14 cut or F8 tripped'),
    ('D12V_OUT', '12V OUT', 'J15 cut. It sits before F2 and F3, so it stays lit when one of them trips: a tripped F2 '
                            'leaves the hand controller dark, a tripped F3 turns off the 5V LED of the other board'),
    ('VCC_U5', '5V PIC', 'J17 cut or F4 tripped'),
    ('VCC_ENCS', '5V ENC', 'J16 cut. It sits before F5 and F9, so it stays lit when one of them trips: '
                           'the encoder LEDs then stop blinking'),
]
for i, (net, lbl, off_when) in enumerate(SECTION_LEDS):
    R(f'R{80+i}', '4k7', net, f'LED_S{i+1}_A', f'NEW: section power LED "{lbl}"', g)
    D(f'D{21+i}', 'green 3mm', FP_LED, 'GND', f'LED_S{i+1}_A', f'NEW: "{lbl}" LED; off = {off_when}', g, 'Device:LED')
R('R84', '2k2', 'MOT_A', 'LED_MOT', 'NEW: motor direction LEDs', g)
D('D25', 'red 3mm', FP_LED, 'MOT_B', 'LED_MOT', 'NEW: "MOTOR →" LED, lights while turning one way', g, 'Device:LED')
D('D26', 'green 3mm', FP_LED, 'LED_MOT', 'MOT_B', 'NEW: "MOTOR ←" LED, lights while turning the other way', g, 'Device:LED')
for i, net in enumerate(['ENC_RB2', 'ENC_RB3', 'ENC_RB4', 'ENC_RB5']):
    R(f'R{85+i}', '4k7', net, f'LED_E{i+1}_A', 'NEW', g)
    D(f'D{27+i}', 'yellow 3mm', FP_LED, 'GND', f'LED_E{i+1}_A',
      f'NEW: encoder LED ({net[-3:]}); blinks while turning = the sensor works', g, 'Device:LED')

# ---------------------------------------------------------------- mechanics
PARTS.extend(mounting_hole(f'H{i+1}') for i in range(4))

# nets that need an ERC power flag (powered through passive parts)
PWR_FLAGS = ['GND', 'D12V', 'VMOT', 'PWR_IN', 'VCC', 'VCC_U5', 'VCC_U6', 'VCC_U7', 'VCC_U8']
