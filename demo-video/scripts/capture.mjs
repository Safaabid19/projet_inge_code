// Capture des séquences interactives avec Playwright (Chromium, 1920 × 1080, enregistrement vidéo de Playwright).
//
// Entrée : build/plan_capture.json (écrit par generate_voice.py : actions déjà placées sur la durée réelle de la voix).
// Sorties : recordings/<scene>.webm, recordings/decalages.json (instant où la scène commence dans chaque vidéo),
//           build/fond_carte.png (vue globale de la carte, fond des scènes de titre), assets/logo/logo.png.
//
// L'application n'est pas modifiée : un script injecté par Playwright ajoute seulement une couche transparente
// (curseur, halo des clics, encadrés, anneaux) au-dessus de la page, sans intercepter les clics.
import { chromium } from 'playwright';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const RACINE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const DEPOT = path.resolve(RACINE, '..');
const plan = JSON.parse(fs.readFileSync(path.join(RACINE, 'build', 'plan_capture.json'), 'utf8'));
const BASE = process.env.DEMO_URL || plan.url;
const TAILLE = { width: 1920, height: 1080 };
const seulement = process.argv.slice(2);           // ex. : node scripts/capture.mjs s4_prix

// Points d'ancrage (latitude, longitude) à l'intérieur des pays, pour viser la forme et non son cadre englobant
const PAYS = {
  'Chile': [-27.5, -70.3], 'Dem. Rep. Congo': [-3.5, 23.5], 'Peru': [-9.8, -75.3],
  'Australia': [-25.5, 134.0], 'China': [34.5, 103.0], 'United States of America': [39.5, -98.5],
};

// ------------------------------------------------------------------ couche de démonstration injectée
const COUCHE = String.raw`
(() => {
  const ACCENT = '#f2a65a';
  const prete = () => {
    if (document.getElementById('demo-couche')) return;
    const c = document.createElement('div');
    c.id = 'demo-couche';
    c.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:2147483647;';
    c.innerHTML = '<svg id="demo-curseur" width="30" height="30" viewBox="0 0 30 30" style="position:absolute;left:0;top:0;'
      + 'transform:translate(-3px,-2px);filter:drop-shadow(0 2px 4px rgba(0,0,0,.55));transition:opacity .2s">'
      + '<path d="M3 2 L3 24 L9 18.5 L13 27 L16.6 25.4 L12.7 17 L20.5 17 Z" fill="#ffffff" stroke="#0d1422" stroke-width="1.6" stroke-linejoin="round"/></svg>';
    document.documentElement.appendChild(c);
    const st = document.createElement('style');
    st.textContent = '@keyframes demoHalo{0%{transform:translate(-50%,-50%) scale(.3);opacity:.95}100%{transform:translate(-50%,-50%) scale(1.6);opacity:0}}'
      + '@keyframes demoAnneau{0%{transform:translate(-50%,-50%) scale(.4);opacity:.9}100%{transform:translate(-50%,-50%) scale(1.5);opacity:0}}'
      + '.demo-encadre{position:absolute;border:2.5px solid ' + ACCENT + ';border-radius:12px;box-shadow:0 0 0 4px rgba(242,166,90,.18),0 0 26px rgba(242,166,90,.45);opacity:0;transition:opacity .35s ease}'
      + '.demo-legende{position:absolute;background:' + ACCENT + ';color:#0d1422;font:600 15px "Segoe UI",sans-serif;padding:5px 11px;border-radius:7px;white-space:nowrap;opacity:0;transition:opacity .35s ease}';
    document.head.appendChild(st);
    const pos = JSON.parse(sessionStorage.getItem('demoCurseur') || '[960,540]');
    window.__demo.curseur(pos[0], pos[1]);
  };
  window.__demo = {
    curseur(x, y) {
      const k = document.getElementById('demo-curseur');
      if (k) { k.style.left = x + 'px'; k.style.top = y + 'px'; }
      sessionStorage.setItem('demoCurseur', JSON.stringify([x, y]));
    },
    halo(x, y) {
      const c = document.getElementById('demo-couche'); if (!c) return;
      const h = document.createElement('div');
      h.style.cssText = 'position:absolute;left:' + x + 'px;top:' + y + 'px;width:64px;height:64px;border-radius:50%;'
        + 'border:3px solid ' + ACCENT + ';background:rgba(242,166,90,.22);animation:demoHalo .65s ease-out forwards';
      c.appendChild(h); setTimeout(() => h.remove(), 800);
    },
    encadre(r, ms, legende) {
      const c = document.getElementById('demo-couche'); if (!c) return;
      const m = 6, b = document.createElement('div');
      b.className = 'demo-encadre';
      b.style.cssText = 'left:' + (r.x - m) + 'px;top:' + (r.y - m) + 'px;width:' + (r.width + 2 * m) + 'px;height:' + (r.height + 2 * m) + 'px';
      c.appendChild(b);
      let l = null;
      if (legende) {
        l = document.createElement('div'); l.className = 'demo-legende'; l.textContent = legende;
        c.appendChild(l);
        const haut = r.y - m - 38 > 8;
        l.style.left = Math.max(8, Math.min(window.innerWidth - l.offsetWidth - 8, r.x - m)) + 'px';
        l.style.top = (haut ? r.y - m - 38 : r.y + r.height + m + 8) + 'px';
      }
      requestAnimationFrame(() => { b.style.opacity = 1; if (l) l.style.opacity = 1; });
      setTimeout(() => { b.style.opacity = 0; if (l) l.style.opacity = 0; }, ms - 350);
      setTimeout(() => { b.remove(); if (l) l.remove(); }, ms + 100);
    },
    anneaux(points, ms) {
      const c = document.getElementById('demo-couche'); if (!c) return;
      const fin = Date.now() + ms;
      const vague = () => {
        if (Date.now() > fin) return;
        for (const [x, y] of points) {
          const a = document.createElement('div');
          a.style.cssText = 'position:absolute;left:' + x + 'px;top:' + y + 'px;width:90px;height:90px;border-radius:50%;'
            + 'border:3px solid ' + ACCENT + ';box-shadow:0 0 18px rgba(242,166,90,.6);animation:demoAnneau 1.4s ease-out forwards';
          c.appendChild(a); setTimeout(() => a.remove(), 1500);
        }
        setTimeout(vague, 700);
      };
      vague();
    },
  };
  document.addEventListener('mousemove', e => window.__demo.curseur(e.clientX, e.clientY), true);
  document.addEventListener('mousedown', e => window.__demo.halo(e.clientX, e.clientY), true);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', prete); else prete();
})();
`;

