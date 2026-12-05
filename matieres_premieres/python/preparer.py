"""Prépare les données de la carte des matières premières (version v0).

Utilisation : python3 python/preparer.py data/brut data/mp.json

Entrées (data/brut/, téléchargées par telecharger.sh) :
- usgs_mcs2026.csv       : USGS Mineral Commodity Summaries 2026 (domaine public) :
                           production et réserves par pays (estimations 2025), prix annuels 2021-2025 ;
- wb_prix_mensuels.xlsx  : Banque mondiale, « Pink Sheet » (CC BY 4.0) : prix mondiaux mensuels ;
- pays.geojson           : frontières Natural Earth 1:110m (domaine public).

Sortie : un fichier JSON avec, pour chaque matière : unité, production et réserves par pays (part
mondiale, rang), prix (mensuel Banque mondiale si disponible, sinon annuel USGS).
"""
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from lire_xlsx import lire_feuille       # noqa: E402

# Noms USGS -> noms Natural Earth (champ NAME) quand ils diffèrent
PAYS_USGS = {"Burma": "Myanmar", "Congo (Kinshasa)": "Dem. Rep. Congo", "Congo (Brazzaville)": "Congo",
             "Côte d’Ivoire": "Côte d'Ivoire", "Korea, North": "North Korea", "Korea, Republic of": "South Korea",
             "United States": "United States of America"}
HORS_PAYS = {"World total", "Other countries", "World total (rounded)"}

# Matière USGS -> colonne du fichier de prix de la Banque mondiale
PRIX_BANQUE_MONDIALE = {"Aluminum": "Aluminum", "Iron Ore": "Iron ore, cfr spot", "Copper": "Copper",
                        "Lead": "Lead", "Tin": "Tin", "Nickel": "Nickel", "Zinc": "Zinc", "Gold": "Gold",
                        "Platinum": "Platinum", "Silver": "Silver", "Phosphate Rock": "Phosphate rock",
                        "Potash": "Potassium chloride **"}

NOMS_FR = {"Aluminum": "Aluminium", "Alumina": "Alumine", "Antimony": "Antimoine", "Bauxite": "Bauxite",
           "Chromium": "Chrome", "Cobalt": "Cobalt", "Copper": "Cuivre", "Gold": "Or", "Graphite (Natural)": "Graphite",
           "Iron Ore": "Minerai de fer", "Lead": "Plomb", "Lithium": "Lithium", "Manganese": "Manganèse",
           "Molybdenum": "Molybdène", "Nickel": "Nickel", "Palladium": "Palladium", "Phosphate Rock": "Phosphate",
           "Platinum": "Platine", "Potash": "Potasse", "Rare Earths": "Terres rares", "Silver": "Argent",
           "Tantalum": "Tantale", "Tin": "Étain", "Titanium Mineral Concentrates": "Titane (concentrés)",
           "Tungsten": "Tungstène", "Uranium": "Uranium", "Vanadium": "Vanadium", "Zinc": "Zinc", "Gallium": "Gallium",
           "Germanium": "Germanium", "Silicon": "Silicium", "Magnesium Metal": "Magnésium", "Niobium (Columbium)": "Niobium",
           "Helium": "Hélium", "Salt": "Sel", "Cement": "Ciment", "Iron And Steel": "Fer et acier (fonte brute)",
           "Indium": "Indium", "Bismuth": "Bismuth", "Mercury": "Mercure", "Fluorspar": "Fluorine", "Barite": "Barytine",
           "Boron": "Bore", "Diamond (Industrial)": "Diamant industriel", "Sulfur": "Soufre"}

# Lexique anglais -> français (matieres_premieres/lexique_fr.csv, modifiable dans un tableur). Seules les lignes
# validées (valide = oui) sont appliquées. Les clés restent en anglais : elles relient les données aux formes des pays.
LEXIQUE = Path(__file__).resolve().parent.parent / "lexique_fr.csv"


def lire_lexique(chemin=LEXIQUE):
    """(categorie, anglais) -> français, pour les lignes validées. Fichier absent : lexique vide (noms anglais affichés)."""
    try:
        with open(chemin, encoding="utf-8", newline="") as f:
            return {(l["categorie"], l["anglais"]): l["francais"] for l in csv.DictReader(f, delimiter=";")
                    if l.get("valide", "").strip().lower() == "oui" and l.get("francais", "").strip()}
    except FileNotFoundError:
        print(f"Lexique absent ({chemin}) : noms affichés en anglais", file=sys.stderr)
        return {}


