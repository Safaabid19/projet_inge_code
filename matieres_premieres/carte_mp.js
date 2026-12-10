// Carte des matières premières : lit data/mp.json, data/brut/pays.geojson et /api/change (facultatif).
// Le navigateur ne parle qu'au serveur de la carte : c'est lui qui appelle l'API de change externe (voir python/serveur.py).
// Un seul monde, sans répétition au dézoom : déplacement limité aux bords du monde,
// et zoom minimal tel que le monde occupe toute la largeur de la fenêtre. Aucun fond de carte externe : tout vient du serveur de la carte.
const MONDE = L.latLngBounds([[-85, -180], [85, 180]]);
const VUE_INITIALE = { centre: [20, 10], zoom: 2 };
const carte = L.map('carte', { maxBounds: MONDE, maxBoundsViscosity: 1.0, maxZoom: 10 });
// Zoom minimal : un monde (256 px au zoom 0, doublé à chaque niveau) au moins aussi large que la carte
const zoomMinimal = () => Math.max(1, Math.ceil(Math.log2(carte.getSize().x / 256)));
function recentrer() {
  carte.setMinZoom(zoomMinimal());
  carte.setView(VUE_INITIALE.centre, Math.max(VUE_INITIALE.zoom, carte.getMinZoom()));
}
recentrer();
carte.on('resize', () => carte.setMinZoom(zoomMinimal()));

// Bouton de recentrage, sous les boutons de zoom
const Recentrer = L.Control.extend({
  options: { position: 'topleft' },
  onAdd() {
    const bloc = L.DomUtil.create('div', 'leaflet-bar');
    const lien = L.DomUtil.create('a', 'bouton-recentrer', bloc);
    lien.href = '#'; lien.textContent = '⌂';
    lien.title = 'Revenir à la vue initiale'; lien.setAttribute('role', 'button'); lien.setAttribute('aria-label', lien.title);
    L.DomEvent.disableClickPropagation(bloc);
    L.DomEvent.on(lien, 'click', e => { L.DomEvent.preventDefault(e); recentrer(); });
    return bloc;
  }
});
new Recentrer().addTo(carte);
// Fond de carte dessiné par l'application : mer (rectangle du monde) et terre (pays) opaques, gris clair.
// Les pays colorés gardent leur transparence au-dessus.
const COULEUR_MER = '#d0cfd4', COULEUR_TERRE = '#efefef';
carte.createPane('mer');
carte.getPane('mer').style.zIndex = 250;   // sous les pays (400)
L.rectangle(MONDE, { pane: 'mer', stroke: false, fillColor: COULEUR_MER, fillOpacity: 1, interactive: false }).addTo(carte);
let baseTerre = null;
carte.attributionControl.addAttribution('Frontières et mers : Natural Earth');

