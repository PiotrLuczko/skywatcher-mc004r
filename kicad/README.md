# MC004-R: KiCad 9 design (two boards: SMD 4 layers, THT 2 layers)

Polska wersja: [README.pl.md](README.pl.md)

An axis board for the Sky-Watcher Flextube 300P SynScan: a replacement for the MC004 Rev F with protection and
bring-up aids. It has the same circuit logic and firmware (`MC004d.hex`) as the original. One definition
(`netlist.py`) gives two boards; build either or both:

- **SMD, 4 layers** (`mc004r/smd_4layer/`): the original's size, 63.8 × 53.3 mm, a drop-in replacement.
- **THT, 2 layers** (`mc004r/tht_2layer/`): through-hole parts, 150 × 166 mm, the chips in
  sockets: easy to repair with a soldering iron, but it needs its own enclosure.

The two identical boards of a telescope (ALT and AZ axis) differ only in the position of jumper J9.

Status (2026-12-16, revision D: fallback jumpers on both boards):

| Board | Parts | ERC | Netlist | DRC |
|---|---|---|---|---|
| SMD | 194 | 0 | 455/455 | 0 violations, 0 unconnected |
| THT | 196 | 0 | 451/451 | 0 violations, 0 unconnected |

On both the encoder path and its gain match the original, the fallbacks are in their factory state, and the original
firmware runs on the emulated boards (`../simulation`). DRC lists 9 "net_conflict" on each: pins deliberately left
unconnected. The RJ12/RJ45/DC jacks are **vertical** as on the original (chosen from photos, not by measurement:
test-fit before ordering, see "Open issues").

## Requirements

- KiCad **9.0** with `kicad-cli` in PATH and the `pcbnew` Python module (Mint/Ubuntu: `ppa:kicad/kicad-9.0-releases`;
  version 7 from the distribution repository and flatpak 10 will not do; KiCad 10 would upgrade the file format).
- Footprint and symbol libraries **version 9** (`sudo apt install kicad-footprints kicad-symbols`; if the system ones
  are still version 7, the scripts take them from `~/opt/kicad9-libs`, see `kicadlibs.py`).
- Freerouting 2.5.0 in `~/opt/freerouting-app/freerouting-2.5.0-linux-x64/bin/freerouting` (path in `route.py`), Java.

## Building

The design is generated from Python: `netlist.py` holds the parts and connections, `netlist_smd.py` turns them into
the SMD board and `netlist_tht.py` into the THT board, `variants.py` says where each board's files go,
`part_numbers.py` maps values to order numbers (`LCSC` for SMD, `LCSC_THT` for THT) and `orig.py` holds the measured
dimensions of the original. The placement is in `board_smd.py` and `board_tht.py`. Do not edit the `.kicad_sch` or
`.kicad_pcb` files by hand: the next build overwrites them.

```
python3 build.py [smd4|tht|all]          # schematic, placement, import of the existing tracks (.ses), finishing, checks, order
python3 build.py [smd4|tht|all] route    # the same with fresh routing (after any change of connections/footprints/placement; 5-10 min a board)
python3 build.py [smd4|tht|all] check    # checks only
python3 -B -m unittest discover -s tests # the definition of both boards
```

Without a board key the build takes the SMD board.

Routing is not repeatable track for track (Freerouting); sometimes it ends with 1-2 unconnected, then run it again
(`route.py auto` does that itself, up to 4 attempts). With 12 V tracks wider than 0.8 mm the autorouter usually does
not finish (the `PWRW` and `REACH` variables in `board_smd.py`).

## SMD board

- 4 layers, GND pour on all of them, parts on both sides; **no split into sections**: a part sits as close as possible
  to the pins it connects to, on the top first. ICs, LEDs, test points, jumpers and ICSP on the top where possible;
  the RJ/DC jacks (vertical) and the JST-PH connectors (right-angle) on the bottom as on the original.
- Jacks: J5 RJ45 On-Shore **PJ012-8P8CX**, J4 RJ12 On-Shore **PJ012-6P6CX** (both 16.4 mm high, the same pads as the
  horizontal jacks), J2 DC 5.5/2.0 Same Sky (CUI) **PJ-006A** (13.2 mm). The pad layout of the DC jack matches the
  unpopulated "PWR" footprint on the original AZ board (photo IMG_9618, accuracy about 0.5 mm); the RJ jacks look like
  this type on the photos (opening at the top, pins towards the inside of the board, latch at the edge).
