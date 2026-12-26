#!/usr/bin/env python3
"""Bring-up map of the board: test points, LEDs, jumpers and connectors with their positions (for testing and fault finding).

python3 bringup_map.py [smd4|tht|all] -> <board folder>/BRINGUP_MAP.md. Coordinates in mm from the bottom left corner, looking at the top
(the IC side); parts on the bottom use the same coordinates (a view "through the board").
"""
import sys
import pcbnew
import led_labels
from variants import selected_variants

ENCODER_SIGNALS = {'RB2': 'axis encoder A (AXIS-IR 3)', 'RB3': 'motor encoder B (MOTOR-IR 4)',
                   'RB4': 'motor encoder A (MOTOR-IR 3)', 'RB5': 'axis encoder B (AXIS-IR 4)'}
EXPECT = {   # test point (name) -> what to expect
    '12V': '12 V after the switch and L1 (D12V)', '5V': '4.9-5.1 V (after J13; with J13 cut, measure at U1/C3)', 'GND': 'ground', 'TxRxD': 'data line: about 5 V at rest',
    'RX': 'PIC pin 18: same as TxRxD (through 100 kΩ)', 'TX': 'PIC pin 17: 5 V at rest, pulses while replying',
    'MCLR': 'about 4.7 V (0 V = PIC held in reset)', 'EN': 'RC0: 5 V when the motor is enabled', 'PWM-A': 'RC2: PWM 19.5 kHz (direction A)',
    'PWM-B': 'RC1: PWM 19.5 kHz (direction B)', 'VMOT': '12 V at the L293 (after J14, F8, L2)',
    'RA5': 'PIC pin 7 through R89 1 kΩ; not connected anywhere else (see Fallbacks)',
    **{f'ENC-{pin}': f'{signal}: 0/5 V square wave while turning' for pin, signal in ENCODER_SIGNALS.items()},
}
LED_ROLES = {
    'D18': '12 V from this board\'s DC jack (before the switch); stays off on a board powered through RJ45',
    'D10': 'main 5 V rail (after J13; off when J13 is cut for a regulator test)', 'D11': 'blinks when the data line is pulled low (talking to the hand controller)',
    'D12': 'signal from the PIC (the firmware toggles it)', 'D21': 'motor 12 V (after J14, F8)',
    'D22': '12 V to the hand controller and the other board (after J15, before F2 and F3: stays lit when they trip)',
    'D23': 'PIC 5 V (after J17, F4)',
    'D24': '5 V for the encoders and LM2902 (after J16, before F5 and F9: stays lit when they trip)',
    'D25': 'motor turning one way', 'D26': 'motor turning the other way',
    **{led: f'{pin}, {signal}' for led, (pin, signal) in zip(('D27', 'D28', 'D29', 'D30'), ENCODER_SIGNALS.items())}}
JUMP = {'J9': 'ALT/AZ, 3-pin header with a removable jumper: pins 1-2 = axis 2 (ALT); pins 2-3 or none = axis 1 (AZ)', 'J13': '5 V from U1 to the rest of the board',
        'J14': '12 V to the motor', 'J15': '12 V to the hand controller and the other board', 'J16': '5 V for the encoders and LM2902 (74HC14 stays powered)',
        'J17': 'PIC 5 V (once cut, the PIC does not load the data line)', 'JP1': 'P4 JP1 (RA0): open', 'JP2': 'P4 JP2 (RA1): open',
        'JP3': 'P4 JP3 (RA2): open',
        'J8': 'P4, 2x3 header: a shunt on pins 1-2 = JP1 (RA0), 3-4 = JP2 (RA1), 5-6 = JP3 (RA2); none fitted (mount model as on the original)'}
# the tables cover both boards; each map lists the parts its board has (JP1-JP3 on SMD, the J8 header on THT)
# what each fallback is set to at the factory and how to switch it (fallbacks.py)
FALLBACK = {
    'JP4': 'ENC SEL, encoder lines. Factory: 4 copper bridges; the pad marked RB2..RB5 goes to that PIC pin (through R64-R67), '
           'the other pad of the pair, marked with its sensor (AX = AXIS-IR, MO = MOTOR-IR, A/B = pin 3/4), to the 74HC14 output '
           '(and its LED). If the firmware counts a line wrongly: cut the bridges '
           'of the pairs concerned and wire each 74HC14 pad to the right RB pad. The emulator with the original firmware: the position '
           'is counted from the axis encoder (RB2, RB5), so swapped RB2/RB5 make it count backwards, swapped RB3/RB4 change nothing',
    'JP5': 'TX SEL, transmit path. Factory: middle pad (data line) bridged to the Q1 side = transmit through Q1. If the hand '
           'controller gets no answer: cut that bridge and solder the middle pad to the other outer pad = through D3, as on the original',
    'JP6': 'RX BYP, receive path. Factory: open = RX through R50 100 kΩ. If replies are garbled: solder it = RX straight from the '
           'line, as on the original',
    'D3': 'the original transmit diode; fitted, in use only when JP5 is switched to it',
    'TP17': 'RA5: pad for a wire, through R89 1 kΩ, if RA5 turns out to be connected on the original',
}
CONN = {'J2': 'DC 12 V (centre +)', 'J3': 'ON/OFF switch', 'J4': 'RJ12 hand controller (HC)', 'J5': 'RJ45 to the other board',
        'J6': 'ICSP PICkit: 1 MCLR, 2 VDD (board 5 V), 3 GND, 4 PGD, 5 PGC, 6 unused',
        'J7': 'UART 5 V: 1 GND, 2 TxRxD (to the adapter RX), 3 adapter TX (through D9), 4 DROP',
        'J10': 'MOTOR: 1 L13/OUT2 (black), 3 L12/OUT1 (red)', 'J11': 'MOTOR-IR: 1 +5 V, 2 GND, 3 A, 4 B', 'J12': 'AXIS-IR: 1 +5 V, 2 GND, 3 A, 4 B'}


