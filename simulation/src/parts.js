/** Electrical models of the board parts: reference and value from the design -> circuit elements. Parameter sources: README.md. */
import {
  Capacitor, Diode, HalfBridge, LinearRegulator, LogicPin, NChannelMosfet, OperationalAmplifier, Resistor, SchmittInverter,
} from './elements.js';

const LED_FORWARD_VOLTS = { green: 2.0, yellow: 1.9, red: 1.75 };
const LED_OHMS = 25;

const bidirectionalTransil = (breakdownVolts) => ({ forwardVolts: breakdownVolts, ohms: 1.5, breakdownVolts });
const DIODE_MODELS = {
  SS34: { forwardVolts: 0.28, ohms: 0.07, breakdownVolts: 45 },
  SMBJ18A: { forwardVolts: 0.75, ohms: 0.3, breakdownVolts: 21 },
  SMAJ18CA: bidirectionalTransil(21),
  'SMAJ6.0A': { forwardVolts: 0.75, ohms: 0.3, breakdownVolts: 7 },
  '1N4148W': { forwardVolts: 0.62, ohms: 5, breakdownVolts: 100 },
  BAT54: { forwardVolts: 0.24, ohms: 10, breakdownVolts: 32 },
  S1M: { forwardVolts: 0.75, ohms: 0.1, breakdownVolts: 1100 },
};

/** Cold resistances; `holdAmperes` is the current the fuse still carries without tripping. */
export const FUSE_MODELS = {
  'PTC 1812 2,0 A': { ohms: 0.06, holdAmperes: 2 },
  'PTC 1812 1,5 A': { ohms: 0.08, holdAmperes: 1.5 },
  'PTC 1812 0,75 A': { ohms: 0.2, holdAmperes: 0.75 },
  'PTC 1206 0,5 A': { ohms: 0.4, holdAmperes: 0.5 },
  'PTC 1206 0,2 A': { ohms: 1.5, holdAmperes: 0.2 },
  'SF-1206F500 (5 A)': { ohms: 0.01, holdAmperes: 5 },
};

const FERRITE_OHMS = { 'ferrite 600R 0805': 0.25, 'power ferrite 120R 0805': 0.03 };
const CLOSED_LINK_OHMS = 0.02;

/** Pins of U5 in the SOIC-28 package (DS40001291H p. 4, table 1). */
const PIC_REF = 'U5';
const PIC_PINS = {
  1: 'RE3', 2: 'RA0', 3: 'RA1', 4: 'RA2', 5: 'RA3', 6: 'RA4', 7: 'RA5', 11: 'RC0', 12: 'RC1', 13: 'RC2', 14: 'RC3', 15: 'RC4',
  16: 'RC5', 17: 'RC6', 18: 'RC7', 21: 'RB0', 22: 'RB1', 23: 'RB2', 24: 'RB3', 25: 'RB4', 26: 'RB5', 27: 'RB6', 28: 'RB7',
};
const PIC_SUPPLY_PIN = 20;
const PIC_GROUND_PIN = 8;
const PIC_OSCILLATOR_PINS = [9, 10];
const CRYSTAL_REF = 'Y1';
/** About 4 mA at 20 MHz and 5 V. */
const PIC_CORE_OHMS = 1250;

/** L293DD quiescent current: typically 44 mA from 5 V and up to 6 mA from 12 V. */
const BRIDGE_LOGIC_OHMS = 115;
const BRIDGE_MOTOR_SUPPLY_OHMS = 2000;

const AMPLIFIER_CHANNELS = [[3, 2, 1], [5, 6, 7], [10, 9, 8], [12, 13, 14]];
const INVERTER_CHANNELS = [[1, 2], [3, 4], [5, 6], [9, 8], [11, 10], [13, 12]];

const NO_ELEMENTS = () => [];

/** The first matching pattern decides. Connectors are empty: what plugs into them is added by telescope.js. */
const PART_MODELS = [
  [/^R\d+$/, ({ pins, value }) => [new Resistor(pins[1], pins[2], parseOhms(value))]],
  [/^C\d+$/, ({ pins, value }) => [new Capacitor(pins[1], pins[2], parseFarads(value))]],
  [/^L\d+$/, ({ pins, value }) => [new Resistor(pins[1], pins[2], modelFor(FERRITE_OHMS, value))]],
  [/^F\d+$/, ({ pins, value }) => [new Resistor(pins[1], pins[2], modelFor(FUSE_MODELS, value).ohms)]],
  [/^D\d+$/, ({ pins, value }) => [new Diode(pins[2], pins[1], diodeModel(value))]],
  [/^(J9|J1[3-7]|JP\d+)$/, jumperElements],
  [/^U1$/, ({ pins }) => [new LinearRegulator({ input: pins[1], ground: pins[2], output: pins[3] })]],
  [/^U5$/, picElements],
  [/^U6$/, bridgeElements],
  [/^U7$/, amplifierElements],
  [/^U8$/, inverterElements],
  [/^Q\d+$/, ({ pins }) => [new NChannelMosfet({ gate: pins[1], source: pins[2], drain: pins[3] })]],
  [/^(J\d+|Y1|H\d|TP\d+)$/, NO_ELEMENTS],
];

