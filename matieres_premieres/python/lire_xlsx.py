"""Lecture minimale d'une feuille Excel (.xlsx) avec la bibliothèque standard (pas d'openpyxl)."""
import re
import zipfile
from xml.etree import ElementTree as ET

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}


def _col(ref):
    """'AB12' -> index de colonne 27 (base 0)."""
    n = 0
    for c in re.match(r"[A-Z]+", ref).group():
        n = n * 26 + ord(c) - 64
    return n - 1


def lire_feuille(chemin, nom_feuille):
    """Renvoie la feuille sous forme de liste de lignes (listes de chaînes)."""
    z = zipfile.ZipFile(chemin)
    partages = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS):
            partages.append("".join(t.text or "" for t in si.iter(f"{{{NS['m']}}}t")))
    classeur = ET.fromstring(z.read("xl/workbook.xml"))
    liens = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    cible = None
    for s in classeur.find("m:sheets", NS):
        if s.get("name") == nom_feuille:
            cible = liens[s.get(f"{{{NS['r']}}}id")]
    if cible is None:
        raise KeyError(f"Feuille absente : {nom_feuille}")
    feuille = ET.fromstring(z.read("xl/" + cible.lstrip("/").replace("xl/", "")))
    lignes = []
    for row in feuille.iter(f"{{{NS['m']}}}row"):
        ligne = []
        for c in row.findall("m:c", NS):
            i = _col(c.get("r"))
            v = c.find("m:v", NS)
            val = "" if v is None else v.text or ""
            if c.get("t") == "s" and val:
                val = partages[int(val)]
            elif c.get("t") == "inlineStr":
                val = "".join(t.text or "" for t in c.iter(f"{{{NS['m']}}}t"))
            ligne += [""] * (i + 1 - len(ligne))
            ligne[i] = val
        lignes.append(ligne)
    return lignes
