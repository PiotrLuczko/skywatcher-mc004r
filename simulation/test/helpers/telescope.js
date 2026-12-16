/** A telescope for the tests: the real firmware, the circuit of a board design, a choice of sensor current. */
import { parsePosition } from '../../src/handcontroller.js';
import { telescopeBoards } from '../../src/netlist.js';
import { Telescope } from '../../src/telescope.js';
import { isFirmwareAvailable, readFirmware } from './project.js';

/** Test options that skip a test, with the reason in the report, where the firmware is missing (as on GitHub Actions). */
export const needsFirmware = { skip: isFirmwareAvailable ? false : 'MC004d.hex is not in the repository, see the main README' };

let firmware;

export const createTelescope = (parts, options = {}) => {
  firmware ??= readFirmware();
  return new Telescope({ firmware, boards: telescopeBoards(parts), ...options });
};

/** Time from switching on until the firmware answers the hand controller. */
const START_SECONDS = 0.3;

/** A telescope switched on from 12 V and ready to talk to the hand controller. */
export const createPoweredTelescope = (parts) => {
  const telescope = createTelescope(parts);
  telescope.setSupply({ volts: 12, isSwitchOn: true });
  telescope.advance(START_SECONDS);
  return telescope;
};

/** The position the firmware reports (ticks from zero) after slewing the axis forward at 1°/s for 1 s. */
export const slewedPosition = (parts, axis) => {
  const telescope = createPoweredTelescope(parts);
  telescope.run(telescope.handController.slew(axis, { degreesPerSecond: 1 }));
  telescope.advance(1);
  return parsePosition(telescope.exchange(`:j${axis}`));
};
