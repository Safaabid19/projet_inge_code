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


# Prix : nombre à multiplier par la valeur d'origine (en dollars ou cents) pour obtenir des dollars par tonne.
# La conversion en euros est faite par la page, avec le taux de la période de chaque prix.
LIVRE_T, ONCE_TROY_T, TONNE_COURTE_T = 0.45359237e-3, 31.1034768e-6, 0.90718474     # définitions, en tonnes
CARAT_T = 0.2e-6               # 1 carat = 0,2 g (définition)
UNITE_TONNE_T = 0.01          # « metric ton unit » : 1 % d'une tonne = 10 kg de substance contenue (USGS, MCS 2001, annexe)
DOLLARS_PAR_TONNE = {
    "$/mt": 1.0, "dollars per metric ton": 1.0, "dollars per ton": 1.0,     # « ton » : le CSV dit « Data in metric tons »
    # Banque mondiale, minerai de fer : colonne notée « $/dmtu », mais sa note dit « spot in US dollar/dry ton » (62 % Fe)
    "$/dmtu": 1.0,
    "dollars per kilogram": 1e3, "dollars per pound": 1 / LIVRE_T, "cents per pound": 0.01 / LIVRE_T,
    "dollars per short ton": 1 / TONNE_COURTE_T, "dollars per troy ounce": 1 / ONCE_TROY_T, "$/troy oz": 1 / ONCE_TROY_T,
    "dollars per carat": 1 / CARAT_T,
    "dollars per metric ton unit": 1 / UNITE_TONNE_T, "dollars per dry metric ton unit": 1 / UNITE_TONNE_T,
}
CONTENU = ("content", "contained", "metric ton unit", "of silicon")      # prix rapporté à la substance contenue

# Quand plusieurs séries de prix existent, celle qui porte sur le même produit que la production affichée
PRIX_PREFERES = {"Clays": "Bentonite", "Titanium Mineral Concentrates": "Ilmenite and leucoxene"}

# Prix mensuels de la Banque mondiale gardés à partir de cette date (les taux de change de la page commencent fin 2020)
DEBUT_SERIE = "2021"
# Pages des sources, affichées dans le tableau de bord (liens cliquables)
LIENS_SOURCES = {
    "usgs": "https://www.sciencebase.gov/catalog/item/69837e43b66b01367d7ec7c7",
    "banque_mondiale": "https://www.worldbank.org/en/research/commodity-markets",
    "change": "https://frankfurter.dev",
    "bce": "https://data.ecb.europa.eu/data/datasets/EXR",
    "natural_earth": "https://www.naturalearthdata.com/",
}

# Matières dont le CSV de l'USGS publie le prix sous un autre nom que la production (casse, ou produit voisin)
PRIX_AUTRE_NOM = {
    "Feldspar And Nepheline Syenite": "Feldspar",                 # prix du feldspath seul (pas de la syénite)
    "Titanium Sponge Metal": "Titanium sponge metal",             # même produit, casse différente
    "Diamond (Industrial)": "Diamond (Bort, grit, and dust and powder; natural and synthetic)",  # diamant industriel
}


def choisir_prix(matiere, series):
    """(détail, unité), années : la série préférée de la matière, sinon la première du fichier."""
    voulu = PRIX_PREFERES.get(matiere)
    if voulu:
        for cle, annees in series.items():
            if voulu in cle[0]:
                return cle, annees
        print(f"ATTENTION : série de prix « {voulu} » introuvable pour {matiere}", file=sys.stderr)
    return next(iter(series.items()))


def infos_prix(detail, unite):
    """Champs ajoutés à un prix : facteur vers des dollars par tonne (None : indice, ou unité inconnue, jamais devinée)."""
    facteur = DOLLARS_PAR_TONNE.get(unite)
    if facteur is None and unite != "index":
        print(f"ATTENTION : unité de prix inconnue, non convertie : {unite}", file=sys.stderr)
    return {"facteur_t": facteur, "contenu": any(mot in detail for mot in CONTENU)}


def variation_annuelle(serie):
    """Variation en % entre la dernière année et l'année d'avant ; None si l'une manque (pas d'années non consécutives)."""
    annee, valeur = serie[-1]
    avant = dict(serie).get(str(int(annee) - 1))
    return round(100 * (valeur / avant - 1), 1) if avant else None


def base_parts(valeurs, autres, monde):
    """Base des parts : le total mondial publié est arrondi ; s'il est inférieur à la somme des pays (gallium), la somme sert de base."""
    return max(monde or 0, sum(valeurs.values()) + (autres or 0))


def parts_mondiales(valeurs, autres, monde):
    """Part de chaque pays en %, jamais au-dessus de 100 % (voir base_parts)."""
    base = base_parts(valeurs, autres, monde)
    return {p: round(100 * v / base, 1) if base else None for p, v in valeurs.items()}


DETAILS_PREFERES = ["Mine production", "Mine production: rounded", "Production", "Refinery production",
                    "Smelter production", "Plant production"]


