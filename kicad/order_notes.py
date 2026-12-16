"""Texts of the PCBWay order packages, per board in variants.py: ASSEMBLY_NOTES.txt (for the factory staff, English,
ASCII only) and ORDER.md (step by step for the owner). export_assembly.py fills them in with what it reads from the
board file; they live apart from it so they can be checked without KiCad.
"""
from dataclasses import dataclass

import part_numbers as J


@dataclass(frozen=True)
class BoardOrder:
    """What the texts need from the board file."""
    size: str               # outline, e.g. '150 x 166 mm'
    unique_parts: int       # BOM lines
    smd_parts: int
    tht_parts: int


def assembly_notes(board_key: str, order: BoardOrder) -> str:
    return NOTES[board_key].format(**text_fields(order))


def order_guide(board_key: str, order: BoardOrder) -> str:
    return ORDER_GUIDES[board_key].format(**text_fields(order))


def text_fields(order: BoardOrder) -> dict:
    return {'size': order.size, 'uniq': order.unique_parts, 'smd': order.smd_parts, 'tht': order.tht_parts,
            'dnp': empty_pads(), 'not_checked': unconfirmed_parts()}


def empty_pads() -> str:
    return ', '.join(sorted(J.DNP, key=reference_sort_key))


def unconfirmed_parts() -> str:
    return ''.join(f'- {value}: {reason}\n' for value, reason in J.NOT_CHECKED_THT.items())


def reference_sort_key(reference: str) -> tuple[str, int]:
    """'R10' after 'R9': letters, then the number."""
    return reference.rstrip('0123456789'), int(''.join(c for c in reference if c.isdigit()) or 0)


NOTES_SMD = """ASSEMBLY NOTES - MC004-R telescope motor controller (SMD, 4 layers, {size})
=====================================================================================
Quantity: 2 assembled boards, both IDENTICAL; they differ only in the jumper shunt on J9 (item 4).

1. Turnkey assembly, all parts in the BOM sourced by PCBWay. PREFERRED SUPPLIER: LCSC - part numbers and links are
   in the BOM columns Supplier / Supplier Part Number / Supplier Link (all parts checked there). Equivalent parts
   from Digi-Key / Mouser with the same Manufacturer Part Number are acceptable.
   Equivalent parts with the same value, package, voltage and temperature range are acceptable for
   resistors, capacitors, LEDs and ferrite beads. Please ask before substituting ICs, U1, diodes, fuses, connectors.
2. Components on BOTH sides (see Layer column in CPL): SMD on both sides + {tht} through-hole connectors, ALL on the
   BOTTOM side: JST J3, J10, J11, J12 (right-angle) and jacks J2, J4, J5.
3. Jacks J2 (DC, PJ-006A), J4 (RJ12, PJ012-6P6CX), J5 (RJ45, PJ012-8P8CX) are VERTICAL / TOP-ENTRY types: the plug
   goes in perpendicular to the board. They sit flat on the BOTTOM side, opening facing away from the board.
   The board must fit an existing enclosure, so jack HEIGHT and footprint are critical:
   DO NOT SUBSTITUTE these three jacks without customer approval (send datasheet of the proposed part).
   The suffix X in PJ012-...X = any gold plating option. J7 = SMD header on the Bottom side.
4. J9 (ALT/AZ) = 3-pin SMD header on the Bottom side (see assembly drawing for pin 1).
   If standard 2.54 mm jumper shunts (e.g. LCSC C132448) are available: Board 1 shunt on pins 1-2 (label "ALT"),
   Board 2 shunt on pins 2-3 (label "AZ"). If shunts are not stocked, leave J9 open (customer will fit the shunt).
   Solder jumpers J13-J17, JP4 (4 bridges) and JP5 are copper-bridged on the PCB (nothing to place, do not cut).
   JP1-JP3 and JP6 stay OPEN (no solder). D3 IS FITTED (it is in the BOM) even though JP5 does not use it at the factory.
5. ASSEMBLY DRAWINGS: mc004r_smd4_assembly_top.pdf and mc004r_smd4_assembly_bottom.pdf (bottom is drawn as seen
   from the bottom side) show every reference designator, pin 1 and cathode marks. The board is small, so MANY
   DESIGNATORS ARE NOT PRINTED ON THE SILKSCREEN - please use the drawings and the CPL.
   Polarised parts - check against the drawings: U1, U5, U6, U7, U8, Q1, Q2, all diodes (D1, D3, D4, D9, D15-D17;
   D5, D6 are bidirectional), all LEDs (D10-D12, D18, D21-D30), C9 (electrolytic).
   CPL rotation = KiCad footprint orientation (bottom-side parts: angle as seen from the top, through the board).
6. U5 (PIC16F886-I/SO): fit BLANK (unprogrammed). No programming service needed - customer programs it via J6.
7. PCB: 4 layers, 1 oz copper on ALL layers (inner layers 1 oz, they carry the 12 V supply), ENIG, tented vias.
   Thermal vias inside U1 thermal pad (0.3 mm drill) are intentional: standard solder mask tenting on the bottom
   side is fine (NO resin plugging / VIPPO needed).
8. No conformal coating. Lead-free solder OK.
9. DNP (do not populate): {dnp}. These pads stay EMPTY on purpose: the parts are not in the BOM or CPL and are
   crossed out on the assembly drawings.
"""