// Noms français des océans et mers : Natural Earth (ne_110m_geography_marine_polys, champ name_fr), placés au centre de la
// zone. [nom, latitude, longitude, type] : 0 = océan (toujours affiché), 1 = mer ou golfe (affiché en zoomant).
const MERS = [
  ["Océan Arctique", 83.9, -5.84, 0],
  ["Océan Austral", -65.42, -18.41, 0],
  ["Océan Atlantique", 31.64, -37.33, 0],
  ["Océan Pacifique", 23.75, -141.5, 0],
  ["Océan Pacifique", -30.52, -126.83, 0],
  ["Océan Indien", -33.85, 82.31, 0],
  ["Océan Atlantique", -34.02, -18.94, 0],
  ["Mer Noire", 43.25, 34.16, 1],
  ["Mer des Philippines", 18.72, 133.67, 1],
  ["Mer de Tasman", -39.64, 160.68, 1],
  ["Golfe du Bengale", 13.57, 87.52, 1],
  ["Mer de Chine méridionale", 11.23, 112.37, 1],
  ["Mer d'Arabie", 13.33, 63.86, 1],
  ["Mer de Beaufort", 72.23, -136.64, 1],
  ["Mer des Caraïbes", 15.33, -74.39, 1],
  ["Golfe du Mexique", 25.49, -89.92, 1],
  ["Mer du Labrador", 56.09, -53.62, 1],
  ["Baie d'Hudson", 59.64, -85.15, 1],
  ["Mer Caspienne", 41.79, 50.67, 1],
  ["Mer de Baffin", 73.58, -67.59, 1],
  ["Golfe d'Alaska", 57.62, -149.41, 1],
  ["Mer Rouge", 20.29, 38.75, 1],
  ["Mer d'Okhotsk", 52.74, 148.23, 1],
  ["Mer de Weddell", -76.39, -46.87, 1],
  ["Golfe Persique", 26.82, 52.0, 1],
  ["Mer Méditerranée", 35.76, 17.97, 1],
  ["Mer de Ross", -76.72, -157.52, 1],
  ["Mer de Corail", -18.29, 156.93, 1],
  ["Mer du Japon", 41.28, 135.74, 1]
];
const ZOOM_MERS = 4;
const groupeMers = L.layerGroup();
const marqueursMers = MERS.map(([nom, lat, lng, type]) => ({ type, marqueur: L.marker([lat, lng], {
  icon: L.divIcon({ className: 'nom-mer', html: `<span>${nom}</span>`, iconSize: [0, 0] }), interactive: false, keyboard: false }) }));

// Noms des pays écrits sur la carte, en français (lexique : nom_fr, sinon NAME_FR des frontières).
// Aucun nom en vue du monde entier ; en zoomant, un nom apparaît quand le pays est assez grand à l'écran pour le contenir.
const caseNoms = document.getElementById('noms-pays');
const groupeNoms = L.layerGroup();
let etiquettes = [];   // { marqueur, ouest, sud, est, nord, nom, anneau, centre, dispos, choix }

// Plus grand morceau du pays (l'Alaska ne doit pas tirer le nom des États-Unis dans la mer) : emprise et centre de gravité
function plusGrandMorceau(geometrie) {
  const polygones = geometrie.type === 'Polygon' ? [geometrie.coordinates] : geometrie.type === 'MultiPolygon' ? geometrie.coordinates : [];
  let meilleur = null;
  for (const [anneau] of polygones) {
    const x = anneau.map(c => c[0]), y = anneau.map(c => c[1]);
    const ouest = Math.min(...x), est = Math.max(...x), sud = Math.min(...y), nord = Math.max(...y);
    const surface = (est - ouest) * (nord - sud);
    if (!meilleur || surface > meilleur.surface) meilleur = { anneau, ouest, est, sud, nord, surface };
  }
  if (!meilleur) return null;
  // Centre de gravité du contour ; emprise si le contour est dégénéré
  let a = 0, cx = 0, cy = 0;
  const p = meilleur.anneau;
  for (let i = 0; i < p.length - 1; i++) {
    const f = p[i][0] * p[i + 1][1] - p[i + 1][0] * p[i][1];
    a += f; cx += (p[i][0] + p[i + 1][0]) * f; cy += (p[i][1] + p[i + 1][1]) * f;
  }
  const centre = a ? [cy / (3 * a), cx / (3 * a)] : [(meilleur.sud + meilleur.nord) / 2, (meilleur.ouest + meilleur.est) / 2];
  return { ...meilleur, centre };
}

// Nom en majuscules et petit. Largeur mesurée avec la police réelle (+ espacement des lettres).
const POLICE_NOM = '9px "Avenir Next", "Segoe UI", Arial, sans-serif', ESPACEMENT_NOM = 1.26, HAUTEUR_LIGNE = 10.5;
const mesureur = document.createElement('canvas').getContext('2d');
mesureur.font = POLICE_NOM;
const largeurNom = nom => mesureur.measureText(nom.toUpperCase()).width + ESPACEMENT_NOM * nom.length + 2;

