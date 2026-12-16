#!/usr/bin/env python3
"""The whole process from the definition to the order files, for each board in variants.py.

  python3 build.py [smd4|tht|all] [route|check]   the board(s) to build (default: smd4, the 4-layer SMD board)

  python3 build.py            everything except routing: schematic, placement, tracks imported from the existing
                              .ses file, GND pours and vias, silkscreen, checks, order package
  python3 build.py route      as above, but with fresh routing by Freerouting (about 5-10 min; needed after
                              every change of connections, footprints or placement)
  python3 build.py check      checks only (ERC, netlist match, fallback labels on the silkscreen, DRC with schematic
                              parity, BOM)

Each step is a separate process (pcbnew in Python does not survive several board operations in one process).
Order: gen_sch -> board script (board_smd / board_tht) -> route prep -> [route auto] -> route finish -> fix_silk ->
checks (verify, fix_silk --check, DRC) -> bringup_map -> orders -> check_bom.
"""
import os, subprocess, sys
from pathlib import Path
import kicadlibs            # sets KICAD9_FOOTPRINT_DIR / KICAD9_SYMBOL_DIR for kicad-cli too
from variants import parse_build_args

os.environ.setdefault('PYTHONHASHSEED', '2')     # deterministic set order for placement and the DSN export

HERE = Path(__file__).parent


def run(*cmd, quiet=('swig/python', 'Debug:')):
    print('>>>', ' '.join(str(c) for c in cmd), flush=True)
    r = subprocess.run([str(c) for c in cmd], cwd=HERE, capture_output=True, text=True)
    for line in (r.stdout + r.stderr).splitlines():
        if line.strip() and not any(q in line for q in quiet):
            print('   ', line)
    if r.returncode:
        raise SystemExit(f'FAILED at step: {cmd[1] if len(cmd) > 1 else cmd[0]}')


def check(variant):
    run(sys.executable, 'verify.py', variant.key)
    run(sys.executable, 'fix_silk.py', variant.pcb, '--check')
    rpt = variant.pcb.with_name('drc.rpt')
    run('kicad-cli', 'pcb', 'drc', '--severity-all', '--schematic-parity', '-o', rpt, variant.pcb)
    kinds = {}
    for line in rpt.read_text().splitlines():
        if line.startswith('['):
            k = line[1:line.index(']')]; kinds[k] = kinds.get(k, 0) + 1
    other = {k: v for k, v in kinds.items() if k != 'net_conflict'}
    print(f'    DRC: {kinds or "0 violations"} (net_conflict = pins deliberately left unconnected, acceptable)')
    if other:
        raise SystemExit(f'DRC: to fix {other} (report: {rpt})')


def main(argv):
    variants, mode = parse_build_args(argv)
    for variant in variants:
        build(variant, mode)
    print('DONE')


def build(variant, mode):
    pcb = variant.pcb
    if mode == 'check':
        check(variant); run(sys.executable, 'check_bom.py', variant.key); return
    run(sys.executable, 'gen_sch.py', variant.key)
    run(sys.executable, variant.board_script)
    run(sys.executable, 'route.py', 'prep', pcb)
    if mode == 'route':
        run(sys.executable, 'route.py', 'auto', pcb, '80')
    elif not pcb.with_suffix('.ses').exists():
        raise SystemExit(f'no .ses file: run "python3 build.py {variant.key} route"')
    run(sys.executable, 'route.py', 'finish', pcb)
    run(sys.executable, 'fix_silk.py', pcb, '--min', '0.8')
    check(variant)
    run(sys.executable, 'bringup_map.py', variant.key)
    run(sys.executable, 'orders.py', variant.key)
    run(sys.executable, 'check_bom.py', variant.key)


if __name__ == '__main__':
    main(sys.argv[1:])
