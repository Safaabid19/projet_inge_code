// Carte des matières premières : lit data/mp.json, data/brut/pays.geojson et /api/change (facultatif).
// Le navigateur ne parle qu'au serveur de la carte : c'est lui qui appelle l'API de change externe (voir python/serveur.py).
// Un seul monde, sans répétition au dézoom : déplacement limité aux bords du monde,
// et zoom minimal tel que le monde entier soit visible dans la fenêtre. Aucun fond de carte externe : tout vient du serveur de la carte.
// Leaflet absent ou refusé (empreinte) : le dire, au lieu d'afficher « Chargement… » sans fin.
if (typeof L === 'undefined') {
  document.getElementById('chargement').textContent = 'La carte n\'a pas pu se charger. Rechargez la page.';
  throw new Error('Leaflet absent');
}
const MONDE = L.latLngBounds([[-85, -180], [85, 180]]);
const VUE_INITIALE = { centre: [20, 10], zoom: 2 };
const carte = L.map('carte', { zoomControl: false, maxBounds: MONDE, maxBoundsViscosity: 1.0, maxZoom: 10, zoomSnap: 0.25 });   // pas de 0,25 : le monde remplit la fenêtre au plus juste
L.control.zoom({ zoomInTitle: 'Zoomer', zoomOutTitle: 'Dézoomer' }).addTo(carte);   // libellés en français
// Zoom minimal : le monde entier (largeur ET hauteur, de -85° à 85° de latitude) tient dans la fenêtre. On repart de 0 avant de
// mesurer : getBoundsZoom ne descend jamais sous le zoom minimal déjà réglé, donc une fenêtre qui rétrécit serait mal calculée.
function zoomMinimal() { carte.setMinZoom(0); return carte.getBoundsZoom(MONDE, false); }
function recentrer() {
  carte.setMinZoom(zoomMinimal());
  carte.setView(VUE_INITIALE.centre, Math.max(VUE_INITIALE.zoom, carte.getMinZoom()));
}
recentrer();
// Taille nulle (page masquée ou restaurée par le navigateur) : ne pas en déduire un zoom minimal, et remesurer dès que la carte réapparaît
carte.on('resize', () => { const t = carte.getSize(); if (t.x && t.y) carte.setMinZoom(zoomMinimal()); });
const remesurer = () => carte.invalidateSize({ animate: false });
if (window.ResizeObserver) new ResizeObserver(remesurer).observe(carte.getContainer());
window.addEventListener('pageshow', remesurer);
document.addEventListener('visibilitychange', () => { if (!document.hidden) remesurer(); });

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
const COULEUR_MER = '#0d1422', COULEUR_TERRE = '#2b3446';   // thème sombre : mer bleu nuit, terre ardoise
carte.createPane('mer');
carte.getPane('mer').style.zIndex = 250;   // sous les pays (400)
L.rectangle(MONDE, { pane: 'mer', stroke: false, fillColor: COULEUR_MER, fillOpacity: 1, interactive: false }).addTo(carte);
let baseTerre = null;
// Pas de mention « Leaflet » sur la carte (la licence BSD-2 ne l'exige pas : elle est dans vendor/leaflet/LICENSE) ;
// seule la source des frontières reste affichée.
carte.attributionControl.setPrefix(false);
carte.attributionControl.addAttribution('Frontières et mers : Natural Earth');

// Noms français des océans et mers : Natural Earth (ne_110m_geography_marine_polys, champ name_fr), placés au centre de la
// zone. [nom, latitude, longitude, type] : 0 = océan (toujours affiché), 1 = mer ou golfe (affiché en zoomant).
// (« Océan Pacifique » placé loin du nom du Mexique, même en fenêtre large)
const MERS = [
  ["Océan Arctique", 83.9, -5.84, 0],
  ["Océan Austral", -65.42, -18.41, 0],
  ["Océan Atlantique", 31.64, -37.33, 0],
  ["Océan Pacifique", 15, -150, 0],
  ["Océan Indien", -33.85, 82.31, 0],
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
const MARGE_VOISINS = 3, TAILLE_MIN_VOISIN = 0.9;   // un voisin d'un nom affiché l'est aussi s'il n'est pas trop petit (emprise au moins 90 % du nom)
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
    etiquettes.push({ voisins: [], cle: f.properties.NAME, clair: false, marqueur, ouest: g.ouest, sud: g.sud, est: g.est, nord: g.nord, nom,
                      anneau: g.anneau, centre: g.centre, dispos: dispositions(nom), choix: null });
  });
  // Voisins : emprises qui se touchent à MARGE_VOISINS degrés près (les îles proches comptent : Madagascar et le Mozambique)
  etiquettes.forEach((a, i) => etiquettes.forEach((b, k) => {
    if (i !== k && a.ouest - MARGE_VOISINS <= b.est && b.ouest - MARGE_VOISINS <= a.est && a.sud - MARGE_VOISINS <= b.nord && b.sud - MARGE_VOISINS <= a.nord) a.voisins.push(b);
  }));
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
    e.dispo = d; e.largeurEcran = largeur; e.hauteurEcran = hauteur;
  });
  // Cohérence : si un nom est lisible, ses voisins le sont aussi, sauf les pays trop petits (Eswatini, Lesotho)
  const voisinsEligibles = z > carte.getMinZoom() ? etiquettes.filter(e => !e.dispo).filter(e => e.voisins.some(v => v.dispo)) : [];
  const strict = new Set(etiquettes.filter(e => e.dispo));
  etiquettes.forEach(e => e.dispo = strict.has(e) ? e.dispo : null);
  voisinsEligibles.forEach(e => {
    if (!e.voisins.some(v => strict.has(v))) return;
    e.dispo = e.dispos.find(d => e.largeurEcran >= TAILLE_MIN_VOISIN * d.largeur && e.hauteurEcran >= TAILLE_MIN_VOISIN * d.hauteur) || null;
  });
  etiquettes.forEach(e => {
    const d = e.dispo;
    if (!d) { groupeNoms.removeLayer(e.marqueur); return; }
    if (e.choix !== d) { e.marqueur.setIcon(iconeNom(d.lignes)); e.choix = d; }
    groupeNoms.addLayer(e.marqueur); appliquerClasse(e);
  });
  // Océans toujours ; mers et golfes seulement en zoomant (sinon trop d'informations)
  marqueursMers.forEach(m => { if (m.type === 0 || z >= ZOOM_MERS) groupeMers.addLayer(m.marqueur); else groupeMers.removeLayer(m.marqueur); });
}

