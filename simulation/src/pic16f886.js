/** PIC16F886 emulator at the instruction level: core, data memory, interrupts and pins. Peripherals are in peripherals.js. */
import { Operation, decodeProgram } from './decoder.js';
import { RELEASED } from './levels.js';
import { DataEeprom, Eusart, Timer2 } from './peripherals.js';
import { Intcon, PHYSICAL_ADDRESS, Rcsta, Register, Status, Txsta } from './registers.js';

const PROGRAM_MASK = 0x1fff;
const STACK_DEPTH = 8;
const INTERRUPT_VECTOR = 0x0004;
const INTERRUPT_LATENCY_CYCLES = 3;
const DATA_BYTES = 0x200;
const PORT_REGISTERS = { A: Register.PORTA, B: Register.PORTB, C: Register.PORTC, E: Register.PORTE };
const TRIS_OFFSET = 0x80;
const TX_BIT = 0x40;
const CCP_OUTPUTS = [
  { mask: 0x04, channel: 1, control: Register.CCP1CON },
  { mask: 0x02, channel: 2, control: Register.CCP2CON },
];

/** Registers whose reads or writes have side effects; the rest is plain memory. */
const HAS_SIDE_EFFECTS = (() => {
  const flags = new Uint8Array(DATA_BYTES);
  for (const address of Object.values(Register)) flags[address] = 1;
  return flags;
})();

export class Pic16F886 {
  constructor({ program, eeprom = new Uint8Array(256).fill(0xff) }) {
    this.program = program;
    this.decoded = decodeProgram(program);
    this.eeprom = eeprom;
    this.reset();
  }

  /** State after power-on (DS40001291H table 14-4). RAM is cleared here for repeatability. */
  reset() {
    this.registers = new Uint8Array(DATA_BYTES);
    this.registers[Register.STATUS] = Status.TO | Status.PD;
    this.registers[Register.OPTION_REG] = 0xff;
    this.registers[Register.PR2] = 0xff;
    this.registers[Register.TXSTA] = Txsta.TRMT;
    this.latch = { A: 0, B: 0, C: 0, E: 0 };
    for (const port of Object.values(PORT_REGISTERS)) this.registers[port + TRIS_OFFSET] = 0xff;
    this.external ??= { A: 0, B: 0, C: 0, E: 0 };
    this.lastPortB = this.external.B;
    this.w = 0;
    this.programCounter = 0;
    this.stack = new Uint16Array(STACK_DEPTH);
    this.stackPointer = 0;
    this.cycles = 0;
    this.eventBoundary = Infinity;
    this.isInterruptRequested = false;
    this.outputRevision = 0;
    this.timer2 = new Timer2(this);
    this.eusart = new Eusart(this);
    this.dataEeprom = new DataEeprom(this, this.eeprom);
    this.eventSources = [this.timer2, this.eusart.transmitter, this.eusart.receiver, this.dataEeprom];
  }

  // ------------------------------------------------------------------ czas

  run(untilCycle) {
    while (this.cycles < untilCycle) this.step();
  }

  step() {
    if (this.cycles >= this.eventBoundary) this.handleDueEvents();
    if (this.isInterruptRequested) this.enterInterrupt();
    this.executeNext();
  }

  schedule(source, cycle) {
    source.nextEventCycle = cycle;
    this.eventBoundary = Math.min(this.eventBoundary, cycle);
  }

  handleDueEvents() {
    for (const source of this.eventSources) if (this.cycles >= source.nextEventCycle) source.handleEvent();
    this.eventBoundary = Math.min(...this.eventSources.map((source) => source.nextEventCycle));
  }

  // ------------------------------------------------------------------ interrupts

  raise(register, mask) {
    this.setFlag(register, mask, true);
  }

  setFlag(register, mask, isSet) {
    if (isSet) this.registers[register] |= mask;
    else this.registers[register] &= ~mask;
    this.updateInterruptRequest();
  }

  updateInterruptRequest() {
    const { registers } = this;
    const intcon = registers[Register.INTCON];
    const isPortChangeActive = intcon & Intcon.RBIE && intcon & Intcon.RBIF;
    const isPeripheralActive = intcon & Intcon.PEIE
      && ((registers[Register.PIR1] & registers[Register.PIE1]) | (registers[Register.PIR2] & registers[Register.PIE2])) !== 0;
    this.isInterruptRequested = Boolean(intcon & Intcon.GIE && (isPortChangeActive || isPeripheralActive));
  }

