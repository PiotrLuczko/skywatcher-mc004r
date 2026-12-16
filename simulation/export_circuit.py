#!/usr/bin/env python3
"""Writes the parts and connections of the MC004-R board from the KiCad file to JSON, from which the emulator builds the circuit.

It reads the board itself (.kicad_pcb), not the definition in kicad/netlist.py: the emulator is meant to check what goes to the factory.
Usage: python3 export_circuit.py <board>   (a key from kicad/variants.py, e.g. smd4; or: npm run circuit)
"""
import hashlib
import json
import sys
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'kicad'))
from variants import variant  # noqa: E402  (the kicad folder is not a package)


def part_record(footprint):
    nets_by_pin = {pad.GetNumber(): pad.GetNetname() for pad in footprint.Pads() if pad.GetNumber()}
    return {
        'ref': footprint.GetReference(),
        'value': footprint.GetValue(),
        'isFitted': not footprint.IsDNP(),
        'pins': {pin: net for pin, net in sorted(nets_by_pin.items(), key=lambda item: int(item[0])) if net},
    }


def main(board_key):
    board_path = variant(board_key).pcb
    circuit_path = HERE / 'circuit' / f'{board_key}.json'
    parts = [part_record(footprint) for footprint in pcbnew.LoadBoard(str(board_path)).GetFootprints()]
    circuit = {
        'boardFile': str(board_path.relative_to(HERE.parent)),
        'boardSha256': hashlib.sha256(board_path.read_bytes()).hexdigest(),
        'parts': sorted(parts, key=lambda part: part['ref']),
    }
    circuit_path.write_text(json.dumps(circuit, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'{circuit_path.relative_to(HERE)}: {len(parts)} parts')


if __name__ == '__main__':
    main(sys.argv[1])
