"""The section power LEDs (D21-D24) name in their notes the jumpers and fuses that turn them off, and only those."""
import re
import unittest

from tests.helpers import BOARD_PART_LISTS, part

SECTION_LEDS = ('D21', 'D22', 'D23', 'D24')
SECTION_SUPPLIES = {'D12V', 'VCC'}      # the rails the power sections branch from
SWITCHES = {'Jumper:SolderJumper_2_Bridged', 'Device:Polyfuse', 'Device:Fuse'}     # cut or tripped = open
SERIES_POWER_PARTS = SWITCHES | {'Device:FerriteBead'}
# a note says "off = <condition>." and names the parts in it as "J15 cut" or "F8 tripped"
NAMED_SWITCH = re.compile(r'\b([JF]\d+) (?:cut|tripped)\b')


class SectionLedNoteTest(unittest.TestCase):
    def test_a_section_led_note_names_exactly_the_jumpers_and_fuses_that_turn_it_off(self):
        for board, parts in BOARD_PART_LISTS.items():
            for led in SECTION_LEDS:
                with self.subTest(board=board, led=led):
                    self.assertEqual(named_switches(part(parts, led)['note']), switches_that_turn_off(parts, led))


def named_switches(note):
    off_condition = note.split('off = ', 1)[1].split('.', 1)[0]
    return set(NAMED_SWITCH.findall(off_condition))


def switches_that_turn_off(parts, led):
    """The jumpers and fuses whose opening leaves the LED's net with no path to a supply."""
    watched = watched_net(parts, led)
    return {p['ref'] for p in parts if p['lib'] in SWITCHES and not reaches_supply(parts, watched, opened=p['ref'])}


def watched_net(parts, led):
    """The net a section LED shows: the far end of its series resistor."""
    anode = part(parts, led)['pins']['2']
    resistor = next(p for p in parts if p['lib'] == 'Device:R' and anode in p['pins'].values())
    return next(net for net in resistor['pins'].values() if net != anode)


def reaches_supply(parts, net, opened):
    """Whether the net connects to a supply through the series power parts, with the part `opened` open."""
    links = [set(p['pins'].values()) for p in parts if p['lib'] in SERIES_POWER_PARTS and p['ref'] != opened]
    reached, frontier = {net}, [net]
    while frontier:
        current = frontier.pop()
        for link in links:
            if current in link:
                new = link - reached
                reached |= new
                frontier.extend(new)
    return bool(reached & SECTION_SUPPLIES)


if __name__ == '__main__':
    unittest.main()
