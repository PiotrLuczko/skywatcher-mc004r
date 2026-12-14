#!/usr/bin/env python3
"""A simple PIC16 disassembler (midrange, 14-bit) for the PIC16F886, with bank tracking (RP0/RP1).

Usage: pic14dasm.py file.hex > output.asm
Bank tracking is linear (it does not follow jumps), so SFR names after jump labels
may be in the wrong bank - they are marked with '?' when the bank is uncertain.
"""
import sys

# PIC16F886 special function registers (DS41291, Tables 2-1 .. 2-4: data memory map)
SFR = {
    0x00: 'INDF', 0x01: 'TMR0', 0x02: 'PCL', 0x03: 'STATUS', 0x04: 'FSR', 0x05: 'PORTA',
    0x06: 'PORTB', 0x07: 'PORTC', 0x09: 'PORTE', 0x0A: 'PCLATH', 0x0B: 'INTCON', 0x0C: 'PIR1',
    0x0D: 'PIR2', 0x0E: 'TMR1L', 0x0F: 'TMR1H', 0x10: 'T1CON', 0x11: 'TMR2', 0x12: 'T2CON',
    0x13: 'SSPBUF', 0x14: 'SSPCON', 0x15: 'CCPR1L', 0x16: 'CCPR1H', 0x17: 'CCP1CON',
    0x18: 'RCSTA', 0x19: 'TXREG', 0x1A: 'RCREG', 0x1B: 'CCPR2L', 0x1C: 'CCPR2H',
    0x1D: 'CCP2CON', 0x1E: 'ADRESH', 0x1F: 'ADCON0',
    0x81: 'OPTION_REG', 0x85: 'TRISA', 0x86: 'TRISB', 0x87: 'TRISC', 0x89: 'TRISE',
    0x8C: 'PIE1', 0x8D: 'PIE2', 0x8E: 'PCON', 0x8F: 'OSCCON', 0x90: 'OSCTUNE', 0x91: 'SSPCON2',
    0x92: 'PR2', 0x93: 'SSPADD', 0x94: 'SSPSTAT', 0x95: 'WPUB', 0x96: 'IOCB', 0x97: 'VRCON',
    0x98: 'TXSTA', 0x99: 'SPBRG', 0x9A: 'SPBRGH', 0x9B: 'PWM1CON', 0x9C: 'ECCPAS',
    0x9D: 'PSTRCON', 0x9E: 'ADRESL', 0x9F: 'ADCON1',
    0x105: 'WDTCON', 0x107: 'CM1CON0', 0x108: 'CM2CON0', 0x109: 'CM2CON1', 0x10C: 'EEDAT',
    0x10D: 'EEADR', 0x10E: 'EEDATH', 0x10F: 'EEADRH',
    0x185: 'SRCON', 0x187: 'BAUDCTL', 0x188: 'ANSEL', 0x189: 'ANSELH', 0x18C: 'EECON1',
    0x18D: 'EECON2',
}
# Registers visible in all banks
COMMON = {0x00, 0x02, 0x03, 0x04, 0x0A, 0x0B}


