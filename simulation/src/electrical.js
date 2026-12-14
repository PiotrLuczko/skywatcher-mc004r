/**
 * Electrics of the whole telescope: power supply, ALT board, RJ45 cable, AZ board, hand controller, motors and encoder sensors.
 * Nets are named "<board>:<net from the design>", e.g. ALT:VCC.
 */
import { Circuit } from './circuit.js';
import { CurrentLoad, Diode, Input, OpenDrainOutput, Phototransistor, Resistor, Switch, VoltageSource } from './elements.js';
import { IslandSolver } from './islands.js';
import { RELEASED } from './levels.js';
import { prefixNets } from './netlist.js';
import { partsFor } from './parts.js';

export const BOARDS = ['ALT', 'AZ'];

/** Sensor signal -> connector and pin on the board. */
const SENSOR_OUTPUTS = { motorA: 'MIR_3', motorB: 'MIR_4', axisA: 'AIR_3', axisB: 'AIR_4' };
const SENSOR_SUPPLIES = { motorA: 'MIR_1', motorB: 'MIR_1', axisA: 'AIR_1', axisB: 'AIR_1' };
const SENSOR_LED = { forwardVolts: 1.15, ohms: 2 };
const SENSOR_LED_SERIES_OHMS = 180;

const CONTROLLED_PINS = ['RC0', 'RC1', 'RC2', 'RC3', 'RC4', 'RC5', 'RC6', 'RA5'];

/** Rails which, at a fixed voltage, split the circuit into independent islands. */
const RAILS = ['GND', 'VCC', 'VCC_U5', 'VCC_U6', 'VCC_U7', 'VCC_U8', 'VCC_ENC', 'D12V'];

const SUPPLY_OHMS = 0.1;
const SWITCH_OHMS = 0.02;
const CABLE_WIRE_OHMS = 0.3;
/** SynScan hand controller with backlight: about 100 mA at 12 V. */
const HAND_CONTROLLER_OHMS = 120;

export class ElectricalSystem {
  /** `boards`: { ALT: parts, AZ: parts }; `shorts`: extra connections [net, net, ohms] for fault scenarios. */
  constructor(boards, { shorts = [] } = {}) {
    this.inputs = createInputs();
    this.full = assemble(boards, this.inputs, shorts);
    this.circuit = new Circuit({ 'ALT:GND': 0 });
    for (const element of this.full.elements) this.circuit.add(element);
    this.solution = this.circuit.solve();
    this.islands = new IslandSolver(assemble(boards, this.inputs, shorts).elements, this.railVolts());
  }

  setSupply({ volts, isSwitchOn }) {
    this.full.supply.volts = volts;
    this.full.powerSwitch.isClosed = isSwitchOn;
    this.refreshSupply();
  }

  /** Recomputes the whole circuit and passes the rail voltages to the fast island model; tells whether they changed there. */
  refreshSupply() {
    this.solution = this.solveEverything();
    return this.islands.setRails(this.railVolts());
  }

  solveEverything() {
    return this.circuit.solve();
  }

  railVolts() {
    return Object.fromEntries(BOARDS.flatMap((board) => RAILS.map((rail) => {
      const net = `${board}:${rail}`;
      return [net, this.solution.voltage(net)];
    })));
  }

  /** Voltage relative to the board's own ground. */
  voltage(net) {
    return this.probe(net)();
  }

  /** A function reading the voltage of one net relative to its board's ground; for repeated use in the simulation loop. */
  probe(net) {
    const readNet = this.potentialReader(net);
    const readGround = this.potentialReader(`${net.split(':')[0]}:GND`);
    return () => readNet() - readGround();
  }

  potentialReader(net) {
    return this.islands.reader(net) ?? (() => this.solution.voltage(net));
  }

  /** Voltage between the red (MOTOR pin 3) and the black (pin 1) motor wire. */
  motorVolts(board) {
    return this.voltage(`${board}:MOTOR_2`) - this.voltage(`${board}:MOTOR_1`);
  }

