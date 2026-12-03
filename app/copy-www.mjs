// Copia il sito (cartella superiore) dentro www/ per includerlo nell'app: così funziona anche offline
import { cpSync, rmSync, mkdirSync, readdirSync } from 'node:fs';
import { aggiungiAvviso } from './aggiorna-app.mjs';
const skip = new Set(['app', '.git', '.github', '.well-known', 'store', 'marketing', '_worker.js', 'README.md', 'sitemap.xml', 'robots.txt', 'seo']);
rmSync('www', { recursive: true, force: true }); mkdirSync('www');
for (const f of readdirSync('..')) if (!skip.has(f)) cpSync('../' + f, 'www/' + f, { recursive: true });
aggiungiAvviso('www'); // barra "Aggiorna" quando su Google Play c'è una versione nuova
console.log('www pronto');
