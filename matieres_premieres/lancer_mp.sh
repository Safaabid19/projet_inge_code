#!/bin/bash
# Lance la carte des matières premières en une commande : bash lancer_mp.sh
# 1. télécharge les données si besoin, 2. les prépare, 3. ouvre la carte. Ctrl+C arrête le serveur.
# Variables (voir .env.example à la racine) : PORT_MP, ADRESSE (défaut 127.0.0.1 ; 0.0.0.0 pour ouvrir au réseau), API_CHANGE, CHANGE_API_URL.
set -euo pipefail
cd "$(dirname "$0")"
. ../outils/outils.sh
charger_env ..
verifier_prerequis curl
# Sans Python : c'est deploy.sh (point d'entrée officiel) qui propose d'installer un Python portable
PYTHON=$(trouver_python 2>/dev/null) \
  || { echo "Python 3.8 ou plus récent introuvable : lancez « bash deploy.sh » depuis la racine du projet, qui propose de l'installer." >&2; exit 1; }
PORT=${PORT_MP:-${PORT:-8001}}
HOTE_URL=$(adresse_joignable "${ADRESSE:-}")
[ "$HOTE_URL" = 127.0.0.1 ] && HOTE_URL=localhost
URL="http://$HOTE_URL:$PORT/carte_mp.html"

if port_occupe "$PORT" "${ADRESSE:-}"; then
  echo "Le port $PORT est déjà utilisé. Libérez-le, ou choisissez-en un autre : PORT_MP=8011 bash lancer_mp.sh" >&2
  exit 1
fi

bash telecharger.sh
$PYTHON python/preparer.py data/brut data/mp.json

# Préchauffe le cache de l'API de change (le serveur la réinterroge ensuite lui-même, au plus une fois par heure). Un échec n'arrête pas le lancement.
$PYTHON python/api_change.py data/change.json || echo "  (API de change indisponible : prix affichés en dollars uniquement)" >&2

$PYTHON python/serveur.py --port "$PORT" --adresse "${ADRESSE:-127.0.0.1}" &          # serveur restreint (liste de chemins, en-têtes de sécurité)
trap 'kill $(jobs -p) 2>/dev/null; echo " Carte arrêtée."; exit' INT TERM
sleep 1
if ! port_occupe "$PORT" "${ADRESSE:-}"; then
  echo "Le serveur n'a pas démarré sur le port $PORT." >&2
  exit 1
fi
open "$URL" 2>/dev/null || xdg-open "$URL" 2>/dev/null || echo "Ouvrir $URL dans un navigateur"
echo "Carte ouverte sur $URL (Ctrl+C pour arrêter)"
wait
