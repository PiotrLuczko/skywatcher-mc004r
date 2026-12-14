import { Pic16F886 } from '../../src/pic16f886.js';

/** A processor with the given program from address 0; the rest of memory is NOPs. */
export function processorWith(...instructions) {
  const program = new Uint16Array(0x2000);
  program.set(instructions.flat());
  return new Pic16F886({ program });
}

/** Executes exactly as many instructions as given and returns the processor. */
export function execute(...instructions) {
  const code = instructions.flat();
  const processor = processorWith(code);
  for (let count = 0; count < code.length; count += 1) processor.step();
  return processor;
}

export const CARRY = 0x01;
export const DIGIT_CARRY = 0x02;
export const ZERO = 0x04;

export const flags = (processor) => processor.read(0x03) & (CARRY | DIGIT_CARRY | ZERO);