// Règle : le nom d'un pays coloré (avec données) est écrit en blanc ; celui d'un pays gris (absence de données) en gris foncé
const appliquerClasse = e => { const el = e.marqueur.getElement(); if (el && el.firstChild) { el.firstChild.classList.toggle('clair', e.clair); el.firstChild.classList.toggle('fonce', !!e.fonce); } };
function colorierEtiquettes(m, mesure, s) {
  etiquettes.forEach(e => { const p = m.pays[e.cle], c = couleur(p && p[mesure], s); e.clair = !!c; e.fonce = COULEURS.indexOf(c) >= 0 && COULEURS.indexOf(c) < 2; appliquerClasse(e); });
}
carte.on('zoomend', majEtiquettes);
caseNoms.addEventListener('change', majEtiquettes);

// Rampe séquentielle (peu → beaucoup) : clarté décroissante régulière, distincte du gris des pays sans données (fond sombre)
const COULEURS = ['#f6e3b4', '#f3c27a', '#ee9a4f', '#de6b3f', '#b83e3f', '#8a2a4f'];
const SANS_DONNEES = '#2b3446', CONTOUR = '#56617a';
const fmt = n => n == null ? '—' : n.toLocaleString('fr-FR', { maximumFractionDigits: 1 });
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
let donnees, frontieres, couche, change, nomsPays = {}, couchePopup = null;   // change : taux EUR/USD (undefined : en cours ; null : indisponible)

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
  return `<svg id="courbe" width="100%" height="${H + 4}" viewBox="0 0 ${L} ${H + 4}" preserveAspectRatio="none" style="margin-top:4px"><polyline points="${pts}" fill="none" stroke="#f2a65a" stroke-width="2" vector-effect="non-scaling-stroke"/><line id="curseur" y1="0" y2="${H + 4}" stroke="#9aa5b8" stroke-width="1" vector-effect="non-scaling-stroke" style="display:none"/></svg>
          <div class="axe-courbe"><span>${periodeAff(serie[0][0])}</span><span>${periodeAff(serie[serie.length - 1][0])}</span></div>`;
}
// Survol : la valeur et la période du point sous la souris remplacent le dernier prix ; elles reviennent quand la souris sort
function brancherCourbe() {
  const c = document.getElementById('courbe'), valeur = document.getElementById('prix-valeur'), periode = document.getElementById('prix-periode');
  if (!c || !courbeCourante) return;
  const { serie, format } = courbeCourante, dernier = serie[serie.length - 1], curseur = document.getElementById('curseur');
  const montrer = (point, i) => {
    valeur.innerHTML = format(point[1]);
    periode.textContent = point === dernier ? periodeAff(point[0]) : `${periodeAff(point[0])} · ${point[0].includes('M') ? 'mois' : 'année'} survolé${point[0].includes('M') ? '' : 'e'}`;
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
const periodeAff = p => p.replace(/^(\d{4})M(\d{2})$/, '$2-$1');   // « 2026M10 » s'écrit « 10-2026 » ; une année reste telle quelle
const periodeAvant = periode => `${+periode.slice(0, 4) - 1}${periode.slice(4)}`;
function variationHtml(v, devise) {
  return `Sur un an${devise ? ' en ' + devise : ''} : <span class="${!v ? '' : v > 0 ? 'hausse' : 'baisse'}">${v == null ? 'non disponible' : (v > 0 ? '+' : '') + fmt(v) + ' %'}</span>`;
}

function blocPrix(p) {
  const titre = '<div class="bloc-titre">Évolution du prix</div>';
  if (!p) { courbeCourante = null; return titre + '<div class="source">Pas de prix disponible</div>'; }
  if (!p.serie.length) { courbeCourante = null; return titre + `<div class="source">Aucun prix publié sur la période ${periodeTexte()} (prix connus de ${esc(periodeAff(p.serieComplete[0][0]))} à ${esc(periodeAff(p.serieComplete[p.serieComplete.length - 1][0]))})</div>`; }
  // Le libellé d'origine (produit, conditions de vente) reste consultable au survol, même sans traduction validée
  const origine = p.source.replace(' (Pink Sheet)', '');   // affichage : le nom du fichier source n'est pas utile au lecteur
  const source = `<div class="source" title="${esc(origine)}">${esc(p.source.startsWith('USGS') ? 'USGS, prix annuel' : origine)}` +
    `${p.description ? ' : ' + esc(p.description) : ''}</div>`;
  // Disposition commune : dernier prix en grand, période, variation, courbe (ou sa mention d'absence), source
  const afficherPrix = (format, serie, dernier, variation, avant = '', apres = '') => {
    courbeCourante = serie.length >= 2 ? { serie, format } : null;
    return `${titre}<div class="grand-chiffre" id="prix-valeur">${format(dernier)}</div>
      <div class="source" id="prix-periode">${esc(periodeAff(p.periode))}</div>${avant}<div>${variation}</div>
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
      : `pas de taux de change pour ${periodeAff(p.periode)}`;
    return afficherPrix(v => montant(v * p.facteur_t, '$') + par, p.serie, p.dernier, variationHtml(p.variation_12_mois, 'dollars'),
      `<div class="avertissement">${esc(raison)}</div>`);
  }
  const serie = p.serie.filter(([d]) => tauxDe(d)).map(([d, v]) => [d, v * p.facteur_t * tauxDe(d)]);
  // Variation sur un an : le point d'un an avant peut être hors de la période choisie, on le prend dans la série complète
  const avantP = (p.serieComplete || p.serie).find(x => x[0] === periodeAvant(p.periode)), tauxAvant = avantP && tauxDe(avantP[0]);
  const euros = p.dernier * p.facteur_t * taux, ancien = avantP && tauxAvant ? [avantP[0], avantP[1] * p.facteur_t * tauxAvant] : null;
  return afficherPrix(v => montant(v, '€') + par, serie, euros, variationHtml(ancien && ancien[1] ? 100 * (euros / ancien[1] - 1) : null, 'euros'), '',
    `<div class="source">1 $ = ${taux.toFixed(3)} € en moyenne sur ${esc(periodeAff(p.periode))}. Taux : ${esc(change.source.replace('Banque centrale européenne', 'BCE'))}${change.actualisation ? ' (' + esc(change.actualisation) + ')' : ''}</div>`);
}

// --- Période choisie au curseur -------------------------------------------------------------------------------
// Partagée avec le tableau de bord : par l'adresse (?debut=&fin=) et par le stockage local du navigateur.
// Les prix sont filtrés sur la période ; la production par pays n'est publiée que pour 2024 et 2025 : la carte montre
// 2025 si la période va jusqu'en 2025 (ou au-delà), sinon 2024.
const ANNEE_MIN = 2021;
let anneeMax = 2026, periode = { debut: ANNEE_MIN, fin: 2026 };
function lirePeriode() {
  const q = new URLSearchParams(location.search);
  let s = {};
  try { s = JSON.parse(localStorage.getItem('periode_mp') || '{}'); } catch (e) { s = {}; }
  const borne = (v, defaut) => { const n = parseInt(v, 10); return isNaN(n) ? defaut : Math.min(anneeMax, Math.max(ANNEE_MIN, n)); };
  const debut = borne(q.get('debut') || s.debut, ANNEE_MIN), fin = borne(q.get('fin') || s.fin, anneeMax);
  return { debut: Math.min(debut, fin), fin: Math.max(debut, fin) };
}
function ecrirePeriode() {
  try { localStorage.setItem('periode_mp', JSON.stringify(periode)); } catch (e) { /* navigation privée : sans mémoire */ }
}
const periodeTexte = () => periode.debut === periode.fin ? String(periode.debut) : `${periode.debut} – ${periode.fin}`;
const dansPeriode = d => +d.slice(0, 4) >= periode.debut && +d.slice(0, 4) <= periode.fin;
const derniereAnneePrix = m => m && m.prix ? +m.prix.serie[m.prix.serie.length - 1][0].slice(0, 4) : null;
const anneeProd = m => (periode.fin >= 2025 || m.monde_2024 == null) ? 2025 : 2024;

// Prix restreint à la période : même forme que mp.json (blocPrix l'affiche tel quel), série complète gardée à part
function prixPeriode(p) {
  if (!p) return null;
  const serie = p.serie.filter(([d]) => dansPeriode(d));
  if (!serie.length) return { ...p, serie: [], serieComplete: p.serie };
  const [per, dernier] = serie[serie.length - 1], avant = p.serie.find(x => x[0] === periodeAvant(per));
  return { ...p, serie, serieComplete: p.serie, dernier, periode: per,
           variation_12_mois: avant && avant[1] ? Math.round(1000 * (dernier / avant[1] - 1)) / 10 : null };
}
// Matière vue pour l'année de production retenue : mêmes champs que 2025 (production, part, rang), le reste inchangé
function vueAnnee(m) {
  if (anneeProd(m) === 2025) return m;
  const pays = {};
  Object.entries(m.pays).forEach(([k, p]) => { pays[k] = { ...p, production: p.production_2024, part: p.part_2024, rang: p.rang_2024 }; });
  return { ...m, pays, monde: m.monde_2024, base_parts: m.base_parts_2024, annee: '2024', monde_publie: undefined };
}

// Série d'un prix convertie pour l'affichage : euros par tonne si un taux existe pour chaque point, sinon dollars par tonne,
// sinon la valeur d'origine (indice, unité inconnue)
function serieAffichee(p, serie) {
  if (!p.facteur_t) return { serie, devise: null, format: v => `${fmtPrix(v)}${p.unite === 'index' ? '' : ' ' + esc(p.unite)}` };
  const par = ` /t${p.seche ? ' sèche' : ''}${p.contenu ? ' de substance contenue' : ''}`;
  if (serie.every(([d]) => tauxDe(d))) return { serie: serie.map(([d, v]) => [d, v * p.facteur_t * tauxDe(d)]), devise: '€', format: v => montant(v, '€') + par };
  return { serie: serie.map(([d, v]) => [d, v * p.facteur_t]), devise: '$', format: v => montant(v, '$') + par };
}
const sourcePrixCourte = p => p.source.startsWith('Banque') ? 'Banque mondiale (Pink Sheet), prix mondial mensuel' : 'USGS, Mineral Commodity Summaries 2026, prix annuel';
function minicourbe(valeurs) {   // tendance seule, sans axe : le détail est dans le tableau de bord
  const L = 220, H = 34, min = Math.min(...valeurs), max = Math.max(...valeurs);
  const pts = valeurs.map((y, i) => `${(i / (valeurs.length - 1) * L).toFixed(1)},${(H - 2 - (y - min) / ((max - min) || 1) * (H - 4)).toFixed(1)}`).join(' ');
  return `<svg class="minicourbe" width="100%" height="${H}" viewBox="0 0 ${L} ${H}" preserveAspectRatio="none" aria-hidden="true"><polyline points="${pts}" fill="none" stroke="#f2a65a" stroke-width="2" vector-effect="non-scaling-stroke"/></svg>`;
}
function lienTableau(cleMatiere, clePays) {
  const q = new URLSearchParams({ matiere: cleMatiere, debut: periode.debut, fin: periode.fin });
  if (clePays) q.set('pays', clePays);
  return `dashboard_mp.html?${q.toString()}`;
}
// Encart d'un pays : production de l'année, part, rang, réserves, puis le prix de la matière sur la période et ses sources
function encartPays(nom, p, m, cleMatiere, clePays, uniteProd, uniteRes) {
  const an = anneeProd(m);
  const prod = p ? `<div class="pop-ligne"><span>Production ${an}</span><b>${fmt(p.production)} <small>${esc(uniteProd)}</small></b></div>
      <div class="pop-ligne"><span>Part mondiale</span><b>${p.part != null ? fmt(p.part) + ' %' : '—'}${p.rang ? ` · rang ${p.rang}` : ''}</b></div>
      <div class="pop-ligne"><span>Réserves</span><b>${fmt(p.reserves)}${p.reserves != null ? ` <small>${esc(uniteRes)}</small>` : ''}</b></div>`
    : `<div class="pop-vide">Pas de production connue de ${esc(m.nom).toLowerCase()} en ${an} (ou non publiée)</div>`;
  const pp = prixPeriode(m.prix);
  let prix;
  if (!pp) prix = '<div class="pop-vide">Aucun prix publié pour cette matière (USGS, Banque mondiale).</div>';
  else if (!pp.serie.length) prix = `<div class="pop-vide">Aucun prix publié sur la période ${periodeTexte()}.</div>`;
  else {
    const c = serieAffichee(pp, pp.serie), v = c.serie.map(x => x[1]), dernier = v[v.length - 1];
    const moyenne = v.reduce((a, b) => a + b, 0) / v.length, evo = v.length > 1 && v[0] ? 100 * (dernier / v[0] - 1) : null;
    prix = `<div class="pop-ligne"><span>Dernier prix (${esc(periodeAff(pp.periode))})</span><b>${c.format(dernier)}</b></div>
      <div class="pop-ligne"><span>Moyenne ${periodeTexte()}</span><b>${c.format(moyenne)}</b></div>
      <div class="pop-ligne"><span>Évolution ${esc(periodeAff(c.serie[0][0]))} → ${esc(periodeAff(pp.periode))}</span>
        <b class="${evo == null || Math.abs(evo) < 0.05 ? '' : evo > 0 ? 'hausse' : 'baisse'}">${evo == null ? '—' : (evo > 0 ? '+' : '') + fmt(evo) + ' %'}</b></div>
      ${v.length > 1 ? minicourbe(v) : ''}
      <div class="pop-source">Source : ${esc(sourcePrixCourte(pp))}${pp.description ? ' — ' + esc(pp.description) : ''}.
        ${c.devise === '€' ? 'Converti en euros au taux moyen BCE de chaque période. ' : ''}Prix de référence du marché, identique pour tous les pays producteurs.</div>`;
  }
  return `<div class="encart"><div class="pop-entete"><b>${esc(nom)}</b><span>${esc(m.nom)}</span></div>${prod}
    <div class="pop-titre">Prix · ${periodeTexte()}</div>${prix}
    <a class="pop-lien" href="${esc(lienTableau(cleMatiere, p ? clePays : null))}">Sources, chiffres et évolution détaillée →</a></div>`;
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

// Bloc 3 : classement des producteurs (ou des détenteurs de réserves), barres normalisées sur le premier pays.
// Parts : production = part déjà calculée sur base_parts ; réserves = valeur / base_parts_reserves, seulement si un total mondial est publié.
const NB_CLASSEMENT = 5;
let classementComplet = false, ctxClassement = null, couchesPays = {}, paysSelectionne = null;
function classement(m, mesure) {
  const prod = mesure === 'production';
  const base = prod ? m.base_parts : (m.reserves_monde != null ? m.base_parts_reserves : null);
  const lignes = Object.entries(m.pays).filter(([, p]) => p[mesure] != null).sort((a, b) => b[1][mesure] - a[1][mesure])
    .map(([cle, p]) => ({ cle, nom: p.nom_fr || cle, valeur: p[mesure], sur_carte: p.sur_carte !== false,
                          part: base > 0 ? 100 * p[mesure] / base : null }));
  const somme = n => lignes.length >= n && base > 0 ? lignes.slice(0, n).reduce((t, l) => t + l.part, 0) : null;
  return { lignes, top3: somme(3), top5: somme(5) };
}
function blocClassement(m, mesure, unite) {
  const prod = mesure === 'production', c = classement(m, mesure);
  const titre = `<div class="bloc-titre">${prod ? 'Premiers producteurs' : 'Plus grandes réserves'}${!prod && m.reserves_annee ? ' · ' + esc(m.reserves_annee) : ''}</div>`;
  if (!c.lignes.length) return titre + `<div class="source">${prod ? 'Aucun producteur déclaré' : 'Absence de données sur les réserves disponibles'}</div>`;
  const vus = classementComplet ? c.lignes : c.lignes.slice(0, NB_CLASSEMENT), max = c.lignes[0].valeur;
  const conc = [['3', c.top3], ['5', c.top5]].filter(x => x[1] != null)
    .map(([n, v]) => `${n} premiers : <b>${fmt(v)} %</b>`).join(' · ');
  return titre + (conc ? `<div class="source">Concentration, ${conc}</div>` : '') +
    `<div class="classement">${vus.map((l, i) => `<button type="button" aria-pressed="${l.cle === paysSelectionne}" class="ligne-classement${l.cle === paysSelectionne ? ' choisi' : ''}" data-pays="${esc(l.cle)}"${l.sur_carte ? '' : ' disabled title="Pays absent de la carte"'}>
      <span class="rang">${i + 1}</span><span class="nom">${esc(l.nom)}</span>
      <span class="valeur">${fmt(l.valeur)}${l.part != null ? ` <small>${fmt(l.part)} %</small>` : ''}</span>
      <span class="barre"><span style="width:${(100 * l.valeur / max).toFixed(1)}%"></span></span></button>`).join('')}</div>` +
    (c.lignes.length > NB_CLASSEMENT ? `<button type="button" id="classement-plus" class="lien">${classementComplet ? 'Réduire le classement' : `Voir le classement complet (${c.lignes.length} pays)`}</button>` : '') +
    `<div class="source">Unité : ${esc(unite)}</div>`;
}
function surbrillance(cle) {   // pays du classement mis en évidence sur la carte (sans recentrage) ; son nom s'affiche en infobulle
  const ancien = couchesPays[paysSelectionne];
  if (ancien) { couche.resetStyle(ancien); ancien.closeTooltip(); }
  paysSelectionne = cle === paysSelectionne ? null : cle;
  const l = couchesPays[paysSelectionne];
  if (l) { l.setStyle({ weight: 3, color: '#ffffff' }); l.bringToFront(); l.openTooltip(l.getBounds().getCenter()); }
}
// Lever la sélection du classement : clic sur la carte (hors fenêtre d'un pays) ou touche Échap
function deselectionner() { if (paysSelectionne) { surbrillance(paysSelectionne); majClassement(); } }
carte.on('click', deselectionner);
// Leaflet ne ferme sa fenêtre par Échap que si la carte elle-même a le focus, pas un pays : on la ferme ici
document.addEventListener('keydown', e => { if (e.key === 'Escape') { carte.closePopup(); deselectionner(); } });
function majClassement() {
  const bloc = document.getElementById('bloc-classement');
  if (!bloc || !ctxClassement) return;
  // la liste est reconstruite : au clavier, on redonne le focus au même bouton (sinon il repart du début de la page)
  const actif = bloc.contains(document.activeElement) ? document.activeElement : null;
  bloc.innerHTML = blocClassement(...ctxClassement);
  const plus = document.getElementById('classement-plus');
  if (plus) plus.addEventListener('click', () => { classementComplet = !classementComplet; majClassement(); });
  bloc.querySelectorAll('.ligne-classement').forEach(b => b.addEventListener('click', () => { surbrillance(b.dataset.pays); majClassement(); }));
  if (actif) {
    const meme = actif.id ? document.getElementById(actif.id)
      : Array.from(bloc.querySelectorAll('.ligne-classement')).find(b => b.dataset.pays === actif.dataset.pays);
    if (meme) meme.focus();
  }
}

function majPrix() {
  const bloc = document.getElementById('bloc-prix'), m = donnees.matieres[document.getElementById('matiere').value];
  if (bloc && m) { bloc.innerHTML = blocPrix(prixPeriode(m.prix)); brancherCourbe(); }
}

// La carte ne bouge pas : la fiche s'ouvre près du pays cliqué sans recouvrir le panneau, le bouton « Tableau de bord »,
// la légende ni les boutons de zoom. Emplacements essayés : au-dessus du pays (par défaut), en dessous, décalée à côté d'un élément gênant,
// puis en haut ou en bas de la carte. Le premier qui ne recouvre rien est retenu (sinon celui qui recouvre le moins) ;
// la pointe vise le pays quand la fiche est juste au-dessus ou au-dessous, elle est masquée sinon.
function obstaclesFiche(marge) {
  const z = carte.getContainer().getBoundingClientRect();
  const recentrage = document.querySelector('.bouton-recentrer');
  return [...['controle', 'vers-tableau', 'legende'].map(id => document.getElementById(id)),
          document.querySelector('.leaflet-control-zoom'), recentrage && recentrage.parentElement]   // + boutons de zoom et de recentrage
    .filter(el => el && el.offsetParent).map(el => el.getBoundingClientRect()).filter(r => r.width && r.height)
    .map(r => ({ g: r.left - z.left - marge, h: r.top - z.top - marge, d: r.right - z.left + marge, b: r.bottom - z.top + marge }));
}
function placerFiche(popup) {
  if (!popup.getElement()) return;
  const point = carte.latLngToContainerPoint(popup.getLatLng()), taille = carte.getSize();
  const ECART = 20, MARGE = 12;   // ECART : hauteur de la pointe
  const dessous = taille.y - point.y - ECART - MARGE, dessus = point.y - ECART - MARGE;
  const obs = obstaclesFiche(MARGE);
  const recouvre = (x, y, l, h) => obs.reduce((s, o) => s + Math.max(0, Math.min(x + l, o.d) - Math.max(x, o.g)) * Math.max(0, Math.min(y + h, o.b) - Math.max(y, o.h)), 0);
  // Hauteur maximale réduite par paliers (la fiche défile) tant qu'aucun emplacement libre n'existe : petits écrans surtout
  const hauteurs = [1, 0.8, 0.65, 0.5, 0.4, 0.3].map(f => Math.max(120, Math.round(f * (Math.max(dessus, dessous, taille.y - 2 * MARGE - 40) - 30))));
  let choix, l, h;
  for (const hauteurMax of hauteurs) {
    popup.options.offset = L.point(0, 0);
    popup.options.maxHeight = hauteurMax;
    popup.update();
    const b = popup.getElement(); l = b.offsetWidth; h = b.offsetHeight;
    const borneX = x => Math.max(MARGE, Math.min(x, taille.x - MARGE - l));
    const xs = [borneX(point.x - l / 2), ...obs.flatMap(o => [borneX(o.g - l), borneX(o.d)])];
    const essais = [];
    const auDessus = h <= dessus || dessus >= dessous;   // au-dessus par défaut, en dessous si la fiche y serait coupée
    for (const bas of auDessus ? [false, true] : [true, false])
      for (const x of xs) essais.push({ x, y: bas ? point.y + ECART : point.y - ECART - h, bas, pointe: Math.abs(x + l / 2 - point.x) <= l / 2 - 30 });
    for (const y of [MARGE, taille.y - MARGE - h]) for (const x of xs) essais.push({ x, y, bas: false, pointe: false });
    // coût : recouvrement d'abord, puis sortie de la carte, puis pointe perdue, puis éloignement du pays
    const cout = e => recouvre(e.x, e.y, l, h) * 1000 + (e.y < 0 || e.y + h > taille.y ? 1e9 : 0) + (e.pointe ? 0 : 2000)
                      + Math.hypot(e.x + l / 2 - point.x, e.y + h / 2 - point.y);
    choix = essais.reduce((a, e) => (cout(e) < cout(a) ? e : a));
    if (recouvre(choix.x, choix.y, l, h) === 0 && choix.y >= 0 && choix.y + h <= taille.y) break;
  }
  const boite = popup.getElement();
  // à offset nul, la fiche est centrée au-dessus du point : on la décale vers l'emplacement retenu
  const dx = Math.round(choix.x - (point.x - l / 2)), dy = Math.round(choix.y - (point.y - ECART - h));
  boite.classList.toggle('popup-bas', choix.pointe && choix.bas);
  boite.classList.toggle('fiche-decalee', !choix.pointe);
  popup.options.offset = L.point(dx, dy);
  popup.update();
  const pointe = boite.querySelector('.leaflet-popup-tip-container');
  if (pointe) pointe.style.marginLeft = `${-20 - Math.max(30 - l / 2, Math.min(l / 2 - 30, dx))}px`;
}
// Fiche ouverte : replacée quand la carte bouge ou change de taille, et quand le panneau est déplié, replié ou élargi
function replacerFiche() { if (couchePopup && couchePopup.getPopup() && couchePopup.isPopupOpen()) placerFiche(couchePopup.getPopup()); }

function afficher() {
  const cle = document.getElementById('matiere').value;
  const mesure = document.querySelector('input[name=mesure]:checked').value;
  const m = vueAnnee(donnees.matieres[cle]), prixP = prixPeriode(m.prix);
  const uniteProd = m.unite_fr || m.unite, uniteRes = m.reserves_unite_fr || m.reserves_unite || '';
  const unite = mesure === 'production' ? uniteProd : (uniteRes || uniteProd);
  const valeurs = Object.values(m.pays).map(p => p[mesure]).filter(x => x != null);
  const s = seuils(valeurs);
  if (couche) carte.removeLayer(couche);
  couchesPays = {}; paysSelectionne = null; couchePopup = null; classementComplet = false;   // nouvelle matière ou mesure : classement réinitialisé
  couche = L.geoJSON(frontieres, {
    style: f => { const p = m.pays[f.properties.NAME]; const c = couleur(p && p[mesure], s);
                  return { color: CONTOUR, weight: 0.6, fillColor: c || SANS_DONNEES, fillOpacity: c ? 0.92 : 1 }; },
    onEachFeature: (f, l) => {
      const p = m.pays[f.properties.NAME];
      couchesPays[f.properties.NAME] = l;
      // Nom affiché en français : lexique (nom_fr) pour les pays avec données, sinon NAME_FR des frontières.
      // La clé NAME reste en anglais : elle relie la forme aux données.
      const nom = nomsPays[f.properties.NAME] || f.properties.NAME_FR || f.properties.NAME;
      // Encart (au clic) : chiffres du pays, prix de la matière sur la période, source, lien vers le tableau de bord
      l.bindPopup(() => encartPays(nom, p && p.production != null ? p : null, m, cle, f.properties.NAME, uniteProd, uniteRes),
                  { maxWidth: 320, minWidth: 260, className: 'popup-sombre', autoPan: false });
      // Infobulle au survol : l'essentiel sans clic ; le clic garde la fiche complète
      const valeur = p && p[mesure] != null
        ? `${mesure === 'production' ? 'Production ' + anneeProd(m) : 'Réserves'} : <b>${fmt(p[mesure])}</b> ${esc(unite)}` +
          (mesure === 'production' && p.part != null ? `<br>${fmt(p.part)} % du monde · rang ${p.rang}` : '')
        : 'Absence de données';
      l.bindTooltip(`<b>${esc(nom)}</b><br>${valeur}`, { sticky: true, direction: 'top', className: 'infobulle' });
      // Au clavier et au lecteur d'écran : chaque pays est un bouton nommé ; Entrée ouvre sa fenêtre, comme un clic
      l.on('add', () => {
        const forme = l.getElement();
        if (!forme) return;
        forme.setAttribute('role', 'button');
        forme.setAttribute('aria-label', `${nom} : ${valeur.replace(/<br>/g, ', ').replace(/<[^>]+>/g, '')}`);
      });
      // Une seule infobulle à la fois : tant qu'un pays est sélectionné (fenêtre ouverte, ou pays choisi dans le classement),
      // le survol des autres pays n'affiche ni infobulle ni contour
      const selectionne = () => couchePopup || couchesPays[paysSelectionne];
      l.on('popupopen', e => {
        couchePopup = l;
        // Écran étroit : le panneau déplié couvre presque toute la carte, il se replie quand une fiche s'ouvre
        if (ecranEtroit.matches && !document.getElementById('controle').classList.contains('replie')) document.getElementById('replier').click();
        l.closeTooltip();   // la fiche dit déjà tout : pas d'infobulle en doublon
        placerFiche(e.popup);
      });
      l.on('popupclose', () => {
        if (couchePopup === l) couchePopup = null;
        if (l !== couchesPays[paysSelectionne]) couche.resetStyle(l);
      });
      l.on('tooltipopen', () => { const s = selectionne(); if (s && (s !== l || couchePopup === l)) l.closeTooltip(); });
      l.on('mouseover', () => { const s = selectionne(); if (!s || s === l) l.setStyle({ weight: 2, color: '#e8ecf3' }); });
      l.on('mouseout', () => { if (l !== couchePopup && l !== couchesPays[paysSelectionne]) couche.resetStyle(l); });
    }
  }).addTo(carte);
  colorierEtiquettes(m, mesure, s);

  document.getElementById('fiche').innerHTML = `
    <div id="entete-matiere">${enteteMatiere(m)}</div>
    <div id="bloc-production" class="bloc">${blocProduction(m, mesure, unite)}</div>
    <div id="bloc-prix" class="bloc">${blocPrix(prixP)}</div>
    <a class="lien-tableau" href="${esc(lienTableau(cle))}">Tableau de bord : sources et évolution des prix →</a>
    <div id="bloc-classement" class="bloc"></div>
    <div class="source">${esc(donnees.sources.production)}<br>${esc(donnees.sources.frontieres)}</div>`;

  ctxClassement = [m, mesure, unite]; majClassement();
  brancherCourbe();

  document.getElementById('legende').innerHTML = `<div class="legende-titre"><b>${mesure === 'production' ? 'Production ' + anneeProd(m) : 'Réserves'}</b> <span>(${esc(unite)})</span></div>` +
    s.map((x, i) => `<div class="legende-ligne"><span class="case" style="background:${COULEURS[i]}"></span>≥ ${fmt(x)}</div>`).join('') +
    `<div class="legende-ligne"><span class="case" style="background:${SANS_DONNEES}"></span>Absence de données</div>`;
  majLiensPeriode(cle);
}


function montrerErreur(d) {
  document.querySelector('#erreur .message').textContent = d.titre;
  document.querySelector('#erreur .detail').textContent = d.texte +
    (d.essai && !d.texte.includes('arrêtés') ? ` Nouvel essai automatique dans ${d.attente} secondes.` : '');
  document.getElementById('consignes-locales').hidden = !['localhost', '127.0.0.1'].includes(location.hostname);
  document.getElementById('erreur').style.display = 'block';
  document.getElementById('controle').style.display = 'none';
  document.getElementById('legende').style.display = 'none';
}

function cacherErreur() {
  document.getElementById('erreur').style.display = 'none';
  document.getElementById('controle').style.display = '';
  document.getElementById('legende').style.display = '';   // vide : la feuille de style décide (bloc, ou flex sur mobile)
}

function afficherDonnees([d, g]) {
  donnees = d; frontieres = g;
  // Taux de change : facultatif, et la carte ne l'attend pas. Tant qu'il n'est pas là (ou s'il manque), les prix sont
  // affichés en dollars avec un avertissement ; la fiche est mise à jour à son arrivée.
  change = undefined;
  json('api/change').catch(() => null).then(c => { change = c; if (donnees) majPrix(); });
  nomsPays = {};   // nom français de chaque pays : lexique (nom_fr), le même pour toutes les matières
  Object.values(d.matieres).forEach(m => Object.entries(m.pays).forEach(([n, p]) => { if (p.nom_fr) nomsPays[n] = p.nom_fr; }));
  construireEtiquettes();
  // Dernière année de prix connue : borne droite du curseur
  anneeMax = Math.max(ANNEE_MIN, ...Object.values(d.matieres).filter(m => m.prix).map(m => +m.prix.serie[m.prix.serie.length - 1][0].slice(0, 4)));
  periode = lirePeriode(); preparerCurseur();
  const voulue = new URLSearchParams(location.search).get('matiere');
  const depart = voulue && d.matieres[voulue] ? voulue : 'Copper';
  const choix = Object.entries(d.matieres).sort((a, b) => a[1].nom.localeCompare(b[1].nom, 'fr'));
  document.getElementById('matiere').innerHTML = choix.map(([k, m]) =>
    `<option value="${esc(k)}" ${k === depart ? 'selected' : ''}>${esc(m.nom)}${m.critique ? ' ★' : ''}${m.prix && m.prix.source.startsWith('Banque') ? ' · prix mensuel' : ''}</option>`).join('');
  afficher();
}

const chargeur = creerChargeur({
  obtenir: () => Promise.all([json('data/mp.json'), json('data/brut/pays.geojson')]).then(([d, g]) => {
    if (!d.matieres || !Object.keys(d.matieres).length) throw new AucuneDonnee();
    return [d, g];
  }),
  appliquer: afficherDonnees,
  etat: (nom, d) => {
    document.getElementById('chargement').hidden = nom !== 'chargement';
    if (nom === 'pret') cacherErreur();
    if (nom === 'erreur') montrerErreur(d);
  },
  signaler: e => { console.error('Erreur d\'affichage :', e); if (window.reportError) reportError(e); }
});

// Curseur de période : deux poignées sur une même piste (début et fin, années entières)
const curseurDebut = document.getElementById('periode-debut'), curseurFin = document.getElementById('periode-fin');
function preparerCurseur() {
  [curseurDebut, curseurFin].forEach(c => { c.min = ANNEE_MIN; c.max = anneeMax; });
  curseurDebut.value = periode.debut; curseurFin.value = periode.fin; majCurseur();
}
function majCurseur() {
  const etendue = (anneeMax - ANNEE_MIN) || 1, g = (periode.debut - ANNEE_MIN) / etendue * 100, d = (periode.fin - ANNEE_MIN) / etendue * 100;
  document.getElementById('periode-piste').style.background =
    `linear-gradient(90deg, rgba(255,255,255,.12) ${g}%, #f2a65a ${g}%, #f2a65a ${d}%, rgba(255,255,255,.12) ${d}%)`;
  document.getElementById('periode-texte').textContent = periodeTexte();
  const m = donnees && donnees.matieres[document.getElementById('matiere').value];
  // La production n'est publiée que pour 2024 et 2025 (USGS, édition 2026 ; 2026 paraîtra début 2027) : au-delà, seuls les prix changent
  document.getElementById('periode-note').textContent = m && anneeProd(m) === 2024
    ? 'Production par pays publiée pour 2024 et 2025 seulement : la carte montre 2024.'
    : periode.fin > 2025
      ? `Pas de production 2026 publiée (USGS, prochaine édition début 2027) : la carte montre 2025. ${derniereAnneePrix(m) >= 2026
          ? 'Prix 2026 : mensuels, Banque mondiale.' : `Prix : rien après ${derniereAnneePrix(m) || 2025} pour cette matière (prix annuels USGS).`}`
      : 'Prix limités à la période. Production par pays : 2025 (2024 si la période s\'arrête avant 2025).';
}
function surCurseur(e) {
  let debut = +curseurDebut.value, fin = +curseurFin.value;
  if (debut > fin) { if (e.target === curseurDebut) fin = debut; else debut = fin; }   // les poignées ne se croisent pas
  curseurDebut.value = debut; curseurFin.value = fin;
  periode = { debut, fin }; ecrirePeriode(); majCurseur();
  if (donnees) afficher();
}
curseurDebut.addEventListener('input', surCurseur);
curseurFin.addEventListener('input', surCurseur);
// Liens vers le tableau de bord : même matière et même période
function majLiensPeriode(cle) {
  document.getElementById('vers-tableau').href = lienTableau(cle);
  majCurseur();
  const q = new URLSearchParams(location.search);
  q.set('matiere', cle); q.set('debut', periode.debut); q.set('fin', periode.fin);
  history.replaceState(null, '', `${location.pathname}?${q.toString()}`);
}

// Écouteurs posés une seule fois (et non à chaque « Réessayer » réussi)
document.getElementById('matiere').addEventListener('change', afficher);
document.querySelectorAll('input[name=mesure]').forEach(r => r.addEventListener('change', afficher));

// Charger les données au démarrage
chargeur.charger();

// Bouton "Réessayer"
document.getElementById('btn-reessayer').addEventListener('click', () => { chargeur.reessayer(); });

// Panneau des prix repliable, pour mieux voir la carte
const boutonReplier = document.getElementById('replier');
boutonReplier.addEventListener('click', () => {
  const replie = document.getElementById('controle').classList.toggle('replie');
  boutonReplier.setAttribute('aria-expanded', String(!replie));
  boutonReplier.textContent = replie ? '▼' : '▲';
  const libelle = replie ? 'Déplier le panneau' : 'Replier le panneau';
  boutonReplier.setAttribute('aria-label', libelle); boutonReplier.title = libelle;
});

// Sur petit écran (moins de 600 px), le panneau démarre replié pour laisser voir la carte
const ecranEtroit = window.matchMedia('(max-width: 599px)');
if (ecranEtroit.matches) boutonReplier.click();
// Écran étroit : déplier le panneau ferme la fiche ouverte (aucune place ne convient aux deux)
boutonReplier.addEventListener('click', () => {
  if (ecranEtroit.matches && !document.getElementById('controle').classList.contains('replie')) carte.closePopup();
});
carte.on('zoomend moveend resize', replacerFiche);
if (window.ResizeObserver) new ResizeObserver(replacerFiche).observe(document.getElementById('controle'));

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
