#!/bin/bash
# Lance la carte des matières premières en une commande : bash lancer_mp.sh
# 1. télécharge les données si besoin, 2. les prépare, 3. ouvre la carte. Ctrl+C arrête le serveur.
set -euo pipefail
cd "$(dirname "$0")"
PORT=${PORT:-8001}
URL="http://localhost:$PORT/carte_mp.html"

bash telecharger.sh
python3 python/preparer.py data/brut data/mp.json

python3 -m http.server "$PORT" >/dev/null 2>&1 &
trap 'kill $(jobs -p) 2>/dev/null; echo " Carte arrêtée."; exit' INT TERM
sleep 1
open "$URL" 2>/dev/null || xdg-open "$URL" 2>/dev/null || echo "Ouvrir $URL dans un navigateur"
echo "Carte ouverte sur $URL (Ctrl+C pour arrêter)"
wait
