/** A DC motor with a gearbox, the telescope axis and two encoders. */

export const MOTOR_COUNTS_PER_REVOLUTION = 1_620_000;
export const MOTOR_COUNTS_PER_DEGREE = MOTOR_COUNTS_PER_REVOLUTION / 360;
const MOTOR_COUNTS_PER_AXIS_COUNT = 137.8958;

/**
 * The motor parameters are assumed, because nobody has measured them: chosen so that the top speed comes out slightly above
 * the 3.75°/s the firmware requires, and the firmware's controller ran stably with this motor.
 */
export const TYPICAL_MOTOR = Object.freeze({
  windingOhms: 12,
  windingHenries: 0.003,
  backEmfVoltsPerCountRate: 3.8e-4,
  frictionAmperes: 0.15,
  mechanicalTimeConstantSeconds: 0.02,
});

const SMALLEST_AMPERES = 1e-6;

/** Successive states of a sensor pair; the first of the pair leads the second when moving in the positive direction. */
const QUADRATURE = [[false, false], [true, false], [true, true], [false, true]];

export class AxisMechanics {
  /** `isMirrored`: the motor is mounted mirrored (altitude), so a positive angle is a rotation the other way. */
  constructor({ isMirrored = false, isJammed = false, motor = TYPICAL_MOTOR } = {}) {
    this.motor = motor;
    this.windingTimeConstantSeconds = motor.windingHenries / motor.windingOhms;
    this.accelerationPerAmpere = motor.windingOhms / (motor.backEmfVoltsPerCountRate * motor.mechanicalTimeConstantSeconds);
    this.axisSign = isMirrored ? -1 : 1;
    this.isJammed = isJammed;
    this.amperes = 0;
    this.countsPerSecond = 0;
    this.motorCounts = 0;
    this.handCounts = 0;
    /** The speed at which someone turns the telescope by hand: the clutch slips, so the motor and its encoder stand still. */
    this.handDegreesPerSecond = 0;
  }

  /** One PWM period: `drive` is segments { fraction, voltsAt(amperes) } with the voltage across the winding. */
  advance(seconds, drive) {
    this.energize(seconds, drive);
    this.move(seconds);
  }

  /** Winding current and speed; called once per PWM period. */
  energize(seconds, drive) {
    const averageAmperes = this.driveWinding(seconds, drive);
    if (this.isJammed) this.countsPerSecond = 0;
    else this.accelerate(seconds, averageAmperes);
  }

  move(seconds) {
    this.motorCounts += this.countsPerSecond * seconds;
    this.handCounts += this.axisSign * this.handDegreesPerSecond * MOTOR_COUNTS_PER_DEGREE * seconds;
  }

  driveWinding(seconds, drive) {
    let charge = 0;
    for (const { fraction, voltsAt } of drive) {
      if (fraction > 0) charge += this.conduct(seconds * fraction, voltsAt);
    }
    return charge / seconds;
  }

  /** Exponential current rise; when it crosses zero the current stops, unless the bridge forces the opposite one. */
  conduct(seconds, voltsAt) {
    const direction = this.currentDirection(voltsAt);
    if (direction === 0) return 0;
    const drivingVolts = voltsAt(direction * Math.max(Math.abs(this.amperes), SMALLEST_AMPERES)) - this.backEmfVolts;
    const finalAmperes = drivingVolts / this.motor.windingOhms;
    const before = this.amperes;
    const after = finalAmperes + (before - finalAmperes) * Math.exp(-seconds / this.windingTimeConstantSeconds);
    const crossesZero = before !== 0 && after * before < 0;
    this.amperes = crossesZero ? 0 : after;
    return ((before + this.amperes) / 2) * seconds;
  }

  currentDirection(voltsAt) {
    if (this.amperes !== 0) return Math.sign(this.amperes);
    if (voltsAt(SMALLEST_AMPERES) > this.backEmfVolts) return 1;
    return voltsAt(-SMALLEST_AMPERES) < this.backEmfVolts ? -1 : 0;
  }

  get backEmfVolts() {
    return this.countsPerSecond * this.motor.backEmfVoltsPerCountRate;
  }

  accelerate(seconds, averageAmperes) {
    const { frictionAmperes } = this.motor;
    const isStanding = this.countsPerSecond === 0;
    if (isStanding && Math.abs(averageAmperes) <= frictionAmperes) return;
    const frictionSign = isStanding ? Math.sign(averageAmperes) : Math.sign(this.countsPerSecond);
    const change = (averageAmperes - frictionSign * frictionAmperes) * this.accelerationPerAmpere * seconds;
    const next = this.countsPerSecond + change;
    const stops = !isStanding && next * this.countsPerSecond <= 0 && Math.abs(averageAmperes) <= frictionAmperes;
    this.countsPerSecond = stops ? 0 : next;
  }

  get axisDegrees() {
    return (this.axisSign * (this.motorCounts + this.handCounts)) / MOTOR_COUNTS_PER_DEGREE;
  }

  /** Which phototransistors are lit. On the axis sensor B leads A, on the motor A leads B. */
  get lights() {
    const [motorA, motorB] = quadratureState(this.motorCounts);
    const [axisB, axisA] = quadratureState((this.motorCounts + this.handCounts) / MOTOR_COUNTS_PER_AXIS_COUNT);
    return { motorA, motorB, axisA, axisB };
  }
}

const quadratureState = (counts) => QUADRATURE[((Math.floor(counts) % 4) + 4) % 4];