// ------------------------------------------------------------------ outils
const pause = ms => new Promise(r => setTimeout(r, Math.max(0, ms)));
const lisse = t => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);     // accélération puis freinage

async function prete(page) {
  if (page.url().includes('dashboard')) await page.waitForFunction(() => document.querySelectorAll('#tuiles .tuile').length > 0);
  else await page.waitForFunction(() => document.querySelectorAll('.leaflet-interactive').length > 100);
  await page.waitForFunction(() => !!document.getElementById('demo-couche'));
}

let souris = { x: 960, y: 540 };
async function deplacer(page, x, y, duree = 650) {
  const dx = x - souris.x, dy = y - souris.y, x0 = souris.x, y0 = souris.y, d = Math.hypot(dx, dy) || 1;
  // léger arc pour un geste naturel ; avancée calée sur l'horloge (et non sur un nombre de pas) : le geste dure
  // « duree » même si la page met du temps à répondre à chaque mouvement (infobulles de la carte)
  const arc = Math.min(60, d * 0.08), t0 = Date.now();
  for (;;) {
    const u = Math.min(1, (Date.now() - t0) / duree), t = lisse(u), courbe = Math.sin(Math.PI * t) * arc;
    await page.mouse.move(x0 + dx * t - courbe * (dy / d), y0 + dy * t + courbe * (dx / d));
    if (u >= 1) break;
    await pause(12);
  }
  souris = { x, y };
}

async function centre(page, sel) {
  const loc = page.locator(sel).first();
  await loc.scrollIntoViewIfNeeded();
  const b = await loc.boundingBox();
  if (!b) throw new Error('élément introuvable ou invisible : ' + sel);
  return { x: b.x + b.width / 2, y: b.y + b.height / 2, b };
}

async function pointPays(page, nom) {
  const ll = PAYS[nom];
  return page.evaluate(([nom, ll]) => {
    const l = couchesPays[nom];
    const c = ll ? L.latLng(ll[0], ll[1]) : l.getBounds().getCenter();
    const p = carte.latLngToContainerPoint(c), r = carte.getContainer().getBoundingClientRect();
    return { x: p.x + r.left, y: p.y + r.top };
  }, [nom, ll]);
}

