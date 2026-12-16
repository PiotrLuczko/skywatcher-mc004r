#!/usr/bin/env python3
"""Checks the design: schematic ERC, the KiCad netlist against the Python definition, that the footprints exist,
the factory state of the fallbacks (fallbacks.py) and the encoder path from the connector to the PIC pin plus the gain of its amplifiers (against the original and the firmware,
independently of the definition).

Usage: python3 verify.py [smd4|tht]   (a board key from variants.py; default smd4)
"""
import os, re, subprocess, sys
from pathlib import Path
from collections import Counter
from sexpr import parse, find, first
from kicadlibs import FPDIR
from repo_paths import make_paths_relative
from encoder_path import ORIGINAL_ENCODER_GAIN, misrouted_encoder_lines, parse_ohms, wrong_amplifier_gains
from fallbacks import factory_state_errors


def fitted_resistors_of(netlist):
    """Fitted resistors from the KiCad netlist: reference -> ohms (DNP pads skipped)."""
    resistors = {}
    for comp in find(first(netlist, 'components'), 'comp'):
        ref, value = first(comp, 'ref')[1], first(comp, 'value')[1]
        is_unfitted = any(first(prop, 'name')[1] == 'dnp' for prop in find(comp, 'property'))
        if re.fullmatch(r'R\d+', ref) and not is_unfitted:
            resistors[ref] = parse_ohms(value)
    return resistors


def run(d, name, parts):
    sch, net = f'{d}/{name}.kicad_sch', f'{d}/{name}.net'
    out = subprocess.run(['kicad-cli', 'sch', 'erc', '--severity-all', '-o', f'{d}/erc.rpt', sch],
                         capture_output=True, text=True).stdout
    erc = [l for l in out.splitlines() if 'violations' in l]
    subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', net, sch],
                   capture_output=True)
    make_paths_relative(net)
    t = parse(open(net).read())[0]
    got = {(first(nd, 'ref')[1], first(nd, 'pin')[1]): first(n, 'name')[1].lstrip('/')
           for n in find(first(t, 'nets'), 'net') for nd in find(n, 'node')}
    exp = {(p['ref'], pin): n for p in parts for pin, n in p['pins'].items() if n}
    bad = [(k, v, got.get(k)) for k, v in exp.items() if got.get(k) != v]
    single = [n for n, k in Counter(exp.values()).items() if k == 1]
    miss = sorted({p['fp'] for p in parts
                   if not any((d / ('%s.pretty/%s.kicad_mod' % tuple(p['fp'].split(':')))).exists()
                              for d in (FPDIR, __import__('pathlib').Path(__file__).parent / 'lib'))})
    print(f'{name}: ERC: {erc[0] if erc else "?"} | matching connections {len(exp) - len(bad)}/{len(exp)} | '
          f'1-pin nets: {single or "none"} | missing footprints: {miss or "none"}')
    for b in bad[:10]:
        print('  mismatched:', b)
    misrouted = misrouted_encoder_lines(got)
    print(f'{name}: encoder path connector -> PIC: {"; ".join(misrouted) or "matches the original and the firmware"}')
    wrong_gains = wrong_amplifier_gains(got, fitted_resistors_of(t))
    print(f'{name}: encoder path gain: {"; ".join(wrong_gains) or f"x{ORIGINAL_ENCODER_GAIN} as on the original"}')
    fallback_errors = factory_state_errors(parts)
    print(f'{name}: fallbacks: {"; ".join(fallback_errors) or "factory state as designed"}')
    return not bad and not miss and not misrouted and not wrong_gains and not fallback_errors


if __name__ == '__main__':
    from variants import DEFAULT_KEY, variant
    board = variant(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_KEY)
    sys.exit(0 if run(board.directory.relative_to(Path(__file__).resolve().parent), board.project, board.parts()) else 1)