// Dispositions possibles d'un nom : sur 1 ligne, puis 2, 3 ou 4 lignes (coupures aux espaces et après les traits d'union),
// chacune avec la coupure qui donne les lignes les plus équilibrées. Un mot seul ne se coupe pas.
function dispositions(nom) {
  const mots = nom.replace(/-/g, '-\u0000').split(/\u0000|\s+/).filter(Boolean);
  const joindre = m => m.reduce((t, x, i) => i && !m[i - 1].endsWith('-') ? t + ' ' + x : t + x, '');
  const resultat = [];
  const decouper = (debut, restantes, lignes) => {   // toutes les coupures de mots[debut..] en `restantes` lignes
    if (restantes === 1) return [[...lignes, joindre(mots.slice(debut))]];
    const sorties = [];
    for (let i = debut + 1; i <= mots.length - restantes + 1; i++) sorties.push(...decouper(i, restantes - 1, [...lignes, joindre(mots.slice(debut, i))]));
    return sorties;
  };
  for (let n = 1; n <= Math.min(mots.length, 4); n++) {
    const meilleure = decouper(0, n, []).map(l => ({ lignes: l, largeur: Math.max(...l.map(largeurNom)) })).sort((a, b) => a.largeur - b.largeur)[0];
    resultat.push({ ...meilleure, hauteur: n * HAUTEUR_LIGNE + 2 });
  }
  return resultat;
}
const iconeNom = lignes => L.divIcon({ className: 'nom-pays', html: `<span>${lignes.map(esc).join('<br>')}</span>`, iconSize: [0, 0] });

// Point dans un contour [lng, lat] (tir de rayon)
function dansContour(anneau, lng, lat) {
  let dedans = false;
  for (let i = 0, j = anneau.length - 1; i < anneau.length; j = i++) {
    const [xi, yi] = anneau[i], [xj, yj] = anneau[j];
    if ((yi > lat) !== (yj > lat) && lng < (xj - xi) * (lat - yi) / (yj - yi) + xi) dedans = !dedans;
  }
  return dedans;
}
// Le nom, centré sur le pays, tient entièrement dans le contour (4 coins et milieux des bords du texte)
function nomDansPays(e, d, z) {
  const c = carte.project(e.centre, z), l = d.largeur / 2, h = d.hauteur / 2;
  return [[-l, -h], [l, -h], [-l, h], [l, h], [0, -h], [0, h], [-l, 0], [l, 0]].every(([dx, dy]) => {
    const pt = carte.unproject([c.x + dx, c.y + dy], z);
    return dansContour(e.anneau, pt.lng, pt.lat);
  });
}

function construireEtiquettes() {
  groupeNoms.clearLayers();
  if (baseTerre) carte.removeLayer(baseTerre);
  baseTerre = L.geoJSON(frontieres, { pane: 'mer', style: { stroke: false, fillColor: COULEUR_TERRE, fillOpacity: 1 }, interactive: false }).addTo(carte);
  etiquettes = [];
  frontieres.features.forEach(f => {
    const g = plusGrandMorceau(f.geometry);
    if (!g) return;
    const nom = nomsPays[f.properties.NAME] || f.properties.NAME_FR || f.properties.NAME;
    const marqueur = L.marker(g.centre, { icon: iconeNom([nom]), interactive: false, keyboard: false });
    etiquettes.push({ cle: f.properties.NAME, clair: false, marqueur, ouest: g.ouest, sud: g.sud, est: g.est, nord: g.nord, nom,
                      anneau: g.anneau, centre: g.centre, dispos: dispositions(nom), choix: null });
  });
  majEtiquettes();
}

