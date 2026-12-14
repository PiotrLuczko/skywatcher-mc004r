#!/usr/bin/env python3
"""Checks the design: schematic ERC, the KiCad netlist against the Python definition, that the footprints exist,
and the encoder path from the connector to the PIC pin plus the gain of its amplifiers (against the original and the firmware,
independently of the definition).

Usage: python3 verify.py [<project_dir> <name> [definition_module[:list_attribute]]]
Default: mc004r/smd_4layer mc004r_smd4 netlist_smd:PARTS4
"""
import importlib, os, re, subprocess, sys
from collections import Counter
from sexpr import parse, find, first
from kicadlibs import FPDIR
from repo_paths import make_paths_relative

# The firmware decodes quadrature from the pairs RB3+RB4 (motor) and RB2+RB5 (axis); the order within a pair = counting direction.
# PIC pin -> connector pin traced on photos of MC004 Rev F; the forum schematic is wrong here
# (../analysis/FIRMWARE_VS_SCHEMATIC.md).
ORIGINAL_ENCODER_SOURCES = {'23': 'J12.3', '24': 'J11.4', '25': 'J11.3', '26': 'J12.4'}     # RB2, RB3, RB4, RB5
INVERTER_INPUTS = {'2': '1', '8': '9', '10': '11', '12': '13'}        # 74HC14: output -> input
AMPLIFIER_INPUTS = {'1': ('3', '2'), '7': ('5', '6'), '8': ('10', '9'), '14': ('12', '13')}   # LM2902: output -> (+, −)
ENCODER_SERIES_PARTS = ('R64', 'R65', 'R66', 'R67', 'L16', 'L17', 'L20', 'L21')
UPSTREAM_PINS = {
    **{('U8', output): ('U8', input_) for output, input_ in INVERTER_INPUTS.items()},
    **{('U7', output): ('U7', plus) for output, (plus, _) in AMPLIFIER_INPUTS.items()},
    **{(ref, '2'): (ref, '1') for ref in ENCODER_SERIES_PARTS},
}


def misrouted_encoder_lines(net_of):
    """Descriptions of the encoder lines that reach a different PIC pin than on the original."""
    sources = {pin: encoder_source(net_of, pin) for pin in ORIGINAL_ENCODER_SOURCES}
    return [f'U5.{pin}: is {sources[pin]}, on the original {original}'
            for pin, original in ORIGINAL_ENCODER_SOURCES.items() if sources[pin] != original]


def encoder_source(net_of, pic_pin):
    """The sensor connector pin a signal on a PIC pin comes from (traced back through the chips)."""
    net = net_of[('U5', pic_pin)]
    for _ in range(len(UPSTREAM_PINS)):
        for (ref, pin), pin_net in net_of.items():
            if pin_net == net and ref in ('J11', 'J12'):
                return f'{ref}.{pin}'
        upstream = next((source for output, source in UPSTREAM_PINS.items() if net_of.get(output) == net), None)
        if upstream is None:
            break
        net = net_of[upstream]
    return f'break in net {net}'


# On the original every LM2902 channel is a ×11 non-inverting amplifier: 10k from the output to the (−) input and 1k from the (−) input
# to ground (photos of MC004 Rev F boards). The forum schematic has 1k from the output to ground, i.e. a gain of 1: the sensor signal
# would have to be about 11 times stronger to switch the 74HC14.
ORIGINAL_ENCODER_GAIN = 11
OHM_MULTIPLIERS = {'R': 1, 'k': 1e3, 'M': 1e6}


def wrong_amplifier_gains(net_of, fitted_resistors):
    """Descriptions of the LM2902 (U7) channels whose gain differs from the original."""
    gains = {output: amplifier_gain(net_of, fitted_resistors, output, minus) for output, (_, minus) in AMPLIFIER_INPUTS.items()}
    return [f'U7.{output}: gain {gain:g}, on the original {ORIGINAL_ENCODER_GAIN}'
            for output, gain in gains.items() if gain != ORIGINAL_ENCODER_GAIN]


def amplifier_gain(net_of, fitted_resistors, output, minus):
    """Non-inverting gain 1 + Rf/Rg; without a resistor from the (−) input to ground it is 1."""
    output_net, minus_net = net_of[('U7', output)], net_of[('U7', minus)]
    feedback = resistance_between(net_of, fitted_resistors, output_net, minus_net)
    ground_leg = resistance_between(net_of, fitted_resistors, minus_net, 'GND')
    return 1 + feedback / ground_leg if ground_leg else 1


def resistance_between(net_of, fitted_resistors, net_a, net_b):
    """Resistance of the fitted resistors connected in parallel between two nets; 0 when there are none."""
    conductance = sum(1 / ohms for ref, ohms in fitted_resistors.items()
                      if {net_of.get((ref, '1')), net_of.get((ref, '2'))} == {net_a, net_b})
    return 1 / conductance if conductance else 0


def parse_ohms(value):
    """A value written with a letter in place of the decimal point: '4k7' -> 4700.0."""
    whole, unit, fraction = re.fullmatch(r'(\d+)([RkM])(\d*)', value).groups()
    return float(f'{whole}.{fraction or 0}') * OHM_MULTIPLIERS[unit]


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
    return not bad and not miss and not misrouted and not wrong_gains


if __name__ == '__main__':
    d = sys.argv[1] if len(sys.argv) > 1 else 'mc004r/smd_4layer'
    name = sys.argv[2] if len(sys.argv) > 2 else 'mc004r_smd4'
    mod, _, attr = (sys.argv[3] if len(sys.argv) > 3 else 'netlist_smd:PARTS4').partition(':')
    parts = getattr(importlib.import_module(mod), attr or 'PARTS')
    sys.exit(0 if run(d, name, parts) else 1)