def nombre(v):
    """'1,234' -> 1234.0 ; 'W', 'NA', '—', '' -> None."""
    v = (v or "").replace(",", "").strip()
    try:
        return float(v)
    except ValueError:
        return None


def lire_usgs(chemin, annee="2025"):
    """Production par pays de l'année demandée (le tableau mondial publie 2024 et 2025), réserves, prix, minerais critiques."""
    with open(chemin, encoding="cp1252") as f:
        lignes = list(csv.DictReader(f))
    prod = defaultdict(lambda: defaultdict(dict))      # matière -> détail -> pays -> (valeur, unité)
    reserves = defaultdict(dict)
    prix = defaultdict(lambda: defaultdict(dict))      # matière -> (détail, unité) -> année -> valeur
    critique = {}
    for l in lignes:
        m = l["Commodity"]
        critique[m] = critique.get(m) or l["Is critical mineral 2025"] == "Yes"
        if l["Section"].startswith("World") and l["Statistics"] == "Production" and l["Year"] == annee:
            prod[m][l["Statistics_detail"]][l["Country"]] = (nombre(l["Value"]), l["Unit"])
        elif l["Section"].startswith("World") and l["Statistics"] == "Reserves":
            reserves[m][l["Country"]] = (nombre(l["Value"]), l["Unit"])
        elif l["Statistics"] == "Price" and l["Year"].isdigit():
            prix[m][(l["Statistics_detail"], l["Unit"])][l["Year"]] = nombre(l["Value"])
    return prod, reserves, prix, critique


def annees_reserves(chemin):
    """matière -> année des réserves USGS ('2025', ou '2024–2025' si les lignes diffèrent) : toutes ne sont pas de 2025."""
    with open(chemin, encoding="cp1252") as f:
        annees = defaultdict(set)
        for l in csv.DictReader(f):
            if l["Section"].startswith("World") and l["Statistics"] == "Reserves" and l["Year"].isdigit() and nombre(l["Value"]) is not None:
                annees[l["Commodity"]].add(l["Year"])
    return {m: min(a) if len(a) == 1 else f"{min(a)}–{max(a)}" for m, a in annees.items()}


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