function majEtiquettes() {
  if (!caseNoms.checked) { carte.removeLayer(groupeNoms); carte.removeLayer(groupeMers); return; }
  if (!carte.hasLayer(groupeNoms)) groupeNoms.addTo(carte);
  if (!carte.hasLayer(groupeMers)) groupeMers.addTo(carte);
  const z = carte.getZoom();
  etiquettes.forEach(e => {
    const coin1 = carte.project([e.sud, e.ouest], z), coin2 = carte.project([e.nord, e.est], z);
    const largeur = Math.abs(coin2.x - coin1.x), hauteur = Math.abs(coin2.y - coin1.y);
    // Première disposition (1 ligne, sinon 2, 3, 4) qui tient entièrement dans le pays à ce zoom
    const d = z > carte.getMinZoom() ? e.dispos.find(d => largeur >= d.largeur && hauteur >= d.hauteur && nomDansPays(e, d, z)) : null;
    if (!d) { groupeNoms.removeLayer(e.marqueur); return; }
    if (e.choix !== d) { e.marqueur.setIcon(iconeNom(d.lignes)); e.choix = d; }
    groupeNoms.addLayer(e.marqueur); appliquerClasse(e);
  });
  // Océans toujours ; mers et golfes seulement en zoomant (sinon trop d'informations)
  marqueursMers.forEach(m => { if (m.type === 0 || z >= ZOOM_MERS) groupeMers.addLayer(m.marqueur); else groupeMers.removeLayer(m.marqueur); });
}

// Règle : le nom d'un pays coloré (avec données) est écrit en blanc ; celui d'un pays gris (absence de données) en gris foncé
const appliquerClasse = e => { const el = e.marqueur.getElement(); if (el && el.firstChild) el.firstChild.classList.toggle('clair', e.clair); };
function colorierEtiquettes(m, mesure, s) {
  etiquettes.forEach(e => { const p = m.pays[e.cle], c = couleur(p && p[mesure], s); e.clair = !!c; appliquerClasse(e); });
}
carte.on('zoomend', majEtiquettes);
caseNoms.addEventListener('change', majEtiquettes);

const COULEURS = ['#fff3c4', '#fdd17f', '#fb9e4f', '#e8603c', '#b52b3a', '#6e0f3a'];
const fmt = n => n == null ? '—' : n.toLocaleString('fr-FR', { maximumFractionDigits: 1 });
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
let donnees, frontieres, couche, change, nomsPays = {};   // change : taux EUR/USD (undefined : en cours ; null : indisponible)

// Seuils logarithmiques : les gros producteurs ne doivent pas écraser les autres
function seuils(valeurs) {
  const v = valeurs.filter(x => x > 0).map(Math.log10);
  if (!v.length) return [];
  const min = Math.min(...v), max = Math.max(...v), pas = (max - min) / COULEURS.length || 1;
  return COULEURS.map((_, i) => Math.pow(10, min + pas * i));
}
const couleur = (v, s) => { if (!(v > 0)) return null; let i = 0; while (i + 1 < s.length && v >= s[i + 1]) i++; return COULEURS[i]; };