- Tracks: signals 0.25 mm (necked to min. 0.2 at pads), 5 V 0.4, ground 0.6, **12 V / motor 0.8 mm**; vias 0.6/0.3,
  5 V and ground 0.8/0.4, 12 V 1.0/0.5 (a few vias on the 12 V/motor path stay 0.6/0.3 or 0.8/0.4 for lack of space;
  a 0.6/0.3 via carries about 1.8 A at +10 °C, which is enough). Clearances 0.2 mm (DRC checks with a 0.17 margin).
  **Order with 1 oz copper on the inner layers too.**
- Cooling: the U1 tab pad and the U6 GND pins join the pour without thermal reliefs; under the U1 tab the other layers
  carry only GND pour and about 15 vias; about 15 GND vias at U6; PTCs F1/F3 at least 6 mm from U1. About 70 GND vias
  in total join the pours (the numbers change a little with each routing).
- No copper around the mounting holes (radius 3.8 mm); parts at least 3.6 mm from the hole centre.
- Dimensions as on the original (`orig.py`): holes 55.9 × 45.6 mm, centres of the DC / RJ45 / RJ12 jacks 15.0 / 31.95 /
  47.15 mm from the left edge, MOTOR on the top edge, PWR_SW on the left, MOTOR-IR and AXIS-IR on the right (viewed
  from the IC side).
- Labels: only some references fit on the silkscreen (about 90 are hidden: a text may not lie under the body of
  another part, where it could not be read once the part is fitted). All of them are on the assembly drawings
  (`*_assembly_top/bottom.pdf`) and in `BRINGUP_MAP.md`.

## THT board

- 2 layers, GND pour on both, 150 × 166 mm. The original's four holes H1–H4, the jacks and the JST-PH connectors keep
  their places relative to each other in the middle of the board, so that it reaches equally far past the original on
  each side (43 mm left and right, 56 mm above and below); four more M3 holes H5–H8 sit 5 mm from the corners for an
  own enclosure. The jacks J2, J4, J5 are the same vertical ones as on the SMD board, on the bottom (the plug goes in
  from below, through the cover), with their names under them; the JST-PH connectors stand on the top.
- **Service strip** along the right edge, next to the encoder chips U7 and U8: everything one may have to cut,
  bridge, rewire or change after the first tests, with room around it for the iron: JP4 (encoder selector), JP5
  with D3 (transmit selector), JP6 with R50 (receive path), R89 with TP17 (RA5), the test points ENC-RB2..RB5 and
  the encoder filter capacitors C25, C26, C29, C30 (value assumed, open issue 2). No other part sits between them.
- Elsewhere, as on the SMD board, a part sits as close as possible to the pins it connects to. The diagnostic LEDs
  stand in one labelled row along the top edge.
- Only through-hole parts: DIP chips in sockets (PCBWay inserts them, the PIC blank), axial resistors, standing
  3 A ferrite beads, Bourns MF-R polymer fuses (footprints sized to the bodies), a 5 A ATO blade fuse F10 in a holder,
  the L7805 lying flat, C1 a radial X7R ceramic.
- The power jumpers J13–J17 are copper-bridged pads with 2.54 mm holes: cut the bridge to disconnect, the holes take
  a wire or a header with a shunt. P4 (JP1–JP3 on the SMD board) is J8, a 2×3 header without shunts.
- Tracks: signals 0.4 mm (0.24–0.3 mm where they pass between pins), 5 V 0.6 mm, 12 V / motor 1.0 mm; where a 12 V
  track passes between pins it narrows to 0.75 mm (about 17 cm in all). The pads
  of JP5, JP6 and C3 may be 0.2 mm apart (their own spacing): a custom DRC rule in `mc004r_tht.kicad_dru`, limited to
  these three parts.
- The silkscreen has every reference and every label; they are also on the assembly drawings and in
  `BRINGUP_MAP.md`. No text lies under the body of another part. The 1:1 print
  (`mc004r/tht_2layer/render/mc004r_tht_print_1to1.pdf`) is on A3.

