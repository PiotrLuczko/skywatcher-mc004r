/**
 * Circuit elements for circuit.js. Each one gives its nets (`nets`), remembers their indices (`connect`), adds itself
 * to the equations (`stamp`) and, if it is nonlinear, checks its state after every solution (`updateState`, and logic chips
 * also `updateLogic`; they return whether the state changed).
 * Typical parameters from datasheets (sources in README.md).
 */
import { RELEASED } from './levels.js';

/** A quantity controlled from outside (pin level, light, current). The same Input can belong to several circuits. */
export class Input {
  constructor(value) {
    this.value = value;
    this.listeners = [];
  }

  set(value) {
    if (value === this.value) return;
    this.value = value;
    for (const listener of this.listeners) listener();
  }
}

class Element {
  constructor(nets) {
    this.nets = nets;
  }

  connect(indexOf) {
    this.nodes = this.nets.map(indexOf);
  }

  /** Changes the state and tells whether it was different. */
  switchTo(state) {
    const hasChanged = state !== this.state;
    this.state = state;
    return hasChanged;
  }
}

export class Resistor extends Element {
  constructor(a, b, ohms) {
    super([a, b]);
    this.ohms = ohms;
  }

  stamp(equations) {
    equations.conductance(this.nodes[0], this.nodes[1], 1 / this.ohms);
  }

  amperes(solution) {
    return (solution.voltage(this.nets[0]) - solution.voltage(this.nets[1])) / this.ohms;
  }
}

export class VoltageSource extends Element {
  constructor(plus, minus, volts, ohms) {
    super([plus, minus]);
    this.volts = volts;
    this.ohms = ohms;
  }

  stamp(equations) {
    equations.branch(this.nodes[0], this.nodes[1], this.volts, this.ohms);
  }

  /** Current delivered by the source. */
  amperes(solution) {
    return (this.volts - solution.voltage(this.nets[0]) + solution.voltage(this.nets[1])) / this.ohms;
  }
}

/** Current draw set from outside (e.g. a motor winding during one simulation step). */
export class CurrentLoad extends Element {
  constructor(from, to, amperes) {
    super([from, to]);
    this.input = amperes;
  }

  stamp(equations) {
    equations.constantCurrent(this.nodes[0], this.nodes[1], this.input.value);
  }
}

const OPEN_SWITCH_OHMS = 1e9;

export class Switch extends Element {
  constructor(a, b, { closedOhms, isClosed }) {
    super([a, b]);
    Object.assign(this, { closedOhms, isClosed });
  }

  stamp(equations) {
    equations.conductance(this.nodes[0], this.nodes[1], 1 / (this.isClosed ? this.closedOhms : OPEN_SWITCH_OHMS));
  }
}

const OPEN_DRAIN_OHMS = 100;

/** An output that only pulls the line to ground (Input = 0) or releases it. */
export class OpenDrainOutput extends Element {
  constructor(net, ground, drive) {
    super([net, ground]);
    this.input = drive;
  }

  stamp(equations) {
    if (this.input.value === 0) equations.conductance(this.nodes[0], this.nodes[1], 1 / OPEN_DRAIN_OHMS);
  }
}

export class Capacitor extends Element {
  constructor(a, b, farads) {
    super([a, b]);
    this.farads = farads;
    this.volts = 0;
  }

  stamp(equations) {
    if (equations.stepSeconds === Infinity) return;
    equations.branch(this.nodes[0], this.nodes[1], this.volts, equations.stepSeconds / this.farads);
  }

  remember(voltages) {
    this.volts = voltages[this.nodes[0]] - voltages[this.nodes[1]];
  }
}

export class Diode extends Element {
  constructor(anode, cathode, { forwardVolts, ohms, breakdownVolts = Infinity }) {
    super([anode, cathode]);
    Object.assign(this, { forwardVolts, ohms, breakdownVolts, state: 'off' });
  }

  stamp(equations) {
    const [anode, cathode] = this.nodes;
    if (this.state === 'forward') equations.branch(anode, cathode, this.forwardVolts, this.ohms);
    if (this.state === 'breakdown') equations.branch(anode, cathode, -this.breakdownVolts, this.ohms);
  }

