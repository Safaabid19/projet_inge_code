"""Empreintes (ETag), réponses 304, compression du fond de carte, cache d'une semaine et retour à une version ancienne."""
import gzip
import hashlib
import http.client
import os
import shutil
import socket
import sys
import tempfile
import threading
import unittest
from pathlib import Path

DOSSIER_MP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(DOSSIER_MP / "python"))
import serveur as S    # noqa: E402

GEO = '{"type":"FeatureCollection","features":[' + ",".join(['{"a":1}'] * 500) + "]}"


def empreinte(texte):
    return hashlib.sha256(texte.encode()).hexdigest()[:16]


class TestCache(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d, True)
        self.ecrire("carte_mp.html", "page")
        self.ecrire("carte_mp.js", "version B")
        self.ecrire("data/mp.json", '{"v":1}')
        self.ecrire("data/brut/pays.geojson", GEO)
        self.ecrire("vendor/leaflet/leaflet.js", "var L = 1;")
        self.serveur = S.creer_serveur(self.d, "127.0.0.1", 0)
        threading.Thread(target=self.serveur.serve_forever, daemon=True).start()
        self.addCleanup(self.serveur.server_close)
        self.addCleanup(self.serveur.shutdown)

    def ecrire(self, nom, texte, date=None):
        f = self.d / nom
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(texte, encoding="utf-8")
        if date:
            os.utime(f, (date, date))

    def requete(self, chemin, methode="GET", **entetes):
        c = http.client.HTTPConnection("127.0.0.1", self.serveur.server_address[1], timeout=5)
        try:
            c.request(methode, chemin, headers={k.replace("_", "-"): v for k, v in entetes.items()})
            r = c.getresponse()
            return r.status, dict(r.getheaders()), r.read()
        finally:
            c.close()

    def test_http_1_1_et_une_requete_par_connexion(self):
        # sans HTTP/1.1, Chrome ne renvoie jamais If-None-Match : l'empreinte ne servirait à rien
        for chemin in ("/carte_mp.js", "/nimporte", "/sante"):
            with socket.create_connection(("127.0.0.1", self.serveur.server_address[1]), timeout=5) as c:
                c.sendall(f"GET {chemin} HTTP/1.1\r\nHost: x\r\n\r\nGET /sante HTTP/1.1\r\nHost: x\r\n\r\n".encode())
                recu = b""
                while (morceau := c.recv(4096)):          # le serveur ferme : la boucle se termine seule
                    recu += morceau
            self.assertTrue(recu.startswith(b"HTTP/1.1 "), chemin)
            self.assertEqual(recu.count(b"HTTP/1.1 "), 1, chemin)
            self.assertEqual(recu.count(b"Connection: close"), 1, chemin)

    def test_etag_puis_304_sans_corps(self):
        statut, entetes, corps = self.requete("/carte_mp.js")
        etag = entetes["ETag"]
        self.assertEqual((statut, corps, etag), (200, b"version B", f'"{empreinte("version B")}"'))
        self.assertEqual(entetes["Cache-Control"], "no-cache")
        for methode in ("GET", "HEAD"):
            for envoye in (etag, "W/" + etag, f'"autre", {etag}', "*"):
                statut, entetes, corps = self.requete("/carte_mp.js", methode, If_None_Match=envoye)
                self.assertEqual((statut, corps, entetes["ETag"]), (304, b"", etag), (methode, envoye))
                self.assertIn("Content-Security-Policy", entetes)
        self.assertEqual(self.requete("/carte_mp.js", If_None_Match='"autre"')[0], 200)
        statut, entetes, corps = self.requete("/carte_mp.js", "HEAD")
        self.assertEqual((statut, corps, entetes["Content-Length"]), (200, b"", "9"))

    def test_if_none_match_reparti_sur_deux_lignes(self):
        etag = self.requete("/carte_mp.js")[1]["ETag"]
        c = http.client.HTTPConnection("127.0.0.1", self.serveur.server_address[1], timeout=5)
        self.addCleanup(c.close)
        c.putrequest("GET", "/carte_mp.js")
        c.putheader("If-None-Match", '"autre"')
        c.putheader("If-None-Match", etag)
        c.endheaders()
        self.assertEqual(c.getresponse().status, 304)

    def test_donnees_reverifiees_et_nouvelle_empreinte_apres_actualisation(self):
        statut, entetes, _ = self.requete("/data/mp.json")
        ancien = entetes["ETag"]
        self.assertEqual(entetes["Cache-Control"], "no-cache")
        self.assertEqual(self.requete("/data/mp.json", If_None_Match=ancien)[0], 304)
        self.ecrire("data/mp.json", '{"v":2}', date=2_000_000_000)
        statut, entetes, corps = self.requete("/data/mp.json", If_None_Match=ancien)
        self.assertEqual((statut, corps), (200, b'{"v":2}'))
        self.assertNotEqual(entetes["ETag"], ancien)

    def test_retour_a_une_version_plus_ancienne(self):
        etag_b = self.requete("/carte_mp.js")[1]["ETag"]
        self.ecrire("carte_mp.js", "version A", date=1_000_000_000)        # même taille, date bien plus vieille
        statut, _, corps = self.requete("/carte_mp.js", If_None_Match=etag_b,
                                        If_Modified_Since="Sun, 01 Jan 2040 00:00:00 GMT")
        self.assertEqual((statut, corps), (200, b"version A"))

    def test_la_date_seule_ne_donne_jamais_304(self):
        statut, entetes, _ = self.requete("/carte_mp.js", If_Modified_Since="Sun, 01 Jan 2040 00:00:00 GMT")
        self.assertEqual(statut, 200)
        self.assertNotIn("Last-Modified", entetes)

    def test_fond_de_carte_compresse_seulement_si_demande(self):
        statut, entetes, corps = self.requete("/data/brut/pays.geojson", Accept_Encoding="br, gzip")
        self.assertEqual((statut, entetes["Content-Encoding"], entetes["Vary"]), (200, "gzip", "Accept-Encoding"))
        self.assertEqual(entetes["Content-Type"], "application/geo+json")
        self.assertEqual(int(entetes["Content-Length"]), len(corps))
        self.assertLess(len(corps), len(GEO) // 2)
        self.assertEqual(gzip.decompress(corps).decode(), GEO)
        etag_gz = entetes["ETag"]
        self.assertEqual(self.requete("/data/brut/pays.geojson", Accept_Encoding="gzip", If_None_Match=etag_gz)[0], 304)
        for refus in ({}, {"Accept_Encoding": "br"}, {"Accept_Encoding": "gzip;q=0"}, {"Accept_Encoding": "gzip; q=0.0"}):
            statut, entetes, corps = self.requete("/data/brut/pays.geojson", If_None_Match=etag_gz, **refus)
            self.assertEqual((statut, corps.decode()), (200, GEO), refus)       # l'empreinte compressée ne vaut pas ici
            self.assertNotIn("Content-Encoding", entetes)
            self.assertEqual(entetes["Vary"], "Accept-Encoding")
        self.assertNotIn("Content-Encoding", self.requete("/carte_mp.js", Accept_Encoding="gzip")[1])

    def test_une_semaine_seulement_avec_l_empreinte_exacte(self):
        v = empreinte("var L = 1;")
        url = "/vendor/leaflet/leaflet.js"
        self.assertEqual(self.requete(f"{url}?v={v}")[1]["Cache-Control"], "public, max-age=604800")
        for adresse in (url, f"{url}?v=0000000000000000", f"{url}?autre={v}"):
            self.assertEqual(self.requete(adresse)[1]["Cache-Control"], "no-cache", adresse)
        self.ecrire("vendor/leaflet/leaflet.js", "var L = 2;", date=2_000_000_000)    # nouvelle version, ancienne adresse
        self.assertEqual(self.requete(f"{url}?v={v}")[1]["Cache-Control"], "no-cache")
        # hors de vendor/, jamais de cache long, même avec la bonne empreinte
        self.assertEqual(self.requete(f"/carte_mp.js?v={empreinte('version B')}")[1]["Cache-Control"], "no-cache")

    def test_fichier_absent_et_api_sans_cache_long(self):
        statut, entetes, _ = self.requete("/vendor/leaflet/leaflet.css?v=abc")
        self.assertEqual(statut, 404)
        self.assertNotIn("max-age", entetes.get("Cache-Control", ""))
        self.assertEqual(self.requete("/sante")[1]["Cache-Control"], "no-store")


if __name__ == "__main__":
    unittest.main()
