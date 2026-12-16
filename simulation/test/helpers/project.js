/** Project files used by the tests. */
import { existsSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { parseIntelHex } from '../../src/intelhex.js';

const repositoryRoot = new URL('../../../', import.meta.url);

export const repositoryPath = (relativePath) => fileURLToPath(new URL(relativePath, repositoryRoot));

/**
 * The board designs the emulator checks: keys of kicad/variants.py, each read into circuit/<key>.json by `npm run circuit`.
 * ("Design", because the telescope itself has two boards, ALT and AZ, built from one design.)
 */
export const BOARD_DESIGNS = ['smd4', 'tht'];

const readCircuitFile = (design) => JSON.parse(readFileSync(new URL(`../../circuit/${design}.json`, import.meta.url), 'utf8'));

export const circuitFiles = Object.fromEntries(BOARD_DESIGNS.map((design) => [design, readCircuitFile(design)]));

/** Sky-Watcher's firmware is not in the repository (see the main README), so only a local copy can be read. */
const firmwarePath = repositoryPath('forum-stargazerslounge-351363/attachments/MC004d.hex');

export const isFirmwareAvailable = existsSync(firmwarePath);

export const readFirmware = () => parseIntelHex(readFileSync(firmwarePath, 'utf8'));
