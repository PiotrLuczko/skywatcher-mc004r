/** The whole telescope over time: two processors, the circuit, motors with encoders and the hand controller, advanced in a common step. */
import { BoardComputer, CYCLES_PER_SECOND } from './board.js';
import { BOARDS, ElectricalSystem } from './electrical.js';
import { HandController } from './handcontroller.js';
import { AxisMechanics, TYPICAL_MOTOR } from './mechanics.js';
import { MotorDrive } from './motordrive.js';
import { picConnections } from './parts.js';

const STEP_CYCLES = 64;
const PWM_PERIOD_CYCLES = 256;
const SUPPLY_REFRESH_CYCLES = 100_000;
/** Current of a lit phototransistor. Unknown (nobody has measured it), so it is a parameter. */
const DEFAULT_SENSOR_AMPERES = 0.001;
const LINE_HIGH_VOLTS = 2.5;

export class Telescope {
  /** `boards`: { ALT: parts, AZ: parts }. */
  constructor({ firmware, boards, sensorAmperes = DEFAULT_SENSOR_AMPERES, shorts = [], jammedAxis = null, motor = TYPICAL_MOTOR }) {
    this.cycle = 0;
    this.sensorAmperes = sensorAmperes;
    this.electrical = new ElectricalSystem(boards, { shorts });
    this.mechanics = {
      ALT: new AxisMechanics({ motor, isMirrored: true, isJammed: jammedAxis === 'ALT' }),
      AZ: new AxisMechanics({ motor, isJammed: jammedAxis === 'AZ' }),
    };
    this.computers = Object.fromEntries(BOARDS.map((name) => [name, new BoardComputer({ name, firmware, connections: picConnections(boards[name]), electrical: this.electrical })]));
    this.drives = Object.fromEntries(BOARDS.map((name) => [name, new MotorDrive(name, this.electrical)]));
    const readLineVolts = this.electrical.probe('ALT:HC_TXRX');
    this.handController = new HandController({ bus: this.electrical.inputs.handController, isLineHigh: () => readLineVolts() > LINE_HIGH_VOLTS });
    this.refreshSupply();
  }

  get seconds() {
    return this.cycle / CYCLES_PER_SECOND;
  }

  setSupply(supply) {
    this.electrical.setSupply(supply);
    this.refreshSupply();
  }

  advance(seconds) {
    const end = this.cycle + seconds * CYCLES_PER_SECOND;
    while (this.cycle < end) this.step();
  }

  step() {
    this.cycle += STEP_CYCLES;
    for (const name of BOARDS) this.computers[name].run(this.cycle);
    if (this.isHandControllerPowered) this.handController.advance(this.cycle);
    for (const name of BOARDS) this.computers[name].publishOutputs();
    if (this.cycle % PWM_PERIOD_CYCLES === 0) this.driveMotors();
    for (const name of BOARDS) this.moveAxis(name);
    for (const name of BOARDS) this.computers[name].readInputs();
    if (this.cycle >= this.nextSupplyRefresh) this.refreshSupply();
  }

  driveMotors() {
    for (const name of BOARDS) {
      const segments = this.drives[name].segments(this.computers[name]);
      this.mechanics[name].energize(PWM_PERIOD_CYCLES / CYCLES_PER_SECOND, segments);
    }
  }

  moveAxis(name) {
    const mechanics = this.mechanics[name];
    mechanics.move(STEP_CYCLES / CYCLES_PER_SECOND);
    const inputs = this.electrical.inputs[name].lights;
    for (const [sensor, isLit] of Object.entries(mechanics.lights)) inputs[sensor].set(isLit ? this.sensorAmperes : 0);
  }

  /** Supply voltages change slowly, so the full circuit only needs recomputing every 20 ms. */
  refreshSupply() {
    for (const name of BOARDS) this.drives[name].loadSupply(this.computers[name], this.mechanics[name].amperes);
    const haveRailsChanged = this.electrical.refreshSupply();
    if (haveRailsChanged) for (const name of BOARDS) this.drives[name].forgetVolts();
    this.updatePower();
    this.nextSupplyRefresh = this.cycle + SUPPLY_REFRESH_CYCLES;
  }

  updatePower() {
    this.isHandControllerPowered = this.electrical.solution.voltage('HC:12V') > HAND_CONTROLLER_MINIMUM_VOLTS;
    for (const name of BOARDS) this.computers[name].updatePower(this.cycle);
  }

  // ------------------------------------------------------------------ synchronous actions (tests and scenarios)

  /** Runs a hand controller action to completion. */
  run(script, { limitSeconds = 120 } = {}) {
    this.handController.enqueue(script);
    const end = this.cycle + limitSeconds * CYCLES_PER_SECOND;
    while (this.handController.isBusy) {
      if (this.cycle > end) throw new Error('The hand controller action did not finish in the allotted time');
      this.step();
    }
  }

  /** One command; returns the reply, or null when there was none. */
  exchange(command) {
    if (!this.isHandControllerPowered) return null;
    this.run(this.handController.single(command));
    return this.handController.result;
  }
}

const HAND_CONTROLLER_MINIMUM_VOLTS = 7;
