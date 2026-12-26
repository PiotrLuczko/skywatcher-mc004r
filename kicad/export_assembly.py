#!/usr/bin/env python3
"""PCBWay order package with full (turnkey) assembly, for each board in variants.py.

Run by orders.py -> mc004r/orders/pcbway/<board folder>/:
<name>_gerber.zip, <name>_BOM.csv (manufacturer parts + LCSC numbers from part_numbers.py), <name>_CPL.csv,
<name>_assembly_top.pdf / _bottom.pdf (assembly drawing), ASSEMBLY_NOTES.txt (for the factory, in English),
ORDER.md (instructions), MC004d.hex, preview/ (renders, do not upload). The customer programs the PIC (PICkit, J6).
The texts are in order_notes.py; the part numbers come from the board's table in part_numbers.py (variants.py).
(The JLCPCB packages were retired on 2026-11-26.)
"""
import csv, shutil
from collections import defaultdict
from pathlib import Path
import pcbnew
import export_fab
import part_numbers as J
from order_notes import BoardOrder, assembly_notes, order_guide, reference_sort_key

HERE = Path(__file__).parent
HEX = HERE.parent / 'forum-stargazerslounge-351363' / 'attachments' / 'MC004d.hex'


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
    return sorted(((key, sorted(refs, key=reference_sort_key)) for key, refs in out.values()), key=lambda x: x[0][fp_idx])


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


def build(variant):
    pcb = variant.pcb
    dest = variant.order_directory
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True)
    b = pcbnew.LoadBoard(str(pcb))
    bb = b.GetBoardEdgesBoundingBox()
    part_numbers, accessories = variant.part_numbers(), variant.accessories()
    rows, cpl, n_smd, n_tht = defaultdict(list), [], 0, 0
    for f in b.GetFootprints():
        ref, val, fpid = f.GetReference(), f.GetValue(), f.GetFPIDAsString()
        if any(k in fpid for k in J.NO_PART) or ref in J.DNP:
            continue
        if val not in part_numbers:
            raise SystemExit(f'not in the part_numbers.py table of {variant.key}: {ref} {val}')
        lc, desc = part_numbers[val]
        mfr, mpn = mfr_split(desc)
        tht = any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in f.Pads())
        n_tht += tht; n_smd += not tht
        rows[(val, mfr, mpn, J.ascii_only(desc), fpid.split(':')[1], lc, 'THT' if tht else 'SMD')].append(ref)
        for name, accessory_lc, accessory_desc in accessories.get(val, []):
            accessory_mfr, accessory_mpn = mfr_split(accessory_desc)
            rows[(name, accessory_mfr, accessory_mpn, J.ascii_only(accessory_desc), J.ACCESSORY_FOOTPRINT, accessory_lc,
                  'THT')].append(ref)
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
    if HEX.exists():
        shutil.copy(HEX, dest)
    order = BoardOrder(size=outline_size(b), unique_parts=len(merge_rows(rows, 4, (1, 2, 3, 4, 5, 6))),
                       smd_parts=n_smd, tht_parts=n_tht)
    (dest / 'ASSEMBLY_NOTES.txt').write_text(assembly_notes(variant.key, order))
    (dest / 'ORDER.md').write_text(order_guide(variant.key, order))
    print(f'{variant.folder}: {n_smd} SMD + {n_tht} THT parts, {order.unique_parts} BOM lines; '
          f'unpopulated: {", ".join(sorted(J.DNP, key=reference_sort_key))}')


def outline_size(board):
    """'63.8 x 53.3 mm': the board outline itself (the edge-cut bounding box also counts the line width)."""
    outline = pcbnew.SHAPE_POLY_SET()
    board.GetBoardPolygonOutlines(outline)
    box = outline.BBox()
    return f'{pcbnew.ToMM(box.GetWidth()):g} x {pcbnew.ToMM(box.GetHeight()):g} mm'


def main(argv):
    from variants import selected_variants
    for variant in selected_variants(argv):
        build(variant)


if __name__ == '__main__':
    import sys
    main(sys.argv[1:])
