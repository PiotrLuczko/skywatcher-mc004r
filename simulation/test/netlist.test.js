import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import {
  EncoderGain, EncoderWiring, prefixNets, withCutBridges, withEncoderGain, withEncoderWiring, withLinks,
} from '../src/netlist.js';
import { partsFor, parseOhms } from '../src/parts.js';
import { BOARD_DESIGNS, circuitFiles, repositoryPath } from './helpers/project.js';

const findPart = (parts, ref) => parts.find((part) => part.ref === ref);
const gainResistorPins = (parts) => ['R31', 'R37', 'R34', 'R40'].map((ref) => Object.values(findPart(parts, ref).pins));
const INVERTING_INPUTS_TO_GROUND = [['INA_N', 'GND'], ['INB_N', 'GND'], ['INC_N', 'GND'], ['IND_N', 'GND']];
const jumper = (ref, bridges = []) => ({ ref, value: ref, isFitted: true, pins: { 1: 'A', 2: 'B', 3: 'C', 4: 'D' }, bridges });
const linkedNets = (parts) => partsFor(parts).flatMap(({ elements }) => elements.map((element) => element.nets));

for (const design of BOARD_DESIGNS) {
  const { boardFile, boardSha256, parts } = circuitFiles[design];

  test(`${design}: the emulator circuit comes from the current board file`, () => {
    const board = readFileSync(repositoryPath(boardFile));
    assert.equal(boardSha256, createHash('sha256').update(board).digest('hex'), 'run: npm run circuit');
  });

  test(`${design}: the board design has a gain of 11 like the original`, () => {
    assert.deepEqual(gainResistorPins(parts), INVERTING_INPUTS_TO_GROUND);
  });

  test(`${design}: hand controller line capacitors C28 and C31 are unpopulated like on the original`, () => {
    assert.deepEqual(['C28', 'C31'].map((ref) => findPart(parts, ref).isFitted), [false, false]);
  });

  test(`${design}: gain 11: the 1k resistor goes from the inverting input to ground`, () => {
    const withGainEleven = withEncoderGain(withEncoderGain(parts, EncoderGain.ONE), EncoderGain.ELEVEN);
    assert.deepEqual(gainResistorPins(withGainEleven), INVERTING_INPUTS_TO_GROUND);
  });

  test(`${design}: gain 1: the 1k resistor goes from the output to ground`, () => {
    const withGainOne = withEncoderGain(parts, EncoderGain.ONE);
    assert.deepEqual(gainResistorPins(withGainOne), [['OUTA', 'GND'], ['OUTB', 'GND'], ['OUTC', 'GND'], ['OUTD', 'GND']]);
  });

  test(`${design}: the old encoder connections mix the motor and axis signals`, () => {
    const { pins } = findPart(withEncoderWiring(parts, EncoderWiring.FORUM_SCHEMATIC), 'U8');
    assert.deepEqual([pins[2], pins[12]], ['ENC_RB5', 'ENC_RB4']);
  });

  test(`${design}: variants do not change the loaded parts list`, () => {
    const before = JSON.stringify(parts);
    withEncoderGain(parts, EncoderGain.ONE);
    withEncoderWiring(parts, EncoderWiring.FORUM_SCHEMATIC);
    withCutBridges(parts, 'J13', [['1', '2']]);
    withLinks(parts, 'J13', [['1', '2']]);
    assert.equal(JSON.stringify(parts), before);
  });

  test(`${design}: the power jumpers J13–J17 come from the board as bridged links`, () => {
    assert.deepEqual(['J13', 'J14', 'J15', 'J16', 'J17'].map((ref) => findPart(parts, ref).bridges), Array(5).fill([['1', '2']]));
  });

  test(`${design}: every fitted part has an emulator model`, () => {
    assert.doesNotThrow(() => partsFor(parts));
  });
}

test('resistor values with a letter in place of the decimal point', () => {
  assert.deepEqual(['220R', '1k', '4k7', '2k2', '100k'].map(parseOhms), [220, 1000, 4700, 2200, 100_000]);
});

test('a bridged jumper is closed until its bridge is cut', () => {
  const parts = [jumper('JP4', [['1', '2'], ['3', '4']])];
  assert.deepEqual(linkedNets(parts), [['A', 'B'], ['C', 'D']]);
  assert.deepEqual(linkedNets(withCutBridges(parts, 'JP4', [['1', '2']])), [['C', 'D']]);
});

test('a wire soldered between two pads links them', () => {
  assert.deepEqual(linkedNets(withLinks([jumper('JP4')], 'JP4', [['1', '4']])), [['A', 'D']]);
});

test('tht: linking a P4 jumper pair on J8 pulls that mount-selector input to ground', () => {
  const thtWithJp2 = withLinks(circuitFiles.tht.parts, 'J8', [['3', '4']]);
  const j8 = partsFor(thtWithJp2).find((part) => part.ref === 'J8');
  assert.deepEqual(j8.elements.map((element) => element.nets), [['RA1_JP2', 'GND']]);
});

test('an open solder jumper stays open until it is soldered', () => {
  assert.deepEqual(linkedNets([jumper('JP6')]), []);
  assert.deepEqual(linkedNets(withLinks([jumper('JP6')], 'JP6', [['1', '2']])), [['A', 'B']]);
});

test('cutting a bridge of a part that is not on the board is refused', () => {
  assert.throws(() => withCutBridges([jumper('JP4')], 'JP9', [['1', '2']]), /JP9/);
});

test('a link to a pad without a net is refused', () => {
  assert.throws(() => partsFor(withLinks([jumper('JP4')], 'JP4', [['1', '9']])), /Pin 9 of JP4/);
});

test('the prefix tells the nets of the two boards apart', () => {
  const [part] = prefixNets([{ ref: 'R1', value: '1k', isFitted: true, pins: { 1: 'VCC', 2: 'GND' } }], 'ALT');
  assert.deepEqual(part.pins, { 1: 'ALT:VCC', 2: 'ALT:GND' });
});

test('a part without a model stops the circuit build', () => {
  assert.throws(() => partsFor([{ ref: 'XX1', value: '?', isFitted: true, pins: {} }]), /XX1/);
});

test('an unpopulated part does not get into the circuit', () => {
  const part = { ref: 'R5', value: '1k', isFitted: false, pins: { 1: 'OUTA', 2: 'ENC_M_B' } };
  assert.equal(partsFor([part]).length, 0);
});