def traduire(lexique, categorie, anglais, manquants):
    """Traduction validée, sinon le terme anglais, noté dans `manquants` pour être signalé."""
    fr = lexique.get((categorie, anglais))
    if fr is None:
        manquants.add(anglais)
    return fr or anglais


DETAILS_PREFERES = ["Mine production", "Mine production: rounded", "Production", "Refinery production",
                    "Smelter production", "Plant production"]


def nombre(v):
    """'1,234' -> 1234.0 ; 'W', 'NA', '—', '' -> None."""
    v = (v or "").replace(",", "").strip()
    try:
        return float(v)
    except ValueError:
        return None


def lire_usgs(chemin):
    with open(chemin, encoding="cp1252") as f:
        lignes = list(csv.DictReader(f))
    prod = defaultdict(lambda: defaultdict(dict))      # matière -> détail -> pays -> (valeur, unité)
    reserves = defaultdict(dict)
    prix = defaultdict(lambda: defaultdict(dict))      # matière -> (détail, unité) -> année -> valeur
    critique = {}
    for l in lignes:
        m = l["Commodity"]
        critique[m] = critique.get(m) or l["Is critical mineral 2025"] == "Yes"
        if l["Section"].startswith("World") and l["Statistics"] == "Production" and l["Year"] == "2025":
            prod[m][l["Statistics_detail"]][l["Country"]] = (nombre(l["Value"]), l["Unit"])
        elif l["Section"].startswith("World") and l["Statistics"] == "Reserves":
            reserves[m][l["Country"]] = (nombre(l["Value"]), l["Unit"])
        elif l["Statistics"] == "Price" and l["Year"].isdigit():
            prix[m][(l["Statistics_detail"], l["Unit"])][l["Year"]] = nombre(l["Value"])
    return prod, reserves, prix, critique


def lire_banque_mondiale(chemin):
    """colonne -> dict(unite, serie [(AAAAMmm, prix)])."""
    l = lire_feuille(chemin, "Monthly Prices")
    entetes, unites = l[4], l[5]
    res = {}
    for j, nom in enumerate(entetes):
        if not nom:
            continue
        serie = []
        for row in l[6:]:
            if row and re.match(r"\d{4}M\d\d", row[0]) and j < len(row):
                v = nombre(row[j])
                if v is not None:
                    serie.append((row[0], v))
        res[nom] = {"unite": unites[j].strip("()"), "serie": serie}
    return res, l[3][0] if l[3] else ""


def choisir_detail(details):
    """Le détail de production à afficher : le préféré disponible, sinon celui qui couvre le plus de pays."""
    for d in DETAILS_PREFERES:
        if d in details and sum(1 for p, (v, _) in details[d].items() if v and p not in HORS_PAYS) >= 3:
            return d
    return max(details, key=lambda d: sum(1 for p, (v, _) in details[d].items() if v and p not in HORS_PAYS))


def total_mondial(details, d):
    """Total mondial du détail choisi, ou d'un détail voisin (ex. « Mine production: rounded » pour l'or)."""
    for det in [d] + [x for x in details if x != d and (x.startswith(d) or d.startswith(x.split(":")[0]))]:
        for cle in ("World total", "World total (rounded)"):
            v = details[det].get(cle, (None, None))[0]
            if v:
                return v
    return None


