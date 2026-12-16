#!/usr/bin/env python3
"""Generates the bridged solder jumper footprints of the MC004R library: python3 lib/gen_solder_jumpers.py

Each pair of pads is joined at the factory by a narrow copper strip (a net tie, so DRC accepts it) under an opening in the
solder mask. Cut the strip with a knife to open the pair; the pads then take a wire, or on the through-hole version a
2.54 mm goldpin header with a jumper. Odd pads are one side of each pair, even pads the other.
"""
from pathlib import Path

LIBRARY = Path(__file__).resolve().parent / 'MC004R.pretty'
COLUMN_PITCH = 2.54            # goldpin grid, also on the SMD version: room for a soldering iron and a wire
BRIDGE_WIDTH = 0.3             # narrow enough to cut with a knife
BRIDGE_OVERLAP = 0.15          # how far the strip reaches into each pad
SILK_LINE, COURTYARD_LINE, COURTYARD_MARGIN = 0.12, 0.05, 0.25
LABEL_HEIGHT = 0.8             # the board's min_text_height
# pad shape per kind: pair pitch (between the two pads of a pair), pad size, drill (None = SMD)
KINDS = {
    'THT': dict(pair_pitch=2.54, pad_width=1.7, pad_height=1.7, drill=1.0),
    'SMD': dict(pair_pitch=1.6, pad_width=1.2, pad_height=1.0, drill=None),
}
PIC_PIN_LABELS = ('RB2', 'RB3', 'RB4', 'RB5')        # under the even pads: the PIC pin each pair feeds
# over the odd pads: the encoder signal each pair carries at the factory, as wired on the original (encoder_path.py):
# AX = AXIS-IR, MO = MOTOR-IR, A/B = its pin 3/4
SENSOR_LABELS = ('AXA', 'MOB', 'MOA', 'AXB')
FOOTPRINTS = [
    # (name, pairs, kind, labels under the even pads, labels over the odd pads)
    ('SolderJumper_2x04_P2.54mm_Bridged_THT', 4, 'THT', PIC_PIN_LABELS, SENSOR_LABELS),
    ('SolderJumper_2x04_P2.54mm_Bridged_SMD', 4, 'SMD', PIC_PIN_LABELS, SENSOR_LABELS),
    ('SolderJumper_1x02_P2.54mm_Bridged_THT', 1, 'THT', (), ()),          # power section jumpers J13-J17
]


def main():
    for name, pairs, kind, pin_labels, sensor_labels in FOOTPRINTS:
        path = LIBRARY / f'{name}.kicad_mod'
        path.write_text(footprint_text(name, pairs, kind, pin_labels, sensor_labels))
        print('written', path.name)