## Changes from the original

- **Transmitting:** PIC TX → Q2 → 74HC14 gate → Q1 (2N7002) pulls the line down through R77 100 Ω (instead of diode
  D3 straight from the TX pin). At rest, in reset, without a PIC and with the PIC unpowered the line is free.
- **Receiving:** RX and DROP through 100 kΩ (instead of directly).
- **Encoders** as on the original board, not as on the forum schematic (which has the lines swapped): MOTOR-IR 3 → RB4,
  MOTOR-IR 4 → RB3, AXIS-IR 3 → RB2, AXIS-IR 4 → RB5. Evidence: `../analysis/FIRMWARE_VS_SCHEMATIC.md`, "Encoders".
- **Encoder amplifiers** ×11 as on the original: 10k from the output to the (−) input, 1k (R31, R34, R37, R40) from
  the (−) input to ground. The forum schematic has that 1k from the output to ground, i.e. a gain of 1: the sensor would
  have to give about 2.8 mA instead of 0.25 mA. Fixed 2026-12-13; `verify.py` checks the gain of all four channels.
- **Empty pads (DNP)** as on the original: C18 (L293 outputs), C28 and C31 (TxRxD and DROP lines) and R5, R6, R7, R11
  (amplifier bypasses, needed only without U7); the list is in `part_numbers.py`.
- **LM324 → LM2902** (−40…125 °C), regulator L78M05ABDT on SMD and L7805ABV on THT (both −40 °C), C1 ceramic
  10 µF/50 V X7R.
- **ALT/AZ:** J9 instead of R4: a 3-pin header (on the bottom of the SMD board) with a removable jumper; pins 1-2 = RA3 low = axis 2 =
  ALT, pins 2-3 (pin 3 unused, parking) or no jumper = axis 1 = AZ (firmware 0x022 and 0x082F).
- **P4 (JP1–JP3):** solder jumpers on SMD, a 2×3 header J8 on THT; open from the factory, labelled as on the original: JP1 = RA0, JP2 = RA1,
  JP3 = RA2. The firmware (0x1185) uses them to select the mount model: gear ratios, ticks per revolution and motor
  direction (open 0x98, JP1 0x99, JP2 0x9A, JP3 0x9B). On both original boards of this telescope the jumpers are open.
  If an axis turns the wrong way or goto misses, try JP2 on both boards (that was the case on another Flextube 300P
  from the forum).
- **ICSP J6** in PICkit order (1 MCLR … 6 free); the original ICD2 has the reverse numbering. **UART J7**, 17 test
  points, 14 LEDs, power jumpers.
- The unused inputs RB0, RB1 and the PGC/PGD lines are pulled to ground through 100 kΩ (on the original they float).
- **Fallbacks** JP4, JP5 + D3, JP6, R89 + TP17: see "Fallbacks" below.

### Protection

Values of the SMD board; where the THT board differs, its value is in brackets.

| Hazard | Protection |
|---|---|
| Short circuit, power from a car socket | F10 5 A fuse (THT: ATO blade fuse) + F1 PTC 2 A (THT: 1.85 A) (the PTC acts first; the current of the whole telescope flows through it) |
| Reverse supply polarity | D1 SS34 (THT: 1N5822) at the input; the "IN" LED stays off |
| Overvoltage on 12 V | D4 TVS 18 V stand-off (SMBJ18A; THT: P6KE22A) on the D12V rail (after switch J3, so it also protects the AZ board powered through RJ45 and trips F3 on reverse polarity at RJ45). A 19 V supply does **not** trigger the protection; at 24 V the diode sacrifices itself (short) and trips F1/F10 or F3 |
| Shorted regulator (12 V on 5 V) | D16 TVS 6 V (THT: 6.8 V): partial protection (until F1 trips the voltage can reach 8–10 V), the diode then needs replacing |
| 5 V higher than the regulator input | D17 |
| 12–15 V on the data or DROP line (badly plugged cable) | D5/D6 TVS 18 V (THT: 22 V) (do not conduct at battery voltage), R50/R51 100 kΩ to the PIC, Q1 60 V + R77, F2/F3 on the 12 V outputs |
| Wrong or missing firmware, PIC in reset | 10 kΩ pull-downs on EN, IN1, IN2 (motor stopped); R52 keeps transmitting at rest |
| Wrong firmware turns inputs into outputs | series resistors: 1 kΩ RA0–RA3, 47 kΩ RB2–RB5, 100 kΩ RX/RA4, 220 Ω RC0–RC2 and TX |
| Shorted motor wires / stalled motor | F8 PTC 0.75 A + the L293 thermal protection |
| Short in a sensor cable, plug in the wrong connector | F9 PTC on the sensor supply |
| Short or failure of an IC | a PTC on each IC's supply: F4 PIC, F5 LM2902, F6 74HC14 (0.2 A; THT: 0.1 A), F7 L293 (0.5 A; THT: 0.2 A) |
| Programming with a PICkit | D15 stops 12 V from MCLR getting back; program only with 12 V applied (J6 pin 2 = the main 5 V, no `-w`) |
| Two boards set to the same axis | open-drain style transmitting: the conflict damages nothing |

