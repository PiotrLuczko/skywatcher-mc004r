import { test } from 'node:test';
import assert from 'node:assert/strict';
import { asm, selectBank } from './helpers/assembler.js';
import { processorWith, execute, flags, CARRY, DIGIT_CARRY, ZERO } from './helpers/processor.js';

const A = 0x20;
const FSR = 0x04;
const INDF = 0x00;
const PCL = 0x02;
const PCLATH = 0x0a;

const store = (address, value) => [asm.movlw(value), asm.movwf(address)];

test('ADDWF sets carry and digit carry', () => {
  const processor = execute(store(A, 0xf8), asm.movlw(0x0a), asm.addwf(A));
  assert.equal(processor.read(A), 0x02);
  assert.equal(flags(processor), CARRY | DIGIT_CARRY);
});

test('ADDWF with a result of 256 sets zero and carry', () => {
  const processor = execute(store(A, 0xff), asm.movlw(0x01), asm.addwf(A));
  assert.equal(processor.read(A), 0x00);
  assert.equal(flags(processor), CARRY | DIGIT_CARRY | ZERO);
});

test('SUBWF without a borrow leaves C = 1', () => {
  const processor = execute(store(A, 5), asm.movlw(3), asm.subwf(A, 'W'));
  assert.equal(processor.w, 2);
  assert.equal(flags(processor) & CARRY, CARRY);
});

test('SUBWF with a borrow clears C', () => {
  const processor = execute(store(A, 3), asm.movlw(5), asm.subwf(A, 'W'));
  assert.equal(processor.w, 0xfe);
  assert.equal(flags(processor) & CARRY, 0);
});

test('SUBLW subtracts W from a literal', () => {
  const processor = execute(asm.movlw(1), asm.sublw(5));
  assert.equal(processor.w, 4);
  assert.equal(flags(processor) & CARRY, CARRY);
});

test('RLF rotates through the carry bit', () => {
  const processor = execute(store(A, 0x81), asm.rlf(A), asm.rlf(A));
  assert.equal(processor.read(A), 0x05);
});

test('RRF rotates through the carry bit', () => {
  const processor = execute(store(A, 0x01), asm.rrf(A), asm.rrf(A));
  assert.equal(processor.read(A), 0x80);
});

test('logic operations and SWAPF', () => {
  const processor = execute(store(A, 0x3c), asm.movlw(0x0f), asm.andwf(A), asm.swapf(A), asm.xorlw(0x0f), asm.iorwf(A, 'W'));
  assert.equal(processor.read(A), 0xc0);
  assert.equal(processor.w, 0xc0);
});

test('MOVF sets the zero flag', () => {
  const processor = execute(store(A, 0x00), asm.movf(A));
  assert.equal(flags(processor) & ZERO, ZERO);
});

test('COMF, DECF and INCF change the register in place', () => {
  const processor = execute(store(A, 0x0f), asm.comf(A), asm.decf(A), asm.incf(A), asm.incf(A));
  assert.equal(processor.read(A), 0xf1);
});

test('DECFSZ skips the next instruction on reaching zero', () => {
  const processor = processorWith(store(A, 1), asm.movlw(7), asm.decfsz(A), asm.movlw(0xff), asm.nop());
  for (let count = 0; count < 5; count += 1) processor.step();
  assert.equal(processor.w, 7);
});

test('skipping an instruction costs an extra cycle', () => {
  const processor = processorWith(store(A, 0x08), asm.btfss(A, 3), asm.nop(), asm.nop());
  for (let count = 0; count < 3; count += 1) processor.step();
  assert.equal(processor.cycles, 4);
});

test('CALL and RETURN come back after the call site, two cycles each', () => {
  const processor = processorWith(asm.call(4), asm.movlw(9), asm.nop(), asm.nop(), asm.return());
  processor.step();
  processor.step();
  assert.equal(processor.programCounter, 1);
  assert.equal(processor.cycles, 4);
});

test('RETLW returns a literal in W', () => {
  const processor = processorWith(asm.call(2), asm.nop(), asm.retlw(0x42));
  processor.step();
  processor.step();
  assert.equal(processor.w, 0x42);
});

test('GOTO builds the address from bits 4:3 of PCLATH', () => {
  const processor = execute(store(PCLATH, 0x18), asm.goto(0x123));
  assert.equal(processor.programCounter, 0x1923);
});

test('a write to PCL jumps to the address from PCLATH (jump table)', () => {
  const processor = execute(store(PCLATH, 0x02), asm.movlw(0x10), asm.movwf(PCL));
  assert.equal(processor.programCounter, 0x0210);
});

test('indirect addressing through FSR and INDF', () => {
  const processor = execute(store(FSR, 0xa5), asm.movlw(0x77), asm.movwf(INDF));
  assert.equal(processor.read(0xa5), 0x77);
});

test('bank 1 selects separate memory, and 0x70–0x7F is shared', () => {
  const processor = execute(store(A, 1), store(0x71, 2), selectBank(1), store(A, 3), store(0x72, 4));
  assert.deepEqual([processor.read(0x20), processor.read(0xa0), processor.read(0xf1), processor.read(0x172)], [1, 3, 2, 4]);
});
