# PCBWay order: MC004-R THT, 2 layers (full assembly)

PCBWay buys all parts in the BOM (by LCSC or manufacturer part number) and solders **everything**; the four chips go
into sockets, so you can swap them yourself. On arrival only programming the PIC and checking jumper J9 remain
(pins 1-2 = ALT, 2-3 or none = AZ). The board is bigger than the original (150 x 166 mm): it needs its own enclosure.

## Files
| File | Where to upload |
|---|---|
| `mc004r_tht_gerber.zip` | PCB: "Upload Gerber File" |
| `mc004r_tht_BOM.csv` | Assembly: "BOM file" |
| `mc004r_tht_CPL.csv` | Assembly: "Centroid / Pick&Place file" |
| `mc004r_tht_assembly_top.pdf`, `mc004r_tht_assembly_bottom.pdf` | Assembly: attach as the assembly drawing (or email it to the order contact) |
| `ASSEMBLY_NOTES.txt` | Assembly: the "Notes / Remarks" field (paste the text) |
| `preview/` | 3D renders, for viewing only (do not upload) |
| `MC004d.hex` | firmware; you program it yourself with a PICkit through J6 |

## PCB Assembly form (pcbway.com -> PCB Assembly -> Quote Now)
| Field | Enter |
|---|---|
| Service | **Turnkey** |
| Board type | Single pieces |
| Assembly side(s) | **Both sides** (the jacks J2, J4, J5 sit on the bottom; everything is soldered from the top) |
| Quantity | **2** |
| Number of Unique Parts | **54** |
| Number of SMD Parts | **0** |
| Number of BGA/QFP Parts | **0** |
| Number of Through-Hole Parts | **156** |

## Board parameters
Layers **2**, 150 x 166 mm, FR-4, **1.6 mm**, Surface finish **HASL lead free**, Copper **1 oz**,
Min track/spacing 6/6 mil (on the board: tracks from 0.24 mm, gaps from 0.2 mm inside JP5, JP6 and C3),
min hole 0.3 mm (vias), Solder mask green, Silkscreen white, Quantity 5 (PCB) / 2 (Assembly).

## Parts I could not confirm (check them in PCBWay's quote)
- 22p: not looked up on LCSC (the former C123150 is gone); the KEMET part has 5.08 mm leads (RS listing)
- MF-R020 (0,2 A): not found on LCSC (exists in the Bourns MF-R datasheet)
- MF-R185 (1,85 A): not found on LCSC (exists in the Bourns MF-R datasheet; MF-R200 does not exist)
- ATO 5A: the 5 A blade fuse is not on LCSC; any ATO (regular size, not mini) 5 A fuse fits
- axial ferrite: ZE datasheet unreadable: lead diameter and DC resistance unknown; rated -25..85 C
- power ferrite 3A axial: ZE datasheet unreadable: lead diameter and DC resistance unknown; rated -25..85 C
- ICSP: the LCSC page does not say straight or right-angle: straight pins are needed
- UART 5V: the LCSC page does not say straight or right-angle: straight pins are needed
- ALT/AZ: the LCSC page does not say straight or right-angle: straight pins are needed
- P4 JP1-JP3: the LCSC page does not say straight or right-angle: straight pins are needed

## Frost
U6 (ST L293D) is rated 0..70 C: in frost it may stop driving the motor. It sits in a socket, so a DIP-16 L293D with a wider
range can replace it later; the other parts are rated to -40 C except the ferrite beads (-25 C), the JST connectors (-25 C),
the DC jack J2 (-25..70 C) and the RJ12 jack J4 (-25..90 C).

## Before you order
- **Check the encoder path on the original board with a meter** (unpowered, connectors unplugged). I read the connections
  from photos, and a few segments are hidden under the chips. Every pair must have continuity:
  U5.23–U8.8, U5.24–U8.10, U5.25–U8.2, U5.26–U8.12, MOTOR-IR 3–U7.5, MOTOR-IR 4–U7.3,
  AXIS-IR 3–U7.12, AXIS-IR 4–U7.10, U7.1–U8.11, U7.7–U8.1, U7.8–U8.13, U7.14–U8.9.
  A pair without continuity does not stop the order: note it and rewire JP4 on the new board (`kicad/README.md`,
  "Fallbacks").
- Print `kicad/mc004r/tht_2layer/render/mc004r_tht_print_1to1.pdf` at 100 % scale on A3 and plan the enclosure with it:
  mounting holes, jacks, JST connectors.
- **Measure with a caliper on the original board the height of the DC jack above the laminate** (13.2 mm in the design)
  and the pin diameter (2.0 or 2.1 mm); the jacks are the same as on the SMD board.

## Then
- Pads C18, C28, C31, R5, R6, R7, R11 must stay **empty** (as on the original boards). They are not in the BOM or the CPL, and they are crossed out
  on the assembly drawing; if PCBWay asks about them, confirm "DNP".
- PCBWay checks the files and the BOM (1-2 days) and may propose substitutes. Resistors, capacitors, LEDs, ferrites:
  accept. ICs, U1, diodes, fuses, connectors, jacks: send me the proposal before accepting.
- If they ask about the rotation/polarity of a part: the assembly drawing (PDF) applies, not the silkscreen.
- The jacks J2, J4, J5 (and C1 plus the unconfirmed parts listed above) have no LCSC numbers (PCBWay buys them e.g. from Digi-Key / Mouser); do not accept substitute jacks
  without checking the drawing (height, pin spacing). I have not checked the availability of these parts.
- Before the first power-up check the finished board with a meter: the DC jack centre pin = plus, no short
  12 V–GND, and which RJ12/RJ45 contacts are 12 V and GND (compare with the original board), before plugging in the hand controller.
- Jumper J9 (ALT/AZ, removable): on pins 1-2 = ALT axis; on pins 2-3 (pin 3 is unused, only a place to park it) or
  removed = AZ axis. PCBWay fits it; check with a meter on arrival: on the ALT board pin 1 of header J9 has continuity
  to ground. J8 (P4) stays without shunts (as on the original boards; it selects the mount model).
- The solder jumpers JP4, JP5, JP6 are set at the factory as the design expects; `kicad/mc004r/tht_2layer/BRINGUP_MAP.md`
  says when and how to change them.

## On arrival
1. Power the board from 12 V (a PICkit alone cannot supply it: J6 pin 2 is the board's main 5 V, do not use `-w`) and program
   the PIC through J6: `pkcmd -p16F886 -f"MC004d.hex" -mpec`, then read back and compare.
2. Bench test: LEDs 12V IN / 5V / 5V PIC, a USB-UART adapter on J7 (`:e1` / `:e2`, 9600 8N1).
