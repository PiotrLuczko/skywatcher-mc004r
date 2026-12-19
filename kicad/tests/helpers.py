"""Shared helpers for the tests of the board definition."""
import copy
import importlib.util

import netlist_smd
import netlist_tht

# the two parts lists made from netlist.py: through-hole footprints and the 4-layer SMD board
BOARD_PART_LISTS = {'tht': netlist_tht.PARTS_THT, 'smd4': netlist_smd.PARTS4}
# the board generator and the scripts that read the boards need KiCad's Python module; CI runs without it
HAS_KICAD = importlib.util.find_spec('pcbnew') is not None


def part(parts, ref):
    return next(p for p in parts if p['ref'] == ref)


def net_map(parts):
    """(reference, pin) -> net, like the netlist KiCad exports from the schematic."""
    return {(p['ref'], pin): net for p in parts for pin, net in p['pins'].items() if net}


def with_changed_part(parts, ref, **fields):
    """A copy of the parts list in which one part has other field values."""
    changed = copy.deepcopy(parts)
    part(changed, ref).update(fields)
    return changed
