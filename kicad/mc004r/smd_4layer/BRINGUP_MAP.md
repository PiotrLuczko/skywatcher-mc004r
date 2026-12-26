# MC004-R SMD 4-layer: bring-up map

Generated file (`python3 bringup_map.py`). X, Y coordinates in mm from the bottom left corner, looking at the top
(the IC side, the jack edge at the bottom). Drawings: `../orders/pcbway/smd_4layer/*_assembly_*.pdf`.

## Test points

| Point | Side | X | Y | Signal: what to expect |
|---|---|---|---|---|
| TP1 | top | 11.6 | 24.4 | **12V** (net `D12V`): 12 V after the switch and L1 (D12V) |
| TP2 | top | 2.1 | 11.3 | **5V** (net `VCC`): 4.9-5.1 V (after J13; with J13 cut, measure at U1/C3) |
| TP3 | top | 14.1 | 24.4 | **GND** (net `GND`): ground |
| TP4 | top | 40.1 | 47.9 | **GND** (net `GND`): ground |
| TP5 | top | 55.6 | 15.3 | **TxRxD** (net `TXRX_BUS`): data line: about 5 V at rest |
| TP6 | top | 57.1 | 33.4 | **RX** (net `RX_PIC`): PIC pin 18: same as TxRxD (through 100 kΩ) |
| TP7 | top | 40.1 | 50.4 | **TX** (net `TX_PIC`): PIC pin 17: 5 V at rest, pulses while replying |
| TP8 | top | 21.1 | 40.9 | **MCLR** (net `MCLR`): about 4.7 V (0 V = PIC held in reset) |
| TP9 | top | 26.1 | 28.4 | **EN** (net `MOT_EN`): RC0: 5 V when the motor is enabled |
| TP10 | top | 26.1 | 25.9 | **PWM-A** (net `PWM_A`): RC2: PWM 19.5 kHz (direction A) |
| TP11 | top | 23.6 | 28.4 | **PWM-B** (net `PWM_B`): RC1: PWM 19.5 kHz (direction B) |
| TP12 | top | 60.1 | 31.4 | **ENC-RB2** (net `ENC_RB2`): axis encoder A (AXIS-IR 3): 0/5 V square wave while turning |
| TP13 | top | 57.1 | 35.9 | **ENC-RB3** (net `ENC_RB3`): motor encoder B (MOTOR-IR 4): 0/5 V square wave while turning |
| TP14 | top | 57.1 | 38.4 | **ENC-RB4** (net `ENC_RB4`): motor encoder A (MOTOR-IR 3): 0/5 V square wave while turning |
| TP15 | top | 57.1 | 40.9 | **ENC-RB5** (net `ENC_RB5`): axis encoder B (AXIS-IR 4): 0/5 V square wave while turning |
| TP16 | top | 16.6 | 24.9 | **VMOT** (net `VMOT`): 12 V at the L293 (after J14, F8, L2) |
| TP17 | top | 17.1 | 13.3 | **RA5** (net `RA5_PAD`): PIC pin 7 through R89 1 kΩ; not connected anywhere else (see Fallbacks) |

## LEDs

| Part | Side | X | Y | Description |
|---|---|---|---|---|
| D10 | top | 19.6 | 27.9 | 5V: main 5 V rail (after J13; off when J13 is cut for a regulator test) |
| D11 | top | 59.0 | 17.9 | COM: blinks when the data line is pulled low (talking to the hand controller) |
| D12 | top | 43.5 | 48.4 | RC4: signal from the PIC (the firmware toggles it) |
| D18 | top | 20.6 | 13.3 | IN: 12 V from this board's DC jack (before the switch); stays off on a board powered through RJ45 |
| D21 | top | 13.6 | 45.4 | MOT: motor 12 V (after J14, F8) |
| D22 | bottom | 31.6 | 21.9 | OUT: 12 V to the hand controller and the other board (after J15, before F2 and F3: stays lit when they trip) |
| D23 | top | 11.1 | 50.9 | PIC: PIC 5 V (after J17, F4) |
| D24 | top | 23.1 | 6.8 | ENC: 5 V for the encoders and LM2902 (after J16, before F5 and F9: stays lit when they trip) |
| D25 | bottom | 3.5 | 32.9 | M>: motor turning one way |
| D26 | bottom | 6.0 | 39.4 | M<: motor turning the other way |
| D27 | bottom | 22.1 | 5.8 | E1: RB2, axis encoder A (AXIS-IR 3) |
| D28 | bottom | 22.1 | 12.8 | E2: RB3, motor encoder B (MOTOR-IR 4) |
| D29 | bottom | 17.1 | 44.9 | E3: RB4, motor encoder A (MOTOR-IR 3) |
| D30 | bottom | 13.6 | 46.9 | E4: RB5, axis encoder B (AXIS-IR 4) |

