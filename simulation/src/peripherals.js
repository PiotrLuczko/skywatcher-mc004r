/** PIC16F886 peripherals used by the MC004d firmware: Timer2 with PWM, UART and data EEPROM. Time is counted in instruction cycles. */
import { Eecon1, Pir1, Pir2, Rcsta, Register, T2con, Txsta } from './registers.js';

const NEVER = Infinity;

/** A time counter shared by both PWM channels; the duty cycle is reloaded at the period boundary. */
export class Timer2 {
  constructor(processor) {
    this.processor = processor;
    this.nextEventCycle = NEVER;
    this.periodStart = 0;
    this.matchesToInterrupt = 1;
    this.latchedDuty = { 1: 0, 2: 0 };
  }

  get periodCycles() {
    const prescaler = [1, 4, 16, 16][this.processor.registers[Register.T2CON] & 3];
    return (this.processor.registers[Register.PR2] + 1) * prescaler;
  }

  configure() {
    const isRunning = this.processor.registers[Register.T2CON] & T2con.TMR2ON;
    this.periodStart = this.processor.cycles;
    this.matchesToInterrupt = this.postscaler;
    this.processor.schedule(this, isRunning ? this.periodStart + this.periodCycles : NEVER);
  }

  get postscaler() {
    return ((this.processor.registers[Register.T2CON] >> 3) & 0xf) + 1;
  }

  handleEvent() {
    this.periodStart = this.nextEventCycle;
    this.latchDuties();
    this.matchesToInterrupt -= 1;
    if (this.matchesToInterrupt === 0) {
      this.matchesToInterrupt = this.postscaler;
      this.processor.raise(Register.PIR1, Pir1.TMR2IF);
    }
    this.processor.schedule(this, this.periodStart + this.periodCycles);
  }

  latchDuties() {
    for (const [channel, low, control] of [[1, Register.CCPR1L, Register.CCP1CON], [2, Register.CCPR2L, Register.CCP2CON]]) {
      const { registers } = this.processor;
      const ticks = (registers[low] << 2) | ((registers[control] >> 4) & 3);
      const duty = Math.min(1, ticks / (4 * (registers[Register.PR2] + 1)));
      if (duty !== this.latchedDuty[channel]) {
        this.latchedDuty[channel] = duty;
        this.processor.markOutputsChanged();
      }
    }
  }

  isPwm(controlRegister) {
    return (this.processor.registers[controlRegister] & 0x0c) === 0x0c;
  }

  /** The momentary level of a PWM pin (needed only by read–modify–write instructions on port C). */
  level(channel) {
    const elapsed = (this.processor.cycles - this.periodStart) / this.periodCycles;
    return elapsed < this.latchedDuty[channel] ? 1 : 0;
  }
}

/** UART in asynchronous mode, 8 bits; transmission and reception at the level of single bits. */
export class Eusart {
  constructor(processor) {
    this.processor = processor;
    this.transmitter = new Transmitter(processor);
    this.receiver = new Receiver(processor);
  }

  get isEnabled() {
    return (this.processor.registers[Register.RCSTA] & Rcsta.SPEN) !== 0;
  }

  get isTransmitterEnabled() {
    return this.isEnabled && (this.processor.registers[Register.TXSTA] & Txsta.TXEN) !== 0;
  }

  configure() {
    if (!this.isTransmitterEnabled) this.transmitter.abort();
    this.processor.setFlag(Register.PIR1, Pir1.TXIF, this.isTransmitterEnabled && !this.transmitter.hasQueuedByte);
    const isReceiving = this.isEnabled && (this.processor.registers[Register.RCSTA] & Rcsta.CREN) !== 0;
    if (!isReceiving) this.receiver.disable();
    this.receiver.isEnabled = isReceiving;
  }
}

function bitCycles(processor) {
  const { registers } = processor;
  return (registers[Register.TXSTA] & Txsta.BRGH ? 4 : 16) * (registers[Register.SPBRG] + 1);
}

const FRAME_BITS = 10;

class Transmitter {
  constructor(processor) {
    this.processor = processor;
    this.nextEventCycle = NEVER;
    this.level = 1;
    this.bitsLeft = 0;
    this.queuedByte = null;
  }

  get hasQueuedByte() {
    return this.queuedByte !== null;
  }

  send(byte) {
    if (this.bitsLeft === 0) {
      this.startFrame(byte, this.processor.cycles);
      return;
    }
    this.queuedByte = byte;
    this.processor.setFlag(Register.PIR1, Pir1.TXIF, false);
  }

  startFrame(byte, cycle) {
    this.frame = (byte << 1) | 0x200;
    this.bitsLeft = FRAME_BITS;
    this.processor.registers[Register.TXSTA] &= ~Txsta.TRMT;
    this.shiftBit(cycle);
  }

  shiftBit(cycle) {
    this.level = this.frame & 1;
    this.frame >>= 1;
    this.processor.markOutputsChanged();
    this.processor.schedule(this, cycle + bitCycles(this.processor));
  }

