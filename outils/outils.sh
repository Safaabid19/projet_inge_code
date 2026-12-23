#!/usr/bin/env bash
# Fonctions communes aux scripts de lancement (chargées avec : . outils/outils.sh ; ce fichier n'est pas fait pour être exécuté seul)

# Charge .env (à la racine du dépôt) s'il existe. Les variables déjà définies dans le terminal gardent la priorité.
charger_env() {
  local f="$1/.env" ligne cle
  [ -f "$f" ] || return 0
  while IFS= read -r ligne || [ -n "$ligne" ]; do
    ligne="${ligne%$(printf '\r')}"
    case "$ligne" in ''|'#'*) continue ;; esac
    cle="${ligne%%=*}"
    [[ "$cle" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]] || continue
    [ -z "${!cle+x}" ] && export "$cle=${ligne#*=}"
  done < "$f"
  return 0
}

# Vérifie que les commandes nécessaires sont installées ; sinon dit lesquelles manquent et s'arrête.
verifier_prerequis() {
  local manque=()
  for c in "$@"; do command -v "$c" >/dev/null 2>&1 || manque+=("$c"); done
  if [ "${#manque[@]}" -gt 0 ]; then
    echo "Prérequis manquants : ${manque[*]}" >&2
    echo "Installez-les (macOS : brew install ... ; Debian/Ubuntu : sudo apt install ...) puis relancez." >&2
    exit 1
  fi
}

# ------------------------------------------------------------------------------------------------ Python
# Python portable : quand la machine n'a pas Python, une version fixée (python_portable.csv : adresse officielle
# python-build-standalone et empreinte SHA-256) peut être installée dans .python/, à la racine du dépôt, et nulle part ailleurs.
# Rien n'est extrait avant la vérification de l'empreinte.
# Variables réservées aux tests : PYTHON_PORTABLE_DIR, PYTHON_PORTABLE_CSV, PYTHON_PORTABLE_PROTO, PP_UNAME_S, PP_UNAME_M.
RACINE_DEPOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"    # racine du dépôt, quel que soit le dossier courant
PYTHON_PORTABLE_DIR="${PYTHON_PORTABLE_DIR:-$RACINE_DEPOT/.python}"
PYTHON_PORTABLE_CSV="${PYTHON_PORTABLE_CSV:-$RACINE_DEPOT/outils/python_portable.csv}"

# Le programme $1 est-il un Python 3.8 ou plus récent qui fonctionne ? (le faux « python3 » de macOS, qui propose
# d'installer les outils Apple, échoue ici : on teste l'exécution, pas seulement la présence)
python_valide() { "$1" -c 'import sys; sys.exit(sys.version_info < (3, 8))' >/dev/null 2>&1; }

# « systeme,processeur » de cette machine, au format de python_portable.csv ; code 1 si non pris en charge
plateforme_python() {
  local s m
  case "${PP_UNAME_S:-$(uname -s)}" in
    Darwin) s=macos ;; Linux) s=linux ;; MINGW*|MSYS*|CYGWIN*) s=windows ;; *) return 1 ;;
  esac
  case "${PP_UNAME_M:-$(uname -m)}" in
    x86_64|amd64) m=x86_64 ;; arm64|aarch64) m=aarch64 ;; *) return 1 ;;
  esac
  echo "$s,$m"
}

# Ligne de python_portable.csv pour cette machine (systeme,processeur,version,taille_octets,sha256,adresse)
ligne_python_portable() {
  local p
  p=$(plateforme_python) || return 1
  [ -f "$PYTHON_PORTABLE_CSV" ] || return 1
  awk -F, -v p="$p" 'NR > 1 && $1 "," $2 == p { print; trouve = 1; exit } END { exit !trouve }' "$PYTHON_PORTABLE_CSV" | tr -d '\r'
}

# Chemin du Python portable s'il est installé, valide ET de la version attendue (fichier témoin VERSION), sinon code 1
python_portable() {
  local ligne version c
  ligne=$(ligne_python_portable) || return 1
  version=$(echo "$ligne" | cut -d, -f3)
  [ "$(cat "$PYTHON_PORTABLE_DIR/VERSION" 2>/dev/null)" = "$version" ] || return 1
  for c in "$PYTHON_PORTABLE_DIR/python/bin/python3" "$PYTHON_PORTABLE_DIR/python/python.exe"; do
    if [ -x "$c" ] && python_valide "$c"; then echo "$c"; return 0; fi
  done
  return 1
}

# Empreinte SHA-256 d'un fichier, avec l'outil présent (Linux et Git Bash : sha256sum ; macOS : shasum ; sinon openssl).
# Le fichier est lu sur l'entrée standard : avec un nom qui contient « \ » (chemin Windows), sha256sum ajouterait un « \ »
# devant l'empreinte (constaté dans la CI Windows le 11/12/2026). On ne garde que les 64 caractères hexadécimaux.
empreinte_sha256() {
  if command -v sha256sum >/dev/null 2>&1; then sha256sum < "$1"
  elif command -v shasum >/dev/null 2>&1; then shasum -a 256 < "$1"
  elif command -v openssl >/dev/null 2>&1; then openssl dgst -sha256 < "$1"
  else return 1
  fi | grep -oE '[0-9a-fA-F]{64}' | head -n 1
}

