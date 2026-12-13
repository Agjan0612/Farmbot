// Haalt de actuele preferentielijsten van Menzis, VGZ en Zilveren Kruis op.
//
// Gebruik:  node scripts/preferentie/ophalen.mjs
// Resultaat: Excel-bestanden in data/preferentie/bron/
//
// Werkwijze: per verzekeraar wordt de publieke pagina voor apotheken geopend in een
// onzichtbare browser (Zilveren Kruis weigert gewone downloads zonder browsersessie).
// Alle Excel-links op die pagina die aan het patroon voldoen worden opgehaald, behalve
// bestanden van eerdere jaren. Welke lijst "huidig" en welke "komend" is, bepaalt
// normaliseer.py aan de hand van de inhoud.

import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

// Playwright via require, zodat ook een globaal geïnstalleerde versie wordt gevonden.
const { chromium } = createRequire(import.meta.url)('playwright');

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const OUT = path.join(ROOT, 'data/preferentie/bron');

const BRONNEN = [
  {
    verzekeraar: 'menzis',
    pagina: 'https://www.menzis.nl/zorgaanbieders/zorgsoorten/farmaceutische-zorg/contractering/preferentiebeleid',
    patroon: /(lijst-preferente-geneesmiddelen|leveringsproblemen)[^/]*\.xlsx/i,
  },
  {
    verzekeraar: 'vgz',
    pagina: 'https://www.cooperatievgz.nl/zorgaanbieders/farmaceutische-zorg/beleid/preferentiebeleid',
    patroon: /lijst-preferente-(middelen|geneesmiddelen)[^/]*\.xlsx/i,
  },
  {
    verzekeraar: 'zk',
    pagina: 'https://www.zilverenkruis.nl/zorgaanbieders/zorgsoort/extramurale-farmacie/preferente-geneesmiddelen',
    // Excel-lijsten, plus de bijlage met de regels bij niet-leverbaarheid (pdf).
    patroon: /((preferent-assortiment-met-artikelnummers|lijst-vervangende-preferente-middelen)[^/]*\.xls[xm]|bijlagen-overeenkomst-farmaceutische-zorg[^/]*\.pdf)$/i,
  },
];

const ditJaar = new Date().getFullYear();

// Sla bestanden over waarvan alle jaartallen in de naam vóór dit jaar liggen
// (bijvoorbeeld "...-2024.xlsx" of "...-2023-2024.xlsx").
function isOud(bestandsnaam) {
  const jaren = (bestandsnaam.match(/20\d\d/g) || []).map(Number);
  return jaren.length > 0 && Math.max(...jaren) < ditJaar;
}

async function main() {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ locale: 'nl-NL' });
  let fouten = 0;

  for (const bron of BRONNEN) {
    const page = await ctx.newPage();
    try {
      await page.goto(bron.pagina, { waitUntil: 'domcontentloaded', timeout: 60000 });
      const links = await page.$$eval('a', (as) => as.map((a) => a.href));
      const gezien = new Set();
      for (const url of links) {
        const naam = decodeURIComponent(new URL(url).pathname.split('/').pop());
        if (!bron.patroon.test(naam) || isOud(naam) || gezien.has(naam)) continue;
        gezien.add(naam);
        // Download binnen de pagina, zodat de browsersessie (cookies) wordt meegestuurd.
        const [status, b64] = await page.evaluate(async (u) => {
          const r = await fetch(u, { credentials: 'include' });
          const u8 = new Uint8Array(await r.arrayBuffer());
          let bin = '';
          for (let i = 0; i < u8.length; i += 0x8000) bin += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000));
          return [r.status, btoa(bin)];
        }, url);
        const doel = path.join(OUT, `${bron.verzekeraar}__${naam}`);
        if (status !== 200) {
          console.error(`FOUT ${status} ${bron.verzekeraar} ${naam}`);
          fouten++;
          continue;
        }
        fs.writeFileSync(doel, Buffer.from(b64, 'base64'));
        console.log(`ok   ${bron.verzekeraar.padEnd(6)} ${naam}`);
      }
      if (gezien.size === 0) {
        console.error(`FOUT ${bron.verzekeraar}: geen lijsten gevonden op ${bron.pagina}`);
        fouten++;
      }
    } catch (e) {
      console.error(`FOUT ${bron.verzekeraar}: ${e.message}`);
      fouten++;
    } finally {
      await page.close();
    }
  }
  await browser.close();
  process.exit(fouten ? 1 : 0);
}

main();
