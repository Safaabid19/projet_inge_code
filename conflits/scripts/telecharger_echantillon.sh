#!/bin/bash
# Télécharge des fichiers GDELT bruts pour l'analyse des données.
#
#   bash scripts/telecharger_echantillon.sh recent  [JOURS]   # 1 fichier par heure sur JOURS jours (9 par défaut)
#   bash scripts/telecharger_echantillon.sh mensuel [MOIS]    # le 1er de chaque mois à 0h, 6h, 12h, 18h (24 mois par défaut)
#
# Les fichiers vont dans data/analyse/<mode>/. Ceux déjà présents ne sont pas retéléchargés.
set -euo pipefail
cd "$(dirname "$0")/.."

MODE=${1:-}
URL="https://data.gdeltproject.org/gdeltv2"

# Horodatage Unix -> AAAAMMJJHHMMSS (UTC), sur macOS comme sur Linux
format() { date -u -r "$1" +%Y%m%d%H%M%S 2>/dev/null || date -u -d "@$1" +%Y%m%d%H%M%S; }

# AAAAMMJJ -> horodatage Unix à minuit UTC
epoch_jour() { date -u -j -f %Y%m%d%H%M%S "${1}000000" +%s 2>/dev/null || date -u -d "$1" +%s; }

telecharger() {   # $1 = horodatage, $2 = dossier
  local f="$2/$1.export.CSV.zip"
  [ -s "$f" ] && return 0
  if curl -sfL --retry 2 "$URL/$1.export.CSV.zip" -o "$f.tmp"; then mv "$f.tmp" "$f"; else rm -f "$f.tmp"; echo "  absent : $1"; fi
}

case "$MODE" in
  recent)
    JOURS=${2:-9}
    DOSSIER=data/analyse/recent; mkdir -p "$DOSSIER"
    fin=$(( $(date +%s) / 3600 * 3600 - 3600 ))        # dernière heure pleine déjà publiée
    for ((i = 0; i < JOURS * 24; i++)); do telecharger "$(format $(( fin - i * 3600 )))" "$DOSSIER"; done
    ;;
  mensuel)
    MOIS=${2:-24}
    DOSSIER=data/analyse/mensuel; mkdir -p "$DOSSIER"
    annee=$(date -u +%Y); mois=$((10#$(date -u +%m)))
    for ((i = 0; i < MOIS; i++)); do
      jour=$(printf "%04d%02d01" "$annee" "$mois")
      base=$(epoch_jour "$jour")
      for h in 0 6 12 18; do telecharger "$(format $(( base + h * 3600 )))" "$DOSSIER"; done
      mois=$((mois - 1)); [ "$mois" -eq 0 ] && { mois=12; annee=$((annee - 1)); }
    done
    ;;
  *)
    echo "Usage : bash $0 recent [JOURS] | mensuel [MOIS]" >&2; exit 1 ;;
esac

echo "$(ls "$DOSSIER" | wc -l | tr -d ' ') fichiers dans $DOSSIER"