  handleEvent() {
    const cycle = this.nextEventCycle;
    this.bitsLeft -= 1;
    if (this.bitsLeft > 0) this.shiftBit(cycle);
    else if (this.hasQueuedByte) this.sendQueuedByte(cycle);
    else this.finish();
  }

  sendQueuedByte(cycle) {
    const byte = this.queuedByte;
    this.queuedByte = null;
    this.processor.setFlag(Register.PIR1, Pir1.TXIF, true);
    this.startFrame(byte, cycle);
  }

  finish() {
    this.processor.registers[Register.TXSTA] |= Txsta.TRMT;
    this.processor.schedule(this, NEVER);
  }

  abort() {
    this.bitsLeft = 0;
    this.queuedByte = null;
    this.level = 1;
    this.finish();
  }
}

const FIFO_BYTES = 2;

class Receiver {
  constructor(processor) {
    this.processor = processor;
    this.nextEventCycle = NEVER;
    this.isEnabled = false;
    this.fifo = [];
    this.sampleIndex = -1;
    this.shifted = 0;
  }

  get isIdle() {
    return this.sampleIndex < 0;
  }

  handleLineFall() {
    const isBlocked = (this.processor.registers[Register.RCSTA] & Rcsta.OERR) !== 0;
    if (!this.isEnabled || !this.isIdle || isBlocked) return;
    this.sampleIndex = 0;
    this.shifted = 0;
    this.processor.schedule(this, this.processor.cycles + bitCycles(this.processor) / 2);
  }

  handleEvent() {
    const level = this.processor.inputLevel('RC7');
    const isFalseStart = this.sampleIndex === 0 && level === 1;
    if (isFalseStart) {
      this.stopSampling();
      return;
    }
    if (this.sampleIndex === FRAME_BITS - 1) {
      this.finishFrame(level);
      return;
    }
    if (this.sampleIndex > 0) this.shifted |= level << (this.sampleIndex - 1);
    this.sampleIndex += 1;
    this.processor.schedule(this, this.nextEventCycle + bitCycles(this.processor));
  }

  finishFrame(stopLevel) {
    this.stopSampling();
    if (this.fifo.length === FIFO_BYTES) {
      this.processor.registers[Register.RCSTA] |= Rcsta.OERR;
      return;
    }
    this.fifo.push({ byte: this.shifted, hasFramingError: stopLevel === 0 });
    this.updateFlags();
  }

  readByte() {
    const received = this.fifo.shift();
    if (received) this.lastByte = received.byte;
    this.updateFlags();
    return this.lastByte ?? 0;
  }

  updateFlags() {
    this.processor.setFlag(Register.PIR1, Pir1.RCIF, this.fifo.length > 0);
    this.processor.setFlag(Register.RCSTA, Rcsta.FERR, this.fifo[0]?.hasFramingError ?? false);
  }

  disable() {
    this.stopSampling();
    this.processor.registers[Register.RCSTA] &= ~Rcsta.OERR;
  }

  stopSampling() {
    this.sampleIndex = -1;
    this.processor.schedule(this, NEVER);
  }
}

const EEPROM_WRITE_CYCLES = 20_000; // 4 ms at 20 MHz
const UNLOCK_SEQUENCE = [0x55, 0xaa];

/** Data EEPROM and program memory reads through the EECON registers (flash writes, used only by the bootloader, are left out). */
export class DataEeprom {
  constructor(processor, contents) {
    this.processor = processor;
    this.contents = contents;
    this.nextEventCycle = NEVER;
    this.unlockProgress = 0;
  }

  unlock(value) {
    this.unlockProgress = value === UNLOCK_SEQUENCE[this.unlockProgress] ? this.unlockProgress + 1 : 0;
  }

  control(value) {
    const { registers } = this.processor;
    const accessesProgram = (value & Eecon1.EEPGD) !== 0;
    if (value & Eecon1.RD) this.readInto(registers, accessesProgram);
    const startsWrite = value & Eecon1.WR && value & Eecon1.WREN && this.unlockProgress === UNLOCK_SEQUENCE.length;
    if (startsWrite && accessesProgram) throw new Error('Program memory writes are not emulated');
    if (startsWrite) this.startWrite(registers);
    registers[Register.EECON1] = (value & ~(Eecon1.RD | Eecon1.WR)) | (startsWrite ? Eecon1.WR : 0);
  }

  readInto(registers, accessesProgram) {
    if (!accessesProgram) {
      registers[Register.EEDAT] = this.contents[registers[Register.EEADR]];
      return;
    }
    const word = this.processor.program[((registers[Register.EEADRH] & 0x1f) << 8) | registers[Register.EEADR]];
    registers[Register.EEDAT] = word & 0xff;
    registers[Register.EEDATH] = word >> 8;
  }

  startWrite(registers) {
    this.contents[registers[Register.EEADR]] = registers[Register.EEDAT];
    this.unlockProgress = 0;
    this.processor.schedule(this, this.processor.cycles + EEPROM_WRITE_CYCLES);
  }

  handleEvent() {
    this.processor.registers[Register.EECON1] &= ~Eecon1.WR;
    this.processor.raise(Register.PIR2, Pir2.EEIF);
    this.processor.schedule(this, NEVER);
  }
}