def footprint_text(name, pairs, kind, pin_labels=(), sensor_labels=()):
    shape = KINDS[kind]
    columns = [(pair - (pairs - 1) / 2) * COLUMN_PITCH for pair in range(pairs)]
    odd_y, even_y = -shape['pair_pitch'] / 2, shape['pair_pitch'] / 2
    half_width = columns[-1] + shape['pad_width'] / 2 + 0.3
    half_height = even_y + shape['pad_height'] / 2 + 0.3
    label_y = half_height + 0.8
    bottom = label_y + 0.5 if pin_labels else half_height
    top = -(label_y + 0.5) if sensor_labels else -half_height
    lines = [
        f'(footprint "{name}"',
        '\t(version 20241229)',
        '\t(generator "mc004r")',
        '\t(layer "F.Cu")',
        f'\t(descr "{pairs} solder jumper pair(s), bridged at the factory by a {BRIDGE_WIDTH} mm copper strip (net tie); '
        f'cut the strip to open a pair ({kind})")',
        '\t(tags "net tie solder jumper bridged")',
        text_property('Reference', 'REF**', 0, top - 1.0, 'F.SilkS'),
        text_property('Value', name, 0, bottom + 1.2, 'F.Fab'),
        hidden_property('Datasheet'), hidden_property('Description'),
        '\t(attr through_hole exclude_from_pos_files exclude_from_bom)' if shape['drill']
        else '\t(attr smd exclude_from_pos_files exclude_from_bom allow_soldermask_bridges)',
        '\t(net_tie_pad_groups ' + ' '.join(f'"{2 * pair + 1}, {2 * pair + 2}"' for pair in range(pairs)) + ')',
    ]
    reach = shape['pair_pitch'] / 2 - shape['pad_height'] / 2 + BRIDGE_OVERLAP
    gap = shape['pair_pitch'] / 2 - shape['pad_height'] / 2
    for x in columns:
        lines.append(filled_polygon('F.Cu', x - BRIDGE_WIDTH / 2, -reach, x + BRIDGE_WIDTH / 2, reach))
        lines.append(filled_rectangle('F.Mask', x - BRIDGE_WIDTH, -gap, x + BRIDGE_WIDTH, gap))
    lines.append(outline('F.SilkS', -half_width, -half_height, half_width, half_height, SILK_LINE))
    lines.append(outline('F.CrtYd', -half_width - COURTYARD_MARGIN, top - COURTYARD_MARGIN,
                         half_width + COURTYARD_MARGIN, bottom + COURTYARD_MARGIN, COURTYARD_LINE))
    lines.append(user_text('${REFERENCE}', 0, 0, 'F.Fab', 0.6))
    lines += [user_text(label, x, -label_y, 'F.SilkS', LABEL_HEIGHT) for x, label in zip(columns, sensor_labels)]
    lines += [user_text(label, x, label_y, 'F.SilkS', LABEL_HEIGHT) for x, label in zip(columns, pin_labels)]
    for pair, x in enumerate(columns):
        lines.append(pad(str(2 * pair + 1), x, odd_y, shape))
        lines.append(pad(str(2 * pair + 2), x, even_y, shape))
    lines.append(')')
    return '\n'.join(lines) + '\n'


def pad(number, x, y, shape):
    size = f'(size {shape["pad_width"]} {shape["pad_height"]})'
    if shape['drill']:
        return f'\t(pad "{number}" thru_hole circle (at {x:g} {y:g}) {size} (drill {shape["drill"]}) (layers "*.Cu" "*.Mask"))'
    return f'\t(pad "{number}" smd roundrect (at {x:g} {y:g}) {size} (layers "F.Cu" "F.Mask") (roundrect_rratio 0.25))'


def text_property(field, value, x, y, layer):
    return (f'\t(property "{field}" "{value}" (at {x:g} {y:g} 0) (layer "{layer}") '
            '(effects (font (size 1 1) (thickness 0.15))))')


def hidden_property(field):
    return f'\t(property "{field}" "" (at 0 0 0) (layer "F.Fab") (hide yes) (effects (font (size 1.27 1.27) (thickness 0.15))))'


def user_text(text, x, y, layer, size):
    return (f'\t(fp_text user "{text}" (at {x:g} {y:g} 0) (layer "{layer}") '
            f'(effects (font (size {size} {size}) (thickness {size * 0.15:g}))))')


def filled_polygon(layer, x0, y0, x1, y1):
    return (f'\t(fp_poly (pts (xy {x0:g} {y0:g}) (xy {x1:g} {y0:g}) (xy {x1:g} {y1:g}) (xy {x0:g} {y1:g})) '
            f'(stroke (width 0) (type solid)) (fill yes) (layer "{layer}"))')


def filled_rectangle(layer, x0, y0, x1, y1):
    return f'\t(fp_rect (start {x0:g} {y0:g}) (end {x1:g} {y1:g}) (stroke (width 0) (type default)) (fill yes) (layer "{layer}"))'


def outline(layer, x0, y0, x1, y1, width):
    return f'\t(fp_rect (start {x0:g} {y0:g}) (end {x1:g} {y1:g}) (stroke (width {width}) (type default)) (fill no) (layer "{layer}"))'


if __name__ == '__main__':
    main()
