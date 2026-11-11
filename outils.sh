#!/usr/bin/env bash
# Fonctions communes aux scripts de lancement (chargées avec : . ./outils.sh ; ce fichier n'est pas fait pour être exécuté seul)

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

# Python 3 : « python3 » sous macOS/Linux, parfois « python » sous Windows.
trouver_python() {
  for c in python3 python; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 8))' 2>/dev/null; then
      echo "$c"; return 0
    fi
  done
  echo "Python 3.8 ou plus récent introuvable." >&2
  exit 1
}

# Le port est-il déjà pris ? (réponse d'un serveur local)
port_occupe() { (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null; }