## Jumpers (headers with a removable shunt: J9, on THT also J8; solder jumpers: closed at the factory except JP1-JP3, cut = open)

| Part | Side | X | Y | Description |
|---|---|---|---|---|
| J9 | bottom | 23.6 | 41.9 | ALT/AZ, 3-pin header with a removable jumper: pins 1-2 = axis 2 (ALT); pins 2-3 or none = axis 1 (AZ) |
| J13 | top | 2.5 | 28.9 | 5 V from U1 to the rest of the board |
| J14 | bottom | 3.0 | 43.4 | 12 V to the motor |
| J15 | bottom | 2.5 | 24.9 | 12 V to the hand controller and the other board |
| J16 | bottom | 56.5 | 17.9 | 5 V for the encoders and LM2902 (74HC14 stays powered) |
| J17 | bottom | 27.6 | 23.9 | PIC 5 V (once cut, the PIC does not load the data line) |
| JP1 | bottom | 24.1 | 23.4 | P4 JP1 (RA0): open |
| JP2 | bottom | 20.6 | 20.9 | P4 JP2 (RA1): open |
| JP3 | bottom | 10.6 | 45.4 | P4 JP3 (RA2): open |

## Fallbacks: to correct a doubtful connection without a new board

| Part | Side | X | Y | Description |
|---|---|---|---|---|
| D3 | bottom | 45.5 | 35.9 | the original transmit diode; fitted, in use only when JP5 is switched to it |
| JP4 | bottom | 51.5 | 38.9 | ENC SEL, encoder lines. Factory: 4 copper bridges; the pad marked RB2..RB5 goes to that PIC pin (through R64-R67), the other pad of the pair, marked with its sensor (AX = AXIS-IR, MO = MOTOR-IR, A/B = pin 3/4), to the 74HC14 output (and its LED). If the firmware counts a line wrongly: cut the bridges of the pairs concerned and wire each 74HC14 pad to the right RB pad. The emulator with the original firmware: the position is counted from the axis encoder (RB2, RB5), so swapped RB2/RB5 make it count backwards, swapped RB3/RB4 change nothing |
| JP5 | top | 56.0 | 22.4 | TX SEL, transmit path. Factory: middle pad (data line) bridged to the Q1 side = transmit through Q1. If the hand controller gets no answer: cut that bridge and solder the middle pad to the other outer pad = through D3, as on the original |
| JP6 | top | 57.0 | 29.9 | RX BYP, receive path. Factory: open = RX through R50 100 kΩ. If replies are garbled: solder it = RX straight from the line, as on the original |
| TP17 | top | 17.1 | 13.3 | RA5: pad for a wire, through R89 1 kΩ, if RA5 turns out to be connected on the original |

## Connectors

| Part | Side | X | Y | Description |
|---|---|---|---|---|
| J2 | bottom | 13.5 | 7.0 | DC 12 V (centre +) |
| J3 | bottom | 2.0 | 15.8 | ON/OFF switch |
| J4 | bottom | 47.2 | 12.3 | RJ12 hand controller (HC) |
| J5 | bottom | 32.0 | 12.7 | RJ45 to the other board |
| J6 | top | 30.1 | 48.9 | ICSP PICkit: 1 MCLR, 2 VDD (board 5 V), 3 GND, 4 PGD, 5 PGC, 6 unused |
| J7 | bottom | 43.5 | 26.9 | UART 5 V: 1 GND, 2 TxRxD (to the adapter RX), 3 adapter TX (through D9), 4 DROP |
| J10 | bottom | 17.2 | 51.4 | MOTOR: 1 L13/OUT2 (black), 3 L12/OUT1 (red) |
| J11 | bottom | 61.9 | 40.0 | MOTOR-IR: 1 +5 V, 2 GND, 3 A, 4 B |
| J12 | bottom | 61.9 | 24.9 | AXIS-IR: 1 +5 V, 2 GND, 3 A, 4 B |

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
