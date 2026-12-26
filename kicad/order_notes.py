"""Texts of the PCBWay order packages, per board in variants.py: ASSEMBLY_NOTES.txt (for the factory staff, English,
ASCII only, kept short so it gets read to the end) and ORDER.md (step by step for the owner). export_assembly.py fills
them in with what it reads from the board file; they live apart from it so they can be checked without KiCad.
"""
from dataclasses import dataclass

import led_labels
import part_numbers as J
from variants import VARIANTS


@dataclass(frozen=True)
class BoardOrder:
    """What the texts need from the board file."""
    size: str               # outline, e.g. '150 x 166 mm'
    unique_parts: int       # BOM lines
    smd_parts: int
    tht_parts: int


@dataclass(frozen=True)
class BoardGuide:
    """What the order guide says differently for each board."""
    title: str
    summary: str
    sides: str              # the "Assembly side(s)" answer
    board_parameters: str
    doubts: str             # sections before "Before you order"; empty when nothing is in doubt
    original_checks: str    # "Before you order" bullets after the encoder check
    sourcing: str           # "Then" bullet on the parts PCBWay buys elsewhere
    mount_jumpers: str      # the mount model selector, left as on the original


def assembly_notes(board_key: str, order: BoardOrder) -> str:
    return NOTES[board_key].format(**text_fields(order))


def order_guide(board_key: str, order: BoardOrder) -> str:
    variant, leds, fields = VARIANTS[board_key], led_labels.BY_BOARD[board_key], text_fields(order)
    board_texts = {name: text.format(**fields) for name, text in vars(GUIDES[board_key]).items()}
    return ORDER_GUIDE.format(**fields, **board_texts, project=variant.project, folder=variant.folder,
                              leds=' / '.join(leds[ref] for ref in ('D18', 'D10', 'D23')))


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


NOTES_SMD = """ASSEMBLY NOTES - MC004-R motor controller (SMD, 4 layers, {size})
2 boards, identical except the J9 shunt (item 4).
1. Turnkey. Preferred supplier LCSC (numbers in the BOM); the same MPN from Digi-Key/Mouser is fine. Resistors,
   capacitors, LEDs, ferrites: equivalents with the same value, package, voltage and temperature range are fine.
   Please ask before substituting anything else.
2. Parts on both sides (CPL Layer column). Bottom: J7, J9 and the {tht} through-hole parts J2, J3, J4, J5, J10, J11, J12.
3. J2, J4, J5 are VERTICAL jacks, flat on the bottom, opening away from the board. Their height fits an enclosure:
   DO NOT SUBSTITUTE them without approval. PJ012-...X = any plating.
4. J9 shunt (BOM line "Jumper shunt 2.54mm"): board 1 on pins 1-2 (ALT), board 2 on pins 2-3 (AZ).
5. Solder jumpers J13-J17, JP4, JP5 are bridged in copper: do not cut. JP1-JP3, JP6 stay open. D3 is fitted.
6. Many designators are not on the silkscreen: use the assembly drawings (bottom drawn as seen from the bottom) and
   the CPL (bottom angles as seen from the top). Polarity as drawn; D5, D6 are bidirectional.
7. U5 (PIC) is fitted BLANK: no programming.
8. The vias in the U1 thermal pad are intentional: standard tenting, no resin fill (VIPPO).
9. DNP, pads stay empty: {dnp}.
"""

NOTES_THT = """ASSEMBLY NOTES - MC004-R motor controller (THT, 2 layers, {size})
2 boards, identical except the J9 shunt (item 5).
1. Turnkey. Preferred supplier LCSC (numbers in the BOM); lines without one: buy by MPN (Digi-Key/Mouser).
   Resistors, capacitors, LEDs, ferrites: equivalents with the same value, lead spacing, voltage and temperature range
   are fine. Please ask before substituting anything else.
2. All {tht} parts are through-hole, on the top, except the jacks J2, J4, J5 on the bottom (soldered from the top).
3. J2, J4, J5 are VERTICAL jacks, opening away from the board. Their height fits an enclosure: DO NOT SUBSTITUTE them
   without approval. PJ012-...X = any plating.
4. U5-U8 go in SOCKETS (BOM lines "IC socket"), the chip inserted, pin 1 to the notch. U5 (PIC) BLANK: no programming.
5. J9 shunt (BOM line "Jumper shunt 2.54mm"): board 1 on pins 1-2 (ALT), board 2 on pins 2-3 (AZ). J8: no shunts.
6. Solder jumpers J13-J17, JP4, JP5 are bridged in copper: do not cut. JP6 stays open. D3 is fitted.
   If the process allows, keep the holes of JP4, J13-J17 and TP* free of solder (wires may go there later).
7. F10: insert the fuse of the BOM line "ATO blade fuse 5A". U1 lies flat, tab down. C1 is ceramic (no polarity).
8. Polarity as on the silkscreen and the assembly drawings; D5, D6 are bidirectional.
9. DNP, pads stay empty: {dnp}.
"""