let courbeCourante = null;   // { serie, format } : la courbe affichée, lue par le survol
const LARGEUR_COURBE = 270, HAUTEUR_COURBE = 50;
function courbe(serie) {   // courbe SVG du prix ; le survol (brancherCourbe) affiche la valeur de la période sous la souris
  const v = serie.map(x => x[1]), min = Math.min(...v), max = Math.max(...v), L = LARGEUR_COURBE, H = HAUTEUR_COURBE;
  const pts = v.map((y, i) => `${(i / (v.length - 1) * L).toFixed(1)},${(H - (y - min) / ((max - min) || 1) * H).toFixed(1)}`).join(' ');
  // Largeur suivant celle du panneau (redimensionnable) ; trait d'épaisseur constante
  return `<svg id="courbe" width="100%" height="${H + 4}" viewBox="0 0 ${L} ${H + 4}" preserveAspectRatio="none" style="margin-top:4px"><polyline points="${pts}" fill="none" stroke="#b52b3a" stroke-width="1.5" vector-effect="non-scaling-stroke"/><line id="curseur" y1="0" y2="${H + 4}" stroke="#555" stroke-width="1" vector-effect="non-scaling-stroke" style="display:none"/></svg>
          <div style="display:flex;justify-content:space-between;color:#666;font-size:11px"><span>${serie[0][0]}</span><span>${serie[serie.length - 1][0]}</span></div>`;
}
// Survol : la valeur et la période du point sous la souris remplacent le dernier prix ; elles reviennent quand la souris sort
function brancherCourbe() {
  const c = document.getElementById('courbe'), valeur = document.getElementById('prix-valeur'), periode = document.getElementById('prix-periode');
  if (!c || !courbeCourante) return;
  const { serie, format } = courbeCourante, dernier = serie[serie.length - 1], curseur = document.getElementById('curseur');
  const montrer = (point, i) => {
    valeur.innerHTML = format(point[1]);
    periode.textContent = point === dernier ? point[0] : `${point[0]} · ${point[0].includes('M') ? 'mois' : 'année'} survolé${point[0].includes('M') ? '' : 'e'}`;
    curseur.style.display = point === dernier ? 'none' : '';
    curseur.setAttribute('x1', i / (serie.length - 1) * LARGEUR_COURBE); curseur.setAttribute('x2', i / (serie.length - 1) * LARGEUR_COURBE);
  };
  c.addEventListener('pointermove', e => {
    const r = c.getBoundingClientRect(), i = Math.max(0, Math.min(serie.length - 1, Math.round((e.clientX - r.left) / r.width * (serie.length - 1))));
    montrer(serie[i], i);
  });
  c.addEventListener('pointerleave', () => montrer(dernier, serie.length - 1));
}