ORDER_GUIDE_SMD = """# PCBWay order: MC004-R SMD, 4 layers (full assembly)

PCBWay buys all parts in the BOM (by manufacturer part number) and solders **everything**, including the jacks J2, J4, J5
and the UART header J7. On arrival only programming the PIC and checking jumper J9 remain (pins 1-2 = ALT, 2-3 or none = AZ).

## Files
| File | Where to upload |
|---|---|
| `mc004r_smd4_gerber.zip` | PCB: „Upload Gerber File” |
| `mc004r_smd4_BOM.csv` | Assembly: „BOM file” |
| `mc004r_smd4_CPL.csv` | Assembly: „Centroid / Pick&Place file” |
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
| Number of Unique Parts | **{uniq}** |
| Number of SMD Parts | **{smd}** |
| Number of BGA/QFP Parts | **0** |
| Number of Through-Hole Parts | **{tht}** |

## Board parameters
Layers **4**, {size}, FR-4, **1.6 mm**, Surface finish **ENIG** (fine SOIC pins),
Copper: **outer 1 oz, inner 1 oz** (the inner layers carry 12 V at up to 2 A; the default 0.5 oz is too little),
Via process: **Tenting vias** (standard solder mask cover, no paid VIPPO resin fill under U1),
Min track/spacing 6/6 mil (on the board: tracks from 0.2 mm, gaps 0.2 mm), min hole 0.3 mm,
Solder mask green, Silkscreen white, Quantity 5 (PCB) / 2 (Assembly).

## Before you order (the jacks are vertical as on the original, pad and pin layout confirmed from photos)
- **Check the encoder path on the original board with a meter** (unpowered, connectors unplugged). I read the connections
  from photos, and a few segments are hidden under the chips. Every pair must have continuity: U5.23–U8.8, U5.24–U8.10,
  U5.25–U8.2, U5.26–U8.12, MOTOR-IR 3–U7.5, MOTOR-IR 4–U7.3, AXIS-IR 3–U7.12, AXIS-IR 4–U7.10,
  U7.1–U8.11, U7.7–U8.1, U7.8–U8.13, U7.14–U8.9. A pair without continuity does not stop the order: note it and rewire JP4
  on the new board (`kicad/README.md`, "Fallbacks").
- Print `kicad/mc004r/smd_4layer/render/mc004r_smd4_print_1to1.pdf` at 100 % scale and lay it on the original
  board: mounting holes, jack centres, JST connectors.
- PCBWay fits the jacks (J2: Same Sky/CUI **PJ-006A** 5.5/2.0 mm for a standard 5.5/2.1 mm plug, vertical, height 13.2 mm;
  J4: On-Shore **PJ012-6P6CX** RJ12 vertical; J5: On-Shore **PJ012-8P8CX** RJ45 vertical, both 16.4 mm high; 17.0 mm was
  measured on the original). **Measure with a caliper on the original board the height of the DC jack above the laminate** (13.2 mm in the design)
  and the pin diameter (2.0 or 2.1 mm), and the mounting hole spacing (55.9 x 45.6 mm in the design).

## Then
- Pads {dnp} must stay **empty** (as on the original boards). They are not in the BOM or the CPL, and they are crossed out
  on the assembly drawing; if PCBWay asks about them, confirm "DNP".
- PCBWay checks the files and the BOM (1-2 days) and may propose substitutes. Resistors, capacitors, LEDs, ferrites:
  accept. ICs, U1, diodes, fuses, connectors: send me the proposal before accepting.
- If they ask about the rotation/polarity of a part: the assembly drawing (PDF) applies, not the silkscreen.
- The jacks J2, J4, J5 and the header J7 have no LCSC numbers (PCBWay buys them e.g. from Digi-Key / Mouser); do not accept
  substitute jacks without checking the drawing (height, pin spacing). I have not checked the availability of these parts.
- Before the first power-up check the finished board with a meter: the DC jack centre pin = plus, no short
  12 V–GND, and which RJ12/RJ45 contacts are 12 V and GND (compare with the original board), before plugging in the hand controller.
- Jumper J9 (ALT/AZ, removable, 3-pin header on the bottom of the board): on pins 1-2 = ALT axis; on pins 2-3 (pin 3 is
  unused, only a place to park it) or removed = AZ axis. PCBWay is to fit it; check with a meter on arrival:
  on the ALT board pin 1 of header J9 has continuity to ground. JP1-JP3 stay open (as on the original boards; they select the mount model).

## On arrival
1. Power the board from 12 V (a PICkit alone cannot supply it: J6 pin 2 is the board's main 5 V, do not use `-w`) and program
   the PIC through J6: `pkcmd -p16F886 -f"MC004d.hex" -mpec`, then read back and compare.
2. Bench test: LEDs IN / 5V / PIC, a USB-UART adapter on J7 (`:e1` / `:e2`, 9600 8N1).
"""