ENCODER_PAIRS = ('U5.23–U8.8, U5.24–U8.10, U5.25–U8.2, U5.26–U8.12, MOTOR-IR 3–U7.5, MOTOR-IR 4–U7.3,\n'
                 '  AXIS-IR 3–U7.12, AXIS-IR 4–U7.10, U7.1–U8.11, U7.7–U8.1, U7.8–U8.13, U7.14–U8.9')

ORDER_GUIDE = """# PCBWay order: MC004-R {title} (full assembly)

{summary}

## Files
| File | Where to upload |
|---|---|
| `{project}_gerber.zip` | PCB: "Upload Gerber File" |
| `{project}_BOM.csv` | Assembly: "BOM file" |
| `{project}_CPL.csv` | Assembly: "Centroid / Pick&Place file" |
| `{project}_assembly_top.pdf`, `{project}_assembly_bottom.pdf` | Assembly: attach as the assembly drawing (or email it to the order contact) |
| `ASSEMBLY_NOTES.txt` | Assembly: the "Notes / Remarks" field (paste the text) |
| `preview/` | 3D renders, for viewing only (do not upload) |
| `MC004d.hex` | firmware; you program it yourself with a PICkit through J6 |

## PCB Assembly form (pcbway.com -> PCB Assembly -> Quote Now)
| Field | Enter |
|---|---|
| Service | **Turnkey** |
| Board type | Single pieces |
| Assembly side(s) | {sides} |
| Quantity | **2** |
| Number of Unique Parts | **{uniq}** |
| Number of SMD Parts | **{smd}** |
| Number of BGA/QFP Parts | **0** |
| Number of Through-Hole Parts | **{tht}** |

## Board parameters
{board_parameters}

{doubts}## Before you order
- **Check the encoder path on the original board with a meter** (unpowered, connectors unplugged). I read the connections
  from photos, and a few segments are hidden under the chips. Every pair must have continuity:
  """ + ENCODER_PAIRS + """.
  A pair without continuity does not stop the order: note it and rewire JP4 on the new board (`kicad/README.md`,
  "Fallbacks").
{original_checks}

## Then
- Pads {dnp} must stay **empty** (as on the original boards). They are not in the BOM or the CPL, and they are crossed out
  on the assembly drawing; if PCBWay asks about them, confirm "DNP".
- PCBWay checks the files and the BOM (1-2 days) and may propose substitutes. Resistors, capacitors, LEDs, ferrites:
  accept. ICs, U1, diodes, fuses, connectors, jacks: send me the proposal before accepting.
- If they ask about the rotation/polarity of a part: the assembly drawing (PDF) applies, not the silkscreen.
{sourcing}
- Before the first power-up check the finished board with a meter: the DC jack centre pin = plus, no short
  12 V–GND, and which RJ12/RJ45 contacts are 12 V and GND (compare with the original board), before plugging in the hand controller.
- Jumper J9 (ALT/AZ, removable): on pins 1-2 = ALT axis; on pins 2-3 (pin 3 is unused, only a place to park it) or
  removed = AZ axis. PCBWay fits it; check with a meter on arrival: on the ALT board pin 1 of header J9 has continuity
  to ground. {mount_jumpers}
- The solder jumpers JP4, JP5, JP6 are set at the factory as the design expects; `kicad/mc004r/{folder}/BRINGUP_MAP.md`
  says when and how to change them.

## On arrival
1. Power the board from 12 V (a PICkit alone cannot supply it: J6 pin 2 is the board's main 5 V, do not use `-w`) and program
   the PIC through J6: `pkcmd -p16F886 -f"MC004d.hex" -mpec`, then read back and compare.
2. Bench test: LEDs {leds}, a USB-UART adapter on J7 (`:e1` / `:e2`, 9600 8N1).
"""

