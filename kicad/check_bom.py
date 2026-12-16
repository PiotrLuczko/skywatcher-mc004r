#!/usr/bin/env python3
"""Checks the parts list of each board's PCBWay package: every board part exactly once, BOM = CPL,
references -> values in the design, values encoded in the R/C part numbers, an accessory line (IC socket, blade fuse,
jumper shunt) for every part that needs one and for no other.

python3 check_bom.py [smd4|tht|all]   (default: every board in variants.py)
"""
import csv, re, sys
from dataclasses import dataclass, field
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import part_numbers as J
from variants import selected_variants


@dataclass
class BomReport:
    rows: int = 0
    parts: int = 0
    design: int = 0
    placements: int = 0
    checked_values: int = 0
    errors: list = field(default_factory=list)


def main(argv):
    has_errors = False
    for variant in selected_variants(argv):
        r = report(variant)
        print(f'{variant.key} BOM: {r.rows} rows, {r.parts} parts (design: {r.design}), CPL: {r.placements}; '
              f'values checked against the part number in {r.checked_values} rows; errors: {len(r.errors)}')
        for error in r.errors:
            print('   ', error)
        has_errors |= bool(r.errors)
    sys.exit(1 if has_errors else 0)


def report(variant):
    parts = variant.parts()
    vals = {p['ref']: p['value'] for p in parts}
    expected = {p['ref'] for p in parts if not any(k in p['fp'] for k in J.NO_PART) and p['ref'] not in J.DNP}
    result = BomReport(design=len(expected))
    seen = []
    all_rows = list(csv.DictReader(open(variant.order_directory / f'{variant.project}_BOM.csv')))
    accessory_rows = [r for r in all_rows if r['Footprint'] == J.ACCESSORY_FOOTPRINT]
    rows = [r for r in all_rows if r['Footprint'] != J.ACCESSORY_FOOTPRINT]
    result.rows = len(all_rows)
    result.errors += accessory_errors(accessory_rows, parts, variant.accessories())
    for r in rows:
        refs = r['Designator'].split(',')
        seen += refs
        if int(r['Qty']) != len(refs): result.errors.append(f'{r["Designator"]}: Qty {r["Qty"]} != {len(refs)}')
        listed = [x.strip() for x in r['Value'].split(' / ')]
        for ref in refs:                                # 1) reference -> value in the design (English description)
            pv = J.en(vals.get(ref, '?'))
            if pv not in listed:
                result.errors.append(f'{ref}: in the BOM "{r["Value"]}", in the design "{vals.get(ref)}" -> "{pv}"')
        val = vals[refs[0]]
        kind, mv = mpn_value(r['Mfr Part Number'])      # 2) part number -> value
        if kind == 'R':
            result.checked_values += 1
            if abs(mv - ohms(val)) > 0.01: result.errors.append(f'{r["Designator"]}: {val} != MPN {mv} ohm')
        elif kind == 'C':
            result.checked_values += 1
            if abs(mv - farads(val)) / farads(val) > 0.01: result.errors.append(f'{r["Designator"]}: {val} != MPN {mv:.3g} F')
    cpl = [r['Designator'] for r in csv.DictReader(open(variant.order_directory / f'{variant.project}_CPL.csv'))]
    result.parts, result.placements = len(seen), len(cpl)
    dup = sorted({x for x in seen if seen.count(x) > 1})
    if dup: result.errors.append(f'duplicated in the BOM: {dup}')
    if set(seen) != expected: result.errors.append(f'BOM != design: missing {sorted(expected - set(seen))}, extra {sorted(set(seen) - expected)}')
    if sorted(cpl) != sorted(seen): result.errors.append(f'BOM != CPL: {sorted(set(seen) ^ set(cpl))}')
    return result


def accessory_errors(rows, parts, accessories):
    """Errors for missing or surplus accessory lines. rows: BOM lines of accessories (Designator, Value);
    accessories: value -> [(accessory name, LCSC, description)]."""
    needed = {(p['ref'], name) for p in parts if not p.get('dnp') for name, _, _ in accessories.get(p['value'], [])}
    listed = {(ref, r['Value']) for r in rows for ref in r['Designator'].split(',')}
    return ([f'{ref}: no "{name}" line in the BOM' for ref, name in sorted(needed - listed)]
            + [f'{ref}: "{name}" line without a part that needs it' for ref, name in sorted(listed - needed)])


def ohms(v):           # '4k7' -> 4700, '220R' -> 220, '10k' -> 10000
    m = re.fullmatch(r'(\d+)([RkM]?)(\d*)', v)
    if not m: return None
    a, u, b = m.groups(); mult = {'R': 1, '': 1, 'k': 1e3, 'M': 1e6}[u]
    return float(f'{a}.{b or 0}') * mult


def farads(v):         # '100n' '22p' '10u/50V' '100n/50V' '1n' '10u/50V X7R'
    m = re.match(r'(\d+)([pnu])', v)
    return float(m.group(1)) * {'p': 1e-12, 'n': 1e-9, 'u': 1e-6}[m.group(2)] if m else None


def code_val(code, digits):   # EIA: '1002' -> 100*10^2 ; '104' -> 10*10^4
    sig, exp = code[:digits], int(code[digits])
    return int(sig) * 10 ** exp


# part number patterns with the value in them: (kind, pattern, value of the first non-empty group)
PICOFARAD_CODES = (r'CC0805KRX7R9BB(\d{3})|CL21[BC](\d{3})|CL31A(\d{3})|1210B(\d{3})'   # YAGEO, Samsung, SMD
                   r'|C3\d\dC(\d{3})|FG\d\dX7R\d[A-Z](\d{3})|CT4-\d{4}B(\d{3})')      # KEMET, TDK, FH
VALUE_PATTERNS = (
    ('R', r'(?:0805W8F|MFR0W4F)(\d{4})', lambda code: code_val(code, 3)),        # UNI-ROYAL SMD 0805 / through-hole 0.25 W
    ('R', r'(?:MF|RN)1/4W-(\d+[RKM]?\d*)$', lambda text: ohms(text.replace('K', 'k'))),     # CCO, TyoHM
    ('R', r'MFR-25\w+-52-(\d+[RKM]\d*)$', lambda text: ohms(text.replace('K', 'k'))),      # YAGEO MFR-25
    ('C', PICOFARAD_CODES, lambda code: code_val(code, 2) * 1e-12),
    ('C', r'UHE\d[A-Z](\d{3})', lambda code: code_val(code, 2) * 1e-6),                    # Nichicon: coded in uF
    ('C', r'^(\d+)UF\d+V', lambda microfarads: int(microfarads) * 1e-6),                   # Econd
)


def mpn_value(mpn):
    for kind, pattern, value in VALUE_PATTERNS:
        m = re.search(pattern, mpn)
        if m:
            return kind, value(next(g for g in m.groups() if g))
    return None, None


if __name__ == '__main__':
    main(sys.argv[1:])
