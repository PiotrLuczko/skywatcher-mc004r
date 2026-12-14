#!/usr/bin/env python3
"""Writes the parts and connections of the MC004-R board from the KiCad file to JSON, from which the emulator builds the circuit.

It reads the board itself (.kicad_pcb), not the definition in kicad/netlist.py: the emulator is meant to check what goes to the factory.
Usage: python3 export_circuit.py   (or: npm run circuit)
"""
import hashlib
import json
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
BOARD_PATH = HERE.parent / 'kicad/mc004r/smd_4layer/mc004r_smd4.kicad_pcb'
CIRCUIT_PATH = HERE / 'circuit/mc004r.json'


def part_record(footprint):
    nets_by_pin = {pad.GetNumber(): pad.GetNetname() for pad in footprint.Pads() if pad.GetNumber()}
    return {
        'ref': footprint.GetReference(),
        'value': footprint.GetValue(),
        'isFitted': not footprint.IsDNP(),
        'pins': {pin: net for pin, net in sorted(nets_by_pin.items(), key=lambda item: int(item[0])) if net},
    }


def main():
    parts = [part_record(footprint) for footprint in pcbnew.LoadBoard(str(BOARD_PATH)).GetFootprints()]
    circuit = {
        'boardFile': str(BOARD_PATH.relative_to(HERE.parent)),
        'boardSha256': hashlib.sha256(BOARD_PATH.read_bytes()).hexdigest(),
        'parts': sorted(parts, key=lambda part: part['ref']),
    }
    CIRCUIT_PATH.write_text(json.dumps(circuit, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'{CIRCUIT_PATH.relative_to(HERE)}: {len(parts)} parts')


if __name__ == '__main__':
    main()