def main():
    if hasattr(sys.stdout, "reconfigure"):          # console Windows en cp1252 : les messages contiennent des accents
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    brut, sortie = Path(sys.argv[1]), Path(sys.argv[2])
    prod, reserves, prix_usgs, critique = lire_usgs(brut / "usgs_mcs2026.csv")
    wb, maj_wb = lire_banque_mondiale(brut / "wb_prix_mensuels.xlsx")
    lexique, pays_sans_fr = lire_lexique(), set()
    noms_ne = {f["properties"]["NAME"] for f in json.loads((brut / "pays.geojson").read_text(encoding="utf-8"))["features"]}

    matieres = {}
    for m, details in sorted(prod.items()):
        d = choisir_detail(details)
        lignes = {p: v for p, v in details[d].items()}
        unite = next(iter(lignes.values()))[1]
        valeurs = {PAYS_USGS.get(p, p): v for p, (v, _) in lignes.items() if v is not None and p not in HORS_PAYS}
        if len(valeurs) < 3:
            continue
        monde = total_mondial(details, d) or sum(v for p, (v, _) in lignes.items()
                                                  if v is not None and p not in HORS_PAYS - {"Other countries"})
        classement = sorted(valeurs.items(), key=lambda x: -x[1])
        res = {PAYS_USGS.get(p, p): v for p, (v, _) in reserves.get(m, {}).items() if v is not None and p not in HORS_PAYS}
        pays = {}
        for rang, (p, v) in enumerate(classement, 1):
            pays[p] = {"production": v, "part": round(100 * v / monde, 1) if monde else None, "rang": rang,
                       "reserves": res.get(p), "sur_carte": p in noms_ne,
                       "nom_fr": traduire(lexique, "pays", p, pays_sans_fr)}
        # Prix : Banque mondiale (mensuel) si disponible, sinon USGS (annuel)
        prix = None
        if m in PRIX_BANQUE_MONDIALE and PRIX_BANQUE_MONDIALE[m] in wb:
            s = wb[PRIX_BANQUE_MONDIALE[m]]["serie"]
            dernier = s[-1]
            un_an = dict(s).get(f"{int(dernier[0][:4]) - 1}{dernier[0][4:]}")
            prix = {"source": "Banque mondiale (Pink Sheet), prix mondial mensuel",
                    "unite": wb[PRIX_BANQUE_MONDIALE[m]]["unite"], "dernier": dernier[1], "periode": dernier[0],
                    "variation_12_mois": round(100 * (dernier[1] / un_an - 1), 1) if un_an else None,
                    "serie": s[-36:]}
        elif prix_usgs.get(m):
            (detail_p, unite_p), annees = next(iter(prix_usgs[m].items()))
            serie = sorted((a, v) for a, v in annees.items() if v is not None)
            if serie:
                prix = {"source": f"USGS, prix annuel ({detail_p})", "unite": unite_p, "dernier": serie[-1][1],
                        "periode": serie[-1][0],
                        "variation_12_mois": round(100 * (serie[-1][1] / serie[-2][1] - 1), 1)
                        if len(serie) > 1 and serie[-2][1] else None, "serie": serie}
        matieres[m] = {"nom": NOMS_FR.get(m, m), "detail": d, "unite": unite, "annee": "2025 (estimation)",
                       "monde": monde, "critique": bool(critique.get(m)), "pays": pays, "prix": prix,
                       "reserves_unite": next(iter(reserves[m].values()))[1] if reserves.get(m) else None}

    sortie.parent.mkdir(parents=True, exist_ok=True)
    tmp = sortie.with_suffix(".tmp")
    tmp.write_text(json.dumps({"sources": {
        "production": "USGS Mineral Commodity Summaries 2026 (domaine public), estimations 2025",
        "prix": f"Banque mondiale, Commodity Price Data (Pink Sheet), CC BY 4.0 — {maj_wb} ; sinon USGS",
        "frontieres": "Natural Earth 1:110m (domaine public)"}, "matieres": matieres}, ensure_ascii=False), encoding="utf-8")
    tmp.replace(sortie)                          # remplacement d'un bloc : le serveur ne lit jamais un fichier à moitié écrit
    hors = sorted({p for x in matieres.values() for p, v in x["pays"].items() if not v["sur_carte"]})
    print(f"{len(matieres)} matières, dont {sum(1 for x in matieres.values() if x['prix'])} avec un prix "
          f"({sum(1 for x in matieres.values() if x['prix'] and 'Banque' in x['prix']['source'])} mensuels) -> {sortie}")
    print("Pays sans forme sur la carte (trop petits à cette échelle ou nom différent) :", ", ".join(hors))
    if pays_sans_fr:      # nouvelle publication USGS : pays à ajouter au lexique (affichés en anglais en attendant)
        print("ATTENTION : pays sans traduction validée dans lexique_fr.csv :", ", ".join(sorted(pays_sans_fr)))


if __name__ == "__main__":
    main()
