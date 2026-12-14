#!/usr/bin/env python3
"""Wszystkie pliki do zamówień w jednym miejscu: python3 zamowienia.py

mc004r/orders/
  CO_GDZIE_WGRAC.md
  pcbway/smd_4layer/   pełny montaż SMD po obu stronach (PCBWay kupuje wszystko)
Pliki: <nazwa>_gerber.zip, <nazwa>_BOM.csv, <nazwa>_CPL.csv, <nazwa>_assembly_top/bottom.pdf, ASSEMBLY_NOTES.txt,
ZAMOWIENIE.md, MC004d.hex, preview/ (rendery, nie wgrywać). Wydruk 1:1 do przymiarki: mc004r/smd_4layer/render/.
(Paczki JLCPCB i wariant przewlekany „jedna_plytka” wycofane 2026-11-26; archiwum: mc004r/jedna_plytka_archiwum_2026-11-26.zip.)
"""
import gc, os, shutil, sys
from pathlib import Path
import orig

HERE = Path(__file__).parent
M = HERE / 'mc004r'
OUT = M / 'orders'
BOARDS = [M / 'smd_4layer' / 'mc004r_smd4.kicad_pcb']
# Dopóki to nie jest puste, paczki są oznaczane jako NIE DO WYSYŁANIA (plik + nagłówek w notatkach)
NIE_GOTOWE = []      # np. ['opis blokady'] -> plik UWAGA_NIE_WYSYLAC.txt i nagłówek DRAFT w uwagach dla fabryki

INFO = f"""# Co gdzie wgrać

Jedno zamówienie: `pcbway/smd_4layer/` (płytka SMD, 4 warstwy, {orig.SIZE_TEXT_PL}; PCBWay, pełny montaż po obu
stronach, kupują wszystkie części, także listwę ICSP J6).

| Plik | Na stronie |
|---|---|
| `*_gerber.zip` | płytka: „Upload Gerber” |
| `*_BOM.csv` | montaż: „BOM” |
| `*_CPL.csv` | montaż: „Centroid” / „Pick & Place” |
| `*_assembly_top.pdf`, `*_assembly_bottom.pdf` | montaż: dołączyć jako rysunek montażowy (oznaczenia i biegunowość elementów) |
| `ASSEMBLY_NOTES.txt` | wkleić w pole uwag montażu |
| `ZAMOWIENIE.md` | instrukcja krok po kroku (nie wgrywać) |
| `MC004d.hex` | firmware PIC (programujesz sam PICkitem przez J6) |
| `preview/` | rendery 3D, tylko do obejrzenia (nie wgrywać) |

Punkt zerowy w Gerberach i plikach CPL: lewy dolny róg płytki.
Folder generuje `kicad/zamowienia.py`; ręczne zmiany zostaną nadpisane.
"""


def main():
    import export_fab, export_montaz
    shutil.rmtree(OUT, ignore_errors=True)
    for b in BOARDS:
        export_fab.render(b, 'smd4')
        print('wydruk 1:1:', export_fab.wydruk_1do1(b).relative_to(M))
    export_montaz.main()
    (OUT / 'CO_GDZIE_WGRAC.md').write_text(INFO)
    if NIE_GOTOWE:
        warn = 'NIE WYSYLAC DO PRODUKCJI - projekt w trakcie poprawek:\n' + ''.join(f'- {x}\n' for x in NIE_GOTOWE)
        draft = '*** DRAFT - DO NOT PRODUCE YET ***\n\n'
        for d in [p for p in OUT.glob('*/*') if p.is_dir()]:
            (d / 'UWAGA_NIE_WYSYLAC.txt').write_text(warn)
            zm = d / 'ZAMOWIENIE.md'
            zm.write_text('> **' + warn.splitlines()[0] + '**\n' + ''.join(f'> {l}\n' for l in warn.splitlines()[1:]) + '\n' + zm.read_text())
            an = d / 'ASSEMBLY_NOTES.txt'
            if an.exists():
                an.write_text(draft + an.read_text())
        print('UWAGA: paczki oznaczone jako NIE DO WYSYLANIA')
    for d in sorted(p for p in OUT.glob('*/*') if p.is_dir()):
        print(f'{d.relative_to(OUT)}: ' + ', '.join(sorted(p.name for p in d.iterdir())))


if __name__ == '__main__':
    gc.disable()                      # pcbnew + GC Pythona potrafi się wysypać przy zamykaniu
    main()
    sys.stdout.flush(); os._exit(0)
