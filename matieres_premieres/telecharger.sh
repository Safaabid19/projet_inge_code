#!/bin/bash
# Télécharge les données de la carte des matières premières dans data/brut/.
#   bash telecharger.sh          # ne retélécharge pas les fichiers déjà présents
#   bash telecharger.sh --force  # retélécharge tout (nouvelle publication)
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p data/brut

# USGS Mineral Commodity Summaries 2026 : production, réserves, prix annuels par matière et par pays (domaine public)
USGS="https://www.sciencebase.gov/catalog/file/get/69837e43b66b01367d7ec7c7?f=__disk__d3%2Fac%2F84%2Fd3ac8466552946c5e8caa2c2c6338d9e1aff655d"
# Banque mondiale, Pink Sheet : prix mensuels mondiaux (CC BY 4.0). L'adresse change à chaque publication :
# la page https://www.worldbank.org/en/research/commodity-markets donne la dernière.
PAGE_WB="https://www.worldbank.org/en/research/commodity-markets"
# Frontières des pays, Natural Earth 1:110m (domaine public)
PAYS="https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson"

telecharger() {   # $1 = adresse, $2 = fichier
  if [ -s "data/brut/$2" ] && [ "${FORCE:-0}" = 0 ]; then
    echo "  déjà présent : $2"; return 0
  fi
  curl -sfL --retry 2 -A "Mozilla/5.0" "$1" -o "data/brut/$2.tmp" && mv "data/brut/$2.tmp" "data/brut/$2" \
    && echo "  téléchargé : $2" || { rm -f "data/brut/$2.tmp"; echo "  ÉCHEC : $2" >&2; return 1; }
}

FORCE=0; [ "${1:-}" = "--force" ] && FORCE=1
echo "Téléchargement des données :"
telecharger "$USGS" usgs_mcs2026.csv
telecharger "$PAYS" pays.geojson
URL_WB=$(curl -sfL -A "Mozilla/5.0" "$PAGE_WB" | grep -oE 'https://thedocs\.worldbank\.org/[^"]+CMO-Historical-Data-Monthly\.xlsx' | head -1 || true)
if [ -n "$URL_WB" ]; then
  telecharger "$URL_WB" wb_prix_mensuels.xlsx
else
  echo "  Lien Banque mondiale introuvable sur $PAGE_WB : on garde le fichier existant." >&2
fi
