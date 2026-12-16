# MC004: the `MC004d.hex` firmware compared with the schematic

Polska wersja: [FIRMWARE_VS_SCHEMATIC.pl.md](FIRMWARE_VS_SCHEMATIC.pl.md)

Analysed 2026-11-18, corrected 2026-12-13 (encoders).
Firmware: `forum-stargazerslounge-351363/attachments/MC004d.hex` (identical to `MC004d_7fb602.hex`, md5 `0f655be7…`)
Schematic: `forum-stargazerslounge-351363/attachments/Schematic_MC004V1_2025-09-29.pdf` (ozarchie / jmarchbold, rev 1.2)

Files in this folder:
- `pic14dasm.py`: my own PIC16 (14-bit) disassembler with RP0/RP1 bank tracking
- `MC004d.asm`: full disassembly (3723 instructions, 0 unrecognised words)

## Summary

**The forum schematic agrees with the firmware on every pin in use except the encoders (RB3, RB4, RB5).**
The first version of this report (2026-11-18) wrongly stated full agreement: the firmware decodes the pairs RB3+RB4 and
RB2+RB5, while the schematic routes the motor encoder to RB3+RB5 and the axis encoder to RB2+RB4. The original board
matches the firmware; the error is in the schematic (section "Encoders").

## Start-up configuration read from the code (routine at 0x1112)

| Register | Value | Meaning |
|---|---|---|
| CONFIG1 | 0x2FE2 | HS oscillator (crystal), WDT off, LVP off, MCLR on, no code protection |
| ANSEL / ANSELH | 0x00 / 0x00 | all pins digital |
| TRISA | 0xDF | RA5 = output, the rest inputs |
| TRISB | (not written → 0xFF after reset) | all inputs |
| TRISC | 0x80 | RC7 (RX) input, RC0–RC6 outputs |
| IOCB | 0x3C | interrupt on change on RB2, RB3, RB4, RB5 (encoders) |
| SPBRG / TXSTA | 0x81 / 0x04 (BRGH=1) | 20 MHz / (16 × 130) = **9615 baud ≈ 9600** → confirms the 20 MHz crystal |
| PR2 / T2CON | 0xFF / 0x04 | Timer2 without prescaler → PWM 20 MHz / (4 × 256) ≈ **19.5 kHz** |
| CCP1CON / CCP2CON | 0x0C / 0x0C | both modules in PWM mode (RC2/CCP1, RC1/CCP2) |
| INTCON / PIE1 | GIE, PEIE, RBIE / RCIE, TMR2IE | interrupts: UART receive, Timer2, PORTB change |

The bootloader (0x000–0x0FA) reads EEPROM[0xFF]. If the byte is not 0, it jumps to the application (0x7FF).
In `MC004d.hex` the EEPROM is all 0xFF, so the application starts. In bootloader mode the axis number
is '1' or '2', depending on RA3.

## Pin by pin: firmware ↔ schematic

| Pin | Name | What the firmware does | What the schematic shows | Match |
|---|---|---|---|---|
| 1 | RE3/MCLR | (hardware reset) | R20 10k to VCC, ICD2 pin 1 | ✅ |
| 2–4 | RA0–RA2 | `MOVF PORTA; ANDLW 0x07` (0x1185): reads 3 configuration bits | P4 jumpers (JP1–JP3), pull-ups R8–R10 47k | ✅ |
| 5 | RA3 | axis selection: axis number '1'/'2' in the bootloader (0x22), different gear constants (0x1194–0x11C0) | ALT/AZ: R3 10k to VCC, R4 0 Ω to GND | ✅ |
| 6 | RA4 | **unused** (never referenced; T0CS=0, so it is not a counter input) | DROP line (J1 pin 7 / HC pin 6 through L7/L11) | ✅ (input, the firmware ignores DROP) |
| 7 | RA5 | output, set by a command (0xCA4–0xCA6, bit 0 of variable 0x75) | **not connected** (short stub) | ⚠️ to check |
| 9, 10 | OSC1/OSC2 | HS mode | 20 MHz crystal + C7/C8 22 pF | ✅ |
| 11 | RC0 | motor enable: BSF at start (0x9A2), BCF at stop (0xE43) | L293DD ENABLE1 (pin 1) | ✅ |
| 12 | RC1/CCP2 | PWM direction B (CCP2CON switched at 0xE5C–0xE8A) | through R45 0 Ω to an L293DD INPUT | ✅ |
| 13 | RC2/CCP1 | PWM direction A | through R44 0 Ω to an L293DD INPUT | ✅ |
| 14, 16 | RC3, RC5 | unused (outputs held low) | not connected | ✅ |
| 15 | RC4 | toggled (0x1056–0x105A), probably a test signal | not connected | ✅ (no effect) |
| 17 | RC6/TX | UART transmit (TXEN), half duplex | through **D3** (cathode to the PIC) to TxRxD | ✅ |
| 18 | RC7/RX | UART receive | directly to TxRxD | ✅ |
| 21, 22 | RB0, RB1 | unused | not connected | ✅ |
| 23–26 | RB2–RB5 | encoders: `PORTB & 0x3C`, IOC interrupt; pair RB3/RB4 (`ANDLW 0x18`) and pair RB2/RB5 | 74HC14 (U8) outputs, but in different pairs | ❌ schematic error, see "Encoders" |
| 27, 28 | RB6/RB7 | (ICSP programming) | ICD2 pins 5/4 | ✅ |
| 20 / 8, 19 | VDD / VSS | | 5 V from the 7805 / GND | ✅ |