// Prix : la source est en dollars, la page affiche des euros par tonne. mp.json donne facteur_t (valeur d'origine vers
// dollars par tonne) ; chaque point est converti au taux moyen de sa période (mois « AAAAMmm » ou année « AAAA »).
const fmtPrix = n => n.toLocaleString('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
function montant(v, devise) {   // échelle lisible : unités, milliers (k) ou millions (M)
  for (const [seuil, prefixe] of [[1e6, 'M'], [1e3, 'k']]) if (v >= seuil * 0.999995) return `${fmtPrix(v / seuil)} ${prefixe}${devise}`;
  return `${fmtPrix(v)} ${devise}`;
}
const tauxDe = periode => change && change.disponible ? (periode.includes('M') ? change.mensuel : change.annuel || {})[periode] : undefined;
const periodeAvant = periode => `${+periode.slice(0, 4) - 1}${periode.slice(4)}`;
function variationHtml(v, devise) {
  return `Sur un an${devise ? ' en ' + devise : ''} : <span class="${!v ? '' : v > 0 ? 'hausse' : 'baisse'}">${v == null ? 'non disponible' : (v > 0 ? '+' : '') + fmt(v) + ' %'}</span>`;
}

function blocPrix(p) {
  const titre = '<div class="bloc-titre">Prix et évolution</div>';
  if (!p) { courbeCourante = null; return titre + '<div class="source">Pas de prix disponible</div>'; }
  // Le libellé d'origine (produit, conditions de vente) reste consultable au survol, même sans traduction validée
  const source = `<div class="source" title="${esc(p.source)}">${esc(p.source.startsWith('USGS') ? 'USGS, prix annuel' : p.source)}` +
    `${p.description ? ' : ' + esc(p.description) : ''}</div>`;
  // Disposition commune : dernier prix en grand, période, variation, courbe (ou sa mention d'absence), source
  const afficherPrix = (format, serie, dernier, variation, avant = '', apres = '') => {
    courbeCourante = serie.length >= 2 ? { serie, format } : null;
    return `${titre}<div class="grand-chiffre" id="prix-valeur">${format(dernier)}</div>
      <div class="source" id="prix-periode">${esc(p.periode)}</div>${avant}<div>${variation}</div>
      ${courbeCourante ? courbe(serie) : '<div class="source">Historique insuffisant pour tracer une courbe</div>'}${source}${apres}`;
  };
  if (!p.facteur_t) {       // indice (un nombre sans devise), unité inconnue ou mp.json d'avant la conversion : valeur d'origine
    const indice = p.unite === 'index';
    return afficherPrix(v => `${fmtPrix(v)}${indice ? '' : ` <span class="unite">${esc(p.unite)}</span>`}`, p.serie, p.dernier,
      variationHtml(p.variation_12_mois), indice ? '<div class="source">Indice des prix, sans devise</div>' : '');
  }
  const par = `<span class="unite"> /t${p.seche ? ' sèche' : ''}${p.contenu ? ' de substance contenue' : ''}</span>`;
  const taux = tauxDe(p.periode);
  if (!taux) {              // pas de conversion possible : les dollars, avec l'avertissement
    const raison = change === undefined ? 'conversion en euros en cours…'
      : !change || !change.disponible ? `prix en euros indisponibles : ${(change && change.raison) || 'API de change injoignable'}`
      : `pas de taux de change pour ${p.periode}`;
    return afficherPrix(v => montant(v * p.facteur_t, '$') + par, p.serie, p.dernier, variationHtml(p.variation_12_mois, 'dollars'),
      `<div class="avertissement">${esc(raison)}</div>`);
  }
  const serie = p.serie.filter(([d]) => tauxDe(d)).map(([d, v]) => [d, v * p.facteur_t * tauxDe(d)]);
  const euros = p.dernier * p.facteur_t * taux, ancien = serie.find(x => x[0] === periodeAvant(p.periode));
  return afficherPrix(v => montant(v, '€') + par, serie, euros, variationHtml(ancien && ancien[1] ? 100 * (euros / ancien[1] - 1) : null, 'euros'), '',
    `<div class="source">1 $ = ${taux.toFixed(3)} € en moyenne sur ${esc(p.periode)}. Taux : ${esc(change.source)}${change.actualisation ? ' (' + esc(change.actualisation) + ')' : ''}</div>`);
}

// Bloc 1 : en-tête de la matière puis volume mondial (production ou réserves selon la mesure choisie)
function enteteMatiere(m) {
  return `<h2>${esc(m.nom)} ${m.critique ? '<span title="Minerai critique (liste USGS 2025)">★</span>' : ''}</h2>
    <div>${esc(m.detail_fr || m.detail)} · ${esc(m.annee)}</div>`;
}
function blocProduction(m, mesure, unite) {
  const prod = mesure === 'production';
  // Production : total publié par l'USGS, ou somme des pays déclarés (monde_publie faux). Réserves : jamais le total de production ;
  // total publié pour 19 matières seulement (reserves_monde), sinon rien n'est inventé. Champs absents d'un ancien mp.json : traités comme absents.
  const total = prod ? m.monde : m.reserves_monde;
  const note = prod ? `${esc(m.annee)}${m.monde_publie === false ? ' · somme des pays déclarés (pas de total publié)' : ''}`
                    : `${m.reserves_annee ? esc(m.reserves_annee) + ' · ' : ''}estimation USGS`;
  return `<div class="bloc-titre">${prod ? 'Production mondiale' : 'Réserves mondiales'}</div>` +
    (total != null ? `<div class="grand-chiffre">${fmt(total)} <span class="unite">${esc(unite)}</span></div><div class="source">${note}</div>`
                   : `<div class="source">Total mondial non publié${!prod && m.reserves_annee ? ' · réserves ' + esc(m.reserves_annee) : ''}</div>`);
}

function majPrix() {
  const bloc = document.getElementById('bloc-prix'), m = donnees.matieres[document.getElementById('matiere').value];
  if (bloc && m) { bloc.innerHTML = blocPrix(m.prix); brancherCourbe(); }
}

function afficher() {
  const cle = document.getElementById('matiere').value;
  const mesure = document.querySelector('input[name=mesure]:checked').value;
  const m = donnees.matieres[cle];
  const uniteProd = m.unite_fr || m.unite, uniteRes = m.reserves_unite_fr || m.reserves_unite || '';
  const unite = mesure === 'production' ? uniteProd : (uniteRes || uniteProd);
  const valeurs = Object.values(m.pays).map(p => p[mesure]).filter(x => x != null);
  const s = seuils(valeurs);
  if (couche) carte.removeLayer(couche);
  couche = L.geoJSON(frontieres, {
    style: f => { const p = m.pays[f.properties.NAME]; const c = couleur(p && p[mesure], s);
                  return { color: '#888', weight: 0.5, fillColor: c || '#e0e0e0', fillOpacity: c ? 0.85 : 0.4 }; },
    onEachFeature: (f, l) => {
      const p = m.pays[f.properties.NAME];
      // Nom affiché en français : lexique (nom_fr) pour les pays avec données, sinon NAME_FR des frontières.
      // La clé NAME reste en anglais : elle relie la forme aux données.
      const nom = nomsPays[f.properties.NAME] || f.properties.NAME_FR || f.properties.NAME;
      l.bindPopup(p ? `<b>${esc(nom)}</b> · ${esc(m.nom)}<br>
          Production 2025 : <b>${fmt(p.production)}</b> ${esc(uniteProd)}<br>
          Part mondiale : <b>${fmt(p.part)} %</b> · rang ${p.rang}<br>
          Réserves : ${fmt(p.reserves)} ${p.reserves != null ? esc(uniteRes) : ''}`
        : `<b>${esc(nom)}</b><br>Pas de production connue de ${esc(m.nom).toLowerCase()} (ou non publiée)`);
      // Infobulle au survol : l'essentiel sans clic ; le clic garde la fiche complète
      const valeur = p && p[mesure] != null
        ? `${mesure === 'production' ? 'Production 2025' : 'Réserves'} : <b>${fmt(p[mesure])}</b> ${esc(unite)}` +
          (mesure === 'production' && p.part != null ? `<br>${fmt(p.part)} % du monde · rang ${p.rang}` : '')
        : 'Absence de données';
      l.bindTooltip(`<b>${esc(nom)}</b><br>${valeur}`, { sticky: true, direction: 'top', className: 'infobulle' });
      l.on('mouseover', () => l.setStyle({ weight: 2, color: '#333' }));
      l.on('mouseout', () => couche.resetStyle(l));
    }
  }).addTo(carte);
  colorierEtiquettes(m, mesure, s);

  const top = Object.entries(m.pays).filter(([, p]) => p[mesure] != null)
    .sort((a, b) => b[1][mesure] - a[1][mesure]).slice(0, 8);
  document.getElementById('fiche').innerHTML = `
    <div id="entete-matiere">${enteteMatiere(m)}</div>
    <div id="bloc-production" class="bloc">${blocProduction(m, mesure, unite)}</div>
    <div id="bloc-prix" class="bloc">${blocPrix(m.prix)}</div>
    <b>${mesure === 'production' ? 'Premiers producteurs' : 'Plus grandes réserves'}</b>
    <table>${top.map(([n, p]) => `<tr><td>${esc(p.nom_fr || n)}</td><td class="n">${fmt(p[mesure])}</td>
      <td class="n">${mesure === 'production' ? fmt(p.part) + ' %' : ''}</td></tr>`).join('')}</table>
    <div class="source">Unité : ${esc(unite)}<br>${esc(donnees.sources.production)}<br>${esc(donnees.sources.frontieres)}</div>`;

  brancherCourbe();

  document.getElementById('legende').innerHTML = `<b>${mesure === 'production' ? 'Production' : 'Réserves'}</b> (${esc(unite)})<br>` +
    s.map((x, i) => `<div><span class="case" style="background:${COULEURS[i]}"></span>≥ ${fmt(x)}</div>`).join('') +
    `<div><span class="case" style="background:#e0e0e0"></span>Absence de données</div>`;
}

const json = adresse => fetch(adresse).then(r => { if (!r.ok) throw new Error(adresse + ' : HTTP ' + r.status); return r.json(); });

function afficherErreur() {
  document.getElementById('erreur').style.display = 'block';
  document.getElementById('controle').style.display = 'none';
  document.getElementById('legende').style.display = 'none';
}

function cacherErreur() {
  document.getElementById('erreur').style.display = 'none';
  document.getElementById('controle').style.display = '';
  document.getElementById('legende').style.display = 'block';
}

function chargerDonnees() {
  // Taux de change : facultatif, et la carte ne l'attend pas. Tant qu'il n'est pas là (ou s'il manque), les prix sont
  // affichés en dollars avec un avertissement ; la fiche est mise à jour à son arrivée.
  change = undefined;
  json('api/change').catch(() => null).then(c => { change = c; if (donnees) majPrix(); });
  return Promise.all([json('data/mp.json'), json('data/brut/pays.geojson')])
    .then(([d, g]) => {
      donnees = d; frontieres = g;
      cacherErreur();
      nomsPays = {};   // nom français de chaque pays : lexique (nom_fr), le même pour toutes les matières
      Object.values(d.matieres).forEach(m => Object.entries(m.pays).forEach(([n, p]) => { if (p.nom_fr) nomsPays[n] = p.nom_fr; }));
      construireEtiquettes();
      const choix = Object.entries(d.matieres).sort((a, b) => a[1].nom.localeCompare(b[1].nom, 'fr'));
      document.getElementById('matiere').innerHTML = choix.map(([k, m]) =>
        `<option value="${esc(k)}" ${k === 'Copper' ? 'selected' : ''}>${esc(m.nom)}${m.critique ? ' ★' : ''}${m.prix && m.prix.source.startsWith('Banque') ? ' · prix mensuel' : ''}</option>`).join('');
      afficher();
    })
    .catch(e => {
      afficherErreur();
      console.error('Erreur chargement données :', e);
    });
}

// Écouteurs posés une seule fois (et non à chaque « Réessayer » réussi)
document.getElementById('matiere').addEventListener('change', afficher);
document.querySelectorAll('input[name=mesure]').forEach(r => r.addEventListener('change', afficher));

// Charger les données au démarrage
chargerDonnees();

// Bouton "Réessayer"
document.getElementById('btn-reessayer').addEventListener('click', () => {
  chargerDonnees();
});

// Panneau des prix repliable, pour mieux voir la carte
const boutonReplier = document.getElementById('replier');
boutonReplier.addEventListener('click', () => {
  const replie = document.getElementById('controle').classList.toggle('replie');
  boutonReplier.setAttribute('aria-expanded', String(!replie));
  boutonReplier.textContent = replie ? '▼' : '▲';
  const libelle = replie ? 'Déplier le panneau' : 'Replier le panneau';
  boutonReplier.setAttribute('aria-label', libelle); boutonReplier.title = libelle;
});

// Panneau redimensionnable : glisser la poignée du bord droit, ou flèches gauche/droite quand elle a le focus
const panneau = document.getElementById('controle'), poignee = document.getElementById('poignee');
const LARGEUR_MIN = 220;
function regler(largeur) {
  const max = Math.max(LARGEUR_MIN, Math.round(window.innerWidth * 0.7));
  panneau.style.width = Math.min(max, Math.max(LARGEUR_MIN, Math.round(largeur))) + 'px';
}
poignee.addEventListener('pointerdown', e => {
  e.preventDefault();
  poignee.setPointerCapture(e.pointerId);
  const depart = e.clientX, largeur = panneau.getBoundingClientRect().width - 24;   // 24 px : marges intérieures
  const bouger = ev => regler(largeur + ev.clientX - depart);
  poignee.addEventListener('pointermove', bouger);
  poignee.addEventListener('pointerup', () => poignee.removeEventListener('pointermove', bouger), { once: true });
});
poignee.addEventListener('keydown', e => {
  if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
  e.preventDefault();
  regler(panneau.getBoundingClientRect().width - 24 + (e.key === 'ArrowRight' ? 20 : -20));
});
