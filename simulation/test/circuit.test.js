import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Circuit } from '../src/circuit.js';
import {
  Capacitor, Diode, HalfBridge, Input, LinearRegulator, LogicPin, NChannelMosfet, OperationalAmplifier, Phototransistor, Resistor,
  SchmittInverter, VoltageSource,
} from '../src/elements.js';

const GROUND = 'GND';

function solve(...elements) {
  const circuit = new Circuit({ [GROUND]: 0 });
  for (const element of elements) circuit.add(element);
  return circuit.solve();
}

function assertVolts(solution, net, expected, tolerance = 0.01) {
  const actual = solution.voltage(net);
  assert.ok(Math.abs(actual - expected) <= tolerance, `${net}: ${actual.toFixed(3)} V zamiast ${expected} V`);
}

const supply = (net, volts) => new VoltageSource(net, GROUND, volts, 0.001);

test('voltage divider', () => {
  const solution = solve(supply('VIN', 12), new Resistor('VIN', 'MID', 1000), new Resistor('MID', GROUND, 2000));
  assertVolts(solution, 'MID', 8);
});

test('a node without a load has a defined voltage, not a calculation error', () => {
  const solution = solve(supply('VIN', 5), new Resistor('VIN', 'OPEN', 10_000));
  assertVolts(solution, 'OPEN', 5);
});

test('a diode conducts one way', () => {
  const forward = solve(supply('VIN', 5), new Resistor('VIN', 'A', 1000), new Diode('A', GROUND, { forwardVolts: 0.65, ohms: 1 }));
  assertVolts(forward, 'A', 0.654);
  const reverse = solve(supply('VIN', 5), new Resistor('VIN', 'A', 1000), new Diode(GROUND, 'A', { forwardVolts: 0.65, ohms: 1 }));
  assertVolts(reverse, 'A', 5);
});

test('an avalanche diode limits the reverse voltage', () => {
  const transil = new Diode(GROUND, 'A', { forwardVolts: 0.7, ohms: 0.1, breakdownVolts: 20 });
  assertVolts(solve(supply('VIN', 30), new Resistor('VIN', 'A', 10), transil), 'A', 20.1, 0.05);
});

function amplifier({ inputVolts, gainResistorFrom }) {
  return solve(
    supply('VCC', 5), supply('IN', inputVolts), new Resistor('OUT', 'FB', 10_000), new Resistor(gainResistorFrom, GROUND, 1000),
    new OperationalAmplifier({ plus: 'IN', minus: 'FB', output: 'OUT', positiveSupply: 'VCC', negativeSupply: GROUND }),
  );
}

test('1k from the inverting input to ground gives a gain of 11', () => {
  assertVolts(amplifier({ inputVolts: 0.2, gainResistorFrom: 'FB' }), 'OUT', 2.2);
});

test('1k from the output to ground gives a gain of 1', () => {
  assertVolts(amplifier({ inputVolts: 0.2, gainResistorFrom: 'OUT' }), 'OUT', 0.2);
});

test('the amplifier output does not reach the supply voltage', () => {
  assertVolts(amplifier({ inputVolts: 1, gainResistorFrom: 'FB' }), 'OUT', 3.6, 0.15);
});

test('a voltage follower comes back from saturation to linear operation', () => {
  const input = supply('IN', 4.9);
  const circuit = new Circuit({ [GROUND]: 0 });
  const follower = new OperationalAmplifier({ plus: 'IN', minus: 'FB', output: 'OUT', positiveSupply: 'VCC', negativeSupply: GROUND });
  for (const element of [supply('VCC', 5), input, follower, new Resistor('OUT', 'FB', 10_000), new Resistor('OUT', GROUND, 1000)]) circuit.add(element);
  const outputFor = (volts) => {
    input.volts = volts;
    return circuit.solve().voltage('OUT');
  };
  assert.deepEqual([4.9, 1, 0, 1].map((volts) => Math.round(outputFor(volts) * 10) / 10), [3.4, 1, 0, 1]);
});

test('a Schmitt gate remembers its state between the thresholds', () => {
  const input = supply('IN', 0);
  const circuit = new Circuit({ [GROUND]: 0 });
  for (const element of [supply('VCC', 5), input, new SchmittInverter({ input: 'IN', output: 'OUT', positiveSupply: 'VCC', negativeSupply: GROUND }), new Resistor('OUT', GROUND, 100_000)]) circuit.add(element);
  const outputFor = (volts) => {
    input.volts = volts;
    return circuit.solve().voltage('OUT');
  };
  assert.deepEqual([0, 2.2, 3.2, 2.2, 1.2].map((volts) => Math.round(outputFor(volts))), [5, 5, 0, 0, 5]);
});

test('the regulator gives 5 V, and with too low an input the voltage drops', () => {
  const output = (inputVolts) => solve(supply('VIN', inputVolts), new LinearRegulator({ input: 'VIN', output: 'VOUT', ground: GROUND }), new Resistor('VOUT', GROUND, 50));
  assertVolts(output(12), 'VOUT', 5, 0.02);
  assertVolts(output(6), 'VOUT', 4.3, 0.2);
});

