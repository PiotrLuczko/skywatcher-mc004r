#!/usr/bin/env python3
"""Sprawdza projekt: ERC schematu, zgodność netlisty KiCada z definicją w Pythonie, istnienie footprintów
oraz tor enkoderów od złącza do nóżki PIC-a i wzmocnienie jego wzmacniaczy (zgodność z oryginałem i firmware,
niezależnie od definicji).

Użycie: python3 verify.py [<katalog_projektu> <nazwa> [moduł_definicji[:atrybut_listy]]]
Domyślnie: mc004r/smd_4layer mc004r_smd4 netlist_smd:PARTS4
"""
import importlib, os, re, subprocess, sys
from collections import Counter
from sexpr import parse, find, first
from kicadlibs import FPDIR

# Firmware dekoduje kwadraturę z par RB3+RB4 (silnik) i RB2+RB5 (oś); kolejność w parze = kierunek liczenia.
# Nóżka PIC-a -> pin złącza prześledzone na zdjęciach MC004 Rev F; schemat z forum ma tu błąd
# (../analysis/RAPORT_firmware_vs_schemat.md).
ORIGINAL_ENCODER_SOURCES = {'23': 'J12.3', '24': 'J11.4', '25': 'J11.3', '26': 'J12.4'}     # RB2, RB3, RB4, RB5
INVERTER_INPUTS = {'2': '1', '8': '9', '10': '11', '12': '13'}        # 74HC14: wyjście -> wejście
AMPLIFIER_INPUTS = {'1': ('3', '2'), '7': ('5', '6'), '8': ('10', '9'), '14': ('12', '13')}   # LM2902: wyjście -> (+, −)
ENCODER_SERIES_PARTS = ('R64', 'R65', 'R66', 'R67', 'L16', 'L17', 'L20', 'L21')
UPSTREAM_PINS = {
    **{('U8', output): ('U8', input_) for output, input_ in INVERTER_INPUTS.items()},
    **{('U7', output): ('U7', plus) for output, (plus, _) in AMPLIFIER_INPUTS.items()},
    **{(ref, '2'): (ref, '1') for ref in ENCODER_SERIES_PARTS},
}


def misrouted_encoder_lines(net_of):
    """Opisy linii enkoderów, które dochodzą do innej nóżki PIC-a niż w oryginale."""
    sources = {pin: encoder_source(net_of, pin) for pin in ORIGINAL_ENCODER_SOURCES}
    return [f'U5.{pin}: jest {sources[pin]}, w oryginale {original}'
            for pin, original in ORIGINAL_ENCODER_SOURCES.items() if sources[pin] != original]


def encoder_source(net_of, pic_pin):
    """Pin złącza czujnika, z którego pochodzi sygnał na nóżce PIC-a (śledzony wstecz przez układy)."""
    net = net_of[('U5', pic_pin)]
    for _ in range(len(UPSTREAM_PINS)):
        for (ref, pin), pin_net in net_of.items():
            if pin_net == net and ref in ('J11', 'J12'):
                return f'{ref}.{pin}'
        upstream = next((source for output, source in UPSTREAM_PINS.items() if net_of.get(output) == net), None)
        if upstream is None:
            break
        net = net_of[upstream]
    return f'przerwa na sieci {net}'


# Na oryginale każdy kanał LM2902 to wzmacniacz nieodwracający ×11: 10k z wyjścia na wejście (−) i 1k z wejścia (−)
# do masy (zdjęcia płytek MC004 Rev F). Schemat z forum ma 1k z wyjścia do masy, czyli wzmocnienie 1: sygnał czujnika
# musiałby być ok. 11 razy silniejszy, żeby przełączyć 74HC14.
ORIGINAL_ENCODER_GAIN = 11
OHM_MULTIPLIERS = {'R': 1, 'k': 1e3, 'M': 1e6}


