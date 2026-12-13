// Tableau de bord des matières premières : lit data/mp.json et /api/change (facultatif), comme la carte.
// Filtres (matière, pays, période) en haut ; ils règlent les chiffres clés, la courbe des prix, le classement des
// producteurs et le détail des sources. L'état est dans l'adresse (?matiere=&pays=&debut=&fin=) : un lien depuis
// l'encart d'un pays sur la carte ouvre directement la bonne vue, et la période est partagée avec la carte.

const ANNEE_MIN = 2021, NB_PRODUCTEURS = 10;
const fmt = (n, d = 1) => n == null ? '—' : n.toLocaleString('fr-FR', { maximumFractionDigits: d });
const fmtPrix = n => n.toLocaleString('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const periodeAff = p => p.replace(/^(\d{4})M(\d{2})$/, '$2-$1');   // « 2026M10 » s'écrit « 10-2026 »
const MOIS = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'];
const periodeLongue = p => { const m = p.match(/^(\d{4})M(\d{2})$/); return m ? `${MOIS[+m[2] - 1]} ${m[1]}` : p; };

let donnees = null, change, anneeMax = 2026;
const etat = { matiere: 'Copper', pays: '', debut: ANNEE_MIN, fin: 2026 };

// --- Prix : dollars d'origine -> euros (ou dollars) par tonne, au taux moyen de chaque période ---------------------
function montant(v, devise) {
  for (const [seuil, prefixe] of [[1e6, 'M'], [1e3, 'k']]) if (Math.abs(v) >= seuil * 0.999995) return `${fmtPrix(v / seuil)} ${prefixe}${devise}`;
  return `${fmtPrix(v)} ${devise}`;
}
const tauxDe = periode => change && change.disponible ? (periode.includes('M') ? change.mensuel : change.annuel || {})[periode] : undefined;
function serieAffichee(p, serie) {
  if (!p.facteur_t) return { serie, devise: null, unite: p.unite === 'index' ? 'indice' : p.unite, format: v => fmtPrix(v) };
  const par = `/t${p.seche ? ' sèche' : ''}${p.contenu ? ' de substance contenue' : ''}`;
  if (serie.every(([d]) => tauxDe(d))) return { serie: serie.map(([d, v]) => [d, v * p.facteur_t * tauxDe(d)]), devise: '€', unite: '€ ' + par, format: v => montant(v, '€') };
  return { serie: serie.map(([d, v]) => [d, v * p.facteur_t]), devise: '$', unite: '$ ' + par, format: v => montant(v, '$') };
}
const dansPeriode = d => +d.slice(0, 4) >= etat.debut && +d.slice(0, 4) <= etat.fin;
const periodeTexte = () => etat.debut === etat.fin ? String(etat.debut) : `${etat.debut} – ${etat.fin}`;
const anneeProd = m => (etat.fin >= 2025 || m.monde_2024 == null) ? 2025 : 2024;
const prodDe = (p, an) => an === 2025 ? { v: p.production, part: p.part, rang: p.rang } : { v: p.production_2024, part: p.part_2024, rang: p.rang_2024 };
const nomPays = (m, cle) => (m.pays[cle] && m.pays[cle].nom_fr) || cle;
const variation = (a, b) => a && b != null ? 100 * (b / a - 1) : null;
const signe = v => v == null ? '—' : `${v > 0 ? '+' : ''}${fmt(v)} %`;
const classeVar = v => v == null || Math.abs(v) < 0.05 ? '' : v > 0 ? 'hausse' : 'baisse';

// --- État dans l'adresse et dans le stockage local (période partagée avec la carte) ----------------------------------
function lireEtat() {
  const q = new URLSearchParams(location.search);
  let s = {};
  try { s = JSON.parse(localStorage.getItem('periode_mp') || '{}'); } catch (e) { s = {}; }
  const borne = (v, defaut) => { const n = parseInt(v, 10); return isNaN(n) ? defaut : Math.min(anneeMax, Math.max(ANNEE_MIN, n)); };
  const debut = borne(q.get('debut') || s.debut, ANNEE_MIN), fin = borne(q.get('fin') || s.fin, anneeMax);
  etat.debut = Math.min(debut, fin); etat.fin = Math.max(debut, fin);
  if (q.get('matiere') && donnees.matieres[q.get('matiere')]) etat.matiere = q.get('matiere');
  etat.pays = q.get('pays') && donnees.matieres[etat.matiere].pays[q.get('pays')] ? q.get('pays') : '';
}
function ecrireEtat() {
  const q = new URLSearchParams({ matiere: etat.matiere, debut: etat.debut, fin: etat.fin });
  if (etat.pays) q.set('pays', etat.pays);
  history.replaceState(null, '', `${location.pathname}?${q.toString()}`);
  try { localStorage.setItem('periode_mp', JSON.stringify({ debut: etat.debut, fin: etat.fin })); } catch (e) { /* sans mémoire */ }
  const retour = new URLSearchParams({ matiere: etat.matiere, debut: etat.debut, fin: etat.fin });
  document.getElementById('vers-carte').href = `carte_mp.html?${retour.toString()}`;
}

// --- Filtres -----------------------------------------------------------------------------------------------------
const selMatiere = document.getElementById('matiere'), selPays = document.getElementById('pays');
const curseurDebut = document.getElementById('periode-debut'), curseurFin = document.getElementById('periode-fin');
function remplirMatieres() {
  selMatiere.innerHTML = Object.entries(donnees.matieres).sort((a, b) => a[1].nom.localeCompare(b[1].nom, 'fr'))
    .map(([k, m]) => `<option value="${esc(k)}"${k === etat.matiere ? ' selected' : ''}>${esc(m.nom)}${m.critique ? ' ★' : ''}</option>`).join('');
}
function remplirPays() {
  const m = donnees.matieres[etat.matiere];
  const liste = Object.keys(m.pays).sort((a, b) => nomPays(m, a).localeCompare(nomPays(m, b), 'fr'));
  selPays.innerHTML = `<option value="">Monde (tous les pays)</option>` +
    liste.map(k => `<option value="${esc(k)}"${k === etat.pays ? ' selected' : ''}>${esc(nomPays(m, k))}</option>`).join('');
}
function preparerCurseur() {
  [curseurDebut, curseurFin].forEach(c => { c.min = ANNEE_MIN; c.max = anneeMax; });
  curseurDebut.value = etat.debut; curseurFin.value = etat.fin;
  const annees = []; for (let a = ANNEE_MIN; a <= anneeMax; a++) annees.push(a);
  document.getElementById('graduations').innerHTML = annees.map(a => `<span>${a}</span>`).join('');
  majCurseur();
}
function majCurseur() {
  const etendue = (anneeMax - ANNEE_MIN) || 1, g = (etat.debut - ANNEE_MIN) / etendue * 100, d = (etat.fin - ANNEE_MIN) / etendue * 100;
  document.getElementById('periode-piste').style.background =
    `linear-gradient(90deg, rgba(255,255,255,.12) ${g}%, #f2a65a ${g}%, #f2a65a ${d}%, rgba(255,255,255,.12) ${d}%)`;
  document.getElementById('periode-texte').textContent = periodeTexte();
}
function surCurseur(e) {
  let debut = +curseurDebut.value, fin = +curseurFin.value;
  if (debut > fin) { if (e.target === curseurDebut) fin = debut; else debut = fin; }
  curseurDebut.value = debut; curseurFin.value = fin;
  etat.debut = debut; etat.fin = fin;
  majCurseur(); afficher();
}
curseurDebut.addEventListener('input', surCurseur);
curseurFin.addEventListener('input', surCurseur);
selMatiere.addEventListener('change', () => {
  etat.matiere = selMatiere.value;
  if (!donnees.matieres[etat.matiere].pays[etat.pays]) etat.pays = '';
  remplirPays(); afficher();
});
selPays.addEventListener('change', () => { etat.pays = selPays.value; afficher(); });

// --- Bulle d'information (survol des graphiques) ------------------------------------------------------------------
const bulle = document.getElementById('bulle');
function montrerBulle(html, x, y) {
  bulle.innerHTML = html; bulle.hidden = false;
  const l = bulle.offsetWidth, h = bulle.offsetHeight;
  bulle.style.left = Math.min(window.innerWidth - l - 8, Math.max(8, x - l / 2)) + 'px';
  bulle.style.top = Math.max(8, y - h - 14) + 'px';
}
const cacherBulle = () => { bulle.hidden = true; };

// --- Graphique : évolution du prix (une seule série, pas de légende ; réticule et bulle au survol) --------------------
function graduationsY(min, max, n = 4) {
  const brut = (max - min) / n || Math.abs(max) || 1, p = Math.pow(10, Math.floor(Math.log10(brut)));
  const pas = [1, 2, 2.5, 5, 10].map(x => x * p).find(x => x >= brut);
  const debut = Math.floor(min / pas) * pas, ticks = [];
  for (let v = debut; v <= max + pas * 0.001; v += pas) ticks.push(v);
  if (ticks[ticks.length - 1] < max) ticks.push(ticks[ticks.length - 1] + pas);
  return ticks;
}
const court = v => { for (const [s, x] of [[1e6, ' M'], [1e3, ' k']]) if (Math.abs(v) >= s) return fmt(v / s, 1) + x; return fmt(v, 2); };

function graphePrix(c) {
  const boite = document.getElementById('graphe-prix');
  const serie = c.serie, n = serie.length;
  if (n < 2) { boite.innerHTML = `<div class="vide">${n ? 'Un seul point sur la période : pas de courbe à tracer.' : 'Aucun prix publié sur la période choisie.'}</div>`; return; }
  const W = Math.max(320, boite.clientWidth), H = 280, mg = 58, md = 18, mh = 14, mb = 30;
  const v = serie.map(x => x[1]), ticks = graduationsY(Math.min(...v), Math.max(...v)), y0 = ticks[0], y1 = ticks[ticks.length - 1];
  const X = i => mg + i / (n - 1) * (W - mg - md), Y = val => mh + (1 - (val - y0) / ((y1 - y0) || 1)) * (H - mh - mb);
  const ligne = serie.map(([, val], i) => `${i ? 'L' : 'M'}${X(i).toFixed(1)},${Y(val).toFixed(1)}`).join('');
  const aire = `${ligne}L${X(n - 1).toFixed(1)},${(H - mb).toFixed(1)}L${X(0).toFixed(1)},${(H - mb).toFixed(1)}Z`;
  const pasX = Math.max(1, Math.ceil(n / 7));
  const etiquettesX = serie.map(([d], i) => (i % pasX === 0 || i === n - 1) && !(i !== n - 1 && n - 1 - i < pasX / 2)
    ? `<text x="${X(i).toFixed(1)}" y="${H - 8}" text-anchor="${i === n - 1 ? 'end' : i === 0 ? 'start' : 'middle'}">${esc(periodeAff(d))}</text>` : '').join('');
  const points = n <= 12 ? serie.map(([, val], i) => `<circle cx="${X(i).toFixed(1)}" cy="${Y(val).toFixed(1)}" r="4" class="point"/>`).join('') : '';
  boite.innerHTML = `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="Évolution du prix sur la période">
    <defs><linearGradient id="degrade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f2a65a" stop-opacity=".28"/><stop offset="1" stop-color="#f2a65a" stop-opacity="0"/></linearGradient></defs>
    ${ticks.map(t => `<line x1="${mg}" x2="${W - md}" y1="${Y(t).toFixed(1)}" y2="${Y(t).toFixed(1)}" class="grille-ligne"/><text x="${mg - 8}" y="${(Y(t) + 4).toFixed(1)}" text-anchor="end">${court(t)}</text>`).join('')}
    <path d="${aire}" fill="url(#degrade)"/>
    <path d="${ligne}" class="ligne-prix"/>
    ${points}${etiquettesX}
    <line id="reticule" y1="${mh}" y2="${H - mb}" class="reticule" style="display:none"/>
    <circle id="point-actif" r="5" class="point-actif" style="display:none"/>
    <rect id="zone-survol" x="${mg}" y="0" width="${W - mg - md}" height="${H}" fill="transparent"/>
  </svg>`;
  const zone = boite.querySelector('#zone-survol'), ret = boite.querySelector('#reticule'), pt = boite.querySelector('#point-actif');
  zone.addEventListener('pointermove', e => {
    const r = zone.getBoundingClientRect(), i = Math.max(0, Math.min(n - 1, Math.round((e.clientX - r.left) / r.width * (n - 1))));
    const [d, val] = serie[i], precedent = i ? serie[i - 1][1] : null;
    ret.setAttribute('x1', X(i)); ret.setAttribute('x2', X(i)); ret.style.display = '';
    pt.setAttribute('cx', X(i)); pt.setAttribute('cy', Y(val)); pt.style.display = '';
    const s = boite.querySelector('svg').getBoundingClientRect();
    montrerBulle(`<b>${esc(periodeLongue(d))}</b><br>${c.format(val)} <span class="discret">${esc(c.unite)}</span>` +
      (precedent ? `<br><span class="${classeVar(variation(precedent, val))}">${signe(variation(precedent, val))}</span> <span class="discret">vs période précédente</span>` : ''),
      s.left + X(i) * s.width / W, s.top + Y(val) * s.height / H);
  });
  zone.addEventListener('pointerleave', () => { ret.style.display = 'none'; pt.style.display = 'none'; cacherBulle(); });
}

function tablePrix(c, brute, p) {
  document.getElementById('table-prix').innerHTML = !c.serie.length ? '<div class="vide">Aucune donnée.</div>' :
    `<table><thead><tr><th>Période</th><th class="n">Prix affiché (${esc(c.unite)})</th><th class="n">Valeur d'origine (${esc(p.unite)})</th></tr></thead><tbody>` +
    c.serie.map(([d, v], i) => `<tr><td>${esc(periodeLongue(d))}</td><td class="n">${c.format(v)}</td><td class="n">${fmt(brute[i][1], 4)}</td></tr>`).reverse().join('') +
    '</tbody></table>';
}

// --- Graphique : premiers producteurs de l'année (barres horizontales, une couleur ; le pays choisi ressort) ---------
function grapheProducteurs(m, an, unite) {
  const lignes = Object.entries(m.pays).map(([k, p]) => ({ k, nom: nomPays(m, k), ...prodDe(p, an) })).filter(x => x.v != null)
    .sort((a, b) => b.v - a.v);
  document.getElementById('titre-producteurs').textContent = `Premiers producteurs · ${an}`;
  document.getElementById('producteurs-unite').textContent = unite;
  const boite = document.getElementById('graphe-producteurs');
  if (!lignes.length) { boite.innerHTML = '<div class="vide">Aucun producteur déclaré pour cette année.</div>'; return; }
  let vus = lignes.slice(0, NB_PRODUCTEURS);
  const choisi = lignes.find(x => x.k === etat.pays);
  if (choisi && !vus.includes(choisi)) vus = [...vus, choisi];   // le pays choisi reste visible, même hors des 10 premiers
  const max = lignes[0].v;
  // les barres sont reconstruites : au clavier, on redonne le focus à la même (sinon il repart du début de la page)
  const actif = boite.contains(document.activeElement) ? document.activeElement.dataset.pays : null;
  boite.innerHTML = `<div class="barres">${vus.map(l => `<button type="button" aria-pressed="${l.k === etat.pays}" class="barre-ligne${l.k === etat.pays ? ' choisi' : ''}" data-pays="${esc(l.k)}">
      <span class="barre-nom"><span class="rang">${l.rang || '·'}</span>${esc(l.nom)}</span>
      <span class="barre-piste"><span class="barre-remplie" style="width:${Math.max(1, 100 * l.v / max).toFixed(1)}%"></span></span>
      <span class="barre-valeur">${fmt(l.v)}${l.part != null ? ` <small>${fmt(l.part)} %</small>` : ''}</span></button>`).join('')}</div>
    <div class="discret pied">${lignes.length} pays producteurs déclarés · cliquer une barre pour choisir le pays</div>`;
  boite.querySelectorAll('.barre-ligne').forEach(b => {
    b.addEventListener('click', () => { etat.pays = etat.pays === b.dataset.pays ? '' : b.dataset.pays; selPays.value = etat.pays; afficher(); });
    b.addEventListener('pointermove', e => {
      const l = lignes.find(x => x.k === b.dataset.pays), p = m.pays[l.k];
      const autre = an === 2025 ? p.production_2024 : p.production, evo = an === 2025 ? variation(autre, l.v) : variation(l.v, autre);
      montrerBulle(`<b>${esc(l.nom)}</b><br>Production ${an} : ${fmt(l.v)} <span class="discret">${esc(unite)}</span>` +
        (l.part != null ? `<br>${fmt(l.part)} % du monde · rang ${l.rang}` : '') +
        (evo != null ? `<br>Évolution 2024 → 2025 : <span class="${classeVar(evo)}">${signe(evo)}</span>` : ''), e.clientX, e.clientY);
    });
    b.addEventListener('pointerleave', cacherBulle);
    if (b.dataset.pays === actif) b.focus();
  });
}

// --- Chiffres clés -----------------------------------------------------------------------------------------------
const tuile = (titre, valeur, detail = '', classe = '') =>
  `<div class="tuile ${classe}"><div class="tuile-titre">${titre}</div><div class="tuile-valeur">${valeur}</div><div class="tuile-detail">${detail}</div></div>`;

function tuiles(m, c, an, unite) {
  const t = [];
  if (c && c.serie.length) {
    const v = c.serie.map(x => x[1]), dernier = v[v.length - 1], moyenne = v.reduce((a, b) => a + b, 0) / v.length;
    const imin = v.indexOf(Math.min(...v)), imax = v.indexOf(Math.max(...v)), evo = variation(v[0], dernier);
    t.push(tuile('Dernier prix', c.format(dernier), `${esc(periodeLongue(c.serie[v.length - 1][0]))} · ${esc(c.unite)}`, 'principale'));
    t.push(tuile(`Prix moyen ${periodeTexte()}`, c.format(moyenne), `${v.length} ${c.serie[0][0].includes('M') ? 'mois' : 'années'} de données`));
    t.push(tuile('Évolution sur la période', `<span class="${classeVar(evo)}">${signe(evo)}</span>`,
      `de ${esc(periodeLongue(c.serie[0][0]))} à ${esc(periodeLongue(c.serie[v.length - 1][0]))}`));
    t.push(tuile('Plus bas · plus haut', `${c.format(v[imin])}<br>${c.format(v[imax])}`,
      `bas : ${esc(periodeLongue(c.serie[imin][0]))} · haut : ${esc(periodeLongue(c.serie[imax][0]))}`, 'compacte'));
  } else {
    t.push(tuile('Prix', '—', m.prix ? `Aucun prix publié sur ${periodeTexte()}` : 'Aucun prix publié pour cette matière', 'principale'));
  }
  const monde = an === 2025 ? m.monde : m.monde_2024, evoMonde = variation(m.monde_2024, m.monde);
  t.push(tuile(`Production mondiale ${an}`, `${fmt(monde)}`, `${esc(unite)}${evoMonde != null ? ` · 2024 → 2025 : <span class="${classeVar(evoMonde)}">${signe(evoMonde)}</span>` : ''}`));
  if (etat.pays) {
    const p = m.pays[etat.pays], d = prodDe(p, an), evo = variation(p.production_2024, p.production);
    t.push(tuile(`${esc(nomPays(m, etat.pays))} · ${an}`, `${fmt(d.v)}`,
      `${d.part != null ? fmt(d.part) + ' % du monde' : 'part non calculée'}${d.rang ? ` · rang ${d.rang}` : ''}${evo != null ? ` · 2024 → 2025 : <span class="${classeVar(evo)}">${signe(evo)}</span>` : ''}`, 'pays'));
  } else {
    const lignes = Object.values(m.pays).map(p => prodDe(p, an)).filter(x => x.v != null).sort((a, b) => b.v - a.v);
    const top3 = lignes.slice(0, 3).reduce((s, x) => s + (x.part || 0), 0);
    t.push(tuile('Concentration', lignes.length >= 3 ? `${fmt(top3)} %` : '—', `part des 3 premiers producteurs · ${lignes.length} pays`));
  }
  document.getElementById('tuiles').innerHTML = t.join('');
}

// --- Sources et méthode ------------------------------------------------------------------------------------------
function sources(m, pp, c, unite) {
  const L = donnees.sources.liens || {}, lien = (u, texte) => u ? `<a href="${esc(u)}" target="_blank" rel="noopener noreferrer">${esc(texte)} ↗</a>` : esc(texte);
  const p = m.prix, blocs = [];
  if (p) {
    const banque = p.source.startsWith('Banque'), detailOrigine = p.source.replace(/^USGS, prix annuel \((.*)\)$/, '$1');
    const conversion = !p.facteur_t ? 'Valeur affichée telle que publiée (pas de conversion en tonnes).'
      : `Valeur d'origine en <i>${esc(p.unite)}</i> × ${fmt(p.facteur_t, 6)} = dollars par tonne${p.contenu ? ' de substance contenue' : ''}` +
        (c && c.devise === '€' ? ', puis × taux moyen EUR/USD de chaque période (mois ou année).' : '.');
    blocs.push(`<div class="source-bloc"><div class="source-titre"><span class="pastille p-prix"></span>Prix</div>
      <p><b>${banque ? 'Banque mondiale, Commodity Price Data (« Pink Sheet »)' : 'USGS, Mineral Commodity Summaries 2026'}</b> —
      ${banque ? 'prix mondial mensuel, licence CC BY 4.0' : 'prix annuel, domaine public'}. ${lien(banque ? L.banque_mondiale : L.usgs, 'Page de la source')}</p>
      ${banque ? '' : `<p>Série d'origine : <q lang="en">${esc(detailOrigine)}</q>${p.description ? `<br>Traduction : ${esc(p.description)}` : ''}</p>`}
      <p>${conversion}</p>
      <p class="discret">Période couverte par la source : ${esc(periodeLongue(p.serie[0][0]))} à ${esc(periodeLongue(p.serie[p.serie.length - 1][0]))}${pp && pp.length ? ` · affichée : ${esc(periodeLongue(pp[0][0]))} à ${esc(periodeLongue(pp[pp.length - 1][0]))}` : ''}.
      Ce prix est une référence de marché (cours mondial ou valeur moyenne aux États-Unis) : il est le même quel que soit le pays producteur.</p></div>`);
  } else {
    blocs.push(`<div class="source-bloc"><div class="source-titre"><span class="pastille p-prix"></span>Prix</div>
      <p>Ni l'USGS ni la Banque mondiale ne publient de prix pour cette matière (ou seulement une fourchette non chiffrable).</p></div>`);
  }
  blocs.push(`<div class="source-bloc"><div class="source-titre"><span class="pastille p-prod"></span>Production et réserves</div>
    <p><b>USGS, Mineral Commodity Summaries 2026</b> — domaine public. ${lien(L.usgs, 'Page de la source')}</p>
    <p>Mesure : ${esc(m.detail_fr || m.detail)} · unité : ${esc(unite)} (1 tonne = 1 000 kg). Production par pays publiée pour 2024 et 2025 seulement (2025 : estimations) ; pas encore de données 2026.
    ${m.monde_publie ? 'Total mondial publié par l\'USGS.' : 'Pas de total mondial publié : somme des pays déclarés.'}
    ${m.reserves_monde != null ? `Réserves mondiales : ${fmt(m.reserves_monde)} ${esc(m.reserves_unite_fr || m.reserves_unite || '')}${m.reserves_annee ? ' (' + esc(m.reserves_annee) + ')' : ''}.` : 'Pas de total mondial publié pour les réserves.'}</p></div>`);
  const ch = change && change.disponible
    ? `<p><b>${esc(change.source)}</b> — ${esc(change.devise)}${change.dernier ? `, dernier taux ${fmt(change.dernier.taux, 5)} le ${esc(change.dernier.date)}` : ''}.
       ${lien(L.change, 'API Frankfurter')} · ${lien(L.bce, 'Taux de référence de la BCE')}</p>`
    : `<p>Taux de change indisponible${change && change.raison ? ' : ' + esc(change.raison) : ''} : les prix sont affichés en dollars.</p>`;
  blocs.push(`<div class="source-bloc"><div class="source-titre"><span class="pastille p-change"></span>Taux de change</div>${ch}</div>`);
  blocs.push(`<div class="source-bloc"><div class="source-titre"><span class="pastille p-carte"></span>Frontières</div>
    <p>${esc(donnees.sources.frontieres)}. ${lien(L.natural_earth, 'Natural Earth')}</p></div>`);
  document.getElementById('sources').innerHTML = blocs.join('');
}

// --- Page --------------------------------------------------------------------------------------------------------
function afficher() {
  ecrireEtat();
  const m = donnees.matieres[etat.matiere], an = anneeProd(m), unite = m.unite_fr || m.unite;
  const p = m.prix, brute = p ? p.serie.filter(([d]) => dansPeriode(d)) : [];
  const c = p ? serieAffichee(p, brute) : null;
  document.getElementById('titre').innerHTML = `<h2>${esc(m.nom)}${m.critique ? ' <span class="etoile" title="Minerai critique (liste USGS 2025)">★</span>' : ''}${etat.pays ? ` <span class="discret">· ${esc(nomPays(m, etat.pays))}</span>` : ''}</h2>
    <div class="discret">${esc(m.detail_fr || m.detail)} · période ${periodeTexte()}${an === 2024 ? ' · production par pays : 2024 (dernière année publiée dans la période)' : ''}</div>
    ${etat.fin > 2025 ? `<div class="avis">Pas de production 2026 publiée (l'USGS publie 2024 et 2025 ; 2026 paraîtra début 2027) : les chiffres de production sont ceux de 2025.
      ${!p ? '' : +p.serie[p.serie.length - 1][0].slice(0, 4) >= 2026
        ? `Prix : mensuels (Banque mondiale), disponibles jusqu'en ${esc(periodeLongue(p.serie[p.serie.length - 1][0]))}.`
        : `Prix : pas de données 2026 non plus pour cette matière, le dernier prix publié (USGS, annuel) date de ${esc(p.serie[p.serie.length - 1][0])}.`}</div>` : ''}`;
  tuiles(m, c, an, unite);
  document.getElementById('prix-unite').textContent = c ? c.unite : '';
  if (c) { graphePrix(c); tablePrix(c, brute, p); }
  else { document.getElementById('graphe-prix').innerHTML = '<div class="vide">Aucun prix publié pour cette matière.</div>'; document.getElementById('table-prix').innerHTML = ''; }
  grapheProducteurs(m, an, unite);
  sources(m, c && c.serie, c, unite);
}

let attente;
window.addEventListener('resize', () => { clearTimeout(attente); attente = setTimeout(() => donnees && afficher(), 150); });

function afficherDonnees(d) {
  donnees = d;
  change = undefined;
  json('api/change').catch(() => null).then(ch => { change = ch; if (donnees) afficher(); });
  anneeMax = Math.max(ANNEE_MIN, ...Object.values(d.matieres).filter(m => m.prix).map(m => +m.prix.serie[m.prix.serie.length - 1][0].slice(0, 4)));
  lireEtat(); remplirMatieres(); remplirPays(); preparerCurseur(); afficher();
}

const chargeur = creerChargeur({
  obtenir: () => json('data/mp.json').then(d => {
    if (!d.matieres || !Object.keys(d.matieres).length) throw new AucuneDonnee();
    return d;
  }),
  appliquer: afficherDonnees,
  etat: (nom, d) => {
    document.getElementById('chargement').hidden = nom !== 'chargement';
    if (nom === 'pret') document.getElementById('erreur').hidden = true;
    if (nom === 'erreur') {
      document.getElementById('erreur-titre').textContent = d.titre;
      document.getElementById('erreur-texte').textContent = d.texte +
        (d.essai && !d.texte.includes('arrêtés') ? ` Nouvel essai automatique dans ${d.attente} secondes.` : '');
      document.getElementById('erreur').hidden = false;
    }
  },
  signaler: e => { console.error('Erreur d\'affichage :', e); if (window.reportError) reportError(e); }
});
document.getElementById('btn-reessayer').addEventListener('click', () => { chargeur.reessayer(); });
chargeur.charger();
