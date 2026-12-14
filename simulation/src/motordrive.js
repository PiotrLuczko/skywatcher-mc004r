/**
 * Voltage across the motor winding during a PWM period. Both PWM channels start the period together with a high level, so the period
 * splits into at most three segments with constant bridge input levels.
 */

/** The current is rounded so that the bridge voltages can be cached. */
const CURRENT_QUANTUM_AMPERES = 0.02;

export class MotorDrive {
  constructor(name, electrical) {
    this.name = name;
    this.electrical = electrical;
    this.inputs = electrical.inputs[name];
    this.knownVolts = new Map();
  }

  /** Segments of the PWM period for AxisMechanics.energize(). */
  segments({ bridgeDuties }) {
    const { RC1, RC2 } = bridgeDuties;
    const shorter = Math.min(RC1, RC2);
    const longer = Math.max(RC1, RC2);
    const aloneLevels = RC1 > RC2 ? [1, 0] : [0, 1];
    return [
      { fraction: shorter, voltsAt: (amperes) => this.volts([1, 1], amperes) },
      { fraction: longer - shorter, voltsAt: (amperes) => this.volts(aloneLevels, amperes) },
      { fraction: 1 - longer, voltsAt: (amperes) => this.volts([0, 0], amperes) },
    ];
  }

  volts(levels, amperes) {
    const quanta = Math.sign(amperes) * Math.ceil(Math.abs(amperes) / CURRENT_QUANTUM_AMPERES);
    const key = `${this.inputs.pins.RC0.value}${levels[0]}${levels[1]}${quanta}`;
    let volts = this.knownVolts.get(key);
    if (volts === undefined) {
      this.setBridge(levels, quanta * CURRENT_QUANTUM_AMPERES);
      volts = this.electrical.motorVolts(this.name);
      this.knownVolts.set(key, volts);
    }
    return volts;
  }

  setBridge([levelB, levelA], amperes) {
    this.inputs.pins.RC1.set(levelB);
    this.inputs.pins.RC2.set(levelA);
    this.inputs.motorAmperes.set(amperes);
  }

  /** Sets the circuit to the state in which the motor loads the supply: the driving segment and the average current drawn from 12 V. */
  loadSupply({ bridgeDuties: { RC1, RC2 } }, amperes) {
    this.setBridge([Number(RC1 > 0), Number(RC2 > 0)], amperes * Math.max(RC1, RC2));
  }

  forgetVolts() {
    this.knownVolts.clear();
  }
}
