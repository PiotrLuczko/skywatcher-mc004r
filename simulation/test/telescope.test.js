import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createTelescope, needsFirmware, partsWithGainOne } from './helpers/telescope.js';

const ALT = 2;
const AZ = 1;

test('without power nobody answers the hand controller', needsFirmware, () => {
  const telescope = createTelescope();
  telescope.advance(0.2);
  assert.equal(telescope.exchange(`:e${AZ}`), null);
});

test('after power-on both axes answer the version query', needsFirmware, () => {
  const telescope = createTelescope();
  telescope.setSupply({ volts: 12, isSwitchOn: true });
  telescope.advance(0.3);
  assert.deepEqual([AZ, ALT].map((axis) => telescope.exchange(`:e${axis}`)), ['=020998', '=020998']);
});

test('a move command from the hand controller turns the axis, and stop halts it', needsFirmware, () => {
  const telescope = createTelescope();
  telescope.setSupply({ volts: 12, isSwitchOn: true });
  telescope.advance(0.3);
  telescope.run(telescope.handController.slew(AZ, { degreesPerSecond: 3 }));
  telescope.advance(3);
  telescope.run(telescope.handController.stop(AZ));
  const degrees = telescope.mechanics.AZ.axisDegrees;
  telescope.advance(0.5);
  assert.ok(degrees > 6 && degrees < 10, `rotation ${degrees}°`);
  assert.ok(Math.abs(telescope.mechanics.AZ.axisDegrees - degrees) < 0.01);
});

test('goto drives to the requested angle and stops by itself', needsFirmware, () => {
  const telescope = createTelescope();
  telescope.setSupply({ volts: 12, isSwitchOn: true });
  telescope.advance(0.3);
  telescope.run(telescope.handController.goTo(ALT, 5));
  assert.ok(Math.abs(telescope.mechanics.ALT.axisDegrees - 5) < 0.02, `${telescope.mechanics.ALT.axisDegrees}°`);
});

test('a board with gain 1 (the design before 2026-12-13) does not count motor movement', needsFirmware, () => {
  const telescope = createTelescope(partsWithGainOne);
  telescope.setSupply({ volts: 12, isSwitchOn: true });
  telescope.advance(0.3);
  telescope.run(telescope.handController.slew(AZ, { degreesPerSecond: 1 }));
  telescope.advance(1);
  assert.equal(telescope.exchange(`:j${AZ}`), '=000080');
  assert.ok(telescope.mechanics.AZ.axisDegrees > 1, 'the motor should spin without control');
});
