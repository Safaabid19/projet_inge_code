// Carte des matières premières : lit data/mp.json, data/brut/pays.geojson et /api/change (facultatif).
// Le navigateur ne parle qu'au serveur de la carte : c'est lui qui appelle l'API de change externe (voir python/serveur.py).
// Un seul monde, sans répétition au dézoom : tuiles sans répétition (noWrap), déplacement limité aux bords du monde,
// et zoom minimal tel que le monde occupe toute la largeur de la fenêtre.
const MONDE = L.latLngBounds([[-85, -180], [85, 180]]);
const VUE_INITIALE = { centre: [20, 10], zoom: 2 };
const carte = L.map('carte', { maxBounds: MONDE, maxBoundsViscosity: 1.0 });
const fond = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}', {
  attribution: 'Fond &copy; Esri', maxZoom: 10, noWrap: true, bounds: MONDE
}).addTo(carte);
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
// Sans Internet, seul le fond manque : les pays et les données viennent du serveur de la carte
const avisFond = document.getElementById('avis-fond');
// Avis seulement si aucune tuile d'un chargement n'a réussi : une tuile isolée en erreur ne compte pas
let tuilesChargees = 0;
fond.on('loading', () => { tuilesChargees = 0; });
fond.on('tileload', () => { tuilesChargees++; avisFond.hidden = true; });
fond.on('load', () => { avisFond.hidden = tuilesChargees > 0; });
const COULEURS = ['#fff3c4', '#fdd17f', '#fb9e4f', '#e8603c', '#b52b3a', '#6e0f3a'];
const fmt = n => n == null ? '—' : n.toLocaleString('fr-FR', { maximumFractionDigits: 1 });
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
let donnees, frontieres, couche, change = null;   // change : taux EUR/USD de l'API (facultatif)

// Seuils logarithmiques : les gros producteurs ne doivent pas écraser les autres
function seuils(valeurs) {
  const v = valeurs.filter(x => x > 0).map(Math.log10);
  if (!v.length) return [];
  const min = Math.min(...v), max = Math.max(...v), pas = (max - min) / COULEURS.length || 1;
  return COULEURS.map((_, i) => Math.pow(10, min + pas * i));
}
const couleur = (v, s) => { if (!(v > 0)) return null; let i = 0; while (i + 1 < s.length && v >= s[i + 1]) i++; return COULEURS[i]; };

function courbe(serie) {   // petite courbe SVG du prix
  if (!serie || serie.length < 2) return '';
  const v = serie.map(x => x[1]), min = Math.min(...v), max = Math.max(...v), L = 270, H = 50;
  const pts = v.map((y, i) => `${(i / (v.length - 1) * L).toFixed(1)},${(H - (y - min) / ((max - min) || 1) * H).toFixed(1)}`).join(' ');
  // Largeur suivant celle du panneau (redimensionnable) ; trait d'épaisseur constante
  return `<svg width="100%" height="${H + 4}" viewBox="0 0 ${L} ${H + 4}" preserveAspectRatio="none" style="margin-top:4px"><polyline points="${pts}" fill="none" stroke="#b52b3a" stroke-width="1.5" vector-effect="non-scaling-stroke"/></svg>
          <div style="display:flex;justify-content:space-between;color:#666;font-size:11px"><span>${serie[0][0]}</span><span>${serie[serie.length - 1][0]}</span></div>`;
}

// Prix en euros : les prix sont en dollars ; on les convertit avec le taux moyen du mois du prix (API de change)
function enEuros(p) {
  if (!change || !/^\$/.test(p.unite) || !/^\d{4}M\d\d$/.test(p.periode)) return '';
  if (!change.disponible) return `<div class="source">Prix en euros indisponibles : ${esc(change.raison || 'API de change injoignable')}</div>`;
  const taux = change.mensuel[p.periode];
  if (!taux) return '';
  const euros = p.dernier * taux;
  const avant = `${+p.periode.slice(0, 4) - 1}${p.periode.slice(4)}`;
  const ancien = p.serie.find(x => x[0] === avant), tauxAncien = change.mensuel[avant];
  const v = ancien && tauxAncien ? 100 * (euros / (ancien[1] * tauxAncien) - 1) : null;
  return `<div>En euros : <b>${fmt(euros)} ${esc(p.unite.replace('$', '€'))}</b>
    <span class="source">(1 $ = ${taux.toFixed(3)} € en moyenne sur ${esc(p.periode)})</span><br>
    Sur un an en euros : <span class="${v > 0 ? 'hausse' : 'baisse'}">${v == null ? '—' : (v > 0 ? '+' : '') + fmt(v) + ' %'}</span>
    <div class="source">Taux : ${esc(change.source)}, dernier cours du ${esc(change.dernier.date)}${change.actualisation ? ' (' + esc(change.actualisation) + ')' : ''}</div></div>`;
}

