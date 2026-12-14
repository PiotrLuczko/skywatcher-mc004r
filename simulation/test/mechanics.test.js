import { test } from 'node:test';
import assert from 'node:assert/strict';
import { AxisMechanics } from '../src/mechanics.js';

const PWM_PERIOD_SECONDS = 51.2e-6;

/** A constant voltage across the winding for the whole PWM period. */
const constantDrive = (volts) => [{ fraction: 1, voltsAt: () => volts }];

function runMotor(mechanics, drive, seconds) {
  for (let elapsed = 0; elapsed < seconds; elapsed += PWM_PERIOD_SECONDS) mechanics.advance(PWM_PERIOD_SECONDS, drive);
}

/** Successive states of a sensor pair while moving, without repeats. */
function sensorSequence(mechanics, sensors, volts) {
  const states = [];
  for (let step = 0; step < 4000 && states.length < 5; step += 1) {
    mechanics.advance(PWM_PERIOD_SECONDS, constantDrive(volts));
    const state = sensors.map((sensor) => Number(mechanics.lights[sensor])).join('');
    if (state !== states.at(-1)) states.push(state);
  }
  return states.slice(1);
}

test('the motor speeds up to a voltage-dependent speed', () => {
  const mechanics = new AxisMechanics();
  runMotor(mechanics, constantDrive(10), 0.5);
  assert.ok(mechanics.countsPerSecond > 18_000 && mechanics.countsPerSecond < 22_000, `${mechanics.countsPerSecond}`);
});

test('a voltage below friction does not start the motor', () => {
  const mechanics = new AxisMechanics();
  runMotor(mechanics, constantDrive(0.3), 0.2);
  assert.equal(mechanics.motorCounts, 0);
});

test('a stalled motor draws the starting current and stands still', () => {
  const mechanics = new AxisMechanics({ isJammed: true });
  runMotor(mechanics, constantDrive(9), 0.1);
  assert.equal(mechanics.motorCounts, 0);
  assert.ok(Math.abs(mechanics.amperes - 0.75) < 0.01, `${mechanics.amperes}`);
});

test('plus on the red wire: the sensor on pin 3 leads the sensor on pin 4', () => {
  assert.deepEqual(sensorSequence(new AxisMechanics(), ['motorA', 'motorB'], 10), ['10', '11', '01', '00']);
});

test('reverse polarity reverses the sensor order', () => {
  assert.deepEqual(sensorSequence(new AxisMechanics(), ['motorA', 'motorB'], -10), ['01', '11', '10', '00']);
});

test('turning the axis by hand moves only the axis encoder', () => {
  const mechanics = new AxisMechanics();
  mechanics.handDegreesPerSecond = 4;
  mechanics.move(0.5);
  assert.equal(mechanics.motorCounts, 0);
  assert.ok(Math.abs(mechanics.axisDegrees - 2) < 1e-9);
});