def led_descriptions(labels):
    """LED -> its label on the board and what it shows."""
    return {ref: f'{labels[ref]}: {role}' for ref, role in LED_ROLES.items()}


def bringup_steps(leds):
    """The bring-up steps, naming the LEDs as the board prints them (led_labels)."""
    def named(*refs):
        return ', '.join(leds[ref] for ref in refs)
    return [
        '1. No cables: ohmmeter 12 V–GND and 5 V–GND (no short).',
        '2. 12 V supply limited to about 0.3 A into the DC jack, J3 (switch) closed: '
        f'LEDs {named("D18", "D10", "D23", "D24", "D21", "D22")} light up;',
        '   TP 5V = 4.9-5.1 V; current draw without motor and hand controller about 20-50 mA.',
        '3. Program the PIC through J6 with the board on 12 V (no `-w`): `pkcmd -p16F886 -f"MC004d.hex" -mpec`.',
        '4. 5 V USB-UART adapter on J7 (9600 8N1): `:e1` + Enter (AZ board, jumper J9 removed) or `:e2` (ALT) -> reply `=...`;',
        f'   the {leds["D11"]} LED blinks while sending in either direction.',
        f'5. Encoders: turning the axis by hand -> {leds["D27"]} and {leds["D30"]} blink (axis); turning the motor -> '
        f'{leds["D28"]} and {leds["D29"]} blink. Motor: after a move command {leds["D25"]} or {leds["D26"]} lights.',
        '6. When something does not work: cut a section jumper (J14 motor, J15 12 V output, J16 encoders, J17 PIC) and check the rest;',
        '   a drop of solder restores the jumper.',
        '7. Hand controller gets no answer, garbled replies or encoders counting the wrong way: see Fallbacks above.',
    ]


def main(argv):
    for variant in selected_variants(argv):
        print('saved', write(variant))


def write(variant):
    b = pcbnew.LoadBoard(str(variant.pcb))
    bb = b.GetBoardEdgesBoundingBox()
    parts = variant.parts()
    val = {p['ref']: p['value'] for p in parts}
    net = {p['ref']: next(iter(p['pins'].values()), '') for p in parts}

    def row(ref, text):
        f = b.FindFootprintByReference(ref)
        pads = list(f.Pads())
        x = sum(p.GetPosition().x for p in pads) / len(pads); y = sum(p.GetPosition().y for p in pads) / len(pads)
        return (f'| {ref} | {"bottom" if f.IsFlipped() else "top"} | {pcbnew.ToMM(x - bb.GetLeft()):.1f} | '
                f'{pcbnew.ToMM(bb.GetBottom() - y):.1f} | {text} |')

    key = lambda r: (r.rstrip('0123456789'), int(''.join(c for c in r if c.isdigit()) or 0))
    out = [f'# {variant.title}: bring-up map', '',
           'Generated file (`python3 bringup_map.py`). X, Y coordinates in mm from the bottom left corner, looking at the top',
           f'(the IC side, the jack edge at the bottom). Drawings: `../orders/pcbway/{variant.folder}/*_assembly_*.pdf`.',
           '', '## Test points', '', '| Point | Side | X | Y | Signal: what to expect |', '|---|---|---|---|---|']
    for r in sorted((r for r in val if r.startswith('TP')), key=key):
        out.append(row(r, f'**{val[r]}** (net `{net[r]}`): {EXPECT.get(val[r], "")}'))
    for title, table in (('LEDs', led_descriptions(led_labels.BY_BOARD[variant.key])), ('Jumpers (headers with a removable shunt: J9, on THT also J8; solder jumpers: closed at the factory except JP1-JP3, cut = open)', JUMP),
                         ('Fallbacks: to correct a doubtful connection without a new board', FALLBACK),
                         ('Connectors', CONN)):
        out += ['', f'## {title}', '', '| Part | Side | X | Y | Description |', '|---|---|---|---|---|']
        out += [row(r, t) for r, t in sorted(table.items(), key=lambda kv: key(kv[0])) if r in val]
    out += ['', '## Bring-up order for a new board', '', *bringup_steps(led_labels.BY_BOARD[variant.key]), '']
    path = variant.pcb.with_name('BRINGUP_MAP.md')
    path.write_text('\n'.join(out))
    return path


if __name__ == '__main__':
    main(sys.argv[1:])
