// Prova del programma corsi Red Line.  Uso: node tests/redline.mjs
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';
import os from 'node:os';
import assert from 'node:assert/strict';
const { chromium } = createRequire(import.meta.url)('playwright');
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const shots = process.env.SHOTS;

const browser = await chromium.launch();
const page = await browser.newPage();
const errors = [];
page.on('pageerror', (e) => errors.push(e.message));
page.on('dialog', (d) => d.accept());
await page.goto(pathToFileURL(path.join(root, 'redline/index.html')).href);

// Catalogo: antincendio livello 1 (e il suo aggiornamento) finanziabili Formazienda
await page.click('nav button[data-v=catalogo]');
await page.check('input[data-cc=fz][data-id=ai1]');
await page.check('input[data-cc=fz][data-id=agg_ai1]');

// Import CSV
const y = new Date().getFullYear();
const csv = `cliente;corso;data;partecipanti;formazienda
Alfa Srl;Addetti antincendio livello 1;10/03/${y - 6};Rossi;no
Alfa Srl;Addetti primo soccorso gruppo B-C;${y}-01-15;Bianchi;no
Beta Spa;Preposto;01/01/${y - 3};Verdi;si
Beta Spa;Corso inesistente;01/01/${y};;`;
const f = path.join(os.tmpdir(), 'rl-test.csv');
fs.writeFileSync(f, csv);
await page.click('nav button[data-v=dati]');
await page.setInputFiles('#importCsv', f);
await page.waitForSelector('#csvMsg:has-text("Importate 3")');
assert.match(await page.textContent('#csvMsg'), /non nel catalogo/);

// Alfa aderisce a Formazienda e deve fare anche la formazione generale
await page.click('nav button[data-v=clienti]');
await page.click('.client-list button:has-text("Alfa Srl")');
await page.check('input[data-cf=fz]');
await page.check('input[data-req=gen]');

await page.click('nav button[data-v=panoramica]');
const rows = await page.$$eval('main table tr', (t) => t.map((r) => r.innerText));
const ai = rows.find((r) => r.includes('Alfa') && r.includes('antincendio'));
assert.match(ai, /Aggiornamento antincendio livello 1/);
assert.match(ai, /Scaduto/);
assert.match(ai, /Formazienda/);
const prep = rows.find((r) => r.includes('Beta'));
assert.match(prep, /Aggiornamento preposto/);
assert.match(prep, /Scaduto/);
assert.match(prep, /Normale/);
const gen = rows.find((r) => r.includes('Alfa') && r.includes('generale'));
assert.match(gen, /Mai fatto/);
assert.match(gen, /Normale/);
assert.ok(!rows.some((r) => r.includes('primo soccorso')), 'il primo soccorso ancora valido non deve comparire');
await page.selectOption('#filtro', 'fz');
assert.equal((await page.$$('main .card:first-of-type table tr, main .card table tr')).length > 0, true);
const fzRows = await page.$$eval('main .card table tr', (t) => t.slice(1).map((r) => r.innerText));
assert.equal(fzRows.length, 1);
if (shots) await page.screenshot({ path: path.join(shots, 'redline.png'), fullPage: true });
assert.deepEqual(errors, []);
await browser.close();
console.log('ok');
