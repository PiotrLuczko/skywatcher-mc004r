"""Fallbacks: places where a guess in the design can be corrected on the board, without ordering a new one.

Each is set at the factory to what the design takes as right (README.md, "Fallbacks"):
- JP4, encoder line selector: four bridges from the 74HC14 outputs to the PIC series resistors (connections read from photos
  and the firmware; cut a bridge and wire the pads in another order if they turn out wrong),
- JP5 + D3, transmit path: bridged 1-2 = the new path through Q1; cut it and solder 2-3 = the original path through diode D3,
- JP6, receive bypass: open = through R50 100 kΩ; soldered = straight, as on the original,
- R89 + TP17: RA5, which the firmware drives but the forum schematic leaves unconnected, brought out to a pad.
"""
import math
from typing import NamedTuple

import part_numbers

ENCODER_PINS = ('RB2', 'RB3', 'RB4', 'RB5')
ENCODER_SELECTOR_PINS = {str(2 * pair + side): (f'ENC_{pin}' if side == 1 else f'ENC_SEL_{pin}')
                         for pair, pin in enumerate(ENCODER_PINS) for side in (1, 2)}

# reference -> (symbol, pins) at the factory
FACTORY_STATE = {
    'JP4': ('MC004R:SolderJumper_4x2_Bridged', ENCODER_SELECTOR_PINS),
    'JP5': ('Jumper:SolderJumper_3_Bridged12', {'1': 'TX_Q1', '2': 'TXRX_BUS', '3': 'TX_D3'}),
    'JP6': ('Jumper:SolderJumper_2_Open', {'1': 'TXRX_BUS', '2': 'RX_PIC'}),
    'D3': ('Device:D', {'1': 'TX_PIC', '2': 'TX_D3'}),
    'R89': ('Device:R', {'1': 'RA5_PIN', '2': 'RA5_PAD'}),
    'TP17': ('Connector:TestPoint', {'1': 'RA5_PAD'}),
}
MUST_BE_FITTED = ('D3', 'R89')


def factory_state_errors(parts, unfitted=part_numbers.DNP):
    """Descriptions of the fallback parts that differ from their factory state; empty when all are as designed.
    unfitted: references left unpopulated (part_numbers.DNP)."""
    by_ref = {p['ref']: p for p in parts}
    errors = []
    for ref, (symbol, pins) in FACTORY_STATE.items():
        if ref not in by_ref:
            errors.append(f'{ref}: missing')
            continue
        found = by_ref[ref]
        if found['lib'] != symbol:
            errors.append(f'{ref}: symbol {found["lib"]}, at the factory {symbol}')
        if found['pins'] != pins:
            errors.append(f'{ref}: pins {found["pins"]}, at the factory {pins}')
    errors += [f'{ref}: marked DNP, must be fitted' for ref in MUST_BE_FITTED if ref in unfitted]
    return errors


# silkscreen labels next to the fallbacks; fix_silk never hides them (the bring-up map gives each label with its position)
LABELS = {'JP4': 'ENC SEL', 'JP5': 'TX SEL', 'JP6': 'RX BYP', 'TP17': 'RA5'}
# fix_silk may move a fallback label up to 6 mm from its place under the part; further away it could name another part
LABEL_REACH = 8.0


class SilkText(NamedTuple):
    text: str
    side: str           # 'F' or 'B'
    x: float            # centre, mm
    y: float


class PartBox(NamedTuple):
    side: str
    x0: float           # courtyard, mm
    y0: float
    x1: float
    y1: float


def misplaced_labels(silk_texts: list[SilkText], part_boxes: dict[str, PartBox]) -> list[str]:
    """The fallback labels that are not on the silkscreen within LABEL_REACH of their part, on its side of the board."""
    return [f'{ref} label "{label}"' for ref, label in LABELS.items()
            if not any(text.text == label and is_next_to(text, part_boxes[ref]) for text in silk_texts)]


def is_next_to(text: SilkText, box: PartBox) -> bool:
    outside_x = max(box.x0 - text.x, 0.0, text.x - box.x1)
    outside_y = max(box.y0 - text.y, 0.0, text.y - box.y1)
    return text.side == box.side and math.hypot(outside_x, outside_y) <= LABEL_REACH
