# PCBWay order: MC004-R SMD, 4 layers (full assembly)

PCBWay buys all parts in the BOM (by manufacturer part number) and solders **everything**, including the jacks J2, J4, J5
and the headers J7, J9. On arrival only programming the PIC and checking jumper J9 remain (pins 1-2 = ALT, 2-3 or none = AZ).

## Files
| File | Where to upload |
|---|---|
| `mc004r_smd4_gerber.zip` | PCB: "Upload Gerber File" |
| `mc004r_smd4_BOM.csv` | Assembly: "BOM file" |
| `mc004r_smd4_CPL.csv` | Assembly: "Centroid / Pick&Place file" |
| `mc004r_smd4_assembly_top.pdf`, `mc004r_smd4_assembly_bottom.pdf` | Assembly: attach as the assembly drawing (or email it to the order contact) |
| `ASSEMBLY_NOTES.txt` | Assembly: the "Notes / Remarks" field (paste the text) |
| `preview/` | 3D renders, for viewing only (do not upload) |
| `MC004d.hex` | firmware; you program it yourself with a PICkit through J6 |

## PCB Assembly form (pcbway.com -> PCB Assembly -> Quote Now)
| Field | Enter |
|---|---|
| Service | **Turnkey** |
| Board type | Single pieces |
| Assembly side(s) | **Both sides** |
| Quantity | **2** |
| Number of Unique Parts | **49** |
| Number of SMD Parts | **148** |
| Number of BGA/QFP Parts | **0** |
| Number of Through-Hole Parts | **7** |

## Board parameters
Layers **4**, 63.8 x 53.3 mm, FR-4, **1.6 mm**, Surface finish **ENIG** (fine SOIC pins),
Copper: **outer 1 oz, inner 1 oz** (the inner layers carry 12 V at up to 2 A; the default 0.5 oz is too little),
Via process: **Tenting vias** (standard solder mask cover, no paid VIPPO resin fill under U1),
Min track/spacing 6/6 mil (on the board: tracks from 0.2 mm, gaps 0.2 mm), min hole 0.3 mm,
Solder mask green, Silkscreen white, Quantity 5 (PCB) / 2 (Assembly).

## Before you order
- **Check the encoder path on the original board with a meter** (unpowered, connectors unplugged). I read the connections
  from photos, and a few segments are hidden under the chips. Every pair must have continuity:
  U5.23–U8.8, U5.24–U8.10, U5.25–U8.2, U5.26–U8.12, MOTOR-IR 3–U7.5, MOTOR-IR 4–U7.3,
  AXIS-IR 3–U7.12, AXIS-IR 4–U7.10, U7.1–U8.11, U7.7–U8.1, U7.8–U8.13, U7.14–U8.9.
  A pair without continuity does not stop the order: note it and rewire JP4 on the new board (`kicad/README.md`,
  "Fallbacks").
- Print `kicad/mc004r/smd_4layer/render/mc004r_smd4_print_1to1.pdf` at 100 % scale and lay it on the original
  board: mounting holes, jack centres, JST connectors.
- PCBWay fits the jacks (J2: Same Sky/CUI **PJ-006A** 5.5/2.0 mm for a standard 5.5/2.1 mm plug, vertical, height 13.2 mm;
  J4: On-Shore **PJ012-6P6CX** RJ12 vertical; J5: On-Shore **PJ012-8P8CX** RJ45 vertical, both 16.4 mm high; 17.0 mm was
  measured on the original). **Measure with a caliper on the original board the height of the DC jack above the laminate**
  (13.2 mm in the design) and the pin diameter (2.0 or 2.1 mm), and the mounting hole spacing (55.9 x 45.6 mm in the design).

## Then
- Pads C18, C28, C31, R5, R6, R7, R11 must stay **empty** (as on the original boards). They are not in the BOM or the CPL, and they are crossed out
  on the assembly drawing; if PCBWay asks about them, confirm "DNP".
- PCBWay checks the files and the BOM (1-2 days) and may propose substitutes. Resistors, capacitors, LEDs, ferrites:
  accept. ICs, U1, diodes, fuses, connectors, jacks: send me the proposal before accepting.
- If they ask about the rotation/polarity of a part: the assembly drawing (PDF) applies, not the silkscreen.
- The jacks J2, J4, J5 and the headers J7, J9 have no LCSC numbers (PCBWay buys them e.g. from Digi-Key / Mouser); do not accept
  substitute jacks without checking the drawing (height, pin spacing). I have not checked the availability of these parts.
- Before the first power-up check the finished board with a meter: the DC jack centre pin = plus, no short
  12 V–GND, and which RJ12/RJ45 contacts are 12 V and GND (compare with the original board), before plugging in the hand controller.
- Jumper J9 (ALT/AZ, removable): on pins 1-2 = ALT axis; on pins 2-3 (pin 3 is unused, only a place to park it) or
  removed = AZ axis. PCBWay fits it; check with a meter on arrival: on the ALT board pin 1 of header J9 has continuity
  to ground. JP1-JP3 stay open (as on the original boards; they select the mount model).
- The solder jumpers JP4, JP5, JP6 are set at the factory as the design expects; `kicad/mc004r/smd_4layer/BRINGUP_MAP.md`
  says when and how to change them.

## On arrival
1. Power the board from 12 V (a PICkit alone cannot supply it: J6 pin 2 is the board's main 5 V, do not use `-w`) and program
   the PIC through J6: `pkcmd -p16F886 -f"MC004d.hex" -mpec`, then read back and compare.
2. Bench test: LEDs IN / 5V / PIC, a USB-UART adapter on J7 (`:e1` / `:e2`, 9600 8N1).
