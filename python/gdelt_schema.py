"""Noms des colonnes GDELT 2.0, d'après le GDELT Event Codebook V2.0.

Référence unique : les autres scripts lisent les colonnes par leur nom, jamais par leur numéro.
Source : http://data.gdeltproject.org/documentation/GDELT-Event_Codebook-V2.0.pdf
"""


def _acteur(n):
    return [f"Actor{n}{c}" for c in ("Code", "Name", "CountryCode", "KnownGroupCode", "EthnicCode",
                                       "Religion1Code", "Religion2Code", "Type1Code", "Type2Code", "Type3Code")]


def _geo(prefixe):
    return [f"{prefixe}_{c}" for c in ("Type", "FullName", "CountryCode", "ADM1Code", "ADM2Code",
                                        "Lat", "Long", "FeatureID")]


# 61 colonnes du fichier export.CSV, dans l'ordre
COLONNES_EVENTS = (
    ["GlobalEventID", "Day", "MonthYear", "Year", "FractionDate"]
    + _acteur(1) + _acteur(2)
    + ["IsRootEvent", "EventCode", "EventBaseCode", "EventRootCode", "QuadClass",
       "GoldsteinScale", "NumMentions", "NumSources", "NumArticles", "AvgTone"]
    + _geo("Actor1Geo") + _geo("Actor2Geo") + _geo("ActionGeo")
    + ["DATEADDED", "SOURCEURL"]
)
assert len(COLONNES_EVENTS) == 61

# Colonnes gardées après le nettoyage (voir docs/info_var.md, « Colonnes retenues »)
COLONNES_UTILES = [
    "GlobalEventID", "Day",
    "Actor1Code", "Actor1Name", "Actor1CountryCode", "Actor1KnownGroupCode",
    "Actor1Type1Code", "Actor1Type2Code", "Actor1Type3Code",
    "Actor2CountryCode", "Actor2KnownGroupCode", "Actor2Type1Code", "Actor2Type2Code", "Actor2Type3Code",
    "IsRootEvent", "EventCode", "EventBaseCode", "EventRootCode", "QuadClass", "GoldsteinScale",
    "NumSources", "NumArticles", "AvgTone",
    "ActionGeo_Type", "ActionGeo_FullName", "ActionGeo_CountryCode", "ActionGeo_ADM1Code",
    "ActionGeo_ADM2Code", "ActionGeo_Lat", "ActionGeo_Long",
    # Lieux des acteurs : servent à relocaliser un évènement placé à tort aux États-Unis
    "Actor1Geo_Type", "Actor1Geo_FullName", "Actor1Geo_CountryCode", "Actor1Geo_ADM1Code", "Actor1Geo_Lat", "Actor1Geo_Long",
    "Actor2Geo_Type", "Actor2Geo_FullName", "Actor2Geo_CountryCode", "Actor2Geo_ADM1Code", "Actor2Geo_Lat", "Actor2Geo_Long",
    "DATEADDED", "SOURCEURL",
]

# Tables de codes officielles
TABLES_CAMEO = {
    "type": "https://www.gdeltproject.org/data/lookups/CAMEO.type.txt",
    "eventcodes": "https://www.gdeltproject.org/data/lookups/CAMEO.eventcodes.txt",
    "knowngroup": "https://www.gdeltproject.org/data/lookups/CAMEO.knowngroup.txt",
}

URL_FICHIER = "https://data.gdeltproject.org/gdeltv2/{horodatage}.export.CSV.zip"


def lire_ligne(ligne):
    """Transforme une ligne brute (texte séparé par des tabulations) en dictionnaire nom -> valeur.

    Lève ValueError si la ligne n'a pas 61 colonnes : GDELT a changé de format.
    """
    champs = ligne.rstrip("\n").split("\t")
    if len(champs) != 61:
        raise ValueError(f"{len(champs)} colonnes au lieu de 61")
    return dict(zip(COLONNES_EVENTS, champs))
