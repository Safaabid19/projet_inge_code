// Carte des matières premières : lit data/mp.json, data/brut/pays.geojson et /api/change (facultatif).
// Le navigateur ne parle qu'au serveur de la carte : c'est lui qui appelle l'API de change externe (voir python/serveur.py).
const carte = L.map('carte', { worldCopyJump: true }).setView([20, 10], 2);
const fond = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}', {
  attribution: 'Fond &copy; Esri', maxZoom: 10
}).addTo(carte);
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
  return `<svg width="${L}" height="${H + 4}" style="margin-top:4px"><polyline points="${pts}" fill="none" stroke="#b52b3a" stroke-width="1.5"/></svg>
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
      l.bindPopup(p ? `<b>${esc(f.properties.NAME)}</b> · ${esc(m.nom)}<br>
          Production 2025 : <b>${fmt(p.production)}</b> ${esc(m.unite)}<br>
          Part mondiale : <b>${fmt(p.part)} %</b> · rang ${p.rang}<br>
          Réserves : ${fmt(p.reserves)} ${p.reserves != null ? esc(m.reserves_unite || '') : ''}`
        : `<b>${esc(f.properties.NAME)}</b><br>Pas de production connue de ${esc(m.nom).toLowerCase()} (ou non publiée)`);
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
    <table>${top.map(([n, p]) => `<tr><td>${esc(n)}</td><td class="n">${fmt(p[mesure])}</td>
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
  document.getElementById('controle').style.display = 'block';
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
      document.getElementById('matiere').addEventListener('change', afficher);
      document.querySelectorAll('input[name=mesure]').forEach(r => r.addEventListener('change', afficher));
      afficher();
    })
    .catch(e => {
      afficherErreur();
      console.error('Erreur chargement données :', e);
    });
}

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
  boutonReplier.textContent = replie ? '▼ Déplier' : '▲ Replier';
});