  updateState(voltages) {
    const volts = voltages[this.nodes[0]] - voltages[this.nodes[1]];
    if (volts > this.forwardVolts) return this.switchTo('forward');
    if (volts < -this.breakdownVolts) return this.switchTo('breakdown');
    return this.switchTo('off');
  }

  amperes(solution) {
    const volts = solution.voltage(this.nets[0]) - solution.voltage(this.nets[1]);
    if (this.state === 'forward') return (volts - this.forwardVolts) / this.ohms;
    if (this.state === 'breakdown') return (volts + this.breakdownVolts) / this.ohms;
    return 0;
  }
}

const PHOTOTRANSISTOR_SATURATION_VOLTS = 0.15;
const PHOTOTRANSISTOR_SATURATION_OHMS = 10;

/** Phototransistor: light-dependent current, limited by saturation when the collector–emitter voltage runs out. */
export class Phototransistor extends Element {
  constructor(collector, emitter, light) {
    super([collector, emitter]);
    this.input = light;
    this.state = 'active';
  }

  get lightAmperes() {
    return this.input.value;
  }

  stamp(equations) {
    const [collector, emitter] = this.nodes;
    if (this.state === 'active') equations.constantCurrent(collector, emitter, this.lightAmperes);
    if (this.state === 'saturated') equations.branch(collector, emitter, PHOTOTRANSISTOR_SATURATION_VOLTS, PHOTOTRANSISTOR_SATURATION_OHMS);
  }

  updateState(voltages) {
    const volts = voltages[this.nodes[0]] - voltages[this.nodes[1]];
    const availableAmperes = (volts - PHOTOTRANSISTOR_SATURATION_VOLTS) / PHOTOTRANSISTOR_SATURATION_OHMS;
    if (availableAmperes <= 0) return this.switchTo(this.state === 'active' && this.lightAmperes > 0 ? 'saturated' : 'off');
    return this.switchTo(availableAmperes < this.lightAmperes ? 'saturated' : 'active');
  }
}

const MOSFET_THRESHOLD_VOLTS = 1.8;
const MOSFET_ON_OHMS = 3;
const MOSFET_TRANSCONDUCTANCE = 0.1;
const MOSFET_BODY_DIODE = { forwardVolts: 0.8, ohms: 1 };

/** N-MOS transistor (2N7002): ohmic or saturated, with a body diode from source to drain. */
export class NChannelMosfet extends Element {
  constructor({ gate, source, drain }) {
    super([gate, source, drain]);
    this.state = 'off';
    this.bodyDiode = new Diode(source, drain, MOSFET_BODY_DIODE);
  }

  connect(indexOf) {
    super.connect(indexOf);
    this.bodyDiode.connect(indexOf);
  }

  stamp(equations) {
    const [gate, source, drain] = this.nodes;
    if (this.state === 'ohmic') equations.conductance(drain, source, 1 / MOSFET_ON_OHMS);
    if (this.state === 'saturated') {
      equations.controlledCurrent(drain, source, gate, source, MOSFET_TRANSCONDUCTANCE);
      equations.constantCurrent(drain, source, -MOSFET_TRANSCONDUCTANCE * MOSFET_THRESHOLD_VOLTS);
    }
    this.bodyDiode.stamp(equations);
  }

  updateState(voltages) {
    const [gate, source, drain] = this.nodes.map((node) => voltages[node]);
    const hasDiodeChanged = this.bodyDiode.updateState(voltages);
    const overdrive = gate - source - MOSFET_THRESHOLD_VOLTS;
    const isOhmic = (drain - source) / MOSFET_ON_OHMS <= MOSFET_TRANSCONDUCTANCE * overdrive;
    const channelState = isOhmic ? 'ohmic' : 'saturated';
    return this.switchTo(overdrive <= 0 ? 'off' : channelState) || hasDiodeChanged;
  }
}