Motor drive: a single L293DD bridge is driven by ENABLE (RC0) and two PWM inputs (RC1, RC2). The direction is chosen
by which of the two CCP modules is in PWM mode. The other channel is then off (CCPxCON = 0, pin low).

## Encoders: the forum schematic is wrong

The interrupt routine (0x0161–0x01BE) counts two independent quadratures: `ANDLW 0x18` (RB3+RB4) → counter 0x51–0x53
and `ANDLW 0x24` (RB2+RB5) → counter 0x54–0x56. Both channels of one encoder must therefore reach one pair, and their
order sets the counting direction. With the schematic's connections each pair gets one channel from each of two
different encoders, and neither counter works.

Tracks on the original (MC004 Rev F, photos `forum-stargazerslounge-351363/images/1835532080_mc004front.jpg`
and `1406116967_mc004back.jpg`, compared with my own IMG_1088 and IMG_1094 (not in this repository) and
`photos/Photos-1-001/IMG_9617.JPG`):

| Sensor | LM324 (U7) | 74HC14 (U8) | PIC on the original | PIC on the forum schematic |
|---|---|---|---|---|
| MOTOR-IR 3 (L20, R7) | B: 5 → 7 | 1 → 2 | **RB4** (25) | RB3 |
| MOTOR-IR 4 (L21, R5) | A: 3 → 1 | 11 → 10 | **RB3** (24) | RB5 |
| AXIS-IR 3 (L16, R11) | D: 12 → 14 | 9 → 8 | **RB2** (23) | RB2 |
| AXIS-IR 4 (L17, R6) | C: 10 → 8 | 13 → 12 | **RB5** (26) | RB4 |

Directly visible: U5.25–U8.2, U8.1–R7, L20–R7, L21–R5, L17–U7.10 and the tracks from U7.1, U7.8 and U7.14 to the vias
under U8. Inferred, because the copper is hidden under the chips: U5.23–U8.8, U5.24–U8.10, U5.26–U8.12, R5–U7.1,
L16–U7.12. To be confirmed with a meter (item 4 below).

R5, R6, R7, R11 and C18 are unpopulated on the original boards.

**Gain (a second schematic error in this section, fixed in the design on 2026-12-13).** On the original each LM324
channel is a ×11 non-inverting amplifier: 10k from the output to the (−) input (R32, R38, R35, R41) and 1k from the
(−) input to ground (R31, R37, R34, R40). The forum schematic has that 1k from the output to ground, which gives a gain
of 1. This is visible on photos of three boards from the forum and of both boards of this telescope
(`photos/IMG_9220.JPG`, `photos/IMG_20220823_115008.jpg`, and IMG_2355, IMG_1088, IMG_1094, which are not in this
repository). The encoder sensor has no amplifier of its own (only an LED, a resistor and a dual
phototransistor). In the emulator (`../simulation/`) the 74HC14 switches at about 0.25 mA of sensor current with a gain
of 11, and only at about 2.8 mA with a gain of 1. The current of the real sensor has not been measured.

## To check on the physical board (with a multimeter)

1. **RA5 (pin 7):** the schematic shows it as unconnected, but the firmware drives it. Check whether a track leaves it
   on the board (e.g. to power the encoder IR LEDs).
2. **R4 on each of the two boards:** fitted (0 Ω) gives RA3 = 0, i.e. one axis. Not fitted gives RA3 = 1, i.e. the
   other axis. On the board in the photos R4 is fitted ("0").
3. **P4 jumpers:** the firmware (0x1185) reads RA2..RA0 and selects one of four parameter sets: all open 0x98,
   JP1 (RA0) 0x99, JP2 (RA1) 0x9A, JP3 (RA2) 0x9B (read from the running firmware in the emulator). The schematic labels
   JP2/JP3 "??"; on the original board JP1 = RA0, JP2 = RA1, JP3 = RA2.
4. **Encoder path** (unpowered, connectors unplugged), each pair must have continuity: U5.23–U8.8, U5.24–U8.10,
   U5.25–U8.2, U5.26–U8.12; MOTOR-IR 3–U7.5, MOTOR-IR 4–U7.3, AXIS-IR 3–U7.12, AXIS-IR 4–U7.10; U7.1–U8.11, U7.7–U8.1,
   U7.8–U8.13, U7.14–U8.9.
5. **Gain** (unpowered): pins 2, 6, 9, 13 of U7 read about 1 kΩ to ground, and pins 1, 7, 8, 14 about 11 kΩ.
   With a gain of 1 it would be the other way round.

## Notes for a possible new board design

- **Keep the PIC connections 1:1** with the table above, and the encoders as in the "Encoders" section. The firmware
  stays as it is.
- **LVP must stay off** (RB3 is an encoder input). Program only `MC004d.hex` (CONFIG1 0x2FE2).
- **Suggested improvements:**
  - a 5 V TVS diode on the TxRxD line and a ~100 Ω series resistor at RX;
  - a polymer fuse on the 12 V input;
  - pull-up resistors on the unused RB0/RB1 inputs.
- **Mechanics** (outline, holes, position of the RJ and JST connectors) need measuring on the original.
