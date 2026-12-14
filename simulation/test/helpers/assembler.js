/** A minimal PIC16 assembler (14-bit instructions, DS40001291H table 15-2), only for the core tests. */

const fileRegister = (opcode) => (address, destination = 'F') =>
  opcode | (destination === 'F' ? 0x80 : 0) | (address & 0x7f);
const bitOriented = (opcode) => (address, bit) => opcode | (bit << 7) | (address & 0x7f);
const literal = (opcode, mask) => (value) => opcode | (value & mask);

export const asm = {
  addwf: fileRegister(0x0700),
  andwf: fileRegister(0x0500),
  clrf: (address) => 0x0180 | (address & 0x7f),
  clrw: () => 0x0100,
  comf: fileRegister(0x0900),
  decf: fileRegister(0x0300),
  decfsz: fileRegister(0x0b00),
  incf: fileRegister(0x0a00),
  incfsz: fileRegister(0x0f00),
  iorwf: fileRegister(0x0400),
  movf: fileRegister(0x0800),
  movwf: (address) => 0x0080 | (address & 0x7f),
  nop: () => 0x0000,
  rlf: fileRegister(0x0d00),
  rrf: fileRegister(0x0c00),
  subwf: fileRegister(0x0200),
  swapf: fileRegister(0x0e00),
  xorwf: fileRegister(0x0600),
  bcf: bitOriented(0x1000),
  bsf: bitOriented(0x1400),
  btfsc: bitOriented(0x1800),
  btfss: bitOriented(0x1c00),
  addlw: literal(0x3e00, 0xff),
  andlw: literal(0x3900, 0xff),
  call: literal(0x2000, 0x7ff),
  goto: literal(0x2800, 0x7ff),
  iorlw: literal(0x3800, 0xff),
  movlw: literal(0x3000, 0xff),
  retfie: () => 0x0009,
  retlw: literal(0x3400, 0xff),
  return: () => 0x0008,
  sublw: literal(0x3c00, 0xff),
  xorlw: literal(0x3a00, 0xff),
};

/** Bank selection: BSF/BCF on bits RP0 and RP1 of STATUS. */
export function selectBank(bank) {
  const STATUS = 0x03;
  return [bank & 1 ? asm.bsf(STATUS, 5) : asm.bcf(STATUS, 5), bank & 2 ? asm.bsf(STATUS, 6) : asm.bcf(STATUS, 6)];
}
