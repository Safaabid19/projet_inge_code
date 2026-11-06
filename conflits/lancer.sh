#!/bin/bash
# Lance la carte des conflits en une commande : bash lancer.sh
# Ctrl+C arrête tout (mise à jour + serveur).
cd "$(dirname "$0")"
PORT=8000
URL="http://localhost:$PORT/carte.html"

bash maj.sh &                                         # mise à jour GDELT toutes les 15 min
python3 -m http.server $PORT >/dev/null 2>&1 &        # serveur local, silencieux
trap 'kill $(jobs -p) 2>/dev/null; echo " Carte arrêtée."; exit' INT TERM

sleep 2                                               # laisse le temps au serveur et au 1er téléchargement
if [ -d "/Applications/Google Chrome.app" ]; then
  open -na "Google Chrome" --args --app="$URL"        # fenêtre type application, sans barre d'adresse
else
  open "$URL"                                         # navigateur par défaut
fi

echo "Carte ouverte sur $URL (Ctrl+C pour arrêter)"
wait
