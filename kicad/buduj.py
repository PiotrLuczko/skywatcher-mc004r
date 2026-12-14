#!/usr/bin/env python3
"""Cały proces od definicji do plików zamówienia (płytka SMD 4 warstwy, mc004r/smd_4layer/).

  python3 buduj.py            wszystko oprócz trasowania: schemat, rozmieszczenie, import ścieżek z istniejącego
                              pliku .ses, wylewki i przelotki GND, opisy, kontrole, paczka zamówienia
  python3 buduj.py trasuj     jak wyżej, ale ze świeżym trasowaniem Freeroutingiem (ok. 5-10 min; potrzebne po
                              każdej zmianie połączeń, obudów lub rozmieszczenia)
  python3 buduj.py kontrola   tylko kontrole (ERC, zgodność netlisty, DRC ze zgodnością schemat-płytka, BOM)

Każdy krok to osobny proces (pcbnew w Pythonie nie znosi kilku operacji na płytce w jednym procesie).
Kolejność: gen_sch -> verify -> board_smd -> route prep -> [route auto] -> route finish -> fix_silk -> DRC ->
mapa -> zamowienia -> check_bom.
"""
import os, subprocess, sys
from pathlib import Path
import kicadlibs            # ustawia KICAD9_FOOTPRINT_DIR / KICAD9_SYMBOL_DIR także dla kicad-cli

os.environ.setdefault('PYTHONHASHSEED', '2')     # deterministyczny porządek zbiorów przy układaniu i eksporcie DSN

HERE = Path(__file__).parent
PCB = HERE / 'mc004r' / 'smd_4layer' / 'mc004r_smd4.kicad_pcb'


def run(*cmd, quiet=('swig/python', 'Debug:')):
    print('>>>', ' '.join(str(c) for c in cmd), flush=True)
    r = subprocess.run([str(c) for c in cmd], cwd=HERE, capture_output=True, text=True)
    for line in (r.stdout + r.stderr).splitlines():
        if line.strip() and not any(q in line for q in quiet):
            print('   ', line)
    if r.returncode:
        raise SystemExit(f'BŁĄD w kroku: {cmd[1] if len(cmd) > 1 else cmd[0]}')


def kontrola():
    run(sys.executable, 'verify.py')
    rpt = PCB.with_name('drc.rpt')
    run('kicad-cli', 'pcb', 'drc', '--severity-all', '--schematic-parity', '-o', rpt, PCB)
    kinds = {}
    for line in rpt.read_text().splitlines():
        if line.startswith('['):
            k = line[1:line.index(']')]; kinds[k] = kinds.get(k, 0) + 1
    other = {k: v for k, v in kinds.items() if k != 'net_conflict'}
    print(f'    DRC: {kinds or "0 naruszeń"} (net_conflict = nóżki celowo niepodłączone, dopuszczalne)')
    if other:
        raise SystemExit(f'DRC: do poprawy {other} (raport: {rpt})')


def main(mode):
    if mode == 'kontrola':
        kontrola(); run(sys.executable, 'check_bom.py'); return
    run(sys.executable, 'gen_sch.py')
    run(sys.executable, 'board_smd.py')
    run(sys.executable, 'route.py', 'prep', PCB)
    if mode == 'trasuj':
        run(sys.executable, 'route.py', 'auto', PCB, '80')
    elif not PCB.with_suffix('.ses').exists():
        raise SystemExit('brak pliku .ses: uruchom "python3 buduj.py trasuj"')
    run(sys.executable, 'route.py', 'finish', PCB)
    run(sys.executable, 'fix_silk.py', PCB, '--min', '0.8')
    kontrola()
    run(sys.executable, 'mapa.py')
    run(sys.executable, 'zamowienia.py')
    run(sys.executable, 'check_bom.py')
    print('GOTOWE')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '')
