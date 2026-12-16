#!/usr/bin/env python3
"""PCBWay order package with full (turnkey) assembly, for each board in variants.py.

Run by orders.py -> mc004r/orders/pcbway/<board folder>/:
<name>_gerber.zip, <name>_BOM.csv (manufacturer parts + LCSC numbers from part_numbers.py), <name>_CPL.csv,
<name>_assembly_top.pdf / _bottom.pdf (assembly drawing), ASSEMBLY_NOTES.txt (for the factory, in English),
ORDER.md (instructions), MC004d.hex, preview/ (renders, do not upload). The customer programs the PIC (PICkit, J6).
(The through-hole variant and the JLCPCB packages were retired on 2026-11-26; archive: mc004r/single_board_archive_2026-11-26.zip.)
"""
import csv, shutil
from collections import defaultdict
from pathlib import Path
import pcbnew
import export_fab
import part_numbers as J
import orig

HERE = Path(__file__).parent
HEX = HERE.parent / 'forum-stargazerslounge-351363' / 'attachments' / 'MC004d.hex'


def refkey(r):
    return (r.rstrip('0123456789'), int(''.join(c for c in r if c.isdigit()) or 0))


def merge_rows(rows, fp_idx, same):
    """Merges rows of the same part (equal `same` fields), values as 'a / b'; sorts by footprint."""
    out = {}
    for key, refs in rows.items():
        k = tuple(key[i] for i in same)
        if k in out:
            okey, orefs = out[k]
            if key[0] not in okey[0].split(' / '):
                okey = (okey[0] + ' / ' + key[0],) + okey[1:]
            out[k] = (okey, orefs + refs)
        else:
            out[k] = (key, list(refs))
    return sorted(((key, sorted(refs, key=refkey)) for key, refs in out.values()), key=lambda x: x[0][fp_idx])


def en_vals(val):
    """'100n / 100n/50V' -> '100nF' (English descriptions for the factory staff, no repeats)."""
    return ' / '.join(dict.fromkeys(J.en(v) for v in val.split(' / ')))


def supplier(lc):
    """Columns for PCBWay: LCSC as the preferred supplier (checked numbers)."""
    return ['LCSC', lc, f'https://www.lcsc.com/product-detail/{lc}.html'] if lc else ['', '', '']


def mfr_split(desc):
    """'UNI-ROYAL 0805W8F1002T5E' -> ('UNI-ROYAL', '0805W8F1002T5E')"""
    t = desc.split()
    return (t[0], t[1]) if len(t) > 1 else ('Generic', desc)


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
   If standard 2.54 mm jumper shunts (e.g. LCSC C132447) are available: Board 1 shunt on pins 1-2 (label "ALT"),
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

ORDER_GUIDE = """# PCBWay order: MC004-R SMD, 4 layers (full assembly)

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
  U7.1–U8.11, U7.7–U8.1, U7.8–U8.13, U7.14–U8.9. If any of them does not, do not order.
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


NOTES = {'smd4': NOTES_SMD}
ORDER_GUIDES = {'smd4': ORDER_GUIDE}


def build(variant):
    pcb = variant.pcb
    dest = variant.order_directory
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True)
    b = pcbnew.LoadBoard(str(pcb))
    bb = b.GetBoardEdgesBoundingBox()
    rows, cpl, n_smd, n_tht = defaultdict(list), [], 0, 0
    for f in b.GetFootprints():
        ref, val, fpid = f.GetReference(), f.GetValue(), f.GetFPIDAsString()
        if any(k in fpid for k in J.NO_PART) or ref in J.DNP:
            continue
        if val not in J.LCSC:
            raise SystemExit(f'not in the part_numbers.py table: {ref} {val}')
        lc, desc = J.LCSC[val]
        mfr, mpn = mfr_split(desc)
        tht = any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in f.Pads())
        n_tht += tht; n_smd += not tht
        rows[(val, mfr, mpn, J.ascii_only(desc), fpid.split(':')[1], lc, 'THT' if tht else 'SMD')].append(ref)
        x, y = export_fab.centroid(f, bb)
        cpl.append([ref, f'{x:.3f}mm', f'{y:.3f}mm', 'Bottom' if f.IsFlipped() else 'Top',
                    f'{f.GetOrientationDegrees():.1f}'])
    with open(dest / f'{variant.project}_BOM.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['Item', 'Qty', 'Designator', 'Manufacturer', 'Mfr Part Number', 'Description', 'Value',
                    'Footprint', 'Type', 'Supplier', 'Supplier Part Number', 'Supplier Link'])
        for i, ((val, mfr, mpn, desc, fp, lc, typ), refs) in enumerate(merge_rows(rows, 4, (1, 2, 3, 4, 5, 6)), 1):
            w.writerow([i, len(refs), ','.join(refs), mfr, mpn, desc, en_vals(val), fp, typ] + supplier(lc))
    with open(dest / f'{variant.project}_CPL.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
        w.writerows(sorted(cpl))
    export_fab.gerber_zip(pcb, dest)
    export_fab.assembly_pdf(pcb, dest)
    (dest / 'preview').mkdir()
    for png in (pcb.parent / 'render').glob('*.png'):
        shutil.copy(png, dest / 'preview')
    shutil.copy(HEX, dest)
    dnp = ', '.join(sorted(J.DNP, key=refkey))
    (dest / 'ASSEMBLY_NOTES.txt').write_text(NOTES[variant.key].format(size=orig.SIZE_TEXT, tht=n_tht, dnp=dnp))
    uniq = len(merge_rows(rows, 4, (1, 2, 3, 4, 5, 6)))
    (dest / 'ORDER.md').write_text(ORDER_GUIDES[variant.key].format(size=orig.SIZE_TEXT, uniq=uniq, smd=n_smd, tht=n_tht, dnp=dnp))
    print(f'{variant.folder}: {n_smd} SMD + {n_tht} THT parts, {uniq} BOM lines; unpopulated: {dnp}')


def main(argv):
    from variants import selected_variants
    for variant in selected_variants(argv):
        build(variant)


if __name__ == '__main__':
    import sys
    main(sys.argv[1:])
