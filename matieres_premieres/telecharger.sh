#!/bin/bash
# Télécharge les données de la carte des matières premières dans data/brut/.
#   bash telecharger.sh              # ne retélécharge pas les fichiers déjà présents
#   bash telecharger.sh --force      # retélécharge tout (nouvelle publication)
#   bash telecharger.sh --restaurer  # remet la version précédente de chaque fichier (relancer pour annuler),
#                                    # puis relancer la préparation : ./deploy.sh restart
# Un fichier remplacé par un contenu différent est gardé dans data/brut/versions/ (3 versions par fichier).
# USGS_URL, PAYS_URL et PAGE_WB_URL remplacent les adresses (tests).
# Si le téléchargement échoue et qu'aucun fichier n'est présent, la copie versionnée de secours/ est utilisée
# (fichier USGS téléchargé le 18/11/2026 : le site refuse parfois les téléchargements automatiques, réponse 403 ;
# prix mensuels de la Banque mondiale, CC BY 4.0, téléchargés le 18/11/2026, aussi utilisés si le lien est introuvable).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p data/brut
VERSIONS=data/brut/versions
GARDER=3

# USGS Mineral Commodity Summaries 2026 : production, réserves, prix annuels par matière et par pays (domaine public)
USGS="${USGS_URL:-https://www.sciencebase.gov/catalog/file/get/69837e43b66b01367d7ec7c7?f=__disk__d3%2Fac%2F84%2Fd3ac8466552946c5e8caa2c2c6338d9e1aff655d}"
# Banque mondiale, Pink Sheet : prix mensuels mondiaux (CC BY 4.0). L'adresse change à chaque publication :
# la page https://www.worldbank.org/en/research/commodity-markets donne la dernière.
PAGE_WB="${PAGE_WB_URL:-https://www.worldbank.org/en/research/commodity-markets}"
# Frontières des pays, Natural Earth 1:110m (domaine public)
PAYS="${PAYS_URL:-https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson}"
FICHIERS="usgs_mcs2026.csv pays.geojson wb_prix_mensuels.xlsx"
# Abandon si la connexion dépasse 10 s ou si le débit reste sous 1000 octets/s pendant 15 s
DELAIS="--connect-timeout 10 --speed-limit 1000 --speed-time 15"

noter() {   # une ligne « date message » dans data/journal.txt (lu avec les pannes de l'API de change ; sans effet si l'écriture échoue)
  printf '%s %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "telechargement : $*" >> data/journal.txt 2>/dev/null || true
}

archiver() {   # $1 = fichier : garde sa version actuelle dans $VERSIONS, puis seulement les $GARDER plus récentes
  local cible
  mkdir -p "$VERSIONS"
  cible="$VERSIONS/$1.$(date +%Y%m%d-%H%M%S)"
  [ -e "$cible" ] && cible="$cible-$$"
  cp -p "data/brut/$1" "$cible"
  ls -1t "$VERSIONS/$1".* | tail -n +$((GARDER + 1)) | while read -r f; do rm -f "$f"; done
}

secourir() {   # $1 = fichier : copie versionnée dans secours/, seulement s'il n'y a encore aucun fichier dans data/brut/
  [ ! -s "data/brut/$1" ] && [ -s "secours/$1" ] || return 1
  cp "secours/$1" "data/brut/$1"
  echo "  copie de secours du dépôt utilisée : $1 (peut être plus ancienne que la source)" >&2
  noter "copie de secours utilisée pour $1"
}

telecharger() {   # $1 = adresse, $2 = fichier
  if [ -s "data/brut/$2" ] && [ "${FORCE:-0}" = 0 ]; then
    echo "  déjà présent : $2"; return 0
  fi
  if ! curl -sfL --retry 2 $DELAIS -A "Mozilla/5.0" "$1" -o "data/brut/$2.tmp"; then
    rm -f "data/brut/$2.tmp"; echo "  ÉCHEC : $2" >&2; noter "ÉCHEC $2"
    secourir "$2" || return 1
    return 0
  fi
  if [ -s "data/brut/$2" ] && [ "$(cksum < "data/brut/$2")" != "$(cksum < "data/brut/$2.tmp")" ]; then
    archiver "$2"
  fi
  mv "data/brut/$2.tmp" "data/brut/$2"
  echo "  téléchargé : $2"; noter "$2 téléchargé"
}

restaurer() {   # échange chaque fichier avec sa version gardée la plus récente
  local f precedente nom n=0
  for f in $FICHIERS; do
    precedente=$(ls -1t "$VERSIONS/$f".* 2>/dev/null | head -n 1 || true)
    [ -n "$precedente" ] || continue
    mv "$precedente" "data/brut/$f.tmp"
    if [ -f "data/brut/$f" ]; then archiver "$f"; fi
    mv "data/brut/$f.tmp" "data/brut/$f"
    nom=${precedente##*/}
    echo "  restauré : $f (version ${nom#"$f".})"
    n=$((n + 1))
  done
  [ "$n" -gt 0 ] || { echo "Aucune version gardée dans $VERSIONS" >&2; return 1; }
}

if [ "${1:-}" = "--restaurer" ]; then
  echo "Restauration des versions précédentes :"
  restaurer
  exit 0
fi

FORCE=0; [ "${1:-}" = "--force" ] && FORCE=1
echo "Téléchargement des données :"
telecharger "$USGS" usgs_mcs2026.csv
telecharger "$PAYS" pays.geojson
URL_WB=$(curl -sfL $DELAIS -A "Mozilla/5.0" "$PAGE_WB" | grep -oE 'https://thedocs\.worldbank\.org/[^"]+CMO-Historical-Data-Monthly\.xlsx' | head -1 || true)
if [ -n "$URL_WB" ]; then
  telecharger "$URL_WB" wb_prix_mensuels.xlsx
else
  echo "  Lien Banque mondiale introuvable sur $PAGE_WB : on garde le fichier existant." >&2
  noter "lien Banque mondiale introuvable"
  secourir wb_prix_mensuels.xlsx || [ -s data/brut/wb_prix_mensuels.xlsx ] \
    || echo "  aucun fichier Banque mondiale : la carte n'aura que les prix annuels de l'USGS" >&2
fi