  enterInterrupt() {
    this.push(this.programCounter);
    this.programCounter = INTERRUPT_VECTOR;
    this.registers[Register.INTCON] &= ~Intcon.GIE;
    this.isInterruptRequested = false;
    this.cycles += INTERRUPT_LATENCY_CYCLES;
  }

  // ------------------------------------------------------------------ pins

  setInput(pin, level) {
    const { port, mask } = parsePin(pin);
    const previous = this.external[port];
    const next = level ? previous | mask : previous & ~mask;
    if (next === previous) return;
    this.external[port] = next;
    if (port === 'B') this.detectPortBChange();
    if (pin === 'RC7' && !level) this.eusart.receiver.handleLineFall();
  }

  inputLevel(pin) {
    const { port, mask } = parsePin(pin);
    return this.external[port] & mask ? 1 : 0;
  }

  pinDrive(pin) {
    const { port, mask } = parsePin(pin);
    if (this.registers[PORT_REGISTERS[port] + TRIS_OFFSET] & mask) return RELEASED;
    if (port === 'C') {
      const pwm = CCP_OUTPUTS.find((output) => output.mask === mask && this.timer2.isPwm(output.control));
      if (pwm) return this.timer2.latchedDuty[pwm.channel];
      if (mask === TX_BIT && this.eusart.isEnabled) {
        return this.eusart.isTransmitterEnabled ? this.eusart.transmitter.level : RELEASED;
      }
    }
    return this.latch[port] & mask ? 1 : 0;
  }

  markOutputsChanged() {
    this.outputRevision += 1;
  }

  detectPortBChange() {
    const watched = this.registers[Register.IOCB] & this.registers[Register.TRISB];
    if ((this.external.B ^ this.lastPortB) & watched) this.raise(Register.INTCON, Intcon.RBIF);
  }

  portLevels(port) {
    const inputs = this.registers[PORT_REGISTERS[port] + TRIS_OFFSET];
    const levels = (this.external[port] & inputs) | (this.latch[port] & ~inputs & 0xff);
    return port === 'C' ? this.withPeripheralLevels(levels, inputs) : levels;
  }

  withPeripheralLevels(levels, inputs) {
    let result = levels;
    for (const { mask, channel, control } of CCP_OUTPUTS) {
      if (inputs & mask || !this.timer2.isPwm(control)) continue;
      result = this.timer2.level(channel) ? result | mask : result & ~mask;
    }
    if (this.eusart.isEnabled) {
      const txLevel = this.eusart.isTransmitterEnabled ? this.eusart.transmitter.level : this.external.C & TX_BIT;
      result = txLevel ? result | TX_BIT : result & ~TX_BIT;
    }
    return result;
  }

  // ------------------------------------------------------------------ data memory

  read(address) {
    const physical = PHYSICAL_ADDRESS[address];
    return HAS_SIDE_EFFECTS[physical] ? this.readRegister(physical) : this.registers[physical];
  }

  write(address, value) {
    const physical = PHYSICAL_ADDRESS[address];
    if (HAS_SIDE_EFFECTS[physical]) this.writeRegister(physical, value & 0xff);
    else this.registers[physical] = value;
  }

  get indirectAddress() {
    return this.registers[Register.FSR] | ((this.registers[Register.STATUS] & Status.IRP) << 1);
  }

  readRegister(physical) {
    switch (physical) {
      case Register.INDF: return this.indirectAddress & 0x7f ? this.read(this.indirectAddress) : 0;
      case Register.PCL: return this.programCounter & 0xff;
      case Register.PORTA: return this.portLevels('A');
      case Register.PORTB: return this.readPortB();
      case Register.PORTC: return this.portLevels('C');
      case Register.PORTE: return this.portLevels('E');
      case Register.RCREG: return this.eusart.receiver.readByte();
      case Register.EECON2: return 0;
      default: return this.registers[physical];
    }
  }

  /** Reading port B ends the mismatch condition that sets RBIF (DS40001291H 3.4.3). */
  readPortB() {
    this.lastPortB = this.external.B;
    return this.portLevels('B');
  }