### Power jumpers (solder jumpers, closed from the factory; cut = disconnect, a drop of solder = connect)

On the THT board the pads have 2.54 mm holes, for a wire or a header with a shunt.

J13 5 V from U1 → the rest; J14 12 V → motor; J15 12 V → hand controller and the other board; J16 5 V → sensors and
LM2902 (the 74HC14 stays powered, because transmitting goes through it); J17 5 V → PIC. With J17 cut (or F4 tripped)
the PIC is really unpowered and **does not load the data line** (with JP5 as from the factory): the PIC pull-ups are on
its supply, the inputs have 47–100 kΩ, R76 discharges the supply, Q2 cuts off the TX pin.

### Fallbacks

Places where a guess in the design can be corrected on the board, without ordering a new one. Each is set at the
factory to what the design takes as right (`fallbacks.py`; `verify.py` checks the factory state, `fix_silk.py` that
the labels are on the silkscreen). Both boards have them; where they are: `BRINGUP_MAP.md` of the board.

| Fallback | The doubt | Factory state | If it turns out wrong |
|---|---|---|---|
| JP4 (ENC SEL), 4 pairs | the encoder lines to RB2–RB5 are read from photos and the firmware; a few segments hide under the chips | 4 copper bridges: each 74HC14 output (pad marked with its sensor: AX = AXIS-IR, MO = MOTOR-IR, A/B = pin 3/4) to the PIC pin marked next to it (RB2..RB5) | cut the bridges of the pairs concerned and wire each 74HC14 pad to the right RB pad. In the emulator the firmware counts the position from the axis encoder (RB2, RB5): swapped RB2/RB5 count backwards, swapped RB3/RB4 change nothing |
| JP5 (TX SEL) + D3 | transmitting through Q1 is new and untested on hardware | middle pad (data line) bridged to the Q1 side; D3 fitted but unused | cut that bridge and solder the middle pad to the other outer pad: transmitting through D3 straight from the TX pin, as on the original (a low level of about 0.7 V). Then, as on the original, an unpowered PIC (J17 cut, F4 tripped) loads the data line through D3 and 12 V on the line reaches the TX pin |
| JP6 (RX BYP) | receiving through R50 100 kΩ is new | open: RX through R50 | solder it: RX straight from the line, as on the original |
| R89 + TP17 (RA5) | the firmware drives RA5, the forum schematic leaves it unconnected | RA5 through R89 1 kΩ to the pad TP17 only | if RA5 turns out to be connected on the original, wire TP17 there |

### LEDs

