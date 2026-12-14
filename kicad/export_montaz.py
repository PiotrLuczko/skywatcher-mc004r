#!/usr/bin/env python3
"""Paczka zamówienia PCBWay z pełnym montażem (turnkey): płytka SMD 4 warstwy, elementy po obu stronach.

Uruchamiane przez zamowienia.py -> mc004r/orders/pcbway/smd_4layer/:
<nazwa>_gerber.zip, <nazwa>_BOM.csv (części producenta + numery LCSC z czesci.py), <nazwa>_CPL.csv,
<nazwa>_assembly_top.pdf / _bottom.pdf (rysunek montażowy), ASSEMBLY_NOTES.txt (dla fabryki, po angielsku),
ZAMOWIENIE.md (instrukcja), MC004d.hex, preview/ (rendery, nie wgrywać). PIC programuje klient (PICkit, J6).
(Wariant przewlekany i paczki JLCPCB wycofane 2026-11-26; archiwum: mc004r/jedna_plytka_archiwum_2026-11-26.zip.)
"""
import csv, shutil
from collections import defaultdict
from pathlib import Path
import pcbnew
import export_fab
import czesci as J
import orig

HERE = Path(__file__).parent
ROOT = HERE / 'mc004r'
OUT = ROOT / 'orders' / 'pcbway'
HEX = HERE.parent / 'forum-stargazerslounge-351363' / 'attachments' / 'MC004d.hex'


def refkey(r):
    return (r.rstrip('0123456789'), int(''.join(c for c in r if c.isdigit()) or 0))


def merge_rows(rows, fp_idx, same):
    """Łączy wiersze tej samej części (pola `same` równe), wartości jako 'a / b'; sortuje po obudowie."""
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
    """'100n / 100n/50V' -> '100nF' (opisy po angielsku dla obsługi fabryki, bez powtórzeń)."""
    return ' / '.join(dict.fromkeys(J.en(v) for v in val.split(' / ')))


def supplier(lc):
    """Kolumny dla PCBWay: preferowany dostawca LCSC (sprawdzone numery)."""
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
   Solder jumpers J13-J17 are copper-bridged on the PCB (nothing to place). JP1-JP3 stay OPEN.
