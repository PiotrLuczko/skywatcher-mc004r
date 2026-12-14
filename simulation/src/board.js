/** The processor on the board: PIC power and reset, and the exchange of levels between its pins and the circuit. */
import { RELEASED } from './levels.js';
import { Pic16F886 } from './pic16f886.js';

export const CYCLES_PER_SECOND = 5_000_000;

/** PWRT: 64 ms after power returns (CONFIG1 bit 4 = 0). */
const POWER_UP_CYCLES = 0.064 * CYCLES_PER_SECOND;
/** CONFIG2 bit BOR4V = 1. */
const BROWN_OUT_VOLTS = 4;
const RESET_RELEASE_FRACTION = 0.8;

const OUTPUT_PINS = ['RC0', 'RC1', 'RC2', 'RC3', 'RC4', 'RC5', 'RC6', 'RA5'];
const PWM_PINS = new Set(['RC1', 'RC2']);

const ttlLevel = (volts, supplyVolts, previous) => levelFor(volts, 0.8, 2, previous);
const schmittLevel = (volts, supplyVolts, previous) => levelFor(volts, 0.2 * supplyVolts, 0.8 * supplyVolts, previous);
/** Inputs read by the firmware and their thresholds (DS40001291H p. 245, D030–D041). */
const INPUT_PINS = {
  RA0: ttlLevel, RA1: ttlLevel, RA2: ttlLevel, RA3: ttlLevel, RA4: schmittLevel,
  RB0: ttlLevel, RB1: ttlLevel, RB2: ttlLevel, RB3: ttlLevel, RB4: ttlLevel, RB5: ttlLevel, RB6: ttlLevel, RB7: ttlLevel,
  RC7: schmittLevel,
};

function levelFor(volts, low, high, previous) {
  if (volts <= low) return 0;
  return volts >= high ? 1 : previous;
}

export class BoardComputer {
  /** `connections`: the result of picConnections() for this board's parts. */
  constructor({ name, firmware, connections, electrical }) {
    this.name = name;
    this.firmware = firmware;
    this.electrical = electrical;
    this.eeprom = firmware.eeprom.slice();
    this.inputs = Object.entries(INPUT_PINS).filter(([pin]) => connections.pinNets[pin])
      .map(([pin, toLevel]) => ({ pin, toLevel, readVolts: electrical.probe(`${name}:${connections.pinNets[pin]}`), level: 0, volts: NaN }));
    this.readSupplyVolts = electrical.probe(`${name}:${connections.supplyNet}`);
    this.readResetVolts = electrical.probe(`${name}:${connections.pinNets.RE3}`);
    this.hasClock = connections.hasCrystal;
    this.processor = null;
    this.startCycle = Infinity;
  }

  get isRunning() {
    return this.processor !== null;
  }

  /** Turns the processor on or off after every power change. */
  updatePower(cycle) {
    const supplyVolts = this.readSupplyVolts();
    const isReleasedFromReset = this.readResetVolts() > RESET_RELEASE_FRACTION * supplyVolts;
    const canRun = supplyVolts > BROWN_OUT_VOLTS && isReleasedFromReset && this.hasClock;
    this.supplyVolts = supplyVolts;
    if (!canRun) this.stop();
    else if (this.startCycle === Infinity) this.startCycle = cycle + POWER_UP_CYCLES;
  }

  stop() {
    this.processor = null;
    this.startCycle = Infinity;
    for (const pin of OUTPUT_PINS) this.electrical.inputs[this.name].pins[pin].set(RELEASED);
  }

  run(untilCycle) {
    if (untilCycle < this.startCycle) return;
    if (!this.isRunning) this.start();
    this.processor.run(untilCycle - this.startCycle);
  }

  start() {
    this.processor = new Pic16F886({ program: this.firmware.program, eeprom: this.eeprom });
    this.publishedRevision = -1;
    for (const input of this.inputs) input.volts = NaN;
    this.readInputs();
  }

  /** Output levels to the circuit. PWM pins are handled by the motor drive, because in a static circuit they have no single level. */
  publishOutputs() {
    if (!this.isRunning || this.processor.outputRevision === this.publishedRevision) return;
    this.publishedRevision = this.processor.outputRevision;
    const { pins } = this.electrical.inputs[this.name];
    for (const pin of OUTPUT_PINS) if (!PWM_PINS.has(pin)) pins[pin].set(this.processor.pinDrive(pin));
  }

  readInputs() {
    if (!this.isRunning) return;
    for (const input of this.inputs) {
      const volts = input.readVolts();
      if (volts === input.volts) continue;
      input.volts = volts;
      input.level = input.toLevel(volts, this.supplyVolts, input.level);
      this.processor.setInput(input.pin, input.level);
    }
  }

  /** PWM duty cycles of both bridge inputs (0…1); a stopped processor forces nothing. */
  get bridgeDuties() {
    return this.isRunning ? { RC1: this.processor.pinDrive('RC1'), RC2: this.processor.pinDrive('RC2') } : { RC1: 0, RC2: 0 };
  }

  get isMotorEnabled() {
    return this.isRunning && this.processor.pinDrive('RC0') === 1;
  }
}
