#!/usr/bin/env python3
"""Assembles the annotated source MC004d_annotated.asm and compares the result with the original MC004d.hex, word by word.

The small assembler handles only what this source uses: EQU, ORG, __CONFIG, labels and 35 PIC16 instructions.
Usage: python3 check_asm.py [source.asm] [original.hex]
"""
import re
import sys
from pathlib import Path

from pic14dasm import load_words

HERE = Path(__file__).resolve().parent
DEFAULT_SOURCE = HERE / 'MC004d_annotated.asm'
DEFAULT_HEX = HERE.parent / 'forum-stargazerslounge-351363/attachments/MC004d.hex'

ERASED_WORD = 0x3FFF
PROGRAM_WORDS = 0x2000
CONFIG_ADDRESSES = (0x2007, 0x2008)
IGNORED_DIRECTIVES = {'LIST', 'ERRORLEVEL', 'END'}

CONTROL = {'NOP': 0x0000, 'RETURN': 0x0008, 'RETFIE': 0x0009, 'SLEEP': 0x0063, 'CLRWDT': 0x0064, 'CLRW': 0x0103}
FILE_ONLY = {'MOVWF': 0x0080, 'CLRF': 0x0180}
FILE_AND_DESTINATION = {'SUBWF': 0x0200, 'DECF': 0x0300, 'IORWF': 0x0400, 'ANDWF': 0x0500, 'XORWF': 0x0600, 'ADDWF': 0x0700,
                        'MOVF': 0x0800, 'COMF': 0x0900, 'INCF': 0x0A00, 'DECFSZ': 0x0B00, 'RRF': 0x0C00, 'RLF': 0x0D00,
                        'SWAPF': 0x0E00, 'INCFSZ': 0x0F00}
FILE_AND_BIT = {'BCF': 0x1000, 'BSF': 0x1400, 'BTFSC': 0x1800, 'BTFSS': 0x1C00}
JUMPS = {'CALL': 0x2000, 'GOTO': 0x2800}
LITERALS = {'MOVLW': 0x3000, 'RETLW': 0x3400, 'IORLW': 0x3800, 'ANDLW': 0x3900, 'XORLW': 0x3A00, 'SUBLW': 0x3C00, 'ADDLW': 0x3E00}


def assemble(source):
    """Word address -> value. The first pass collects the symbols, the second encodes the instructions."""
    statements, symbols = collect_statements(source)
    return {address: encode(mnemonic, [value_of(operand, symbols) for operand in operands])
            for address, mnemonic, operands in statements}


def collect_statements(source):
    statements, symbols, address = [], {}, 0
    for line in source.splitlines():
        text = line.split(';')[0].rstrip()
        if label := re.match(r'(\w+):$', text):
            symbols[label[1]] = address
        elif constant := re.match(r'(\w+)\s+EQU\s+(\S+)$', text):
            symbols[constant[1]] = parse_number(constant[2])
        elif text.strip():
            mnemonic, _, rest = text.strip().partition(' ')
            operands = [operand.strip() for operand in rest.split(',')] if rest.strip() else []
            if mnemonic == 'ORG':
                address = parse_number(operands[0])
            elif mnemonic == '__CONFIG':
                statements.append((parse_number(operands[0]), 'WORD', operands[1:]))
            elif mnemonic not in IGNORED_DIRECTIVES:
                statements.append((address, mnemonic, operands))
                address += 1
    return statements, symbols


def value_of(operand, symbols):
    return symbols[operand] if operand in symbols else parse_number(operand)


def parse_number(text):
    return ord(text[1]) if re.fullmatch(r"'.'", text) else int(text, 0)


def encode(mnemonic, values):
    if mnemonic == 'WORD':
        return values[0]
    if mnemonic in CONTROL:
        return CONTROL[mnemonic]
    if mnemonic in FILE_ONLY:
        return FILE_ONLY[mnemonic] | values[0] & 0x7F
    if mnemonic in FILE_AND_DESTINATION:
        return FILE_AND_DESTINATION[mnemonic] | values[1] << 7 | values[0] & 0x7F
    if mnemonic in FILE_AND_BIT:
        return FILE_AND_BIT[mnemonic] | values[1] << 7 | values[0] & 0x7F
    if mnemonic in JUMPS:
        return JUMPS[mnemonic] | values[0] & 0x7FF
    return LITERALS[mnemonic] | values[0] & 0xFF


def differences(assembled, original):
    addresses = [*range(PROGRAM_WORDS), *CONFIG_ADDRESSES]
    pairs = ((address, assembled.get(address, ERASED_WORD), original.get(address, ERASED_WORD)) for address in addresses)
    return [(address, ours, theirs) for address, ours, theirs in pairs if ours != theirs]


def main(source_path=DEFAULT_SOURCE, hex_path=DEFAULT_HEX):
    assembled = assemble(Path(source_path).read_text(encoding='utf-8'))
    mismatches = differences(assembled, load_words(hex_path))
    for address, ours, theirs in mismatches[:20]:
        print(f'0x{address:04X}: assembled 0x{ours:04X}, the original has 0x{theirs:04X}')
    print(f'{len(assembled)} words, differences: {len(mismatches)}')
    return 1 if mismatches else 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:]))
