"""Contrôle de la documentation de restitution : liens valides, documents orphelins, numérotation des paragraphes.

  python3 .claude/skills/restitution/verifier_liens.py            # contrôle tout
  python3 .claude/skills/restitution/verifier_liens.py --prochain # affiche le prochain numéro de paragraphe libre

Bibliothèque standard seulement. Lecture seule : ne modifie aucun fichier. Code de sortie 0 si tout est correct, 1 sinon.

Contrôles :
  - chaque lien relatif d'un document de restitution/ (et du README du projet) mène à un fichier qui existe ;
  - aucun lien « restitution » ne mène ailleurs qu'à restitution/README.md, et aucun document de restitution/ ne pointe vers
    le README de la racine du dépôt par erreur (confusion fréquente après un déplacement de fichiers) ;
  - chaque document de restitution/ est atteignable depuis restitution/README.md (pas d'orphelin) ;
  - les paragraphes numérotés (« ### 12. Titre ») des README des dossiers numérotés (1-..., 2-...) se suivent sans doublon ni trou.
"""
import argparse
import re
import sys
from pathlib import Path

LIEN = re.compile(r"\]\(([^)\s#]+)(#[^)\s]*)?\)")
PARAGRAPHE = re.compile(r"(?m)^#{2,3} (\d+)\. ")


def racine_du_depot(depart):
    for p in [depart, *depart.parents]:
        if (p / "restitution" / "README.md").is_file():
            return p
    return None


def dans(chemin, parent):
    """Vrai si `chemin` est situé sous `parent` (Path.is_relative_to n'existe qu'à partir de Python 3.9)."""
    try:
        chemin.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def liens_relatifs(chemin):
    texte = chemin.read_text(encoding="utf-8")
    texte = re.sub(r"(?s)```.*?```", "", texte)            # pas de liens dans les blocs de code
    texte = re.sub(r"`[^`\n]*`", "", texte)                  # ni dans le code en ligne
    for m in LIEN.finditer(texte):
        cible = m.group(1)
        if not cible.startswith(("http://", "https://", "mailto:")):
            yield cible, m.group(0)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--racine", help="racine du dépôt (défaut : détectée depuis le dossier courant)")
    ap.add_argument("--prochain", action="store_true", help="affiche le prochain numéro de paragraphe libre et s'arrête")
    a = ap.parse_args(argv)
    racine = Path(a.racine).resolve() if a.racine else racine_du_depot(Path.cwd().resolve())
    if racine is None:
        print("restitution/README.md introuvable : lancez la commande depuis le dépôt.", file=sys.stderr)
        return 2
    dossier = racine / "restitution"
    accueil = dossier / "README.md"
    docs = sorted(dossier.rglob("*.md"))

    # numérotation des paragraphes dans les dossiers numérotés
    numeros = []        # (numéro, fichier)
    for d in sorted(dossier.iterdir()):
        if d.is_dir() and re.match(r"\d+-", d.name) and (d / "README.md").is_file():
            texte = (d / "README.md").read_text(encoding="utf-8")
            numeros += [(int(n), d / "README.md") for n in PARAGRAPHE.findall(texte)]
    if a.prochain:
        print(max((n for n, _ in numeros), default=0) + 1)
        return 0

    erreurs, alertes = [], []
    rel = lambda p: p.relative_to(racine).as_posix()

    # liens
    total = 0
    racine_readme = (racine / "README.md").resolve()
    for doc in docs + [racine / "matieres_premieres" / "README.md"]:
        if not doc.is_file():
            continue
        for cible, _brut in liens_relatifs(doc):
            total += 1
            absolu = (doc.parent / cible).resolve()
            if not absolu.exists():
                erreurs.append(f"{rel(doc)} : lien cassé vers « {cible} »")
            elif dans(doc, dossier):
                if absolu == racine_readme:
                    alertes.append(f"{rel(doc)} : lien vers le README de la racine du dépôt (voulu ? sinon : restitution/README.md)")
                texte = re.search(r"\[([^\]]*)\]\(" + re.escape(cible), doc.read_text(encoding="utf-8"))
                if texte and texte.group(1).strip().lower() == "restitution" and absolu != accueil.resolve():
                    erreurs.append(f"{rel(doc)} : le lien « Restitution » ne mène pas à restitution/README.md (« {cible} »)")

    # orphelins : tout doit être atteignable depuis restitution/README.md
    vus, a_voir = set(), [accueil]
    while a_voir:
        p = a_voir.pop()
        if p.resolve() in vus or not p.is_file():
            continue
        vus.add(p.resolve())
        for cible, _ in liens_relatifs(p):
            q = (p.parent / cible).resolve()
            if q.suffix == ".md" and q.is_file() and dans(q, dossier):
                a_voir.append(q)
    for doc in docs:
        if doc.resolve() not in vus:
            erreurs.append(f"{rel(doc)} : document orphelin (aucun lien depuis restitution/README.md)")

    # numérotation
    vus_n = {}
    for n, f in numeros:
        if n in vus_n:
            erreurs.append(f"paragraphe {n} en double : {rel(vus_n[n])} et {rel(f)}")
        vus_n[n] = f
    if numeros:
        manquants = sorted(set(range(1, max(vus_n) + 1)) - set(vus_n))
        if manquants:
            alertes.append(f"numéros de paragraphe manquants : {manquants}")

    print(f"{len(docs)} documents, {total} liens relatifs, {len(numeros)} paragraphes numérotés (dernier : {max(vus_n, default=0)})")
    for e in erreurs:
        print("ERREUR :", e)
    for w in alertes:
        print("ATTENTION :", w)
    if not erreurs and not alertes:
        print("tout est cohérent")
    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main())