function afficher() {
  const cle = document.getElementById('matiere').value;
  const mesure = document.querySelector('input[name=mesure]:checked').value;
  const m = donnees.matieres[cle];
  const unite = mesure === 'production' ? m.unite : (m.reserves_unite || m.unite);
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
      const nom = (p && p.nom_fr) || f.properties.NAME_FR || f.properties.NAME;
      l.bindPopup(p ? `<b>${esc(nom)}</b> · ${esc(m.nom)}<br>
          Production 2025 : <b>${fmt(p.production)}</b> ${esc(m.unite)}<br>
          Part mondiale : <b>${fmt(p.part)} %</b> · rang ${p.rang}<br>
          Réserves : ${fmt(p.reserves)} ${p.reserves != null ? esc(m.reserves_unite || '') : ''}`
        : `<b>${esc(nom)}</b><br>Pas de production connue de ${esc(m.nom).toLowerCase()} (ou non publiée)`);
      // Infobulle au survol : l'essentiel sans clic ; le clic garde la fiche complète
      const valeur = p && p[mesure] != null
        ? `${mesure === 'production' ? 'Production 2025' : 'Réserves'} : <b>${fmt(p[mesure])}</b> ${esc(unite)}` +
          (mesure === 'production' && p.part != null ? `<br>${fmt(p.part)} % du monde · rang ${p.rang}` : '')
        : 'Pas de donnée';
      l.bindTooltip(`<b>${esc(nom)}</b><br>${valeur}`, { sticky: true, direction: 'top', className: 'infobulle' });
      l.on('mouseover', () => l.setStyle({ weight: 2, color: '#333' }));
      l.on('mouseout', () => couche.resetStyle(l));
    }
  }).addTo(carte);

  const top = Object.entries(m.pays).filter(([, p]) => p[mesure] != null)
    .sort((a, b) => b[1][mesure] - a[1][mesure]).slice(0, 8);
  const totalMesure = mesure === 'production' ? m.monde : null;
  let prix = '<div class="prix">Pas de prix disponible</div>';
  if (m.prix) {
    const v = m.prix.variation_12_mois;
    prix = `<div class="prix"><b>Prix : ${fmt(m.prix.dernier)} ${esc(m.prix.unite)}</b> (${esc(m.prix.periode)})<br>
      Sur un an en dollars : <span class="${v > 0 ? 'hausse' : 'baisse'}">${v == null ? '—' : (v > 0 ? '+' : '') + fmt(v) + ' %'}</span>
      ${enEuros(m.prix)}
      ${courbe(m.prix.serie)}<div class="source">${esc(m.prix.source)}</div></div>`;
  }
  document.getElementById('fiche').innerHTML = `
    <h2>${esc(m.nom)} ${m.critique ? '<span title="Minerai critique (liste USGS 2025)">★</span>' : ''}</h2>
    <div>${esc(m.detail)} · ${esc(m.annee)}</div>
    ${totalMesure ? `<div>Total mondial : <b>${fmt(totalMesure)}</b> ${esc(m.unite)}</div>` : ''}
    ${prix}
    <b>${mesure === 'production' ? 'Premiers producteurs' : 'Plus grandes réserves'}</b>
    <table>${top.map(([n, p]) => `<tr><td>${esc(p.nom_fr || n)}</td><td class="n">${fmt(p[mesure])}</td>
      <td class="n">${mesure === 'production' ? fmt(p.part) + ' %' : ''}</td></tr>`).join('')}</table>
    <div class="source">Unité : ${esc(unite)}<br>${esc(donnees.sources.production)}<br>${esc(donnees.sources.frontieres)}</div>`;

  document.getElementById('legende').innerHTML = `<b>${mesure === 'production' ? 'Production' : 'Réserves'}</b> (${esc(unite)})<br>` +
    s.map((x, i) => `<div><span class="case" style="background:${COULEURS[i]}"></span>≥ ${fmt(x)}</div>`).join('') +
    `<div><span class="case" style="background:#e0e0e0"></span>pas de donnée</div>`;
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
  // Taux de change : facultatif. Serveur sans /api/change ou API indisponible : la page affiche seulement les prix en dollars.
  const tauxChange = json('api/change').catch(() => null);
  return Promise.all([json('data/mp.json'), json('data/brut/pays.geojson'), tauxChange])
    .then(([d, g, c]) => {
      donnees = d; frontieres = g; change = c;
      cacherErreur();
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

// Réinitialiser les filtres : cuivre (ou la première matière), production 2025, fenêtres fermées
document.getElementById('reinitialiser').addEventListener('click', () => {
  if (!donnees) return;
  const liste = document.getElementById('matiere');
  liste.value = donnees.matieres.Copper ? 'Copper' : (liste.options[0] || {}).value;
  document.querySelector('input[name=mesure][value=production]').checked = true;
  carte.closePopup();
  afficher();
});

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
