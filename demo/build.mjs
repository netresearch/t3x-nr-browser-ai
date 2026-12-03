// SPDX-License-Identifier: GPL-2.0-or-later
// SPDX-FileCopyrightText: Netresearch DTT GmbH
/**
 * Assembles the GitHub Pages artifact for the demo page.
 *
 * The demo runs the real distributable bundle. Everything it loads is copied
 * here and served same-origin, so the published page makes no third-party
 * request — including for fonts.
 *
 * Run `npm run build && npm run build:css` first; this script copies the
 * committed output rather than rebuilding it. The HTML itself is rendered from
 * demo/content/<lang>.json and the derived project manifest — see render.mjs.
 */

import {cp, mkdir, rm} from 'node:fs/promises';
import {dirname, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

import {render} from './render.mjs';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const output = resolve(root, 'public');

/** @type {ReadonlyArray<readonly [string, string]>} */
const FILES = [
    ['demo/demo.css', 'assets/demo.css'],
    ['demo/capability-check.js', 'assets/capability-check.js'],
    ['demo/site-shell/site-shell.css', 'assets/site-shell/site-shell.css'],
    ['demo/site-shell/site-shell.js', 'assets/site-shell/site-shell.js'],
    ['demo/site-shell/theme-bootstrap.js', 'assets/site-shell/theme-bootstrap.js'],
    ['demo/site-shell/lufox-symbol-only.svg', 'assets/site-shell/lufox-symbol-only.svg'],
    ['demo/og-browser-ai-en.png', 'assets/og-browser-ai-en.png'],
    ['demo/og-browser-ai-de.png', 'assets/og-browser-ai-de.png'],
    ['Resources/Public/JavaScript/Assistant.js', 'assets/Assistant.js'],
    ['Resources/Public/Css/Assistant.css', 'assets/Assistant.css'],
    ['Resources/Public/Icons/Extension.svg', 'assets/icon.svg'],
    ['node_modules/@fontsource/raleway/files/raleway-latin-600-normal.woff2', 'fonts/raleway-latin-600-normal.woff2'],
    ['node_modules/@fontsource/raleway/files/raleway-latin-700-normal.woff2', 'fonts/raleway-latin-700-normal.woff2'],
    ['node_modules/@fontsource/open-sans/files/open-sans-latin-400-normal.woff2', 'fonts/open-sans-latin-400-normal.woff2'],
    ['node_modules/@fontsource/open-sans/files/open-sans-latin-600-normal.woff2', 'fonts/open-sans-latin-600-normal.woff2'],
    ['node_modules/@fontsource/manrope/files/manrope-latin-700-normal.woff2', 'fonts/manrope-latin-700-normal.woff2'],
    ['node_modules/@fontsource/manrope/LICENSE', 'fonts/manrope-OFL.txt'],
    ['node_modules/@fontsource/ibm-plex-sans/files/ibm-plex-sans-latin-400-normal.woff2', 'fonts/ibm-plex-sans-latin-400-normal.woff2'],
    ['node_modules/@fontsource/ibm-plex-sans/files/ibm-plex-sans-latin-600-normal.woff2', 'fonts/ibm-plex-sans-latin-600-normal.woff2'],
    ['node_modules/@fontsource/ibm-plex-sans/LICENSE', 'fonts/ibm-plex-sans-OFL.txt'],
];

await rm(output, {recursive: true, force: true});

for (const [source, target] of FILES) {
    const destination = resolve(output, target);
    await mkdir(dirname(destination), {recursive: true});
    await cp(resolve(root, source), destination);
}

const manifest = await render();

process.stdout.write(
    `Assembled ${FILES.length} files and rendered 2 pages into ${output}\n`
    + `Manifest: ${manifest.name} ${manifest.stage}, main ${manifest.main_version}, `
    + `release ${manifest.latest_release ?? 'unknown'}\n`,
);
