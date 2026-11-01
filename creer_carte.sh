#!/bin/bash
# Crée carte.html (carte du monde Leaflet) et maj.sh (téléchargement GDELT en boucle)
# dans le dossier courant.
# Utilisation :
#   bash creer_carte.sh
#   bash maj.sh &                  # garde les conflits des dernières 24 h, mis à jour toutes les 15 min
#   python3 -m http.server 8000    # sert le dossier en local
#   ouvrir http://localhost:8000/carte.html

cat > carte.html <<'EOF'
<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <title>Carte des conflits</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <style>
    html, body, #carte { height: 100%; margin: 0; }
    #info { position: absolute; top: 10px; right: 10px; z-index: 1000;
            background: white; padding: 6px 10px; border-radius: 4px; font: 13px sans-serif; }
  </style>
</head>
<body>
  <div id="carte"></div>
  <div id="info">Chargement…</div>
  <script>
    const carte = L.map('carte').setView([20, 0], 2);

    // Fond satellite Esri (attribution obligatoire)
    L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {
      attribution: 'Tiles &copy; Esri', maxZoom: 18
    }).addTo(carte);

    const couche = L.layerGroup().addTo(carte);
    const couleurs = { '18': 'orange', '19': 'red', '20': 'darkred' };

    async function charger() {
      // ?t= évite que le navigateur garde une ancienne version en cache
      const texte = await (await fetch('conflits.csv?t=' + Date.now())).text();
      const lignes = texte.trim().split('\n').slice(1);   // saute l'en-tête
      couche.clearLayers();
      for (const ligne of lignes) {
        const [date, code, lieu, lat, lon, ...reste] = ligne.split(',');
        const source = reste.join(',');
        if (!lat || !lon) continue;
        L.circleMarker([+lat, +lon], {
          radius: 6, color: couleurs[code.slice(0, 2)] || 'red', fillOpacity: 0.7
        }).bindPopup(`<b>${lieu}</b><br>${date} · code ${code}<br><a href="${source}" target="_blank">source</a>`)
          .addTo(couche);
      }
      document.getElementById('info').textContent =
        `${lignes.length} conflits (dernières 24 h) · ${new Date().toLocaleTimeString('fr-FR')}`;
    }

    charger();
    setInterval(charger, 60 * 1000);   // relit le CSV chaque minute
  </script>
</body>
</html>
EOF

cat > maj.sh <<'EOF'
#!/bin/bash
# Garde dans conflits.csv les conflits GDELT des dernières HEURES heures.
# GDELT publie un fichier toutes les 15 min : on télécharge ceux qui manquent,
# on supprime les trop vieux, puis on rassemble le tout. Mise à jour toutes les 15 min.
cd "$(dirname "$0")"
HEURES=${HEURES:-24}     # fenêtre affichée sur la carte
JOURS=${JOURS:-2}        # ignore les événements datés de plus de JOURS jours (articles historiques)
DOSSIER=donnees
mkdir -p "$DOSSIER"
shopt -s nullglob

# Convertit un horodatage Unix en AAAAMMJJHHMMSS (UTC), sur macOS comme sur Linux
format() { date -u -r "$1" +%Y%m%d%H%M%S 2>/dev/null || date -u -d "@$1" +%Y%m%d%H%M%S; }

# Rassemble les fichiers en un seul CSV, sans doublons ni événements anciens
assembler() {
  local min_jour=$(format $(( $(date +%s) - JOURS * 86400 )) | cut -c1-8)
  { echo "date,code,lieu,lat,lon,source"
    cat "$DOSSIER"/*.csv | awk -F, -v min="$min_jour" '$1 >= min && !vu[$0]++'
  } > conflits.tmp && mv conflits.tmp conflits.csv
}

while true; do
  maintenant=$(( $(date +%s) / 900 * 900 ))   # arrondi au quart d'heure

  # 1. Télécharge les fichiers manquants, du plus récent au plus ancien
  for ((i = 0; i < HEURES * 4; i++)); do
    ts=$(format $(( maintenant - i * 900 )))
    fichier="$DOSSIER/$ts.csv"
    [ -e "$fichier" ] && continue
    curl -sfL "https://data.gdeltproject.org/gdeltv2/$ts.export.CSV.zip" -o "$DOSSIER/tmp.zip" || continue
    # Garde : événements principaux ($26), codes 18/19/20 ($29), localisés ($57)
    unzip -p "$DOSSIER/tmp.zip" | awk -F'\t' 'BEGIN{OFS=","}
      $26 == "1" && ($29 == "18" || $29 == "19" || $29 == "20") && $57 != "" {
        gsub(/,/, " ", $53); print $2, $27, $53, $57, $58, $61 }' > "$fichier"
    assembler                                   # la carte se remplit au fur et à mesure
  done
  rm -f "$DOSSIER/tmp.zip"

  # 2. Supprime les fichiers sortis de la fenêtre
  limite=$(format $(( maintenant - HEURES * 3600 )))
  for f in "$DOSSIER"/*.csv; do
    [[ "$(basename "$f" .csv)" < "$limite" ]] && rm "$f"
  done

  assembler
  echo "$(date '+%H:%M') : $(( $(wc -l < conflits.csv) - 1 )) conflits sur les $HEURES dernières heures"
  sleep 900
done
EOF
chmod +x maj.sh

echo "Créés : carte.html et maj.sh dans $(pwd)"