NOTES_THT = """ASSEMBLY NOTES - MC004-R telescope motor controller (THT, 2 layers, {size})
==================================================================================
Quantity: 2 assembled boards, both IDENTICAL; they differ only in the jumper shunt on J9 (item 5).

1. Turnkey assembly, all parts in the BOM sourced by PCBWay. PREFERRED SUPPLIER: LCSC - part numbers and links are
   in the BOM columns Supplier / Supplier Part Number / Supplier Link. Rows WITHOUT an LCSC number: please buy by the
   Manufacturer Part Number (e.g. Digi-Key / Mouser).
   Equivalent parts with the same value, package, lead spacing, voltage and temperature range are acceptable for
   resistors, capacitors, LEDs and ferrite beads. Please ask before substituting ICs, U1, diodes, fuses, connectors.
2. ALL {tht} parts are THROUGH-HOLE (no SMD). All on the TOP side EXCEPT the jacks J2, J4, J5, which sit on the
   BOTTOM side (Layer column in the CPL) and are soldered from the top.
3. Jacks J2 (DC, PJ-006A), J4 (RJ12, PJ012-6P6CX), J5 (RJ45, PJ012-8P8CX) are VERTICAL / TOP-ENTRY types: the plug
   goes in perpendicular to the board. They sit flat on the BOTTOM side, opening facing away from the board.
   Jack HEIGHT and footprint are critical for the enclosure:
   DO NOT SUBSTITUTE these three jacks without customer approval (send datasheet of the proposed part).
   The suffix X in PJ012-...X = any gold plating option.
4. ICs U5, U6, U7, U8 go in SOCKETS: solder the IC SOCKET (its own BOM lines "IC socket DIP-..." with the same
   designators), then INSERT the IC, pin 1 to the notch on the silkscreen. U5 (PIC16F886-I/SP): fit BLANK (unprogrammed), no programming
   service needed - customer programs it via J6.
5. J9 (ALT/AZ) = 3-pin header with one 2.54 mm jumper shunt (BOM line "Jumper shunt"): Board 1 shunt on pins 1-2 (label "ALT"),
   Board 2 shunt on pins 2-3 (label "AZ"). J8 (P4, 2x3 header): NO shunts.
   Solder jumpers J13-J17, JP4 (4 bridges) and JP5 are copper-bridged on the PCB (nothing to place, do not cut).
   JP6 stays OPEN (no solder). D3 IS FITTED (it is in the BOM) even though JP5 does not use it at the factory.
6. Polarised parts - check against the silkscreen and the assembly drawings: U1, U5, U6, U7, U8, Q1, Q2, diodes
   D1, D3, D4, D9, D15, D16, D17 (cathode band; D5, D6 are bidirectional), all LEDs (D10-D12, D18, D21-D30, short
   lead = cathode), electrolytic capacitors C3, C9 (+). C1 is a ceramic capacitor (not polarised).
   U1 (L7805, TO-220) lies flat on the board, tab down.
7. F10 = ATO fuse holder: insert one 5 A ATO blade fuse (BOM line "ATO blade fuse 5A").
8. Test points TP*, mounting holes H1-H4: nothing to place.
9. PCB: 2 layers, 1 oz copper, HASL lead-free. No conformal coating. Lead-free solder OK.
10. DNP (do not populate): {dnp}. These pads stay EMPTY on purpose: the parts are not in the BOM or CPL and are
    crossed out on the assembly drawings.
"""