const AMPLIFIER_GAIN = 1e5;
const AMPLIFIER_OUTPUT_OHMS = 50;
const AMPLIFIER_HEADROOM_VOLTS = 1.4;
const AMPLIFIER_LOW_VOLTS = 0.005;
const AMPLIFIER_MINIMUM_SUPPLY_VOLTS = 3;

/** LM324-class op amp: the output goes down to ground but does not reach the positive supply. */
export class OperationalAmplifier extends Element {
  constructor({ plus, minus, output, positiveSupply, negativeSupply }) {
    super([plus, minus, output, positiveSupply, negativeSupply]);
    this.state = 'linear';
    this.isPowered = true;
  }

  stamp(equations) {
    if (!this.isPowered) return;
    const [plus, minus, output, positiveSupply, negativeSupply] = this.nodes;
    const siemens = 1 / AMPLIFIER_OUTPUT_OHMS;
    if (this.state === 'linear') {
      equations.controlledCurrent(positiveSupply, output, plus, minus, siemens * AMPLIFIER_GAIN);
      equations.controlledCurrent(positiveSupply, output, negativeSupply, output, siemens);
    }
    if (this.state === 'high') equations.branch(positiveSupply, output, AMPLIFIER_HEADROOM_VOLTS, AMPLIFIER_OUTPUT_OHMS);
    if (this.state === 'low') equations.branch(output, negativeSupply, AMPLIFIER_LOW_VOLTS, AMPLIFIER_OUTPUT_OHMS);
  }

  updateLogic(voltages) {
    const [, , , positiveSupply, negativeSupply] = this.nodes.map((node) => voltages[node]);
    const wasPowered = this.isPowered;
    this.isPowered = positiveSupply - negativeSupply > AMPLIFIER_MINIMUM_SUPPLY_VOLTS;
    return this.isPowered !== wasPowered;
  }

  updateState(voltages) {
    if (!this.isPowered) return false;
    const [plus, minus, , positiveSupply, negativeSupply] = this.nodes.map((node) => voltages[node]);
    const demandedVolts = AMPLIFIER_GAIN * (plus - minus);
    if (demandedVolts > positiveSupply - negativeSupply - AMPLIFIER_HEADROOM_VOLTS) return this.saturate('high');
    return demandedVolts < AMPLIFIER_LOW_VOLTS ? this.saturate('low') : this.switchTo('linear');
  }

  /** From one saturation to the other only through linear operation; otherwise the feedback would oscillate forever. */
  saturate(side) {
    const isAtOppositeSide = this.state !== 'linear' && this.state !== side;
    return this.switchTo(isAtOppositeSide ? 'linear' : side);
  }
}

const LOGIC_OUTPUT_OHMS = 40;
const LOGIC_MINIMUM_SUPPLY_VOLTS = 2;
const CLAMP_DIODE = { forwardVolts: 0.6, ohms: 30 };
/** 74HC14 thresholds as a fraction of the supply (typically 2.5 V and 1.6 V at 4.5 V). */
export const TYPICAL_SCHMITT_THRESHOLDS = { rising: 0.555, falling: 0.355 };

/** PIC16F886 output resistances (DS40001291H p. 245, D080 and D090: 0.6 V at 8.5 mA and VDD − 0.7 V at 3 mA). */
const PIN_HIGH_OHMS = 230;
const PIN_LOW_OHMS = 70;
/** The MCLR/RE3 pin accepts the programming voltage, so it has no diode to the supply. */
const HIGH_VOLTAGE_PIN = 'RE3';

/** A microcontroller pin: an output with the resistance of its transistors, or an input; Input takes 0, 1 or RELEASED. */
export class LogicPin extends Element {
  constructor({ name, pin, positiveSupply, negativeSupply, drive = new Input(RELEASED) }) {
    super([pin, positiveSupply, negativeSupply]);
    this.name = name;
    this.input = drive;
    this.clamps = [new Diode(negativeSupply, pin, CLAMP_DIODE)];
    if (name !== HIGH_VOLTAGE_PIN) this.clamps.push(new Diode(pin, positiveSupply, CLAMP_DIODE));
  }

  connect(indexOf) {
    super.connect(indexOf);
    for (const clamp of this.clamps) clamp.connect(indexOf);
  }

