/** Project files used by the tests. */
import { existsSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { parseIntelHex } from '../../src/intelhex.js';

const repositoryRoot = new URL('../../../', import.meta.url);

export const repositoryPath = (relativePath) => fileURLToPath(new URL(relativePath, repositoryRoot));

export const circuitFile = JSON.parse(readFileSync(new URL('../../circuit/mc004r.json', import.meta.url), 'utf8'));

/** Sky-Watcher's firmware is not in the repository (see the main README), so only a local copy can be read. */
const firmwarePath = repositoryPath('forum-stargazerslounge-351363/attachments/MC004d.hex');

export const isFirmwareAvailable = existsSync(firmwarePath);

export const readFirmware = () => parseIntelHex(readFileSync(firmwarePath, 'utf8'));
