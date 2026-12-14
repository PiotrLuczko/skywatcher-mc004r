/**
 * The SynScan hand controller on the protocol side: sends commands bit by bit on the shared line, holds DROP and waits for the reply.
 * Longer actions (move, goto) are generators: they yield successive commands and receive the replies.
 */
import { MOTOR_COUNTS_PER_DEGREE } from './mechanics.js';
import { RELEASED } from './levels.js';

const CYCLES_PER_BIT = 520; // 9600 bit/s at 5 million cycles per second
const REPLY_TIMEOUT_CYCLES = 1_000_000;
const PAUSE_BETWEEN_COMMANDS_CYCLES = 10_000;
const TIMER_FREQUENCY = 19_531;
const HIGH_SPEED_RATIO = 32;
/** Above this speed (128 × sidereal) the fast motion mode is used. */
const FAST_MODE_DEGREES_PER_SECOND = 0.535;
const CARRIAGE_RETURN = '\r';
const POSITION_ZERO = 0x800000;

export const Direction = Object.freeze({ FORWARD: 0, REVERSE: 1 });

export class HandController {
  /** `bus`: { data, drop } line inputs, `isLineHigh()` the line level as the hand controller sees it. */
  constructor({ bus, isLineHigh }) {
    this.bus = bus;
    this.receiver = new SerialReceiver(isLineHigh);
    this.log = [];
    this.scripts = [];
    this.exchange = null;
    this.idleUntil = 0;
  }

  get isBusy() {
    return this.exchange !== null || this.scripts.length > 0;
  }

  enqueue(script) {
    this.scripts.push(script);
  }

  /** A step in simulation time; `cycle` is the current cycle. */
  advance(cycle) {
    if (this.exchange) this.continueExchange(cycle);
    else if (this.scripts.length > 0 && cycle >= this.idleUntil) this.continueScript(cycle);
  }

  continueScript(cycle) {
    const { value: command, done } = this.scripts[0].next(this.lastReply);
    if (done) {
      this.scripts.shift();
      this.lastReply = undefined;
      return;
    }
    this.bus.drop.set(0);
    this.exchange = { command, startCycle: cycle, bits: frameBits(command + CARRIAGE_RETURN), reply: '' };
  }

  continueExchange(cycle) {
    const { bits, startCycle } = this.exchange;
    const bitIndex = Math.floor((cycle - startCycle) / CYCLES_PER_BIT);
    if (bitIndex < bits.length) {
      this.bus.data.set(bits[bitIndex] === 0 ? 0 : RELEASED);
      return;
    }
    if (!this.exchange.isListening) this.startListening(cycle);
    const character = this.receiver.advance(cycle);
    if (character === CARRIAGE_RETURN) this.finishExchange(cycle, this.exchange.reply);
    else if (character !== null) this.exchange.reply += character;
    else if (cycle > this.exchange.deadline) this.finishExchange(cycle, null);
  }

  startListening(cycle) {
    this.bus.data.set(RELEASED);
    this.receiver.reset();
    this.exchange.isListening = true;
    this.exchange.deadline = cycle + REPLY_TIMEOUT_CYCLES;
  }

  finishExchange(cycle, reply) {
    this.bus.drop.set(RELEASED);
    this.log.push({ command: this.exchange.command, reply, cycle });
    this.lastReply = reply;
    this.exchange = null;
    this.idleUntil = cycle + PAUSE_BETWEEN_COMMANDS_CYCLES;
  }

  // ------------------------------------------------------------------ actions

  *single(command) {
    this.result = yield command;
  }

  /** Motion at a constant speed until stop() arrives. */
  *slew(channel, { degreesPerSecond, direction = Direction.FORWARD }) {
    const isFast = degreesPerSecond > FAST_MODE_DEGREES_PER_SECOND;
    const countsPerSecond = degreesPerSecond * MOTOR_COUNTS_PER_DEGREE;
    const period = Math.round(((isFast ? HIGH_SPEED_RATIO : 1) * TIMER_FREQUENCY) / countsPerSecond);
    yield* this.stop(channel);
    yield `:G${channel}${isFast ? 3 : 1}${direction}`;
    yield `:I${channel}${littleEndianHex(period)}`;
    yield `:J${channel}`;
  }

  *stop(channel) {
    yield `:K${channel}`;
    yield* this.waitUntilStopped(channel);
  }

  /** Rotation by a given angle relative to the current position. */
  *goTo(channel, degrees) {
    const counts = Math.round(Math.abs(degrees) * MOTOR_COUNTS_PER_DEGREE);
    yield* this.stop(channel);
    yield `:G${channel}0${degrees < 0 ? Direction.REVERSE : Direction.FORWARD}`;
    yield `:H${channel}${littleEndianHex(counts)}`;
    yield `:J${channel}`;
    yield* this.waitUntilStopped(channel);
  }

  *waitUntilStopped(channel) {
    for (;;) {
      const status = yield `:f${channel}`;
      if (status === null || !isRunning(status)) return;
    }
  }
}

const isRunning = (statusReply) => (Number.parseInt(statusReply[2], 16) & 1) === 1;

/** A 24-bit number in protocol order: least significant byte first. */
export function littleEndianHex(value) {
  return [0, 8, 16].map((shift) => ((value >> shift) & 0xff).toString(16).toUpperCase().padStart(2, '0')).join('');
}

/** The position read ("=…" from the j or d command) in ticks from zero. */
export function parsePosition(reply) {
  const bytes = [1, 3, 5].map((index) => Number.parseInt(reply.slice(index, index + 2), 16));
  return (bytes[0] | (bytes[1] << 8) | (bytes[2] << 16)) - POSITION_ZERO;
}

function frameBits(text) {
  return [...text].flatMap((character) => {
    const code = character.charCodeAt(0);
    return [0, ...Array.from({ length: 8 }, (_, bit) => (code >> bit) & 1), 1];
  });
}

const DATA_BITS = 8;

/** The hand controller's serial receiver: samples the line in the middle of each bit. */
class SerialReceiver {
  constructor(isLineHigh) {
    this.isLineHigh = isLineHigh;
    this.reset();
  }

  reset() {
    this.startCycle = null;
    this.code = 0;
    this.sampledBits = 0;
  }

  /** Returns the received character or null. */
  advance(cycle) {
    if (this.startCycle === null) {
      if (!this.isLineHigh()) this.startCycle = cycle;
      return null;
    }
    const nextSampleCycle = this.startCycle + (this.sampledBits + 1.5) * CYCLES_PER_BIT;
    if (cycle < nextSampleCycle) return null;
    if (this.sampledBits < DATA_BITS) {
      this.code |= Number(this.isLineHigh()) << this.sampledBits;
      this.sampledBits += 1;
      return null;
    }
    const character = String.fromCharCode(this.code);
    this.reset();
    return character;
  }
}
