import { test } from 'node:test';
import assert from 'node:assert/strict';
import { parseIntelHex } from '../src/intelhex.js';

const CONFIG_RECORD = ':02400E00E22F9F';

test('a data record gives 14-bit program words (low byte first)', () => {
  const { program } = parseIntelHex(':040000000A128A282E\n:00000001FF');
  assert.equal(program[0], 0x120a);
  assert.equal(program[1], 0x288a);
});

test('unprogrammed words hold the erased-memory value 0x3FFF', () => {
  const { program } = parseIntelHex(':00000001FF');
  assert.equal(program[100], 0x3fff);
});

test('the configuration word is read from address 0x2007', () => {
  const { config1 } = parseIntelHex(`${CONFIG_RECORD}\n:00000001FF`);
  assert.equal(config1, 0x2fe2);
});

test('a wrong checksum stops loading', () => {
  assert.throws(() => parseIntelHex(':040000000A128A282F\n:00000001FF'), /checksum/);
});
