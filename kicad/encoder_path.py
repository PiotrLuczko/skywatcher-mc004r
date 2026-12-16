"""The encoder path from the sensor connectors to the PIC pins and the gain of its amplifiers, checked against the original
board and the firmware, independently of the definition in netlist.py. Pure functions over a net map
{(reference, pin): net}, so they run without KiCad (verify.py, tests).
"""
import re

# The firmware decodes quadrature from the pairs RB3+RB4 (motor) and RB2+RB5 (axis); the order within a pair = counting direction.
# PIC pin -> connector pin traced on photos of MC004 Rev F; the forum schematic is wrong here
# (../analysis/FIRMWARE_VS_SCHEMATIC.md).
ORIGINAL_ENCODER_SOURCES = {'23': 'J12.3', '24': 'J11.4', '25': 'J11.3', '26': 'J12.4'}     # RB2, RB3, RB4, RB5
INVERTER_INPUTS = {'2': '1', '8': '9', '10': '11', '12': '13'}        # 74HC14: output -> input
AMPLIFIER_INPUTS = {'1': ('3', '2'), '7': ('5', '6'), '8': ('10', '9'), '14': ('12', '13')}   # LM2902: output -> (+, −)
ENCODER_SERIES_PARTS = ('R64', 'R65', 'R66', 'R67', 'L16', 'L17', 'L20', 'L21')
# JP4 (encoder line selector): each pair is bridged at the factory, U8 side on the odd pin, PIC side on the even one
ENCODER_SELECTOR_BRIDGES = {('JP4', str(2 * pair + 2)): ('JP4', str(2 * pair + 1)) for pair in range(4)}
UPSTREAM_PINS = {
    **{('U8', output): ('U8', input_) for output, input_ in INVERTER_INPUTS.items()},
    **{('U7', output): ('U7', plus) for output, (plus, _) in AMPLIFIER_INPUTS.items()},
    **{(ref, '2'): (ref, '1') for ref in ENCODER_SERIES_PARTS},
    **ENCODER_SELECTOR_BRIDGES,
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
