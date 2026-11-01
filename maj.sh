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