def wrong_amplifier_gains(net_of, fitted_resistors):
    """Opisy kanałów LM2902 (U7), których wzmocnienie różni się od oryginału."""
    gains = {output: amplifier_gain(net_of, fitted_resistors, output, minus) for output, (_, minus) in AMPLIFIER_INPUTS.items()}
    return [f'U7.{output}: wzmocnienie {gain:g}, w oryginale {ORIGINAL_ENCODER_GAIN}'
            for output, gain in gains.items() if gain != ORIGINAL_ENCODER_GAIN]


def amplifier_gain(net_of, fitted_resistors, output, minus):
    """Wzmocnienie nieodwracające 1 + Rf/Rg; bez rezystora z wejścia (−) do masy wynosi 1."""
    output_net, minus_net = net_of[('U7', output)], net_of[('U7', minus)]
    feedback = resistance_between(net_of, fitted_resistors, output_net, minus_net)
    ground_leg = resistance_between(net_of, fitted_resistors, minus_net, 'GND')
    return 1 + feedback / ground_leg if ground_leg else 1


def resistance_between(net_of, fitted_resistors, net_a, net_b):
    """Rezystancja obsadzonych rezystorów połączonych równolegle między dwiema sieciami; 0, gdy żadnego nie ma."""
    conductance = sum(1 / ohms for ref, ohms in fitted_resistors.items()
                      if {net_of.get((ref, '1')), net_of.get((ref, '2'))} == {net_a, net_b})
    return 1 / conductance if conductance else 0


def parse_ohms(value):
    """Zapis z literą w miejscu przecinka: '4k7' -> 4700.0."""
    whole, unit, fraction = re.fullmatch(r'(\d+)([RkM])(\d*)', value).groups()
    return float(f'{whole}.{fraction or 0}') * OHM_MULTIPLIERS[unit]


def fitted_resistors_of(netlist):
    """Obsadzone rezystory z netlisty KiCada: oznaczenie -> omy (pola DNP pomijane)."""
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
    erc = [l for l in out.splitlines() if 'naruszeń' in l or 'violations' in l]
    subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', net, sch],
                   capture_output=True)
    t = parse(open(net).read())[0]
    got = {(first(nd, 'ref')[1], first(nd, 'pin')[1]): first(n, 'name')[1].lstrip('/')
           for n in find(first(t, 'nets'), 'net') for nd in find(n, 'node')}
    exp = {(p['ref'], pin): n for p in parts for pin, n in p['pins'].items() if n}
    bad = [(k, v, got.get(k)) for k, v in exp.items() if got.get(k) != v]
    single = [n for n, k in Counter(exp.values()).items() if k == 1]
    miss = sorted({p['fp'] for p in parts
                   if not any((d / ('%s.pretty/%s.kicad_mod' % tuple(p['fp'].split(':')))).exists()
                              for d in (FPDIR, __import__('pathlib').Path(__file__).parent / 'lib'))})
    print(f'{name}: ERC: {erc[0] if erc else "?"} | połączeń zgodnych {len(exp) - len(bad)}/{len(exp)} | '
          f'sieci 1-pinowe: {single or "brak"} | brakujące footprinty: {miss or "brak"}')
    for b in bad[:10]:
        print('  niezgodne:', b)
    misrouted = misrouted_encoder_lines(got)
    print(f'{name}: tor enkoderów złącze -> PIC: {"; ".join(misrouted) or "zgodny z oryginałem i firmware"}')
    wrong_gains = wrong_amplifier_gains(got, fitted_resistors_of(t))
    print(f'{name}: wzmocnienie torów enkoderów: {"; ".join(wrong_gains) or f"x{ORIGINAL_ENCODER_GAIN} jak w oryginale"}')
    return not bad and not miss and not misrouted and not wrong_gains


if __name__ == '__main__':
    d = sys.argv[1] if len(sys.argv) > 1 else 'mc004r/smd_4layer'
    name = sys.argv[2] if len(sys.argv) > 2 else 'mc004r_smd4'
    mod, _, attr = (sys.argv[3] if len(sys.argv) > 3 else 'netlist_smd:PARTS4').partition(':')
    parts = getattr(importlib.import_module(mod), attr or 'PARTS')
    sys.exit(0 if run(d, name, parts) else 1)