def unite_du_prix(detail, unite):
    """Unité d'un prix USGS. Pour le manganèse, la colonne « Unit » dit « per metric ton » alors que le libellé dit
    « per metric ton unit » (10 kg de métal contenu) : le libellé fait foi, sinon le prix est faux d'un facteur 100."""
    if detail.endswith("dollars per metric ton unit"):
        return "dollars per metric ton unit"
    return unite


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
    prod_2024 = lire_usgs(brut / "usgs_mcs2026.csv", "2024")[0]
    annees_res = annees_reserves(brut / "usgs_mcs2026.csv")
    fichier_wb = brut / "wb_prix_mensuels.xlsx"
    if fichier_wb.exists():
        wb, maj_wb = lire_banque_mondiale(fichier_wb)
    else:       # la carte reste utilisable : prix annuels de l'USGS seulement
        print(f"ATTENTION : {fichier_wb.name} absent : aucun prix mensuel de la Banque mondiale", file=sys.stderr)
        wb, maj_wb = {}, "fichier absent"
    lexique, pays_sans_fr, matieres_sans_fr = lire_lexique(), set(), set()
    noms_ne = {f["properties"]["NAME"] for f in json.loads((brut / "pays.geojson").read_text(encoding="utf-8"))["features"]}

    matieres = {}
    for m, details in sorted(prod.items()):
        d = choisir_detail(details)
        lignes = {p: v for p, v in details[d].items()}
        unite = next(iter(lignes.values()))[1]
        valeurs = {PAYS_USGS.get(p, p): v for p, (v, _) in lignes.items() if v is not None and p not in HORS_PAYS}
        if len(valeurs) < 3:
            continue
        monde_publie = total_mondial(details, d)
        monde = monde_publie or sum(v for p, (v, _) in lignes.items()
                                                  if v is not None and p not in HORS_PAYS - {"Other countries"})
        classement = sorted(valeurs.items(), key=lambda x: -x[1])
        res = {PAYS_USGS.get(p, p): v for p, (v, _) in reserves.get(m, {}).items() if v is not None and p not in HORS_PAYS}
        autres = lignes.get("Other countries", (None, None))[0]
        parts = parts_mondiales(valeurs, autres, monde)
        # Réserves : total mondial publié (19 matières) et base des parts, pour la fiche (le total de production ne s'y applique pas)
        lr = reserves.get(m, {})
        reserves_monde = next((lr[c][0] for c in ("World total", "World total (rounded)") if c in lr and lr[c][0] is not None), None)
        # 2024 : même détail que 2025, pour comparer les deux années (curseur de période de la carte et du tableau de bord)
        lignes_24 = prod_2024.get(m, {}).get(d, {})
        valeurs_24 = {PAYS_USGS.get(p, p): v for p, (v, _) in lignes_24.items() if v is not None and p not in HORS_PAYS}
        autres_24 = lignes_24.get("Other countries", (None, None))[0]
        monde_24 = (total_mondial(prod_2024[m], d) if d in prod_2024.get(m, {}) else None) or (sum(
            v for p, (v, _) in lignes_24.items() if v is not None and p not in HORS_PAYS - {"Other countries"}) or None)
        parts_24 = parts_mondiales(valeurs_24, autres_24, monde_24) if valeurs_24 else {}
        rangs_24 = {p: r for r, (p, _) in enumerate(sorted(valeurs_24.items(), key=lambda x: -x[1]), 1)}
        rangs = {p: r for r, (p, _) in enumerate(classement, 1)}
        pays = {}
        for p in sorted(set(valeurs) | set(valeurs_24), key=lambda x: (rangs.get(x, 10**6), rangs_24.get(x, 10**6))):
            pays[p] = {"production": valeurs.get(p), "part": parts.get(p), "rang": rangs.get(p),
                       "production_2024": valeurs_24.get(p), "part_2024": parts_24.get(p), "rang_2024": rangs_24.get(p),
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
                    "serie": [x for x in s if x[0] >= DEBUT_SERIE]}
            prix.update(infos_prix("", prix["unite"]), seche=prix["unite"] == "$/dmtu")
        elif prix_usgs.get(m) or prix_usgs.get(PRIX_AUTRE_NOM.get(m)):
            (detail_p, unite_p), annees = choisir_prix(m, prix_usgs.get(m) or prix_usgs[PRIX_AUTRE_NOM[m]])
            serie = sorted((a, v) for a, v in annees.items() if v is not None)
            if serie:
                prix = {"source": f"USGS, prix annuel ({detail_p})", "unite": unite_du_prix(detail_p, unite_p), "dernier": serie[-1][1],
                        "periode": serie[-1][0],
                        "variation_12_mois": variation_annuelle(serie), "serie": serie}
                prix.update(infos_prix(detail_p, prix["unite"]), description=lexique.get(("prix", detail_p)))
        unite_reserves = next(iter(reserves[m].values()))[1] if reserves.get(m) else None
        # Libellés et unités traduits à part : les clés anglaises restent celles des données
        matieres[m] = {"nom": traduire(lexique, "matiere", m, matieres_sans_fr), "detail": d, "unite": unite, "annee": "2025 (estimation)",
                       "detail_fr": lexique.get(("libelle", d), d), "unite_fr": lexique.get(("unite", unite), unite),
                       "reserves_unite_fr": lexique.get(("unite", unite_reserves), unite_reserves),
                       "monde": monde, "monde_publie": bool(monde_publie), "base_parts": base_parts(valeurs, autres, monde),
                       "monde_2024": monde_24, "base_parts_2024": base_parts(valeurs_24, autres_24, monde_24) if valeurs_24 else None,
                       "reserves_monde": reserves_monde, "reserves_annee": annees_res.get(m),
                       "base_parts_reserves": base_parts(res, (lr.get("Other countries") or (None,))[0], reserves_monde) if reserves_monde else None,
                       "critique": bool(critique.get(m)), "pays": pays, "prix": prix,
                       "reserves_unite": unite_reserves}

    sortie.parent.mkdir(parents=True, exist_ok=True)
    tmp = sortie.with_suffix(".tmp")
    tmp.write_text(json.dumps({"sources": {
        "production": "USGS Mineral Commodity Summaries 2026 (domaine public), estimations 2025",
        "prix": f"Banque mondiale, Commodity Price Data (Pink Sheet), CC BY 4.0 — {maj_wb} ; sinon USGS",
        "frontieres": "Natural Earth 1:110m (domaine public)",
        "liens": LIENS_SOURCES}, "matieres": matieres}, ensure_ascii=False), encoding="utf-8")
    tmp.replace(sortie)                          # remplacement d'un bloc : le serveur ne lit jamais un fichier à moitié écrit
    hors = sorted({p for x in matieres.values() for p, v in x["pays"].items() if not v["sur_carte"]})
    print(f"{len(matieres)} matières, dont {sum(1 for x in matieres.values() if x['prix'])} avec un prix "
          f"({sum(1 for x in matieres.values() if x['prix'] and 'Banque' in x['prix']['source'])} mensuels) -> {sortie}")
    print("Pays sans forme sur la carte (trop petits à cette échelle ou nom différent) :", ", ".join(hors))
    if matieres_sans_fr:  # nouvelle publication USGS : matières à ajouter au lexique (affichées en anglais en attendant)
        print("ATTENTION : matières sans traduction validée dans lexique_fr.csv :", ", ".join(sorted(matieres_sans_fr)))
    if pays_sans_fr:      # nouvelle publication USGS : pays à ajouter au lexique (affichés en anglais en attendant)
        print("ATTENTION : pays sans traduction validée dans lexique_fr.csv :", ", ".join(sorted(pays_sans_fr)))


if __name__ == "__main__":
    main()
