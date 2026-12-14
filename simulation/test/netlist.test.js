import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { EncoderGain, EncoderWiring, prefixNets, withEncoderGain, withEncoderWiring } from '../src/netlist.js';
import { partsFor, parseOhms } from '../src/parts.js';
import { circuitFile, repositoryPath } from './helpers/project.js';

const findPart = (parts, ref) => parts.find((part) => part.ref === ref);
const gainResistorPins = (parts) => ['R31', 'R37', 'R34', 'R40'].map((ref) => Object.values(findPart(parts, ref).pins));
const INVERTING_INPUTS_TO_GROUND = [['INA_N', 'GND'], ['INB_N', 'GND'], ['INC_N', 'GND'], ['IND_N', 'GND']];

test('the emulator circuit comes from the current board file', () => {
  const board = readFileSync(repositoryPath(circuitFile.boardFile));
  assert.equal(circuitFile.boardSha256, createHash('sha256').update(board).digest('hex'), 'run: npm run circuit');
});

test('resistor values with a letter in place of the decimal point', () => {
  assert.deepEqual(['220R', '1k', '4k7', '2k2', '100k'].map(parseOhms), [220, 1000, 4700, 2200, 100_000]);
});

test('the board design has a gain of 11 like the original', () => {
  assert.deepEqual(gainResistorPins(circuitFile.parts), INVERTING_INPUTS_TO_GROUND);
});

test('hand controller line capacitors C28 and C31 are unpopulated like on the original', () => {
  assert.deepEqual(['C28', 'C31'].map((ref) => findPart(circuitFile.parts, ref).isFitted), [false, false]);
});

test('gain 11: the 1k resistor goes from the inverting input to ground', () => {
  const parts = withEncoderGain(withEncoderGain(circuitFile.parts, EncoderGain.ONE), EncoderGain.ELEVEN);
  assert.deepEqual(gainResistorPins(parts), INVERTING_INPUTS_TO_GROUND);
});

test('gain 1: the 1k resistor goes from the output to ground', () => {
  const parts = withEncoderGain(circuitFile.parts, EncoderGain.ONE);
  assert.deepEqual(gainResistorPins(parts), [['OUTA', 'GND'], ['OUTB', 'GND'], ['OUTC', 'GND'], ['OUTD', 'GND']]);
});

test('the old encoder connections mix the motor and axis signals', () => {
  const parts = withEncoderWiring(circuitFile.parts, EncoderWiring.FORUM_SCHEMATIC);
  const { pins } = findPart(parts, 'U8');
  assert.deepEqual([pins[2], pins[12]], ['ENC_RB5', 'ENC_RB4']);
});

test('variants do not change the loaded parts list', () => {
  const before = JSON.stringify(circuitFile.parts);
  withEncoderGain(circuitFile.parts, EncoderGain.ONE);
  withEncoderWiring(circuitFile.parts, EncoderWiring.FORUM_SCHEMATIC);
  assert.equal(JSON.stringify(circuitFile.parts), before);
});

test('the prefix tells the nets of the two boards apart', () => {
  const [part] = prefixNets([{ ref: 'R1', value: '1k', isFitted: true, pins: { 1: 'VCC', 2: 'GND' } }], 'ALT');
  assert.deepEqual(part.pins, { 1: 'ALT:VCC', 2: 'ALT:GND' });
});

test('every board part has a model, and an unknown part stops the circuit build', () => {
  assert.doesNotThrow(() => partsFor(circuitFile.parts));
  assert.throws(() => partsFor([{ ref: 'XX1', value: '?', isFitted: true, pins: {} }]), /XX1/);
});

test('an unpopulated part does not get into the circuit', () => {
  const part = { ref: 'R5', value: '1k', isFitted: false, pins: { 1: 'OUTA', 2: 'ENC_M_B' } };
  assert.equal(partsFor([part]).length, 0);
});
