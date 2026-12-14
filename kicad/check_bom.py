#!/usr/bin/env python3
"""Kontrola listy czesci w mc004r/orders/pcbway/smd_4layer: kazdy element plytki dokladnie raz, BOM = CPL,
oznaczenia -> wartosci w projekcie, wartosci zakodowane w numerach katalogowych R/C."""
import csv, re, sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
import netlist_smd as S
import czesci as J
Z = str(__import__('pathlib').Path(__file__).parent / 'mc004r' / 'orders' / 'pcbway' / 'smd_4layer')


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

def mpn_value(mpn):
    m = re.search(r'0805W8F(\d{4})', mpn)
    if m: return 'R', code_val(m.group(1), 3)
    m = re.search(r'CC0805KRX7R9BB(\d{3})|CL21[BC](\d{3})|CL31A(\d{3})|1210B(\d{3})', mpn)
    if m:
        c = next(g for g in m.groups() if g)
        return 'C', code_val(c, 2) * 1e-12
    return None, None

vals = {p['ref']: p['value'] for p in S.PARTS4}
expected = {p['ref'] for p in S.PARTS4 if not any(k in p['fp'] for k in J.NO_PART) and p['ref'] not in J.DNP}
bad = []; nchk = 0; seen = []
rows = list(csv.DictReader(open(f'{Z}/mc004r_smd4_BOM.csv')))
for r in rows:
    refs = r['Designator'].split(',')
    seen += refs
    if int(r['Qty']) != len(refs): bad.append(f'{r["Designator"]}: Qty {r["Qty"]} != {len(refs)}')
    listed = [x.strip() for x in r['Value'].split(' / ')]
    for ref in refs:                                # 1) oznaczenie -> wartość w projekcie (opis EN)
        pv = J.en(vals.get(ref, '?'))
        if pv not in listed:
            bad.append(f'{ref}: w BOM "{r["Value"]}", w projekcie "{vals.get(ref)}" -> "{pv}"')
    val = vals[refs[0]]
    kind, mv = mpn_value(r['Mfr Part Number'])      # 2) numer katalogowy -> wartość
    if kind == 'R':
        nchk += 1
        if abs(mv - ohms(val)) > 0.01: bad.append(f'{r["Designator"]}: {val} != MPN {mv} ohm')
    elif kind == 'C':
        nchk += 1
        if abs(mv - farads(val)) / farads(val) > 0.01: bad.append(f'{r["Designator"]}: {val} != MPN {mv:.3g} F')
cpl = [r['Designator'] for r in csv.DictReader(open(f'{Z}/mc004r_smd4_CPL.csv'))]
dup = sorted({x for x in seen if seen.count(x) > 1})
if dup: bad.append(f'powtorzone w BOM: {dup}')
if set(seen) != expected: bad.append(f'BOM != projekt: brak {sorted(expected - set(seen))}, nadmiar {sorted(set(seen) - expected)}')
if sorted(cpl) != sorted(seen): bad.append(f'BOM != CPL: {sorted(set(seen) ^ set(cpl))}')
print(f'BOM: {len(rows)} wierszy, {len(seen)} elementow (projekt: {len(expected)}), CPL: {len(cpl)}; '
      f'wartosci z numeru katalogowego sprawdzone w {nchk} wierszach; bledy: {len(bad)}')
for b in bad: print('   ', b)
sys.exit(1 if bad else 0)