  stamp(equations) {
    const [pin, positiveSupply, negativeSupply] = this.nodes;
    if (this.input.value === 1) equations.conductance(positiveSupply, pin, 1 / PIN_HIGH_OHMS);
    if (this.input.value === 0) equations.conductance(pin, negativeSupply, 1 / PIN_LOW_OHMS);
    for (const clamp of this.clamps) clamp.stamp(equations);
  }

  updateState(voltages) {
    return this.clamps.map((clamp) => clamp.updateState(voltages)).includes(true);
  }

  /** Current flowing out of the pin: through the output transistor and the diodes. */
  amperes(solution) {
    const [pin, positiveSupply, negativeSupply] = this.nets.map((net) => solution.voltage(net));
    const driven = { 1: (positiveSupply - pin) / PIN_HIGH_OHMS, 0: (negativeSupply - pin) / PIN_LOW_OHMS }[this.input.value] ?? 0;
    const [lower, upper] = this.clamps.map((clamp) => clamp.amperes(solution));
    return driven + lower - (upper ?? 0);
  }
}

export class SchmittInverter extends Element {
  constructor({ input, output, positiveSupply, negativeSupply, thresholds = TYPICAL_SCHMITT_THRESHOLDS }) {
    super([input, output, positiveSupply, negativeSupply]);
    this.thresholds = thresholds;
    this.state = 'high';
    /** The result depends on the previous state, so islands.js caches it together with the inputs. */
    this.hasMemory = true;
    this.inputClamps = [new Diode(input, positiveSupply, CLAMP_DIODE), new Diode(negativeSupply, input, CLAMP_DIODE)];
  }

  connect(indexOf) {
    super.connect(indexOf);
    for (const clamp of this.inputClamps) clamp.connect(indexOf);
  }

  stamp(equations) {
    const [, output, positiveSupply, negativeSupply] = this.nodes;
    if (this.state === 'high') equations.conductance(positiveSupply, output, 1 / LOGIC_OUTPUT_OHMS);
    if (this.state === 'low') equations.conductance(output, negativeSupply, 1 / LOGIC_OUTPUT_OHMS);
    for (const clamp of this.inputClamps) clamp.stamp(equations);
  }

  updateState(voltages) {
    return this.inputClamps.map((clamp) => clamp.updateState(voltages)).includes(true);
  }

  updateLogic(voltages) {
    return this.switchTo(this.nextState(voltages));
  }

  nextState(voltages) {
    const [input, , positiveSupply, negativeSupply] = this.nodes.map((node) => voltages[node]);
    const supplyVolts = positiveSupply - negativeSupply;
    if (supplyVolts < LOGIC_MINIMUM_SUPPLY_VOLTS) return 'unpowered';
    if (input - negativeSupply > this.thresholds.rising * supplyVolts) return 'low';
    if (input - negativeSupply < this.thresholds.falling * supplyVolts) return 'high';
    return this.state === 'unpowered' ? 'high' : this.state;
  }
}

const REGULATOR_VOLTS = 5;
const REGULATOR_OUTPUT_OHMS = 0.02;
const REGULATOR_DROPOUT_VOLTS = 1.5;
const REGULATOR_DROPOUT_OHMS = 1.2;
const REGULATOR_LIMIT_AMPERES = 0.7;
const REGULATOR_QUIESCENT_OHMS = 2000;

/** 78M05 regulator: regulates, drops out at a low input, limits current and does not conduct backwards. */
export class LinearRegulator extends Element {
  constructor({ input, output, ground }) {
    super([input, output, ground]);
    this.state = 'regulating';
  }

  stamp(equations) {
    const [input, output, ground] = this.nodes;
    equations.conductance(input, ground, 1 / REGULATOR_QUIESCENT_OHMS);
    if (this.state === 'regulating') {
      equations.controlledCurrent(input, output, ground, output, 1 / REGULATOR_OUTPUT_OHMS);
      equations.constantCurrent(input, output, REGULATOR_VOLTS / REGULATOR_OUTPUT_OHMS);
    }
    if (this.state === 'dropout') equations.branch(input, output, REGULATOR_DROPOUT_VOLTS, REGULATOR_DROPOUT_OHMS);
    if (this.state === 'limited') equations.constantCurrent(input, output, REGULATOR_LIMIT_AMPERES);
  }

