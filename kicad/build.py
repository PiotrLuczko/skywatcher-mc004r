#!/usr/bin/env python3
"""The whole process from the definition to the order files (4-layer SMD board, mc004r/smd_4layer/).

  python3 build.py            everything except routing: schematic, placement, tracks imported from the existing
                              .ses file, GND pours and vias, silkscreen, checks, order package
  python3 build.py route      as above, but with fresh routing by Freerouting (about 5-10 min; needed after
                              every change of connections, footprints or placement)
  python3 build.py check      checks only (ERC, netlist match, DRC with schematic parity, BOM)

Each step is a separate process (pcbnew in Python does not survive several board operations in one process).
Order: gen_sch -> verify -> board_smd -> route prep -> [route auto] -> route finish -> fix_silk -> DRC ->
bringup_map -> orders -> check_bom.
"""
import os, subprocess, sys
from pathlib import Path
import kicadlibs            # sets KICAD9_FOOTPRINT_DIR / KICAD9_SYMBOL_DIR for kicad-cli too

os.environ.setdefault('PYTHONHASHSEED', '2')     # deterministic set order for placement and the DSN export

HERE = Path(__file__).parent
PCB = HERE / 'mc004r' / 'smd_4layer' / 'mc004r_smd4.kicad_pcb'


def run(*cmd, quiet=('swig/python', 'Debug:')):
    print('>>>', ' '.join(str(c) for c in cmd), flush=True)
    r = subprocess.run([str(c) for c in cmd], cwd=HERE, capture_output=True, text=True)
    for line in (r.stdout + r.stderr).splitlines():
        if line.strip() and not any(q in line for q in quiet):
            print('   ', line)
    if r.returncode:
        raise SystemExit(f'FAILED at step: {cmd[1] if len(cmd) > 1 else cmd[0]}')


def check():
    run(sys.executable, 'verify.py')
    rpt = PCB.with_name('drc.rpt')
    run('kicad-cli', 'pcb', 'drc', '--severity-all', '--schematic-parity', '-o', rpt, PCB)
    kinds = {}
    for line in rpt.read_text().splitlines():
        if line.startswith('['):
            k = line[1:line.index(']')]; kinds[k] = kinds.get(k, 0) + 1
    other = {k: v for k, v in kinds.items() if k != 'net_conflict'}
    print(f'    DRC: {kinds or "0 violations"} (net_conflict = pins deliberately left unconnected, acceptable)')
    if other:
        raise SystemExit(f'DRC: to fix {other} (report: {rpt})')


def main(mode):
    if mode == 'check':
        check(); run(sys.executable, 'check_bom.py'); return
    run(sys.executable, 'gen_sch.py')
    run(sys.executable, 'board_smd.py')
    run(sys.executable, 'route.py', 'prep', PCB)
    if mode == 'route':
        run(sys.executable, 'route.py', 'auto', PCB, '80')
    elif not PCB.with_suffix('.ses').exists():
        raise SystemExit('no .ses file: run "python3 build.py route"')
    run(sys.executable, 'route.py', 'finish', PCB)
    run(sys.executable, 'fix_silk.py', PCB, '--min', '0.8')
    check()
    run(sys.executable, 'bringup_map.py')
    run(sys.executable, 'orders.py')
    run(sys.executable, 'check_bom.py')
    print('DONE')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '')