// durée du geste qui précède l'instant de l'action (le clic tombe à l'instant prévu)
const ANTICIPATION = { survol: 500, choisir: 550, cliquer: 550, survol_pays: 480, survol_courbe: 500, curseur_periode: 550, cliquer_pays: 550 };
// les gestes commencent après l'apparition de la légende qui les annonce (actions placées à « pN+0,5 » et plus)

async function executer(page, a) {
  switch (a.type) {
    case 'survol': { const c = await centre(page, a.cible); await deplacer(page, c.x, c.y, ANTICIPATION.survol); break; }
    case 'choisir': {
      const c = await centre(page, a.cible); await deplacer(page, c.x, c.y, ANTICIPATION.choisir);
      await page.evaluate(([x, y]) => window.__demo.halo(x, y), [c.x, c.y]);
      await page.selectOption(a.cible, a.valeur);   // le menu natif n'est pas filmé : on montre le choix directement
      break;
    }
    case 'cliquer': {
      const c = await centre(page, a.cible); await deplacer(page, c.x, c.y, ANTICIPATION.cliquer);
      if (a.navigation) {
        await Promise.all([page.waitForURL(u => !u.toString().includes('carte_mp')), page.mouse.click(c.x, c.y)]);
        await prete(page);
      } else await page.mouse.click(c.x, c.y);
      break;
    }
    case 'cliquer_pays': {   // ouvre la fiche du pays, comme un clic sur la carte
      const p = await pointPays(page, a.pays); await deplacer(page, p.x, p.y, ANTICIPATION.cliquer_pays);
      await page.mouse.click(p.x, p.y);
      await page.waitForSelector('.leaflet-popup', { timeout: 3000 });
      break;
    }
    case 'survol_pays': { const p = await pointPays(page, a.pays); await deplacer(page, p.x, p.y, ANTICIPATION.survol_pays); break; }
    case 'anneaux_pays': {
      const pts = [];
      for (const n of a.pays) { const p = await pointPays(page, n); pts.push([p.x, p.y]); }
      await page.evaluate(([pts, ms]) => window.__demo.anneaux(pts, ms), [pts, a.duree * 1000]);
      break;
    }
    case 'encadre': {
      const c = await centre(page, a.cible);
      await page.evaluate(([r, ms, l]) => window.__demo.encadre(r, ms, l), [c.b, a.duree * 1000, a.legende || null]);
      break;
    }
    case 'survol_courbe': {
      const c = await centre(page, '#graphe-prix svg');
      const x = c.b.x + c.b.width * (0.06 + 0.9 * a.position), y = c.b.y + c.b.height * 0.5;
      await deplacer(page, x, y, ANTICIPATION.survol_courbe);
      break;
    }
    case 'curseur_periode': {
      // geste de glisser montré par le curseur ; la valeur suit le geste, comme avec la souris
      const loc = page.locator(a.cible), b = await loc.boundingBox();
      const [min, max, v0] = await loc.evaluate(e => [Number(e.min), Number(e.max), Number(e.value)]);
      const xDe = v => b.x + 10 + (b.width - 20) * (v - min) / (max - min), y = b.y + b.height / 2;
      await deplacer(page, xDe(v0), y, ANTICIPATION.curseur_periode);
      await page.evaluate(([x, y]) => window.__demo.halo(x, y), [xDe(v0), y]);
      const pas = Math.sign(a.valeur - v0);
      for (let v = v0 + pas; pas && v !== a.valeur + pas; v += pas) {
        await deplacer(page, xDe(v), y, 200);
        await loc.evaluate((e, v) => { e.value = v; e.dispatchEvent(new Event('input', { bubbles: true })); }, v);
      }
      break;
    }
    case 'defiler':
      await page.evaluate(sel => document.querySelector(sel).scrollIntoView({ behavior: 'smooth', block: 'center' }), a.cible);
      await pause(700);
      break;
    default: throw new Error('action inconnue : ' + a.type);
  }
}

