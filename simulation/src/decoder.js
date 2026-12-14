/** PIC16 instruction decoder (14 bits, DS40001291H table 15-2): program word -> operation and arguments. */

export const Operation = Object.freeze({
  NOP: 0, MOVWF: 1, CLRW: 2, CLRF: 3, SUBWF: 4, DECF: 5, IORWF: 6, ANDWF: 7, XORWF: 8, ADDWF: 9, MOVF: 10, COMF: 11,
  INCF: 12, DECFSZ: 13, RRF: 14, RLF: 15, SWAPF: 16, INCFSZ: 17, BCF: 18, BSF: 19, BTFSC: 20, BTFSS: 21, CALL: 22,
  GOTO: 23, MOVLW: 24, RETLW: 25, IORLW: 26, ANDLW: 27, XORLW: 28, SUBLW: 29, ADDLW: 30, RETURN: 31, RETFIE: 32,
  UNSUPPORTED: 33,
});

const BYTE_OPERATIONS = [
  null, null, Operation.SUBWF, Operation.DECF, Operation.IORWF, Operation.ANDWF, Operation.XORWF, Operation.ADDWF,
  Operation.MOVF, Operation.COMF, Operation.INCF, Operation.DECFSZ, Operation.RRF, Operation.RLF, Operation.SWAPF,
  Operation.INCFSZ,
];
const BIT_OPERATIONS = [Operation.BCF, Operation.BSF, Operation.BTFSC, Operation.BTFSS];

const CLRWDT_WORD = 0x0064;
const RETURN_WORD = 0x0008;
const RETFIE_WORD = 0x0009;

/** Instructions of the whole memory unpacked into typed arrays, so that the execution loop does not decode them every time. */
export function decodeProgram(program) {
  const decoded = {
    operation: new Uint8Array(program.length),
    file: new Uint8Array(program.length),
    toFile: new Uint8Array(program.length),
    literal: new Uint16Array(program.length),
  };
  program.forEach((word, address) => {
    const { operation, file = 0, toFile = 0, literal = 0 } = decodeWord(word);
    decoded.operation[address] = operation;
    decoded.file[address] = file;
    decoded.toFile[address] = toFile;
    decoded.literal[address] = literal;
  });
  return decoded;
}

function decodeWord(word) {
  switch (word >> 12) {
    case 0: return decodeByteOriented(word);
    case 1: return { operation: BIT_OPERATIONS[(word >> 10) & 3], file: word & 0x7f, literal: 1 << ((word >> 7) & 7) };
    case 2: return { operation: word & 0x0800 ? Operation.GOTO : Operation.CALL, literal: word & 0x07ff };
    default: return { operation: literalOperation((word >> 8) & 0xf), literal: word & 0xff };
  }
}

function decodeByteOriented(word) {
  const opcode = (word >> 8) & 0xf;
  const operands = { file: word & 0x7f, toFile: (word >> 7) & 1 };
  if (opcode === 0) return operands.toFile ? { operation: Operation.MOVWF, ...operands } : decodeControl(word);
  if (opcode === 1) return { operation: operands.toFile ? Operation.CLRF : Operation.CLRW, ...operands };
  return { operation: BYTE_OPERATIONS[opcode], ...operands };
}

function decodeControl(word) {
  if (word === RETURN_WORD) return { operation: Operation.RETURN };
  if (word === RETFIE_WORD) return { operation: Operation.RETFIE };
  const isNop = (word & 0x9f) === 0 || word === CLRWDT_WORD;
  return { operation: isNop ? Operation.NOP : Operation.UNSUPPORTED };
}

function literalOperation(opcode) {
  if (opcode < 0x4) return Operation.MOVLW;
  if (opcode < 0x8) return Operation.RETLW;
  if (opcode === 0x8) return Operation.IORLW;
  if (opcode === 0x9) return Operation.ANDLW;
  if (opcode === 0xa) return Operation.XORLW;
  if (opcode === 0xc || opcode === 0xd) return Operation.SUBLW;
  if (opcode >= 0xe) return Operation.ADDLW;
  return Operation.UNSUPPORTED;
}
