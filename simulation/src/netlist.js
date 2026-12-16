/** Variants of the board's parts list: the same parts, different connections. All functions return a new list. */

/** Gain of the LM2902 stages in the encoder path; 11 on the original, 1 in the design until 2026-12-13. */
export const EncoderGain = Object.freeze({ ONE: 1, ELEVEN: 11 });

export const EncoderWiring = Object.freeze({
  /** As on the original board (traced on photos of the copper). */
  ORIGINAL: 'original',
  /** As in the 2025 forum schematic (wrong; the design followed it before 2026-12-13). */
  FORUM_SCHEMATIC: 'forum',
});

/** The 1k resistor of each channel: [inverting input, output]. Its other end always goes to ground. */
const GAIN_RESISTORS = { R31: ['INA_N', 'OUTA'], R37: ['INB_N', 'OUTB'], R34: ['INC_N', 'OUTC'], R40: ['IND_N', 'OUTD'] };

const ENCODER_WIRING_PINS = {
  [EncoderWiring.ORIGINAL]: { U7: { 3: 'ENC_M_B', 5: 'ENC_M_A' }, U8: { 2: 'ENC_RB4', 12: 'ENC_RB5' } },
  [EncoderWiring.FORUM_SCHEMATIC]: { U7: { 3: 'ENC_M_A', 5: 'ENC_M_B' }, U8: { 2: 'ENC_RB5', 12: 'ENC_RB4' } },
};

export function withEncoderGain(parts, gain) {
  const pins = Object.fromEntries(Object.entries(GAIN_RESISTORS).map(([ref, [invertingInput, output]]) => (
    [ref, { 1: gain === EncoderGain.ELEVEN ? invertingInput : output, 2: 'GND' }]
  )));
  return withPins(parts, pins);
}

export function withEncoderWiring(parts, wiring) {
  return withPins(parts, ENCODER_WIRING_PINS[wiring]);
}

export const withoutParts = (parts, refs) => parts.filter((part) => !refs.includes(part.ref));

/** Closes the jumpers (J9, JP1–JP3); without this they are open. */
export const withClosedJumpers = (parts, refs) => parts.map((part) => (refs.includes(part.ref) ? { ...part, isClosed: true } : part));

/** Cuts factory copper bridges of a solder jumper; `pinPairs` like [['1', '2']]. */
export const withCutBridges = (parts, ref, pinPairs) => withPinPairs(parts, ref, 'cutBridges', pinPairs);

/** Solder or a wire between two pads of a part: a solder jumper closed by hand or a rewired line. */
export const withLinks = (parts, ref, pinPairs) => withPinPairs(parts, ref, 'links', pinPairs);

/** Two identical boards: only jumper J9, fitted on the altitude (ALT) board, decides the axis number. */
export const telescopeBoards = (parts) => ({ ALT: withClosedJumpers(parts, ['J9']), AZ: parts });

function withPinPairs(parts, ref, field, pinPairs) {
  if (!parts.some((part) => part.ref === ref)) throw new Error(`No part ${ref} on the board`);
  return parts.map((part) => (part.ref === ref ? { ...part, [field]: [...(part[field] ?? []), ...pinPairs] } : part));
}

function withPins(parts, pinsByRef) {
  return parts.map((part) => ({ ...part, pins: { ...part.pins, ...pinsByRef[part.ref] } }));
}

/** Net names prefixed with the board name, so that two boards can share one circuit. */
export function prefixNets(parts, prefix) {
  return parts.map((part) => ({
    ...part,
    pins: Object.fromEntries(Object.entries(part.pins).map(([pin, net]) => [pin, `${prefix}:${net}`])),
  }));
}