test('shorting the regulator output ends in current limiting', () => {
  const regulator = new LinearRegulator({ input: 'VIN', output: 'VOUT', ground: GROUND });
  const solution = solve(supply('VIN', 12), regulator, new Resistor('VOUT', GROUND, 0.01));
  assert.equal(regulator.state, 'limited');
  assertVolts(solution, 'VOUT', 0, 0.02);
});

test('an unpowered regulator does not conduct backwards', () => {
  const regulator = new LinearRegulator({ input: 'VIN', output: 'VOUT', ground: GROUND });
  const solution = solve(supply('VOUT', 5), regulator, new Resistor('VIN', GROUND, 1000));
  assert.equal(regulator.state, 'off');
  assertVolts(solution, 'VIN', 0, 0.01);
});

test('an open-drain transistor pulls the line down once its gate is driven', () => {
  const line = (gateVolts) => solve(supply('VCC', 5), supply('G', gateVolts), new Resistor('VCC', 'LINE', 10_000), new NChannelMosfet({ gate: 'G', source: GROUND, drain: 'LINE' }));
  assertVolts(line(5), 'LINE', 0, 0.01);
  assertVolts(line(0), 'LINE', 5, 0.01);
});

test('a switch with its gate on the supply passes a low level, and with its source released lets the output go', () => {
  const shifter = (...source) => solve(supply('VCC', 5), new Resistor('VCC', 'OUT', 10_000), new NChannelMosfet({ gate: 'VCC', source: 'TX', drain: 'OUT' }), ...source);
  assertVolts(shifter(supply('TX', 0)), 'OUT', 0, 0.01);
  assertVolts(shifter(), 'OUT', 5, 0.05);
});

test('a phototransistor is a current source as long as it has enough voltage', () => {
  const load = (amperes) => solve(supply('VCC', 5), new Phototransistor('VCC', 'E', new Input(amperes)), new Resistor('E', GROUND, 1000));
  assertVolts(load(0.001), 'E', 1, 0.02);
  assertVolts(load(0.02), 'E', 4.8, 0.1);
});

test('a half-bridge gives the motor voltage minus the transistor drop', () => {
  const bridge = (input) => new HalfBridge({ input, enable: 'EN', output: `OUT_${input}`, motorSupply: 'VM', logicSupply: 'VCC', ground: GROUND });
  const solution = solve(supply('VM', 12), supply('VCC', 5), supply('EN', 5), supply('A', 5), supply('B', 0), bridge('A'), bridge('B'), new Resistor('OUT_A', 'OUT_B', 20));
  const motorVolts = solution.voltage('OUT_A') - solution.voltage('OUT_B');
  assert.ok(motorVolts > 9 && motorVolts < 10.5, `${motorVolts.toFixed(2)} V on the motor`);
});

test('a logic chip pin either forces a level or does not', () => {
  const drive = new Input(1);
  const circuit = new Circuit({ [GROUND]: 0 });
  for (const element of [supply('VCC', 5), new LogicPin({ name: 'RC6', pin: 'PIN', positiveSupply: 'VCC', negativeSupply: GROUND, drive }), new Resistor('PIN', GROUND, 100_000)]) circuit.add(element);
  const voltsFor = (value) => {
    drive.set(value);
    return Math.round(circuit.solve().voltage('PIN'));
  };
  assert.deepEqual([1, 0, -1].map(voltsFor), [5, 0, 0]);
});

test('the input diodes of a pin clamp the voltage above the supply', () => {
  const solution = solve(supply('VCC', 5), supply('BUS', 12), new Resistor('BUS', 'PIN', 100_000), new LogicPin({ name: 'RC7', pin: 'PIN', positiveSupply: 'VCC', negativeSupply: GROUND }));
  assertVolts(solution, 'PIN', 5.6, 0.05);
});

test('nodes with a fixed voltage replace power sources', () => {
  const circuit = new Circuit({ [GROUND]: 0, VCC: 5 });
  circuit.add(new Resistor('VCC', 'MID', 1000));
  circuit.add(new Resistor('MID', GROUND, 4000));
  assertVolts(circuit.solve(), 'MID', 4);
});

test('a capacitor charges with the RC time constant', () => {
  const circuit = new Circuit({ [GROUND]: 0, VCC: 5 });
  circuit.add(new Resistor('VCC', 'OUT', 10_000));
  circuit.add(new Capacitor('OUT', GROUND, 1e-9));
  let solution;
  for (let step = 0; step < 100; step += 1) solution = circuit.advance(1e-7);
  assertVolts(solution, 'OUT', 5 * (1 - Math.exp(-1)), 0.02);
});

test('gates switch only after the voltages settle, not during the calculation', () => {
  // The gate's supply comes through a diode: in the first approximation it is missing, which must not turn off a gate with memory.
  const circuit = new Circuit({ [GROUND]: 0 });
  const gate = new SchmittInverter({ input: 'IN', output: 'OUT', positiveSupply: 'VGATE', negativeSupply: GROUND });
  for (const element of [supply('VIN', 5.3), new Diode('VIN', 'VGATE', { forwardVolts: 0.3, ohms: 1 }), new Resistor('VGATE', GROUND, 1000), supply('IN', 2.3), gate, new Resistor('OUT', GROUND, 10_000)]) circuit.add(element);
  gate.state = 'low';
  circuit.solve();
  assert.equal(gate.state, 'low');
});