def load_words(fn):
    """All words from the HEX file (word address -> value), including the configuration and EEPROM."""
    mem, base = {}, 0
    for line in open(fn):
        line = line.strip()
        if not line.startswith(':'):
            continue
        b = bytes.fromhex(line[1:])
        n, addr, typ, data = b[0], (b[1] << 8) | b[2], b[3], b[4:4 + b[0]]
        if typ == 4:
            base = ((data[0] << 8) | data[1]) << 16
        elif typ == 0:
            for i, x in enumerate(data):
                mem[base + addr + i] = x
    return {a // 2: (mem[a] | (mem.get(a + 1, 0x3F) << 8)) & 0x3FFF for a in mem if a % 2 == 0}


def load_hex(fn):
    """Program memory only."""
    return {a: word for a, word in load_words(fn).items() if a < 0x2000}


def fname(f, bank):
    if f in COMMON:
        return SFR[f]
    if bank is None:
        return f'0x{f:02X}?'
    full = bank * 0x80 + f
    if full in SFR:
        return SFR[full]
    return f'0x{full:03X}'


def disasm(w, bank):
    f, d, b = w & 0x7F, (w >> 7) & 1, (w >> 7) & 7
    k8, k11 = w & 0xFF, w & 0x7FF
    dst = ',F' if d else ',W'
    top6, top4, top3 = w >> 8, w >> 10, w >> 11
    if w == 0x0008: return 'RETURN', None
    if w == 0x0009: return 'RETFIE', None
    if w == 0x0063: return 'SLEEP', None
    if w == 0x0064: return 'CLRWDT', None
    if w & 0x3F9F == 0x0000: return 'NOP', None
    if w & 0x3F80 == 0x0080: return f'MOVWF {fname(f, bank)}', ('wr', f)
    if w & 0x3F80 == 0x0100: return 'CLRW', None
    if w & 0x3F80 == 0x0180: return f'CLRF {fname(f, bank)}', ('wr', f)
    ops6 = {0x02: 'SUBWF', 0x03: 'DECF', 0x04: 'IORWF', 0x05: 'ANDWF', 0x06: 'XORWF', 0x07: 'ADDWF',
            0x08: 'MOVF', 0x09: 'COMF', 0x0A: 'INCF', 0x0B: 'DECFSZ', 0x0C: 'RRF', 0x0D: 'RLF',
            0x0E: 'SWAPF', 0x0F: 'INCFSZ'}
    if top6 in ops6:
        return f'{ops6[top6]} {fname(f, bank)}{dst}', ('rd', f)
    bops = {0x4: 'BCF', 0x5: 'BSF', 0x6: 'BTFSC', 0x7: 'BTFSS'}
    if top4 in bops:
        return f'{bops[top4]} {fname(f, bank)},{b}', (bops[top4], f, b)
    if top3 == 0x4: return f'CALL 0x{k11:03X}', ('call', k11)
    if top3 == 0x5: return f'GOTO 0x{k11:03X}', ('goto', k11)
    lits = {0x30: 'MOVLW', 0x31: 'MOVLW', 0x32: 'MOVLW', 0x33: 'MOVLW', 0x34: 'RETLW', 0x35: 'RETLW',
            0x36: 'RETLW', 0x37: 'RETLW', 0x38: 'IORLW', 0x39: 'ANDLW', 0x3A: 'XORLW', 0x3C: 'SUBLW',
            0x3D: 'SUBLW', 0x3E: 'ADDLW', 0x3F: 'ADDLW'}
    if top6 in lits:
        return f'{lits[top6]} 0x{k8:02X}', (lits[top6], k8)
    return f'DW 0x{w:04X}', None


def run(words):
    bank = 0
    out = []
    for a in range(0, 0x2000):
        if a not in words:
            continue
        w = words[a]
        txt, info = disasm(w, bank)
        out.append((a, w, txt, info, bank))
        # tracking RP0 (bit 5) / RP1 (bit 6) of the STATUS register
        if info and info[0] in ('BSF', 'BCF') and info[1] == 0x03 and info[2] in (5, 6) and bank is not None:
            bit = 1 if info[2] == 5 else 2
            bank = (bank | bit) if info[0] == 'BSF' else (bank & ~bit)
        elif info and info[0] in ('goto',) or txt in ('RETURN', 'RETFIE') or txt.startswith('RETLW'):
            bank = 0  # after an unconditional jump assume bank 0 (heuristic)
    return out


if __name__ == '__main__':
    words = load_hex(sys.argv[1])
    for a, w, txt, info, bank in run(words):
        if w == 0x3FFF:
            continue
        print(f'{a:04X}  {w:04X}  [b{bank}]  {txt}')
