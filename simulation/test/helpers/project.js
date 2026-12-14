/** Project files used by the tests. */
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { parseIntelHex } from '../../src/intelhex.js';

const repositoryRoot = new URL('../../../', import.meta.url);

export const repositoryPath = (relativePath) => fileURLToPath(new URL(relativePath, repositoryRoot));

export const circuitFile = JSON.parse(readFileSync(new URL('../../circuit/mc004r.json', import.meta.url), 'utf8'));

export const firmware = parseIntelHex(readFileSync(repositoryPath('forum-stargazerslounge-351363/attachments/MC004d.hex'), 'utf8'));
