// Mette l'avviso "nuova versione" (aggiorna-app.js) dentro la copia del sito che finisce nell'app (www/).
// Sul sito vero non cambia nulla. Uguale in tutte le app di Daniele.
import { readFileSync, writeFileSync, copyFileSync, readdirSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

export function aggiungiAvviso(www) {
  copyFileSync(join(dirname(fileURLToPath(import.meta.url)), 'aggiorna-app.js'), join(www, 'aggiorna-app.js'));
  const tag = '<script src="/aggiorna-app.js" defer></script>';
  let n = 0;
  (function giro(dir) {
    for (const f of readdirSync(dir)) {
      const p = join(dir, f);
      if (statSync(p).isDirectory()) giro(p);
      else if (f.endsWith('.html')) {
        const h = readFileSync(p, 'utf8');
        if (!h.includes('aggiorna-app.js') && h.includes('</body>')) { writeFileSync(p, h.replace('</body>', tag + '\n</body>')); n++; }
      }
    }
  })(www);
  console.log(`avviso aggiornamenti aggiunto a ${n} pagine`);
}
