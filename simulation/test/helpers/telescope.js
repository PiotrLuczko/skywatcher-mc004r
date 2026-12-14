/** A telescope for the tests: the real firmware, the circuit from the design, a choice of sensor current. */
import { EncoderGain, telescopeBoards, withEncoderGain } from '../../src/netlist.js';
import { Telescope } from '../../src/telescope.js';
import { circuitFile, firmware } from './project.js';

/** A board with gain 1 in the encoder path: the bug the design had until 2026-12-13 (like the forum schematic). */
export const partsWithGainOne = withEncoderGain(circuitFile.parts, EncoderGain.ONE);

export const createTelescope = (parts = circuitFile.parts, options = {}) => new Telescope({ firmware, boards: telescopeBoards(parts), ...options });