ORDER_GUIDE_THT = """# PCBWay order: MC004-R THT, 2 layers (full assembly)

PCBWay buys all parts in the BOM (by LCSC or manufacturer part number) and solders **everything**; the four chips go
into sockets, so you can swap them yourself. On arrival only programming the PIC and checking jumper J9 remain
(pins 1-2 = ALT, 2-3 or none = AZ). The board is bigger than the original ({size}): it needs its own enclosure.

## Files
| File | Where to upload |
|---|---|
| `mc004r_tht_gerber.zip` | PCB: „Upload Gerber File” |
| `mc004r_tht_BOM.csv` | Assembly: „BOM file” |
| `mc004r_tht_CPL.csv` | Assembly: „Centroid / Pick&Place file” |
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
| Number of Unique Parts | **{uniq}** |
| Number of SMD Parts | **{smd}** |
| Number of BGA/QFP Parts | **0** |
| Number of Through-Hole Parts | **{tht}** |

## Board parameters
Layers **2**, {size}, FR-4, **1.6 mm**, Surface finish **HASL lead free**, Copper **1 oz**,
Min track/spacing 6/6 mil (on the board: tracks from 0.3 mm, gaps from 0.2 mm inside the solder jumpers),
min hole 0.3 mm (vias), Solder mask green, Silkscreen white, Quantity 5 (PCB) / 2 (Assembly).

## Parts I could not confirm (check them in PCBWay's quote)
{not_checked}
## Frost
U6 (ST L293D) is rated 0..70 C: in frost it may stop driving the motor. It sits in a socket, so a DIP-16 L293D with a wider
range can replace it later; the other parts are rated to -40 C except the ferrite beads (-25 C) and the JST connectors (-25 C).

## Before you order
- **Check the encoder path on the original board with a meter** (unpowered, connectors unplugged), as for the SMD board:
  every pair must have continuity: U5.23–U8.8, U5.24–U8.10, U5.25–U8.2, U5.26–U8.12, MOTOR-IR 3–U7.5, MOTOR-IR 4–U7.3,
  AXIS-IR 3–U7.12, AXIS-IR 4–U7.10, U7.1–U8.11, U7.7–U8.1, U7.8–U8.13, U7.14–U8.9. A pair without continuity does not stop
  the order: note it and rewire JP4 on the new board (`kicad/README.md`, "Fallbacks").
- Print `kicad/mc004r/tht_2layer/render/mc004r_tht_print_1to1.pdf` at 100 % scale on A3 and plan the enclosure with it:
  mounting holes, jacks, JST connectors.
- **Measure with a caliper on the original board the height of the DC jack above the laminate** (13.2 mm in the design)
  and the pin diameter (2.0 or 2.1 mm); the jacks are the same as on the SMD board.

## Then
- Pads {dnp} must stay **empty** (as on the original boards). They are not in the BOM or the CPL, and they are crossed out
  on the assembly drawing; if PCBWay asks about them, confirm "DNP".
- PCBWay checks the files and the BOM (1-2 days) and may propose substitutes. Resistors, capacitors, LEDs, ferrites:
  accept. ICs, U1, diodes, fuses, connectors, jacks: send me the proposal before accepting.
- If they ask about the rotation/polarity of a part: the assembly drawing (PDF) applies, not the silkscreen.
- Before the first power-up check the finished board with a meter: the DC jack centre pin = plus, no short
  12 V–GND, and which RJ12/RJ45 contacts are 12 V and GND (compare with the original board), before plugging in the hand controller.
- Jumper J9 (ALT/AZ, removable): on pins 1-2 = ALT axis; on pins 2-3 (pin 3 is unused, only a place to park it) or
  removed = AZ axis. J8 (P4) stays without shunts (as on the original boards; it selects the mount model).
- The solder jumpers JP4, JP5, JP6 are set at the factory as the design expects; `kicad/mc004r/tht_2layer/BRINGUP_MAP.md`
  says when and how to change them.

## On arrival
1. Power the board from 12 V (a PICkit alone cannot supply it: J6 pin 2 is the board's main 5 V, do not use `-w`) and program
   the PIC through J6: `pkcmd -p16F886 -f"MC004d.hex" -mpec`, then read back and compare.
2. Bench test: LEDs 12V IN / 5V / 5V PIC, a USB-UART adapter on J7 (`:e1` / `:e2`, 9600 8N1).
"""


NOTES = {'smd4': NOTES_SMD, 'tht': NOTES_THT}
ORDER_GUIDES = {'smd4': ORDER_GUIDE_SMD, 'tht': ORDER_GUIDE_THT}
