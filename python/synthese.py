"""Regroupe les évènements retenus en foyers de conflit et les résume, pour une carte synthétique.

Utilisation :
    python3 python/synthese.py DOSSIER_ZIP data/synthese/foyers.csv [--llm]

Étapes :
1. nettoyage (regles.nettoyer) et score de chaque évènement ; seuls ceux au-dessus du seuil
   d'affichage (regles.SEUIL_CORROBORE) sont gardés ;
2. regroupement par région (pays + ADM1) : un foyer = une région ;
3. un foyer est un « conflit récurrent » s'il revient au moins JOURS_MIN jours, dans au moins
   ARTICLES_MIN articles différents, et si sa zone est active (combats nets au moins
   regles.SEUIL_ZONE_ACTIVE des jours) ; sinon c'est un « signal isolé ». Sans la condition de zone,
   Toronto, Londres ou Sydney, très présentes dans la presse, passaient pour des conflits ;
4. résumé : avec --llm, les titres des articles sont envoyés à un modèle local Ollama
   (gratuit, rien ne sort de l'ordinateur) ; sans --llm ou si Ollama est absent, le résumé
   est la liste des titres les plus fréquents.

Les titres viennent de l'adresse des articles (pas de téléchargement des pages) : c'est rapide,
gratuit et ne pose pas de problème de droits ni de murs payants.
"""
import csv
import json
import os
import re
import sys
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).parent))
import regles as R                       # noqa: E402
from analyse_gdelt import lire           # noqa: E402

JOURS_MIN = 3          # jours distincts pour parler de conflit récurrent
ARTICLES_MIN = 5       # articles distincts pour parler de conflit récurrent
TITRES_MAX = 15        # titres envoyés au modèle par foyer
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/generate")
OLLAMA_MODELE = os.environ.get("OLLAMA_MODELE", "llama3.2")


def titre_url(url):
    """Titre lisible tiré de l'adresse (segment du chemin qui contient le plus de mots), ou None."""
    segments = [s for s in urlparse(url).path.split("/") if s]
    if not segments:
        return None
    seg = max(segments, key=lambda s: s.count("-") + s.count("_"))
    seg = re.sub(r"\.(html?|php|aspx?|cms|shtml)$", "", seg)
    seg = re.sub(r"(^|[-_])[0-9a-f]{6,}($|[-_])|(^|[-_])\d{4,}($|[-_])", " ", seg)   # identifiants
    titre = re.sub(r"[-_]+", " ", seg).strip()
    return titre if len(titre.split()) >= 3 else None


def resumer_llm(lieu, titres):
    """Résumé en une phrase par Ollama. Renvoie None si Ollama ne répond pas."""
    consigne = ("Voici des titres d'articles de presse sur des évènements violents situés en "
                f"{lieu}. Résume en une ou deux phrases, en français, le conflit qu'ils décrivent "
                "(qui s'oppose à qui, et ce qui se passe). Si les titres ne décrivent pas un "
                "conflit armé, réponds seulement : « Pas de conflit armé identifié ».\n\n"
                + "\n".join(f"- {t}" for t in titres))
    corps = json.dumps({"model": OLLAMA_MODELE, "prompt": consigne, "stream": False}).encode()
    try:
        req = urllib.request.Request(OLLAMA_URL, data=corps, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())["response"].strip()
    except (OSError, ValueError, KeyError):
        return None


def foyers(dossier):
    """Renvoie la liste des foyers (dictionnaires), du plus couvert au moins couvert."""
    _, _, cand = lire(dossier)
    propres = [x for x in (R.nettoyer(e) for _, e in cand) if x]

    # Persistance des zones, comme dans le score
    jours = {e["DATEADDED"][:8] for e in propres}
    zones = defaultdict(set)
    for e in propres:
        if R.compte_pour_zone(e):
            zones[R.cle_zone(e)].add(e["DATEADDED"][:8])
    part = {k: len(v) / max(len(jours), 1) for k, v in zones.items()}

    groupes = defaultdict(list)
    for e in propres:
        s = R.score(e, part.get(R.cle_zone(e), 0))[0]
        if s >= R.SEUIL_CORROBORE:
            groupes[R.cle_zone(e)].append((s, e))

    resultat = []
    for cle, evts in groupes.items():
        es = [e for _, e in evts]
        urls = {e["SOURCEURL"] for e in es}
        jours_f = sorted({e["DATEADDED"][:8] for e in es})
        lieux = Counter((e["ActionGeo_Lat"], e["ActionGeo_Long"], e["ActionGeo_FullName"]) for e in es)
        (lat, lon, nom), _ = lieux.most_common(1)[0]
        titres = [t for t, _ in Counter(filter(None, (titre_url(u) for u in urls))).most_common(TITRES_MAX)]
        recurrent = len(jours_f) >= JOURS_MIN and len(urls) >= ARTICLES_MIN and part.get(cle, 0) >= R.SEUIL_ZONE_ACTIVE
        resultat.append({
            "zone": cle, "pays": es[0]["ActionGeo_CountryCode"], "lieu": nom, "lat": lat, "lon": lon,
            "evenements": len(es), "articles": len(urls), "jours": len(jours_f),
            "premier_jour": jours_f[0], "dernier_jour": jours_f[-1],
            "score_moyen": round(sum(s for s, _ in evts) / len(evts), 1),
            "codes": " ".join(c for c, _ in Counter(e["EventCode"] for e in es).most_common(3)),
            "relocalises": sum(1 for e in es if e.get("lieu_corrige")),
            "zone_active": round(part.get(cle, 0), 2),
            "type": "conflit_recurrent" if recurrent else "signal_isole",
            "titres": titres,
        })
    return sorted(resultat, key=lambda f: (-f["articles"], f["zone"]))


def main():
    dossier, sortie = sys.argv[1], Path(sys.argv[2])
    avec_llm = "--llm" in sys.argv
    liste = foyers(dossier)
    llm_ok = None
    for f in liste:
        f["resume"] = ""
        if avec_llm and f["type"] == "conflit_recurrent" and llm_ok is not False:
            r = resumer_llm(f["lieu"], f["titres"])
            llm_ok = r is not None
            f["resume"] = r or ""
        if not f["resume"]:
            f["resume"] = " ; ".join(f["titres"][:3]) or "(pas de titre lisible dans les adresses)"
    if avec_llm and llm_ok is False:
        print(f"Ollama ne répond pas ({OLLAMA_URL}) : résumés remplacés par les titres principaux.")

    sortie.parent.mkdir(parents=True, exist_ok=True)
    champs = ["zone", "pays", "lieu", "lat", "lon", "type", "zone_active", "evenements", "articles", "jours",
              "premier_jour", "dernier_jour", "score_moyen", "codes", "relocalises", "resume"]
    with open(sortie, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=champs, extrasaction="ignore")
        w.writeheader()
        w.writerows(liste)
    n_rec = sum(1 for f in liste if f["type"] == "conflit_recurrent")
    print(f"{len(liste)} foyers, dont {n_rec} conflits récurrents -> {sortie}")


if __name__ == "__main__":
    main()
