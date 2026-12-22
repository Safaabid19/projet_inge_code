"""Dessine l'image de partage (matieres_premieres/og.png, 1200 x 630) à partir des données de la carte : production de
cuivre, mêmes couleurs et mêmes classes que la page. Aucune dépendance. Sans texte (l'image est accompagnée du titre).

    python3 outils/creer_image_partage.py <mp.json> [matiere] [fichier de sortie]
"""
import json
import math
import struct
import sys
import zlib
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
L, H, S = 1200, 630, 2                                         # taille finale et suréchantillonnage (lissage)
COULEURS = ["#f6e3b4", "#f3c27a", "#ee9a4f", "#de6b3f", "#b83e3f", "#8a2a4f"]
MER, SANS_DONNEES, CONTOUR = "#0d1422", "#2b3446", "#56617a"


def rvb(c):
    return bytes(int(c[i:i + 2], 16) for i in (1, 3, 5))


def mercator(lat):
    return math.log(math.tan(math.pi / 4 + math.radians(max(-85, min(85, lat))) / 2))


ECHELLE = L * S / 360
HAUT = mercator(79)


def point(lon, lat):
    return (lon + 180) * ECHELLE, (HAUT - mercator(lat)) * ECHELLE * 180 / math.pi


def remplir(image, anneaux, couleur):
    """Remplissage par lignes (règle pair-impair : les trous sont respectés)."""
    ys = [y for a in anneaux for _, y in a]
    for y in range(max(0, int(min(ys))), min(H * S - 1, int(max(ys))) + 1):
        c = y + 0.5
        xs = sorted(x1 + (c - y1) * (x2 - x1) / (y2 - y1)
                    for a in anneaux for (x1, y1), (x2, y2) in zip(a, a[1:]) if (y1 <= c) != (y2 <= c))
        for g, d in zip(xs[::2], xs[1::2]):
            g, d = max(0, round(g)), min(L * S, round(d))
            if d > g:
                image[y][3 * g:3 * d] = couleur * (d - g)


def tracer(image, anneau, couleur):
    for (x1, y1), (x2, y2) in zip(anneau, anneau[1:]):
        n = int(max(abs(x2 - x1), abs(y2 - y1))) + 1
        for i in range(n + 1):
            x, y = int(x1 + (x2 - x1) * i / n), int(y1 + (y2 - y1) * i / n)
            if 0 <= x < L * S and 0 <= y < H * S:
                image[y][3 * x:3 * x + 3] = couleur


def main(chemin_mp, matiere="Copper", sortie=None):
    valeurs = {n: p["production"] for n, p in json.loads(Path(chemin_mp).read_text(encoding="utf-8"))["matieres"][matiere]["pays"].items()
               if p.get("production")}
    bas, haut = math.log10(min(valeurs.values())), math.log10(max(valeurs.values()))
    pas = (haut - bas) / len(COULEURS) or 1
    frontieres = json.loads((RACINE / "matieres_premieres" / "secours" / "pays.geojson").read_text(encoding="utf-8"))
    image = [bytearray(rvb(MER) * (L * S)) for _ in range(H * S)]
    for f in frontieres["features"]:
        v = valeurs.get(f["properties"]["NAME"])
        couleur = rvb(COULEURS[min(len(COULEURS) - 1, int((math.log10(v) - bas) / pas))] if v else SANS_DONNEES)
        g = f["geometry"]
        for polygone in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]):
            anneaux = [[point(*p[:2]) for p in a] for a in polygone]
            remplir(image, anneaux, couleur)
            for a in anneaux:
                tracer(image, a, rvb(CONTOUR))
    lignes = bytearray()
    for y in range(H):
        a, b = image[S * y], image[S * y + 1]
        lignes.append(0)                                       # filtre PNG « aucun »
        for x in range(L):
            i = 3 * S * x
            lignes.extend((a[i + k] + a[i + 3 + k] + b[i + k] + b[i + 3 + k]) // 4 for k in range(3))

    def bloc(nom, donnees):
        return struct.pack(">I", len(donnees)) + nom + donnees + struct.pack(">I", zlib.crc32(nom + donnees))

    cible = Path(sortie) if sortie else RACINE / "matieres_premieres" / "og.png"
    cible.write_bytes(b"\x89PNG\r\n\x1a\n" + bloc(b"IHDR", struct.pack(">IIBBBBB", L, H, 8, 2, 0, 0, 0))
                      + bloc(b"IDAT", zlib.compress(bytes(lignes), 9)) + bloc(b"IEND", b""))
    print(f"{cible.name} : {L} x {H}, {cible.stat().st_size} octets, {len(valeurs)} producteurs de {matiere}")


if __name__ == "__main__":
    main(*sys.argv[1:])
