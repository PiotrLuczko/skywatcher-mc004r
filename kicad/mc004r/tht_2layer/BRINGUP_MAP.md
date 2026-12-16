# MC004-R THT 2-layer: bring-up map

Generated file (`python3 bringup_map.py`). X, Y coordinates in mm from the bottom left corner, looking at the top
(the IC side, the jack edge at the bottom). Drawings: `../orders/pcbway/tht_2layer/*_assembly_*.pdf`.

## Test points

| Point | Side | X | Y | Signal: what to expect |
|---|---|---|---|---|
| TP1 | top | 34.1 | 59.5 | **12V** (net `D12V`): 12 V after the switch and L1 (D12V) |
| TP2 | top | 29.6 | 70.5 | **5V** (net `VCC`): 4.9-5.1 V |
| TP3 | top | 34.1 | 64.5 | **GND** (net `GND`): ground |
| TP4 | top | 61.6 | 129.6 | **GND** (net `GND`): ground |
| TP5 | top | 54.6 | 72.5 | **TxRxD** (net `TXRX_BUS`): data line: about 5 V at rest |
| TP6 | top | 65.1 | 103.0 | **RX** (net `RX_PIC`): PIC pin 18: same as TxRxD (through 100 kΩ) |
| TP7 | top | 66.6 | 112.5 | **TX** (net `TX_PIC`): PIC pin 17: 5 V at rest, pulses while replying |
| TP8 | top | 23.1 | 127.0 | **MCLR** (net `MCLR`): about 4.7 V (0 V = PIC held in reset) |
| TP9 | top | 61.6 | 112.5 | **EN** (net `MOT_EN`): RC0: 5 V when the motor is enabled |
| TP10 | top | 69.1 | 129.6 | **PWM-A** (net `PWM_A`): RC2: PWM 19.5 kHz (direction A) |
| TP11 | top | 56.6 | 112.5 | **PWM-B** (net `PWM_B`): RC1: PWM 19.5 kHz (direction B) |
| TP12 | top | 135.6 | 62.5 | **ENC-RB2** (net `ENC_RB2`): axis encoder A (AXIS-IR 3): 0/5 V square wave while turning |
| TP13 | top | 130.6 | 62.5 | **ENC-RB3** (net `ENC_RB3`): motor encoder B (MOTOR-IR 4): 0/5 V square wave while turning |
| TP14 | top | 123.1 | 45.5 | **ENC-RB4** (net `ENC_RB4`): motor encoder A (MOTOR-IR 3): 0/5 V square wave while turning |
| TP15 | top | 125.6 | 62.5 | **ENC-RB5** (net `ENC_RB5`): axis encoder B (AXIS-IR 4): 0/5 V square wave while turning |
| TP16 | top | 81.6 | 66.0 | **VMOT** (net `VMOT`): 12 V at the L293 (after J14, F8, L2) |
| TP17 | top | 96.6 | 134.6 | **RA5** (net `RA5_PAD`): PIC pin 7 through R89 1 kΩ; not connected anywhere else (see Fallbacks) |

## LEDs

| Part | Side | X | Y | Description |
|---|---|---|---|---|
| D10 | top | 18.6 | 159.1 | 5V: regulator output |
| D11 | top | 28.1 | 159.1 | COM: blinks when the data line is pulled low (talking to the hand controller) |
| D12 | top | 37.5 | 159.1 | RC4: signal from the PIC (the firmware toggles it) |
| D18 | top | 9.1 | 159.1 | IN: 12 V from this board's DC jack (before the switch); stays off on a board powered through RJ45 |
| D21 | top | 47.0 | 159.1 | MOT: motor 12 V (after J14, F8) |
| D22 | top | 56.5 | 159.1 | OUT: 12 V to the hand controller and the other board (after J15) |
| D23 | top | 66.0 | 159.1 | PIC: PIC 5 V (after J17, F4) |
| D24 | top | 75.5 | 159.1 | ENC: 5 V for the encoders and LM2902 (after J16) |
| D25 | top | 85.0 | 159.1 | M>: motor turning one way |
| D26 | top | 94.5 | 159.1 | M<: motor turning the other way |
| D27 | top | 104.0 | 159.1 | E1: RB2, axis encoder A (AXIS-IR 3) |
| D28 | top | 113.5 | 159.1 | E2: RB3, motor encoder B (MOTOR-IR 4) |
| D29 | top | 123.0 | 159.1 | E3: RB4, motor encoder A (MOTOR-IR 3) |
| D30 | top | 132.6 | 159.1 | E4: RB5, axis encoder B (AXIS-IR 4) |

## Jumpers (headers with a removable shunt: J9, on THT also J8; solder jumpers: closed at the factory except JP1-JP3, cut = open)