  writeRegister(physical, value) {
    switch (physical) {
      case Register.INDF:
        if (this.indirectAddress & 0x7f) this.write(this.indirectAddress, value);
        return;
      case Register.PCL:
        this.programCounter = ((this.registers[Register.PCLATH] & 0x1f) << 8) | value;
        this.cycles += 1;
        return;
      case Register.STATUS:
        this.registers[physical] = (value & ~(Status.TO | Status.PD)) | (this.registers[physical] & (Status.TO | Status.PD));
        return;
      case Register.PORTA: return void this.writeLatch('A', value);
      case Register.PORTB: return void this.writeLatch('B', value);
      case Register.PORTC: return void this.writeLatch('C', value);
      case Register.PORTE: return void this.writeLatch('E', value);
      case Register.PIR1: {
        const readOnly = 0x30;
        this.registers[physical] = (value & ~readOnly) | (this.registers[physical] & readOnly);
        return void this.updateInterruptRequest();
      }
      case Register.INTCON:
        this.registers[physical] = value;
        this.detectPortBChange();
        return void this.updateInterruptRequest();
      case Register.RCSTA: {
        const readOnly = Rcsta.OERR | Rcsta.FERR;
        this.registers[physical] = (value & ~readOnly) | (this.registers[physical] & readOnly);
        return void this.reconfigureUart();
      }
      case Register.TXSTA:
        this.registers[physical] = (value & ~Txsta.TRMT) | (this.registers[physical] & Txsta.TRMT);
        return void this.reconfigureUart();
      case Register.TXREG:
        this.registers[physical] = value;
        if (this.eusart.isTransmitterEnabled) this.eusart.transmitter.send(value);
        return;
      case Register.EECON1: return void this.dataEeprom.control(value);
      case Register.EECON2: return void this.dataEeprom.unlock(value);
      default:
        this.registers[physical] = value;
        this.applyConfiguration(physical);
    }
  }

  applyConfiguration(physical) {
    switch (physical) {
      case Register.T2CON: case Register.PR2: return void this.timer2.configure();
      case Register.PIE1: case Register.PIE2: case Register.PIR2: return void this.updateInterruptRequest();
      case Register.CCP1CON: case Register.CCP2CON:
      case Register.TRISA: case Register.TRISB: case Register.TRISC: return void this.markOutputsChanged();
      default:
    }
  }

  reconfigureUart() {
    this.eusart.configure();
    this.markOutputsChanged();
  }

  writeLatch(port, value) {
    if (this.latch[port] === value) return;
    this.latch[port] = value;
    this.markOutputsChanged();
  }

  // ------------------------------------------------------------------ instruction execution

  executeNext() {
    const address = this.programCounter;
    const { operation, file, toFile, literal } = this.decoded;
    const argument = literal[address];
    const target = file[address] | ((this.registers[Register.STATUS] & Status.RP) << 2);
    const isStoredInFile = toFile[address];
    this.programCounter = (address + 1) & PROGRAM_MASK;
    this.cycles += 1;
    switch (operation[address]) {
      case Operation.NOP: return;
      case Operation.MOVWF: return void this.write(target, this.w);
      case Operation.CLRW: this.w = 0; return void this.setZero(0);
      case Operation.CLRF: this.write(target, 0); return void this.setZero(0);
      case Operation.SUBWF: return void this.store(target, isStoredInFile, this.subtract(this.read(target), this.w));
      case Operation.DECF: return void this.storeWithZero(target, isStoredInFile, this.read(target) - 1);
      case Operation.IORWF: return void this.storeWithZero(target, isStoredInFile, this.read(target) | this.w);
      case Operation.ANDWF: return void this.storeWithZero(target, isStoredInFile, this.read(target) & this.w);
      case Operation.XORWF: return void this.storeWithZero(target, isStoredInFile, this.read(target) ^ this.w);
      case Operation.ADDWF: return void this.store(target, isStoredInFile, this.add(this.read(target), this.w));
      case Operation.MOVF: return void this.storeWithZero(target, isStoredInFile, this.read(target));
      case Operation.COMF: return void this.storeWithZero(target, isStoredInFile, ~this.read(target));
      case Operation.INCF: return void this.storeWithZero(target, isStoredInFile, this.read(target) + 1);
      case Operation.DECFSZ: return void this.storeAndSkipOnZero(target, isStoredInFile, this.read(target) - 1);
      case Operation.INCFSZ: return void this.storeAndSkipOnZero(target, isStoredInFile, this.read(target) + 1);
      case Operation.RRF: return void this.store(target, isStoredInFile, this.rotateRight(this.read(target)));
      case Operation.RLF: return void this.store(target, isStoredInFile, this.rotateLeft(this.read(target)));
      case Operation.SWAPF: return void this.store(target, isStoredInFile, swapNibbles(this.read(target)));
      case Operation.BCF: return void this.write(target, this.read(target) & ~argument);
      case Operation.BSF: return void this.write(target, this.read(target) | argument);
      case Operation.BTFSC: if (!(this.read(target) & argument)) this.skip(); return;
      case Operation.BTFSS: if (this.read(target) & argument) this.skip(); return;
      case Operation.CALL: this.push(this.programCounter); return void this.jump(this.pagedAddress(argument));
      case Operation.GOTO: return void this.jump(this.pagedAddress(argument));
      case Operation.RETURN: return void this.jump(this.pop());
      case Operation.RETLW: this.w = argument; return void this.jump(this.pop());
      case Operation.RETFIE: this.jump(this.pop()); return void this.setFlag(Register.INTCON, Intcon.GIE, true);
      case Operation.MOVLW: this.w = argument; return;
      case Operation.IORLW: this.w |= argument; return void this.setZero(this.w);
      case Operation.ANDLW: this.w &= argument; return void this.setZero(this.w);
      case Operation.XORLW: this.w ^= argument; return void this.setZero(this.w);
      case Operation.SUBLW: this.w = this.subtract(argument, this.w); return;
      case Operation.ADDLW: this.w = this.add(argument, this.w); return;
      default: throw new Error(`Unsupported instruction 0x${this.program[address].toString(16)} at 0x${address.toString(16)}`);
    }
  }