/** A list of { ref, value, elements } for the fitted parts. `pinDrives`: the processor's output Inputs by pin name. */
export function partsFor(parts, pinDrives = {}) {
  return parts.filter((part) => part.isFitted).map((part) => {
    const { ref, value } = part;
    const model = PART_MODELS.find(([pattern]) => pattern.test(ref));
    if (!model) throw new Error(`No model for part ${ref} (${value})`);
    return { ref, value, elements: model[1]({ ...part, pinDrives }) };
  });
}

/** What the processor is connected to: pin nets by port name, the supply net and whether a crystal is present. */
export function picConnections(parts) {
  const pinsOf = (ref) => parts.find((part) => part.ref === ref && part.isFitted)?.pins ?? {};
  const pins = pinsOf(PIC_REF);
  const crystalNets = new Set(Object.values(pinsOf(CRYSTAL_REF)));
  return {
    pinNets: Object.fromEntries(Object.entries(PIC_PINS).filter(([number]) => pins[number]).map(([number, name]) => [name, pins[number]])),
    supplyNet: pins[PIC_SUPPLY_PIN],
    hasCrystal: PIC_OSCILLATOR_PINS.every((number) => crystalNets.has(pins[number])),
  };
}

function modelFor(models, value) {
  const model = models[value];
  if (model === undefined) throw new Error(`No model for the value "${value}"`);
  return model;
}

function diodeModel(value) {
  const color = value.split(' ')[0];
  return color in LED_FORWARD_VOLTS ? { forwardVolts: LED_FORWARD_VOLTS[color], ohms: LED_OHMS } : modelFor(DIODE_MODELS, value);
}

const OHM_MULTIPLIERS = { R: 1, k: 1e3, M: 1e6 };
const FARAD_MULTIPLIERS = { p: 1e-12, n: 1e-9, u: 1e-6 };

/** A value written with a letter in place of the decimal point: "4k7" = 4700. */
export const parseOhms = (text) => parseScaled(text, /^(\d+)([RkM])(\d*)$/, OHM_MULTIPLIERS);

const parseFarads = (text) => parseScaled(text.split(/[ /]/)[0], /^(\d+)([pnu])(\d*)$/, FARAD_MULTIPLIERS);

function parseScaled(text, pattern, multipliers) {
  const match = pattern.exec(text);
  if (!match) throw new Error(`Unrecognised value "${text}"`);
  const [, whole, unit, fraction] = match;
  return Number(`${whole}.${fraction || 0}`) * multipliers[unit];
}

/**
 * Jumpers: a closed link for each factory copper bridge that is not cut, each soldered link (solder or a wire between two
 * pads) and, when a removable jumper is fitted (`isClosed`), for pins 1-2.
 */
function jumperElements({ ref, pins, bridges = [], cutBridges = [], links = [], isClosed }) {
  const isCut = (pair) => cutBridges.some((cut) => samePair(cut, pair));
  const closedPairs = [...bridges.filter((pair) => !isCut(pair)), ...links, ...(isClosed ? [['1', '2']] : [])];
  return closedPairs.map((pair) => new Resistor(...pair.map((pin) => netOfPin(ref, pins, pin)), CLOSED_LINK_OHMS));
}

const samePair = ([a, b], [c, d]) => (a === c && b === d) || (a === d && b === c);

function netOfPin(ref, pins, pin) {
  if (!pins[pin]) throw new Error(`Pin ${pin} of ${ref} has no net`);
  return pins[pin];
}

function picElements({ pins, pinDrives }) {
  const [positiveSupply, negativeSupply] = [pins[PIC_SUPPLY_PIN], pins[PIC_GROUND_PIN]];
  const logicPins = Object.entries(PIC_PINS).filter(([number]) => pins[number])
    .map(([number, name]) => new LogicPin({ name, pin: pins[number], positiveSupply, negativeSupply, drive: pinDrives[name] }));
  return [...logicPins, new Resistor(positiveSupply, negativeSupply, PIC_CORE_OHMS)];
}

function bridgeElements({ pins }) {
  const shared = { enable: pins[1], motorSupply: pins[10], logicSupply: pins[20], ground: pins[4] };
  return [
    new HalfBridge({ input: pins[2], output: pins[3], ...shared }), new HalfBridge({ input: pins[9], output: pins[8], ...shared }),
    new Resistor(shared.logicSupply, shared.ground, BRIDGE_LOGIC_OHMS), new Resistor(shared.motorSupply, shared.ground, BRIDGE_MOTOR_SUPPLY_OHMS),
  ];
}

function amplifierElements({ pins }) {
  return AMPLIFIER_CHANNELS.map(([plus, minus, output]) => new OperationalAmplifier({
    plus: pins[plus], minus: pins[minus], output: pins[output], positiveSupply: pins[4], negativeSupply: pins[11],
  }));
}

function inverterElements({ pins }) {
  return INVERTER_CHANNELS.map(([input, output]) => new SchmittInverter({
    input: pins[input], output: pins[output], positiveSupply: pins[14], negativeSupply: pins[7],
  }));
}