  /** Elements of a board part in the full circuit, e.g. to read a fuse current. */
  elementsOf(board, ref) {
    return this.full.partElements[board].get(ref) ?? [];
  }

  amperes(board, ref) {
    const [element] = this.elementsOf(board, ref);
    return element ? element.amperes(this.solution) : 0;
  }
}

function createInputs() {
  const boardInputs = () => ({
    pins: Object.fromEntries(CONTROLLED_PINS.map((pin) => [pin, new Input(RELEASED)])),
    lights: Object.fromEntries(Object.keys(SENSOR_OUTPUTS).map((sensor) => [sensor, new Input(0)])),
    motorAmperes: new Input(0),
  });
  return {
    ALT: boardInputs(),
    AZ: boardInputs(),
    handController: { data: new Input(RELEASED), drop: new Input(RELEASED) },
  };
}

/** A fresh set of elements; inputs are shared by the full circuit and the islands, diode and gate states are separate. */
function assemble(boards, inputs, shorts) {
  const partElements = {};
  for (const board of BOARDS) {
    const parts = partsFor(prefixNets(boards[board], board), inputs[board].pins);
    partElements[board] = new Map(parts.map(({ ref, elements }) => [ref, elements]));
  }
  const supply = new VoltageSource('ALT:PWR_IN', 'ALT:PWR_RET2', 0, SUPPLY_OHMS);
  const powerSwitch = new Switch('ALT:12V_P', 'ALT:12V_SW', { closedOhms: SWITCH_OHMS, isClosed: false });
  const elements = [
    supply, powerSwitch, ...boardCable(), ...handController(inputs.handController),
    ...BOARDS.flatMap((board) => [...partElements[board].values()].flat()),
    ...BOARDS.flatMap((board) => motorAndSensors(board, inputs[board])),
    ...shorts.map(([a, b, ohms]) => new Resistor(a, b, ohms)),
  ];
  return { elements, partElements, supply, powerSwitch };
}

/** A straight-through RJ45 cable; power and ground have two wires each. */
function boardCable() {
  const wires = { J1_12V: CABLE_WIRE_OHMS / 2, J1_GND: CABLE_WIRE_OHMS / 2, J1_TXRX: CABLE_WIRE_OHMS / 2, J1_DROP: CABLE_WIRE_OHMS };
  return Object.entries(wires).map(([net, ohms]) => new Resistor(`ALT:${net}`, `AZ:${net}`, ohms));
}

function handController({ data, drop }) {
  return [
    new Resistor('ALT:HC_12V', 'HC:12V', CABLE_WIRE_OHMS), new Resistor('ALT:HC_GND', 'HC:GND', CABLE_WIRE_OHMS),
    new Resistor('HC:12V', 'HC:GND', HAND_CONTROLLER_OHMS),
    new OpenDrainOutput('ALT:HC_TXRX', 'HC:GND', data), new OpenDrainOutput('ALT:HC_DROP', 'HC:GND', drop),
  ];
}

function motorAndSensors(board, { lights, motorAmperes }) {
  const net = (name) => `${board}:${name}`;
  const sensorLeds = [['MIR_1', 'MIR_2'], ['AIR_1', 'AIR_2']].flatMap(([supply, ground]) => [
    new Resistor(net(supply), net(`${supply}_LED`), SENSOR_LED_SERIES_OHMS), new Diode(net(`${supply}_LED`), net(ground), SENSOR_LED),
  ]);
  return [
    new CurrentLoad(net('MOTOR_2'), net('MOTOR_1'), motorAmperes), ...sensorLeds,
    ...Object.entries(lights).map(([sensor, light]) => new Phototransistor(net(SENSOR_SUPPLIES[sensor]), net(SENSOR_OUTPUTS[sensor]), light)),
  ];
}