GUIDE_SMD = BoardGuide(
    title='SMD, 4 layers',
    summary="""PCBWay buys all parts in the BOM (by manufacturer part number) and solders **everything**, including the jacks J2, J4, J5
and the headers J7, J9. On arrival only programming the PIC and checking jumper J9 remain (pins 1-2 = ALT, 2-3 or none = AZ).""",
    sides='**Both sides**',
    board_parameters="""Layers **4**, {size}, FR-4, **1.6 mm**, Surface finish **ENIG** (fine SOIC pins),
Copper: **outer 1 oz, inner 1 oz** (the inner layers carry 12 V at up to 2 A; the default 0.5 oz is too little),
Via process: **Tenting vias** (standard solder mask cover, no paid VIPPO resin fill under U1),
Min track/spacing 6/6 mil (on the board: tracks from 0.2 mm, gaps 0.2 mm), min hole 0.3 mm,
Solder mask green, Silkscreen white, Quantity 5 (PCB) / 2 (Assembly).""",
    doubts='',
    original_checks="""- Print `kicad/mc004r/smd_4layer/render/mc004r_smd4_print_1to1.pdf` at 100 % scale and lay it on the original
  board: mounting holes, jack centres, JST connectors.
- PCBWay fits the jacks (J2: Same Sky/CUI **PJ-006A** 5.5/2.0 mm for a standard 5.5/2.1 mm plug, vertical, height 13.2 mm;
  J4: On-Shore **PJ012-6P6CX** RJ12 vertical; J5: On-Shore **PJ012-8P8CX** RJ45 vertical, both 16.4 mm high; 17.0 mm was
  measured on the original). **Measure with a caliper on the original board the height of the DC jack above the laminate**
  (13.2 mm in the design) and the pin diameter (2.0 or 2.1 mm), and the mounting hole spacing (55.9 x 45.6 mm in the design).""",
    sourcing="""- The jacks J2, J4, J5 and the headers J7, J9 have no LCSC numbers (PCBWay buys them e.g. from Digi-Key / Mouser); do not accept
  substitute jacks without checking the drawing (height, pin spacing). I have not checked the availability of these parts.""",
    mount_jumpers='JP1-JP3 stay open (as on the original boards; they select the mount model).',
)

GUIDE_THT = BoardGuide(
    title='THT, 2 layers',
    summary="""PCBWay buys all parts in the BOM (by LCSC or manufacturer part number) and solders **everything**; the four chips go
into sockets, so you can swap them yourself. On arrival only programming the PIC and checking jumper J9 remain
(pins 1-2 = ALT, 2-3 or none = AZ). The board is bigger than the original ({size}): it needs its own enclosure.""",
    sides='**Both sides** (the jacks J2, J4, J5 sit on the bottom; everything is soldered from the top)',
    board_parameters="""Layers **2**, {size}, FR-4, **1.6 mm**, Surface finish **HASL lead free**, Copper **1 oz**,
Min track/spacing 6/6 mil (on the board: tracks from 0.24 mm, gaps from 0.2 mm inside JP5, JP6 and C3),
min hole 0.3 mm (vias), Solder mask green, Silkscreen white, Quantity 5 (PCB) / 2 (Assembly).""",
    doubts="""## Parts I could not confirm (check them in PCBWay's quote)
{not_checked}
## Frost
U6 (ST L293D) is rated 0..70 C: in frost it may stop driving the motor. It sits in a socket, so a DIP-16 L293D with a wider
range can replace it later; the other parts are rated to -40 C except the ferrite beads (-25 C), the JST connectors (-25 C),
the DC jack J2 (-25..70 C) and the RJ12 jack J4 (-25..90 C).

""",
    original_checks="""- Print `kicad/mc004r/tht_2layer/render/mc004r_tht_print_1to1.pdf` at 100 % scale on A3 and plan the enclosure with it:
  mounting holes, jacks, JST connectors.
- **Measure with a caliper on the original board the height of the DC jack above the laminate** (13.2 mm in the design)
  and the pin diameter (2.0 or 2.1 mm); the jacks are the same as on the SMD board.""",
    sourcing="""- The jacks J2, J4, J5 (and C1 plus the unconfirmed parts listed above) have no LCSC numbers (PCBWay buys them e.g. from Digi-Key / Mouser); do not accept substitute jacks
  without checking the drawing (height, pin spacing). I have not checked the availability of these parts.""",
    mount_jumpers='J8 (P4) stays without shunts (as on the original boards; it selects the mount model).',
)

NOTES = {'smd4': NOTES_SMD, 'tht': NOTES_THT}
GUIDES = {'smd4': GUIDE_SMD, 'tht': GUIDE_THT}
