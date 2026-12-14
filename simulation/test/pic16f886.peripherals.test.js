import { test } from 'node:test';
import assert from 'node:assert/strict';
import { asm, selectBank } from './helpers/assembler.js';
import { processorWith } from './helpers/processor.js';
import { RELEASED } from '../src/levels.js';

const PORTB = 0x06;
const PORTC = 0x07;
const INTCON = 0x0b;
const PIR1 = 0x0c;
const T2CON = 0x12;
const CCPR1L = 0x15;
const CCP1CON = 0x17;
const RCSTA = 0x18;
const TXREG = 0x19;
const RCREG = 0x1a;
const PIE1 = 0x8c;
const PR2 = 0x92;
const TRISB = 0x86;
const TRISC = 0x87;
const IOCB = 0x96;
const TXSTA = 0x98;
const SPBRG = 0x99;
const EEDAT = 0x10c;
const EEADR = 0x10d;
const EECON1 = 0x18c;
const EECON2 = 0x18d;

/** UART settings of the MC004d firmware: BRGH = 1, SPBRG = 0x81, i.e. 130 · 16 clocks = 520 cycles per bit. */
const BIT_CYCLES = 520;

const idleLoop = asm.goto(0);

/** A processor spinning in an empty loop, with registers set from outside as if by the program. */
function processorWithRegisters(registers) {
  const processor = processorWith(idleLoop);
  for (const [address, value] of registers) processor.write(address, value);
  return processor;
}

const uartRegisters = [[TRISC, 0x80], [SPBRG, 0x81], [TXSTA, 0x24], [RCSTA, 0x90]];

/** A byte on pin RC7; the line is high at rest, because only a falling edge starts reception. */
function receiveByte(processor, byte) {
  processor.setInput('RC7', 1);
  const bits = [0, ...Array.from({ length: 8 }, (_, index) => (byte >> index) & 1), 1];
  for (const bit of bits) {
    processor.setInput('RC7', bit);
    processor.run(processor.cycles + BIT_CYCLES);
  }
}

test('an output port gives the latch state, an input port is released', () => {
  const processor = processorWithRegisters([[TRISC, 0xfe], [PORTC, 0x01]]);
  assert.equal(processor.pinDrive('RC0'), 1);
  assert.equal(processor.pinDrive('RC1'), RELEASED);
});

test('reading a port returns the external level on the inputs', () => {
  const processor = processorWithRegisters([[TRISB, 0xff]]);
  processor.setInput('RB4', 1);
  assert.equal(processor.read(PORTB) & 0x10, 0x10);
});

test('Timer2 raises an interrupt every PR2 + 1 cycles', () => {
  const processor = processorWithRegisters([[PR2, 0xff], [T2CON, 0x04]]);
  processor.run(255);
  assert.equal(processor.read(PIR1) & 0x02, 0);
  processor.run(258);
  assert.equal(processor.read(PIR1) & 0x02, 0x02);
});

test('an enabled interrupt jumps to address 4 and blocks further ones', () => {
  const program = [idleLoop, asm.nop(), asm.nop(), asm.nop(), asm.goto(4)];
  const processor = processorWith(program);
  for (const [address, value] of [[PR2, 0xff], [T2CON, 0x04], [PIE1, 0x02], [INTCON, 0xc0]]) processor.write(address, value);
  processor.run(300);
  assert.equal(processor.programCounter, 4);
  assert.equal(processor.read(INTCON) & 0x80, 0);
});

test('the PWM duty cycle is computed from 10 bits of the CCP registers', () => {
  const processor = processorWithRegisters([[TRISC, 0x80], [PR2, 0xff], [T2CON, 0x04], [CCPR1L, 0x40], [CCP1CON, 0x0c]]);
  processor.run(600);
  assert.equal(processor.pinDrive('RC2'), 0.25);
});

test('a change on port B sets the RBIF flag only for the selected pins', () => {
  const processor = processorWithRegisters([[TRISB, 0xff], [IOCB, 0x3c], [INTCON, 0x00]]);
  processor.read(PORTB);
  processor.setInput('RB0', 1);
  processor.run(10);
  assert.equal(processor.read(INTCON) & 0x01, 0);
  processor.setInput('RB2', 1);
  processor.run(20);
  assert.equal(processor.read(INTCON) & 0x01, 0x01);
});

test('the transmitter sends a start bit, the data from the least significant bit, and a stop bit', () => {
  const processor = processorWithRegisters(uartRegisters);
  processor.write(TXREG, 0x3a);
  const sampled = [];
  for (let bit = 0; bit < 10; bit += 1) {
    processor.run(bit * BIT_CYCLES + BIT_CYCLES / 2);
    sampled.push(processor.pinDrive('RC6'));
  }
  assert.deepEqual(sampled, [0, 0, 1, 0, 1, 1, 1, 0, 0, 1]);
});

test('the TX pin is released when the transmitter is disabled', () => {
  const processor = processorWithRegisters([...uartRegisters, [TXSTA, 0x04]]);
  assert.equal(processor.pinDrive('RC6'), RELEASED);
});

test('the receiver assembles a byte and sets RCIF', () => {
  const processor = processorWithRegisters(uartRegisters);
  receiveByte(processor, 0x65);
  assert.equal(processor.read(PIR1) & 0x20, 0x20);
  assert.equal(processor.read(RCREG), 0x65);
  assert.equal(processor.read(PIR1) & 0x20, 0);
});

test('a third unread byte reports an overrun, and disabling CREN clears it', () => {
  const processor = processorWithRegisters(uartRegisters);
  for (const byte of [1, 2, 3]) receiveByte(processor, byte);
  assert.equal(processor.read(RCSTA) & 0x02, 0x02);
  processor.write(RCSTA, 0x80);
  assert.equal(processor.read(RCSTA) & 0x02, 0);
});

test('the EEPROM writes a byte after the unlock sequence and reads it back', () => {
  const processor = processorWithRegisters([[EEADR, 0x12], [EEDAT, 0x5a], [EECON1, 0x04], [EECON2, 0x55], [EECON2, 0xaa], [EECON1, 0x06]]);
  processor.run(50_000);
  assert.equal(processor.read(EECON1) & 0x02, 0);
  processor.write(EEDAT, 0);
  processor.write(EECON1, 0x01);
  assert.equal(processor.read(EEDAT), 0x5a);
});

test('reading program memory through EECON1 with EEPGD gives a word from flash', () => {
  const EEDATH = 0x10e;
  const processor = processorWith(idleLoop, 0x1234);
  for (const [address, value] of [[EEADR, 0x01], [0x10f, 0x00], [EECON1, 0x80], [EECON1, 0x81]]) processor.write(address, value);
  assert.equal((processor.read(EEDATH) << 8) | processor.read(EEDAT), 0x1234);
});

test('selecting a bank does not get in the way of the shared registers', () => {
  const processor = processorWith(selectBank(1), asm.movlw(0x80), asm.movwf(0x0b), idleLoop);
  processor.run(5);
  assert.equal(processor.read(0x0b) & 0x80, 0x80);
});