5. ASSEMBLY DRAWINGS: mc004r_smd4_assembly_top.pdf and mc004r_smd4_assembly_bottom.pdf (bottom is drawn as seen
   from the bottom side) show every reference designator, pin 1 and cathode marks. The board is small, so MANY
   DESIGNATORS ARE NOT PRINTED ON THE SILKSCREEN - please use the drawings and the CPL.
   Polarised parts - check against the drawings: U1, U5, U6, U7, U8, Q1, Q2, all diodes (D1, D4, D9, D15-D17;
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

ZAMOWIENIE_SMD = """# Zamówienie PCBWay: MC004-R SMD 4 warstwy (pełny montaż)

PCBWay kupuje wszystkie części z BOM (wg numerów producenta) i lutuje **wszystko**, także gniazda J2, J4, J5 i listwę
UART J7. Po otrzymaniu zostaje tylko programowanie PIC-a i sprawdzenie zworki J9 (piny 1-2 = ALT, 2-3 lub brak = AZ).

## Pliki
| Plik | Gdzie wgrać |
|---|---|
| `mc004r_smd4_gerber.zip` | PCB: „Upload Gerber File” |
| `mc004r_smd4_BOM.csv` | Assembly: „BOM file” |
| `mc004r_smd4_CPL.csv` | Assembly: „Centroid / Pick&Place file” |
| `mc004r_smd4_assembly_top.pdf`, `mc004r_smd4_assembly_bottom.pdf` | Assembly: dołączyć jako rysunek montażowy (albo wysłać mailem opiekunowi zamówienia) |
| `ASSEMBLY_NOTES.txt` | Assembly: pole „Notes / Remarks” (wkleić tekst) |
| `preview/` | rendery 3D, tylko do obejrzenia (nie wgrywać) |
| `MC004d.hex` | firmware; wgrywasz sam PICkitem przez J6 |

## Formularz PCB Assembly (pcbway.com -> PCB Assembly -> Quote Now)
| Pole | Wpisz |
|---|---|
| Service | **Turnkey** |
| Board type | Single pieces |
| Assembly side(s) | **Both sides** |
| Quantity | **2** |
| Number of Unique Parts | **{uniq}** |
| Number of SMD Parts | **{smd}** |
| Number of BGA/QFP Parts | **0** |
| Number of Through-Hole Parts | **{tht}** |

## Parametry płytki
Layers **4**, {size}, FR-4, **1,6 mm**, Surface finish **ENIG** (drobne nóżki SOIC),
Copper: **outer 1 oz, inner 1 oz** (warstwami wewnętrznymi płynie 12 V do 2 A; domyślne 0,5 oz to za mało),
Via process: **Tenting vias** (standardowe zakrycie maską, bez płatnego żywicowania VIPPO pod U1),
Min track/spacing 6/6 mil (na płytce: ścieżki od 0,2 mm, odstępy 0,2 mm), min hole 0,3 mm,
Solder mask zielona, Silkscreen biały, Quantity 5 (PCB) / 2 (Assembly).

## Zanim zamówisz (gniazda są pionowe jak w oryginale, układ pól i pinów potwierdzony ze zdjęć)
- **Sprawdź miernikiem tor enkoderów na oryginalnej płytce** (bez zasilania, złącza odpięte). Połączenia odczytałem
  ze zdjęć, a kilka odcinków jest schowanych pod układami. Każda para ma mieć przejście: U5.23–U8.8, U5.24–U8.10,
  U5.25–U8.2, U5.26–U8.12, MOTOR-IR 3–U7.5, MOTOR-IR 4–U7.3, AXIS-IR 3–U7.12, AXIS-IR 4–U7.10,
  U7.1–U8.11, U7.7–U8.1, U7.8–U8.13, U7.14–U8.9. Jeśli któraś nie ma, nie zamawiaj.
- Wydrukuj `kicad/mc004r/smd_4layer/render/mc004r_smd4_wydruk_1do1.pdf` w skali 100 % i przyłóż do oryginalnej
  płytki: otwory montażowe, środki gniazd, złącza JST.
- Gniazda montuje PCBWay (J2: Same Sky/CUI **PJ-006A** 5,5/2,0 mm pod standardowy wtyk 5,5/2,1 mm, pionowe, wys. 13,2 mm;
  J4: On-Shore **PJ012-6P6CX** RJ12 pionowe; J5: On-Shore **PJ012-8P8CX** RJ45 pionowe, oba wys. 16,4 mm; w oryginale
  zmierzono 17,0 mm). **Zmierz suwmiarką na oryginalnej płytce wysokość gniazda DC nad laminatem** (w projekcie 13,2 mm)
  i średnicę bolca (2,0 czy 2,1 mm) oraz rozstaw otworów montażowych (w projekcie 55,9 x 45,6 mm).

## Potem
- Pola {dnp} mają zostać **puste** (jak na oryginalnych płytkach). Nie ma ich w BOM ani CPL, a na rysunku
  montażowym są przekreślone; jeśli PCBWay o nie zapyta, potwierdź „DNP”.
- PCBWay sprawdzi pliki i BOM (1-2 dni) i może zaproponować zamienniki. Rezystory, kondensatory, LED, ferryty:
  akceptuj. Układy scalone, U1, diody, bezpieczniki, złącza: podeślij mi propozycję przed akceptacją.
- Jeśli zapytają o obrót/biegunowość elementu: obowiązuje rysunek montażowy (PDF), nie nadruk.
- Gniazda J2, J4, J5 i listwa J7 nie mają numerów LCSC (PCBWay kupi je np. w Digi-Key / Mouser); zamienników gniazd
  nie akceptuj bez sprawdzenia rysunku (wysokość, rozstaw nóżek). Dostępności tych części nie sprawdzałem.
- Przed pierwszym włączeniem sprawdź miernikiem na gotowej płytce: środkowy pin gniazda DC = plus, brak zwarcia
  12 V–GND, oraz które styki RJ12/RJ45 to 12 V i GND (porównaj z oryginalną płytką), zanim wepniesz pilota.
- Zworka J9 (ALT/AZ, wyjmowana, listwa 3-pin od spodu płytki): na pinach 1-2 = oś ALT; na pinach 2-3 (pin 3 jest
  wolny, to tylko miejsce do przechowania) albo zdjęta = oś AZ. PCBWay ma ją założyć; sprawdź po odbiorze miernikiem:
  na płytce ALT pin 1 listwy J9 ma przejście do masy. JP1-JP3 zostają rozwarte (jak na oryginalnych płytkach; wybierają model montażu).

## Po otrzymaniu
1. Zasil płytkę z 12 V (PICkit sam jej nie uciągnie: J6 pin 2 to główne 5 V płytki, nie używaj `-w`) i zaprogramuj
   PIC przez J6: `pkcmd -p16F886 -f"MC004d.hex" -mpec`, potem odczyt i porównanie.
2. Test na stole: diody IN / 5V / PIC, adapter USB-UART na J7 (`:e1` / `:e2`, 9600 8N1).
"""


def build_smd4():
    pcb = ROOT / 'smd_4layer' / 'mc004r_smd4.kicad_pcb'
    dest = OUT / 'smd_4layer'
    dest.mkdir(parents=True)
    b = pcbnew.LoadBoard(str(pcb))
    bb = b.GetBoardEdgesBoundingBox()
    rows, cpl, n_smd, n_tht = defaultdict(list), [], 0, 0
    for f in b.GetFootprints():
        ref, val, fpid = f.GetReference(), f.GetValue(), f.GetFPIDAsString()
        if any(k in fpid for k in J.NO_PART) or ref in J.DNP:
            continue
        if val not in J.LCSC:
            raise SystemExit(f'brak w tabeli czesci.py: {ref} {val}')
        lc, desc = J.LCSC[val]
        mfr, mpn = mfr_split(desc)
        tht = any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in f.Pads())
        n_tht += tht; n_smd += not tht
        rows[(val, mfr, mpn, J.ascii_only(desc), fpid.split(':')[1], lc, 'THT' if tht else 'SMD')].append(ref)
        x, y = export_fab.centroid(f, bb)
        cpl.append([ref, f'{x:.3f}mm', f'{y:.3f}mm', 'Bottom' if f.IsFlipped() else 'Top',
                    f'{f.GetOrientationDegrees():.1f}'])
    with open(dest / 'mc004r_smd4_BOM.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['Item', 'Qty', 'Designator', 'Manufacturer', 'Mfr Part Number', 'Description', 'Value',
                    'Footprint', 'Type', 'Supplier', 'Supplier Part Number', 'Supplier Link'])
        for i, ((val, mfr, mpn, desc, fp, lc, typ), refs) in enumerate(merge_rows(rows, 4, (1, 2, 3, 4, 5, 6)), 1):
            w.writerow([i, len(refs), ','.join(refs), mfr, mpn, desc, en_vals(val), fp, typ] + supplier(lc))
    with open(dest / 'mc004r_smd4_CPL.csv', 'w', newline='') as fh:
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
    (dest / 'ASSEMBLY_NOTES.txt').write_text(NOTES_SMD.format(size=orig.SIZE_TEXT, tht=n_tht, dnp=dnp))
    uniq = len(merge_rows(rows, 4, (1, 2, 3, 4, 5, 6)))
    (dest / 'ZAMOWIENIE.md').write_text(ZAMOWIENIE_SMD.format(size=orig.SIZE_TEXT_PL, uniq=uniq, smd=n_smd, tht=n_tht, dnp=dnp))
    print(f'smd_4layer: {n_smd} SMD + {n_tht} THT elementów, {uniq} pozycji BOM; nieobsadzone: {dnp}')


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    build_smd4()


if __name__ == '__main__':
    main()