| Part | Side | X | Y | Description |
|---|---|---|---|---|
| J8 | top | 90.0 | 130.1 | P4, 2x3 header: a shunt on pins 1-2 = JP1 (RA0), 3-4 = JP2 (RA1), 5-6 = JP3 (RA2); none fitted (mount model as on the original) |
| J9 | top | 90.0 | 114.0 | ALT/AZ, 3-pin header with a removable jumper: pins 1-2 = axis 2 (ALT); pins 2-3 or none = axis 1 (AZ) |
| J13 | top | 29.1 | 47.0 | 5 V from U1 to the rest of the board |
| J14 | top | 100.5 | 74.5 | 12 V to the motor |
| J15 | top | 5.5 | 76.5 | 12 V to the hand controller and the other board |
| J16 | top | 115.0 | 119.5 | 5 V for the encoders and LM2902 (74HC14 stays powered) |
| J17 | top | 33.5 | 121.0 | PIC 5 V (once cut, the PIC does not load the data line) |

## Fallbacks: to correct a doubtful connection without a new board

| Part | Side | X | Y | Description |
|---|---|---|---|---|
| D3 | top | 78.0 | 98.5 | the original transmit diode; fitted, in use only when JP5 is switched to it |
| JP4 | top | 96.4 | 111.0 | ENC SEL, encoder lines. Factory: 4 copper bridges; the pad marked RB2..RB5 goes to that PIC pin (through R64-R67), the other pad of the pair to the 74HC14 output (and its E LED). If the firmware counts a line wrongly: cut the bridges of the pairs concerned and wire each 74HC14 pad to the right RB pad. The emulator with the original firmware: the position is counted from the axis encoder (RB2, RB5), so swapped RB2/RB5 make it count backwards, swapped RB3/RB4 change nothing |
| JP5 | top | 64.5 | 95.0 | TX SEL, transmit path. Factory: middle pad (data line) bridged to the Q1 side = transmit through Q1. If the hand controller gets no answer: cut that bridge and solder the middle pad to the other outer pad = through D3, as on the original |
| JP6 | top | 58.5 | 96.0 | RX BYP, receive path. Factory: open = RX through R50 100 kΩ. If replies are garbled: solder it = RX straight from the line, as on the original |
| TP17 | top | 96.6 | 134.6 | RA5: pad for a wire, through R89 1 kΩ, if RA5 turns out to be connected on the original |

## Connectors

| Part | Side | X | Y | Description |
|---|---|---|---|---|
| J2 | bottom | 56.6 | 7.0 | DC 12 V (centre +) |
| J3 | top | 46.1 | 15.8 | ON/OFF switch |
| J4 | bottom | 90.3 | 12.3 | RJ12 hand controller (HC) |
| J5 | bottom | 75.1 | 12.7 | RJ45 to the other board |
| J6 | top | 14.1 | 137.1 | ICSP PICkit: 1 MCLR, 2 VDD (board 5 V), 3 GND, 4 PGD, 5 PGC, 6 unused |
| J7 | top | 14.1 | 96.0 | UART 5 V: 1 GND, 2 TxRxD (to the adapter RX), 3 adapter TX (through D9), 4 DROP |
| J10 | top | 60.4 | 50.4 | MOTOR: 1 L13/OUT2 (black), 3 L12/OUT1 (red) |
| J11 | top | 102.9 | 40.0 | MOTOR-IR: 1 +5 V, 2 GND, 3 A, 4 B |
| J12 | top | 102.9 | 24.9 | AXIS-IR: 1 +5 V, 2 GND, 3 A, 4 B |

## Bring-up order for a new board

1. No cables: ohmmeter 12 V–GND and 5 V–GND (no short).
2. 12 V supply limited to about 0.3 A into the DC jack, J3 (switch) closed: LEDs IN, 5V, PIC, ENC, MOT, OUT light up;
   TP 5V = 4.9-5.1 V; current draw without motor and hand controller about 20-50 mA.
3. Program the PIC through J6 with the board on 12 V (no `-w`): `pkcmd -p16F886 -f"MC004d.hex" -mpec`.
4. 5 V USB-UART adapter on J7 (9600 8N1): `:e1` + Enter (AZ board, jumper J9 removed) or `:e2` (ALT) -> reply `=...`;
   the COM LED blinks while sending in either direction.
5. Encoders: turning the axis by hand -> E1 and E4 blink (axis); turning the motor -> E2 and E3 blink. Motor: after a move command M> or M< lights.
6. When something does not work: cut a section jumper (J14 motor, J15 12 V output, J16 encoders, J17 PIC) and check the rest;
   a drop of solder restores the jumper.
7. Hand controller gets no answer, garbled replies or encoders counting the wrong way: see Fallbacks above.
