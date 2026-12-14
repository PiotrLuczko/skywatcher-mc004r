import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Input, LogicPin, Phototransistor, Resistor, SchmittInverter } from '../src/elements.js';
import { IslandSolver } from '../src/islands.js';

const rails = { GND: 0, VCC: 5 };

/** Two independent paths: light -> resistor -> gate, and pin -> divider. */
function twoPaths() {
  const light = new Input(0);
  const drive = new Input(1);
  const elements = [
    new Phototransistor('VCC', 'SENSE', light), new Resistor('SENSE', 'GND', 1000),
    new SchmittInverter({ input: 'SENSE', output: 'GATE', positiveSupply: 'VCC', negativeSupply: 'GND' }),
    new LogicPin({ name: 'RC4', pin: 'LED', positiveSupply: 'VCC', negativeSupply: 'GND', drive }), new Resistor('LED', 'GND', 4700),
    new Resistor('VCC', 'GND', 100),
  ];
  return { light, drive, solver: new IslandSolver(elements, rails) };
}

test('the circuit splits into islands separated by the supply rails', () => {
  assert.equal(twoPaths().solver.islandCount, 2);
});

test('changing an input changes only its own island', () => {
  const { light, solver } = twoPaths();
  assert.equal(Math.round(solver.voltage('GATE')), 5);
  light.set(0.004);
  assert.equal(Math.round(solver.voltage('GATE')), 0);
  assert.ok(solver.voltage('LED') > 4.5);
});

test('hysteresis depends on the path, not only on the current input', () => {
  const { light, solver } = twoPaths();
  const gateFor = (amperes) => {
    light.set(amperes);
    return Math.round(solver.voltage('GATE'));
  };
  assert.deepEqual([0, 0.0022, 0.004, 0.0022, 0, 0.0022].map(gateFor), [5, 5, 0, 0, 5, 5]);
});

test('changing a rail voltage invalidates the cached results', () => {
  const { solver } = twoPaths();
  solver.voltage('LED');
  solver.setRails({ GND: 0, VCC: 4 });
  assert.ok(solver.voltage('LED') < 4);
});

test('a supply rail has its fixed voltage', () => {
  assert.equal(twoPaths().solver.voltage('VCC'), 5);
});

test('changing a rail by a fraction of a percent does not invalidate the cached results', () => {
  const { solver } = twoPaths();
  assert.equal(solver.setRails({ GND: 0, VCC: 5.002 }), false);
  assert.equal(solver.setRails({ GND: 0, VCC: 5.1 }), true);
});
