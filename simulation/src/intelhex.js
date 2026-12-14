/** Loading an Intel HEX file for the PIC16F886 (addresses in the file are in bytes, memory has 14-bit words). */

const PROGRAM_WORDS = 0x2000;
const CONFIG1_WORD = 0x2007;
const EEPROM_FIRST_WORD = 0x2100;
const EEPROM_BYTES = 256;
const ERASED_WORD = 0x3fff;

const RECORD_DATA = 0;
const RECORD_EXTENDED_LINEAR_ADDRESS = 4;

export function parseIntelHex(text) {
  const words = readWords(text);
  const program = new Uint16Array(PROGRAM_WORDS).fill(ERASED_WORD);
  const eeprom = new Uint8Array(EEPROM_BYTES).fill(0xff);
  for (const [address, word] of words) {
    if (address < PROGRAM_WORDS) program[address] = word;
    else if (address >= EEPROM_FIRST_WORD && address < EEPROM_FIRST_WORD + EEPROM_BYTES) {
      eeprom[address - EEPROM_FIRST_WORD] = word & 0xff;
    }
  }
  return { program, eeprom, config1: words.get(CONFIG1_WORD) ?? ERASED_WORD };
}

function readWords(text) {
  const words = new Map();
  let baseAddress = 0;
  for (const line of text.split(/\r?\n/).filter((candidate) => candidate.startsWith(':'))) {
    const { address, type, data } = parseRecord(line);
    if (type === RECORD_EXTENDED_LINEAR_ADDRESS) baseAddress = ((data[0] << 8) | data[1]) << 16;
    if (type !== RECORD_DATA) continue;
    for (let offset = 0; offset < data.length; offset += 2) {
      words.set((baseAddress + address + offset) / 2, (data[offset] | (data[offset + 1] << 8)) & ERASED_WORD);
    }
  }
  return words;
}

function parseRecord(line) {
  const bytes = line.slice(1).match(/../g).map((pair) => Number.parseInt(pair, 16));
  const sum = bytes.reduce((total, byte) => total + byte, 0);
  if ((sum & 0xff) !== 0) throw new Error(`HEX record checksum mismatch: ${line}`);
  const [length, addressHigh, addressLow, type] = bytes;
  return { address: (addressHigh << 8) | addressLow, type, data: bytes.slice(4, 4 + length) };
}