IN (12 V from this board's DC jack, before the switch; off on a board powered through RJ45), 5V, COM, RC4,
MOT and PIC (off = cut jumper or tripped fuse: J14/F8, J17/F4), OUT and ENC (off = cut jumper J15 or J16; they sit
before the two fuses of their section and stay lit when one trips: a tripped F2 leaves the hand controller dark,
a tripped F3 turns off the 5V LED of the other board, a tripped F5 or F9 stops E1–E4 blinking), M> / M< (motor
direction), E1–E4 (encoders). Position and description: `mc004r/<board folder>/BRINGUP_MAP.md`.

### Working in frost

Parts rated to −40 °C except: the SMD crystal (−20 °C), the JST-PH connectors (−25 °C), the DC jack J2 Same Sky
PJ-006A (−25…70 °C), the RJ12 jack J4 On-Shore PJ012-6P6CX (−25…90 °C), **U6 HGSEMI L293DDM
(−20…85 °C; the original ST L293DD is 0…70 °C)**. On the THT board: **U6 ST L293D (0…70 °C, in a socket: easy to
swap)** and the ferrite beads (−25…85 °C). A conformal coating after assembly is worth it (dew and frost).

## Order (PCBWay, full assembly)

`mc004r/orders/pcbway/smd_4layer/` (SMD) and `mc004r/orders/pcbway/tht_2layer/` (THT), each with: Gerbers, BOM (manufacturer parts + LCSC as the preferred supplier), CPL
(through-hole parts: centre of the pads), PDF assembly drawings (top and bottom, all references and polarity),
`ASSEMBLY_NOTES.txt`, `ORDER.md`, `MC004d.hex`, `preview/`. Origin: the bottom left corner of the board. What to upload
where: `mc004r/orders/UPLOAD_GUIDE.md`.
PCBWay fits **everything**, including the jacks J2, J4, J5 and the headers J7, J9 (on SMD these five lines have no LCSC
number and are bought by manufacturer part number; do not accept substitute jacks without checking the height and the
pin spacing). What PCBWay buys for a part but does not solder as a part of its own has its own BOM line with the
designators of the parts that need it: the J9 jumper shunt on both boards, on THT also the IC sockets and the 5 A blade
fuse; `check_bom.py` checks that each one is there. `ASSEMBLY_NOTES.txt` is short (about 15 lines) on purpose, so
the factory reads it to the end. `ORDER.md` has a "Before you order" checklist.
J6/J7/J9 on SMD: Amphenol 95293-401A06LF / -401A04LF / -401A03LF SMD headers (footprint `…SMD_Pin1Right`, matching the
manufacturer drawing). THT: PCBWay solders the IC sockets and inserts the chips; the parts whose numbers could not be
confirmed (`NOT_CHECKED_THT` in `part_numbers.py`) are listed in its `ORDER.md`. The JLCPCB packages were retired on
2026-11-26.

## Open issues

1. **Height of the vertical jacks against the cover:** the pad layout and pin numbering of J2 (DC), J4 (RJ12),
   J5 (RJ45) and of connectors J10 (MOTOR: pin 1 = L13/OUT2 black, pin 3 = L12/OUT1 red), J11 and J12 are confirmed
   from photos of both sides of the original boards (`photos/Photos-1-001/IMG_9612..9618.JPG`, and IMG_1088..1094,
   which are not in this repository). Before ordering, lay the 1:1 print on the original and measure with a
   caliper the height of the DC jack (13.2 mm on the PJ-006A, 2.0 mm pin for a 5.5/2.1 mm plug) and the mounting hole
   spacing. RJ jacks measured: 17.0 mm on the original, 16.4 mm on the PJ012.
2. Values of C25, C26, C29, C30 (encoder filters, 1 nF assumed), C3, C12 (on the original the pads C18, C19, C20 at
   the MOTOR connector and C28 and C31 at the hand controller lines are left empty from the factory).
3. Current draw with both axes moving: F1 (2 A; THT 1.85 A), F3 (1.5 A; THT 1.6 A) and F8 (0.75 A) depend on it;
   chosen without a measurement.
4. The new parts of the circuit (transmitting through Q2 + 74HC14 + Q1, receiving through 100 kΩ) have not been tested
   on a physical board yet; JP5 and JP6 switch them back to the original paths.
5. **Confirm the encoder path on the original with a meter** (list of pairs: `ORDER.md`, "Before you order"): it is
   read from photos and the firmware, but a few segments are hidden under the chips; JP4 lets the lines be rewired.
6. THT board: the part numbers in `NOT_CHECKED_THT` (22 pF, MF-R020, MF-R185, the ATO fuse, the ferrite beads, the
   pin headers) were not confirmed on LCSC; check them in PCBWay's quote.

Review and fix history: `../analysis/REVIEW_2026-11-26.md`.