  store(address, isStoredInFile, value) {
    if (isStoredInFile) this.write(address, value);
    else this.w = value;
  }

  storeWithZero(address, isStoredInFile, value) {
    const byte = value & 0xff;
    this.store(address, isStoredInFile, byte);
    this.setZero(byte);
  }

  storeAndSkipOnZero(address, isStoredInFile, value) {
    const byte = value & 0xff;
    this.store(address, isStoredInFile, byte);
    if (byte === 0) this.skip();
  }

  setZero(value) {
    if (value === 0) this.registers[Register.STATUS] |= Status.Z;
    else this.registers[Register.STATUS] &= ~Status.Z;
  }

  setArithmeticFlags(result, hasCarry, hasDigitCarry) {
    const others = this.registers[Register.STATUS] & ~(Status.C | Status.DC | Status.Z);
    this.registers[Register.STATUS] = others
      | (hasCarry ? Status.C : 0) | (hasDigitCarry ? Status.DC : 0) | (result === 0 ? Status.Z : 0);
  }

  add(left, right) {
    const sum = left + right;
    this.setArithmeticFlags(sum & 0xff, sum > 0xff, (left & 0xf) + (right & 0xf) > 0xf);
    return sum & 0xff;
  }

  /** Subtraction on the PIC adds the two's complement, which is why C = 1 means no borrow. */
  subtract(minuend, subtrahend) {
    const difference = (minuend - subtrahend) & 0xff;
    this.setArithmeticFlags(difference, minuend >= subtrahend, (minuend & 0xf) >= (subtrahend & 0xf));
    return difference;
  }

  rotateLeft(value) {
    const carryIn = this.registers[Register.STATUS] & Status.C;
    this.setCarry(value & 0x80);
    return ((value << 1) & 0xff) | carryIn;
  }

  rotateRight(value) {
    const carryIn = this.registers[Register.STATUS] & Status.C;
    this.setCarry(value & 0x01);
    return (value >> 1) | (carryIn << 7);
  }

  setCarry(isSet) {
    if (isSet) this.registers[Register.STATUS] |= Status.C;
    else this.registers[Register.STATUS] &= ~Status.C;
  }

  skip() {
    this.jump((this.programCounter + 1) & PROGRAM_MASK);
  }

  jump(address) {
    this.programCounter = address;
    this.cycles += 1;
  }

  pagedAddress(address) {
    return ((this.registers[Register.PCLATH] & 0x18) << 8) | address;
  }

  push(address) {
    this.stack[this.stackPointer] = address;
    this.stackPointer = (this.stackPointer + 1) % STACK_DEPTH;
  }

  pop() {
    this.stackPointer = (this.stackPointer + STACK_DEPTH - 1) % STACK_DEPTH;
    return this.stack[this.stackPointer];
  }
}

const swapNibbles = (value) => ((value << 4) & 0xf0) | (value >> 4);

const PARSED_PINS = new Map();

function parsePin(pin) {
  let parsed = PARSED_PINS.get(pin);
  if (!parsed) {
    parsed = { port: pin[1], mask: 1 << Number(pin[2]) };
    PARSED_PINS.set(pin, parsed);
  }
  return parsed;
}
