/** A telescope for the tests: the real firmware, the circuit from the design, a choice of sensor current. */
import { EncoderGain, telescopeBoards, withEncoderGain } from '../../src/netlist.js';
import { Telescope } from '../../src/telescope.js';
import { circuitFile, isFirmwareAvailable, readFirmware } from './project.js';

/** Test options that skip a test, with the reason in the report, where the firmware is missing (as on GitHub Actions). */
export const needsFirmware = { skip: isFirmwareAvailable ? false : 'MC004d.hex is not in the repository, see the main README' };

/** A board with gain 1 in the encoder path: the bug the design had until 2026-12-13 (like the forum schematic). */
export const partsWithGainOne = withEncoderGain(circuitFile.parts, EncoderGain.ONE);

let firmware;

export const createTelescope = (parts = circuitFile.parts, options = {}) => {
  firmware ??= readFirmware();
  return new Telescope({ firmware, boards: telescopeBoards(parts), ...options });
};
