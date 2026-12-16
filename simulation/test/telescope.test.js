import { test } from 'node:test';
import assert from 'node:assert/strict';
import { withCutBridges, withLinks } from '../src/netlist.js';
import { circuitFile } from './helpers/project.js';
import {
  createPoweredTelescope, createTelescope, needsFirmware, partsWithGainOne, slewedPosition,
} from './helpers/telescope.js';

const ALT = 2;
const AZ = 1;

test('without power nobody answers the hand controller', needsFirmware, () => {
  const telescope = createTelescope();
  telescope.advance(0.2);
  assert.equal(telescope.exchange(`:e${AZ}`), null);
});

const FIRMWARE_VERSION_REPLIES = ['=020998', '=020998'];
const versionReplies = (parts) => {
  const telescope = createPoweredTelescope(parts);
  return [AZ, ALT].map((axis) => telescope.exchange(`:e${axis}`));
};

test('after power-on both axes answer the version query', needsFirmware, () => {
  assert.deepEqual(versionReplies(circuitFile.parts), FIRMWARE_VERSION_REPLIES);
});

test('transmitting through D3 (JP5 bridge 1-2 cut, 2-3 soldered) still answers the hand controller', needsFirmware, () => {
  const parts = withLinks(withCutBridges(circuitFile.parts, 'JP5', [['1', '2']]), 'JP5', [['2', '3']]);
  assert.deepEqual(versionReplies(parts), FIRMWARE_VERSION_REPLIES);
});

test('receiving straight through JP6 still answers the hand controller', needsFirmware, () => {
  assert.deepEqual(versionReplies(withLinks(circuitFile.parts, 'JP6', [['1', '2']])), FIRMWARE_VERSION_REPLIES);
});

/** JP4 with two bridged pairs cut and their lines swapped: pairs given as [74HC14 pad, PIC pad]. */
const withCrossedEncoderLines = (parts, [firstGate, firstPic], [secondGate, secondPic]) => withLinks(
  withCutBridges(parts, 'JP4', [[firstGate, firstPic], [secondGate, secondPic]]),
  'JP4',
  [[firstGate, secondPic], [secondGate, firstPic]],
);
const AXIS_ENCODER_PAIRS = [['1', '2'], ['7', '8']];   // RB2, RB5
const MOTOR_ENCODER_PAIRS = [['3', '4'], ['5', '6']];  // RB3, RB4

test('crossing the axis encoder lines on JP4 reverses the counted direction', needsFirmware, () => {
  assert.ok(slewedPosition(circuitFile.parts, AZ) > 0);
  assert.ok(slewedPosition(withCrossedEncoderLines(circuitFile.parts, ...AXIS_ENCODER_PAIRS), AZ) < 0);
});

test('the counted position comes from the axis encoder: crossing the motor lines on JP4 does not change it', needsFirmware, () => {
  assert.equal(slewedPosition(withCrossedEncoderLines(circuitFile.parts, ...MOTOR_ENCODER_PAIRS), AZ),
    slewedPosition(circuitFile.parts, AZ));
});

test('a move command from the hand controller turns the axis, and stop halts it', needsFirmware, () => {
  const telescope = createPoweredTelescope();
  telescope.run(telescope.handController.slew(AZ, { degreesPerSecond: 3 }));
  telescope.advance(3);
  telescope.run(telescope.handController.stop(AZ));
  const degrees = telescope.mechanics.AZ.axisDegrees;
  telescope.advance(0.5);
  assert.ok(degrees > 6 && degrees < 10, `rotation ${degrees}°`);
  assert.ok(Math.abs(telescope.mechanics.AZ.axisDegrees - degrees) < 0.01);
});

test('goto drives to the requested angle and stops by itself', needsFirmware, () => {
  const telescope = createPoweredTelescope();
  telescope.run(telescope.handController.goTo(ALT, 5));
  assert.ok(Math.abs(telescope.mechanics.ALT.axisDegrees - 5) < 0.02, `${telescope.mechanics.ALT.axisDegrees}°`);
});

test('a board with gain 1 (the design before 2026-12-13) does not count motor movement', needsFirmware, () => {
  const telescope = createPoweredTelescope(partsWithGainOne);
  telescope.run(telescope.handController.slew(AZ, { degreesPerSecond: 1 }));
  telescope.advance(1);
  assert.equal(telescope.exchange(`:j${AZ}`), '=000080');
  assert.ok(telescope.mechanics.AZ.axisDegrees > 1, 'the motor should spin without control');
});