  /** Transitions only between neighbouring segments of the characteristic; a jump "off" ↔ "limiting" would never end. */
  updateState(voltages) {
    const [input, output, ground] = this.nodes.map((node) => voltages[node]);
    const regulated = (REGULATOR_VOLTS + ground - output) / REGULATOR_OUTPUT_OHMS;
    const available = (input - output - REGULATOR_DROPOUT_VOLTS) / REGULATOR_DROPOUT_OHMS;
    const slope = regulated <= available ? 'regulating' : 'dropout';
    const demandedAmperes = Math.min(regulated, available);
    if (demandedAmperes <= 0) return this.switchTo(this.state === slope || this.state === 'off' ? 'off' : slope);
    if (demandedAmperes >= REGULATOR_LIMIT_AMPERES) return this.switchTo(this.state === 'off' ? slope : 'limited');
    return this.switchTo(slope);
  }

  watts(solution) {
    const [input, output] = this.nets.map((net) => solution.voltage(net));
    return (input - output) * this.amperes(solution);
  }

  amperes(solution) {
    const [input, output, ground] = this.nets.map((net) => solution.voltage(net));
    if (this.state === 'regulating') return (REGULATOR_VOLTS + ground - output) / REGULATOR_OUTPUT_OHMS;
    if (this.state === 'dropout') return (input - output - REGULATOR_DROPOUT_VOLTS) / REGULATOR_DROPOUT_OHMS;
    return this.state === 'limited' ? REGULATOR_LIMIT_AMPERES : 0;
  }
}

const BRIDGE_INPUT_THRESHOLD_VOLTS = 1.9;
const BRIDGE_MINIMUM_LOGIC_VOLTS = 4.4;
/** L293D drops (ST, VCEsat typ. 1.4 V and 1.2 V at 0.6 A) split into a fixed part and a resistance. */
const BRIDGE_SOURCE_DROP = { forwardVolts: 0.9, ohms: 0.8 };
const BRIDGE_SINK_DROP = { forwardVolts: 0.8, ohms: 0.7 };
const BRIDGE_CLAMP = { forwardVolts: 1, ohms: 0.5 };

/** One L293D channel: a high-side or low-side transistor, both with protection diodes to the supply and ground. */
export class HalfBridge extends Element {
  constructor({ input, enable, output, motorSupply, logicSupply, ground }) {
    super([input, enable, output, motorSupply, logicSupply, ground]);
    this.state = 'disabled';
    this.source = new Diode(motorSupply, output, BRIDGE_SOURCE_DROP);
    this.sink = new Diode(output, ground, BRIDGE_SINK_DROP);
    this.clamps = [new Diode(output, motorSupply, BRIDGE_CLAMP), new Diode(ground, output, BRIDGE_CLAMP)];
  }

  connect(indexOf) {
    super.connect(indexOf);
    for (const diode of [this.source, this.sink, ...this.clamps]) diode.connect(indexOf);
  }

  get activeDiodes() {
    if (this.state === 'high') return [this.source, ...this.clamps];
    return this.state === 'low' ? [this.sink, ...this.clamps] : this.clamps;
  }

  stamp(equations) {
    for (const diode of this.activeDiodes) diode.stamp(equations);
  }

  updateState(voltages) {
    return this.activeDiodes.map((diode) => diode.updateState(voltages)).includes(true);
  }

  updateLogic(voltages) {
    const [input, enable, , , logicSupply, ground] = this.nodes.map((node) => voltages[node]);
    const isActive = logicSupply - ground > BRIDGE_MINIMUM_LOGIC_VOLTS && enable - ground > BRIDGE_INPUT_THRESHOLD_VOLTS;
    const drivenState = input - ground > BRIDGE_INPUT_THRESHOLD_VOLTS ? 'high' : 'low';
    return this.switchTo(isActive ? drivenState : 'disabled');
  }
}
