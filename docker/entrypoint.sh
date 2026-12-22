#!/usr/bin/env bash
# Point d'entrée du conteneur : démarre le serveur tout de suite, prépare les données en arrière-plan, puis les actualise.
#
# Le serveur démarre en premier : le contrôle de santé répond sans attendre les téléchargements, et la page affiche
# « Données absentes » (au lieu d'une erreur de connexion) tant que la préparation n'est pas finie.
#
# Variables : ACTUALISER_HEURES (heures entre deux téléchargements complets, 24 ; 0 = jamais),
#             ACTUALISER_SECONDES (même réglage en secondes, pour les essais ; prioritaire),
#             SANS_DONNEES=1 (ne rien télécharger : tests, démonstration hors ligne),
#             PORT (hébergeur) sinon PORT_MP (8001), ADRESSE (0.0.0.0 dans le conteneur), API_CHANGE, CHANGE_DUREE.
set -uo pipefail
cd /app/matieres_premieres

ACTUALISER_HEURES=${ACTUALISER_HEURES:-24}
PAUSE=${ACTUALISER_SECONDES:-$((ACTUALISER_HEURES * 3600))}     # secondes entre deux téléchargements complets

preparer() {   # $1 = option de téléchargement ("" ou --force). Un échec n'arrête rien : on garde les fichiers existants.
  bash telecharger.sh $1 || echo "[entrypoint] téléchargement incomplet, on garde les fichiers déjà présents" >&2
  if [ -s data/brut/usgs_mcs2026.csv ] && [ -s data/brut/pays.geojson ]; then
    python python/preparer.py data/brut data/mp.json || echo "[entrypoint] préparation impossible" >&2
  else
    echo "[entrypoint] données de base absentes : la page affichera un message d'attente" >&2
  fi
  python python/api_change.py data/change.json || echo "[entrypoint] API de change indisponible : prix en dollars seulement" >&2
}

travail_de_fond() {
  preparer ""
  [ "$PAUSE" -gt 0 ] 2>/dev/null || return 0
  while sleep "$PAUSE"; do
    echo "[entrypoint] actualisation périodique"
    preparer "--force"
  done
}

if [ "${SANS_DONNEES:-0}" != "1" ]; then
  # Entre parenthèses : le travail de fond est rattaché à init et non au serveur (qui remplace ce script par exec),
  # sinon il resterait un processus zombie à la fin du premier téléchargement.
  ( travail_de_fond & )
else
  echo "[entrypoint] SANS_DONNEES=1 : aucun téléchargement"
fi

echo "[entrypoint] démarrage du serveur sur ${ADRESSE:-0.0.0.0}:${PORT:-${PORT_MP:-8001}}"
exec python python/serveur.py