// ------------------------------------------------------------------ scènes
async function enregistrer(browser, s) {
  const dossier = path.join(RACINE, 'recordings', 'tmp-' + s.id);
  fs.rmSync(dossier, { recursive: true, force: true });
  const contexte = await browser.newContext({ viewport: TAILLE, deviceScaleFactor: 1, recordVideo: { dir: dossier, size: TAILLE } });
  await contexte.addInitScript(COUCHE);
  const page = await contexte.newPage();
  const t0 = Date.now();
  await page.goto(BASE + s.page, { waitUntil: 'load' });
  await prete(page);
  souris = { x: 1650, y: 160 };                     // zone neutre (ni pays ni barre) : aucune infobulle avant la première légende
  await page.mouse.move(souris.x, souris.y);
  await pause(600);                                  // tuiles et carte posées
  // Repère de synchronisation : carré magenta dans le coin, retiré à l'instant exact où la scène commence.
  // render.py retrouve sa dernière image dans la vidéo (l'horodatage de la vidéo ne suit pas l'horloge de la page).
  await page.evaluate(() => { const m = document.createElement('div'); m.id = 'demo-synchro';
    m.style.cssText = 'position:fixed;left:0;top:0;width:24px;height:24px;background:#ff00ff;z-index:2147483647';
    document.documentElement.appendChild(m); });
  await pause(500);
  await page.evaluate(() => document.getElementById('demo-synchro').remove());
  const debut = Date.now();
  // ordre des gestes : par instant de départ (l'action moins la durée du geste qui la prépare)
  const actions = [...s.actions].sort((p, q) => (p.a * 1000 - (ANTICIPATION[p.type] || 0)) - (q.a * 1000 - (ANTICIPATION[q.type] || 0)));
  for (const a of actions) {
    const avance = ANTICIPATION[a.type] || 0;
    await pause(debut + a.a * 1000 - avance - Date.now());
    const retard = Date.now() - (debut + a.a * 1000 - avance);
    if (retard > 250) console.warn(`  ${s.id} : action ${a.type} en retard de ${retard} ms`);
    await executer(page, a);
  }
  await pause(debut + s.duree * 1000 + 400 - Date.now());
  const video = page.video();
  await contexte.close();
  const cible = path.join(RACINE, 'recordings', s.id + '.webm');
  fs.copyFileSync(await video.path(), cible);
  fs.rmSync(dossier, { recursive: true, force: true });
  console.log(`${s.id} : ${cible} (scène à partir de ${((debut - t0) / 1000).toFixed(2)} s)`);
  return (debut - t0) / 1000;
}

async function fondEtLogo(browser) {
  const page = await browser.newPage({ viewport: TAILLE });
  await page.goto(BASE + '/carte_mp.html?matiere=Copper&debut=2021&fin=2026', { waitUntil: 'load' });
  await page.waitForFunction(() => document.querySelectorAll('.leaflet-interactive').length > 100);
  await page.click('#replier');                     // vue globale : panneau replié
  await pause(700);
  fs.mkdirSync(path.join(RACINE, 'build'), { recursive: true });
  await page.screenshot({ path: path.join(RACINE, 'build', 'fond_carte.png') });
  // logo réel de l'application (favicon.svg) rendu en grand, fond transparent
  const svg = fs.readFileSync(path.join(DEPOT, 'matieres_premieres', 'favicon.svg'), 'utf8');
  await page.setViewportSize({ width: 512, height: 512 });
  await page.setContent(`<html><body style="margin:0;background:transparent">${svg.replace('<svg ', '<svg width="512" height="512" ')}</body></html>`);
  fs.mkdirSync(path.join(RACINE, 'assets', 'logo'), { recursive: true });
  await page.screenshot({ path: path.join(RACINE, 'assets', 'logo', 'logo.png'), omitBackground: true });
  await page.close();
}

const browser = await chromium.launch();
try {
  const sante = await fetch(BASE + '/sante').catch(() => null);
  if (!sante || !sante.ok) throw new Error(`application injoignable sur ${BASE} : lancez ./deploy.sh (ou définissez DEMO_URL)`);
  fs.mkdirSync(path.join(RACINE, 'recordings'), { recursive: true });
  const fichierDec = path.join(RACINE, 'recordings', 'decalages.json');
  const decalages = fs.existsSync(fichierDec) ? JSON.parse(fs.readFileSync(fichierDec, 'utf8')) : {};
  if (!seulement.length) await fondEtLogo(browser);
  for (const s of plan.scenes) {
    if (seulement.length && !seulement.includes(s.id)) continue;
    decalages[s.id] = await enregistrer(browser, s);
  }
  fs.writeFileSync(fichierDec, JSON.stringify(decalages, null, 1));
} finally {
  await browser.close();
}