# Télécharge le Python portable de cette machine, vérifie son empreinte, l'installe dans .python/.
# Codes : 0 installé · 1 machine non prise en charge · 4 téléchargement, empreinte ou installation en échec.
# Installation atomique : extraction dans .python.tmp/, renommage en .python/ seulement si tout a réussi.
installer_python_portable() {
  local ligne version taille sha adresse archive tmp calcul c exe=""
  if ! ligne=$(ligne_python_portable); then
    echo "Python portable : système ou processeur non pris en charge ($(uname -s) $(uname -m))." >&2
    return 1
  fi
  IFS=, read -r _ _ version taille sha adresse <<< "$ligne"
  archive="$PYTHON_PORTABLE_DIR.tar.gz.part"
  tmp="$PYTHON_PORTABLE_DIR.tmp"
  rm -rf "$archive" "$tmp"                          # restes d'une installation interrompue
  echo "Téléchargement de Python $version ($((taille / 1000000)) Mo) : $adresse" >&2
  if ! curl -fL --proto "${PYTHON_PORTABLE_PROTO:-=https}" --tlsv1.2 --connect-timeout 10 --speed-limit 1000 --speed-time 30 \
       --retry 2 -sS -o "$archive" "$adresse"; then
    rm -f "$archive"; echo "Python portable : téléchargement impossible (vérifiez la connexion)." >&2; return 4
  fi
  calcul=$(empreinte_sha256 "$archive" | tr 'A-F' 'a-f') || calcul=""
  if [ -z "$calcul" ] || [ "$calcul" != "$sha" ]; then
    rm -f "$archive"
    echo "Python portable : fichier refusé, empreinte SHA-256 différente de celle de python_portable.csv (attendue $sha, obtenue ${calcul:-impossible à calculer})." >&2
    return 4
  fi
  # Aucun chemin n'est donné à tar : l'archive arrive par l'entrée standard et tar extrait dans le dossier courant.
  # Le tar de Git Bash ne comprend pas un chemin Windows (« C:\… ») passé à -f ou -C (constaté dans la CI Windows le 11/12/2026) ;
  # « cd » de bash, lui, accepte les deux formes.
  if ! mkdir -p "$tmp" || ! (cd "$tmp" && tar -xzf -) < "$archive"; then
    rm -rf "$archive" "$tmp"; echo "Python portable : extraction impossible." >&2; return 4
  fi
  rm -f "$archive"
  for c in "$tmp/python/bin/python3" "$tmp/python/python.exe"; do
    if [ -x "$c" ] && python_valide "$c"; then exe=$c; break; fi
  done
  if [ -z "$exe" ]; then
    rm -rf "$tmp"; echo "Python portable : l'archive ne contient pas de Python qui fonctionne." >&2; return 4
  fi
  echo "$version" > "$tmp/VERSION"
  # Ne supprime qu'une ancienne installation (fichier VERSION) ou un dossier nommé .python : jamais un autre dossier
  if [ -e "$PYTHON_PORTABLE_DIR" ] && [ ! -f "$PYTHON_PORTABLE_DIR/VERSION" ] && [ "${PYTHON_PORTABLE_DIR##*/}" != .python ]; then
    rm -rf "$tmp"; echo "Python portable : $PYTHON_PORTABLE_DIR existe et n'est pas une installation de Python portable ; il n'est pas supprimé." >&2; return 4
  fi
  rm -rf "$PYTHON_PORTABLE_DIR" && mv "$tmp" "$PYTHON_PORTABLE_DIR" \
    || { rm -rf "$tmp"; echo "Python portable : installation impossible dans $PYTHON_PORTABLE_DIR." >&2; return 4; }
  echo "Python $version installé dans $PYTHON_PORTABLE_DIR (pour le retirer : supprimez ce dossier)." >&2
}

# Python à utiliser : d'abord le Python portable installé (.python/), puis « python3 » (macOS, Linux), puis « python » (Windows).
trouver_python() {
  local c
  if c=$(python_portable); then echo "$c"; return 0; fi
  for c in python3 python; do
    if command -v "$c" >/dev/null 2>&1 && python_valide "$c"; then
      echo "$c"; return 0
    fi
  done
  echo "Python 3.8 ou plus récent introuvable." >&2
  exit 1
}

# Adresse où joindre un serveur qui écoute sur $1 : « 0.0.0.0 » (toutes les interfaces) se joint par 127.0.0.1 ; une adresse
# précise (ex. 192.168.1.20) ne répond que sur elle-même.
adresse_joignable() { case "${1:-}" in ''|0.0.0.0) echo 127.0.0.1 ;; *) echo "$1" ;; esac; }

# Le port $1 est-il déjà pris ? $2 = adresse d'écoute (127.0.0.1 par défaut)
port_occupe() { (exec 3<>"/dev/tcp/$(adresse_joignable "${2:-}")/$1") 2>/dev/null; }
