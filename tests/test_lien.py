"""The leaderboard link: what it carries, and that no script talks to the network."""
import glob
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import urllib.parse

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.join(ICI, "..")


def charger(dossier, nom):
    spec = importlib.util.spec_from_file_location("lien_" + nom, os.path.join(RACINE, dossier, "scripts", nom + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


fr, en = charger("mon-annee-avec-claude", "classement"), charger("my-year-with-claude", "leaderboard")
STATS = {
    "periode": {"du": "2026-01-01", "au": "2026-12-31"},
    "transcripts": {"jetons": {"total": 900}, "cout_au_tarif_api_usd": 40, "couvre_du": "2026-10-06", "couvre_au": "2026-12-09"},
    "prompts": {"total": 67091, "plus_longue_serie_jours": {"jours": 125, "fin": "2026-08-28"}, "nuits_blanches": 0,
                "lexique": {"ca_marche_pas": 291}, "projets_top": [["Secret project", 12]]},
    "bingo": {"score": 14, "sur": 16},
}
ATTENDU = {"tokens": 900, "costUsd": 40, "months": 3, "agent": "claude-code", "messages": 67091, "streak": 125, "nights": 0, "broken": 291, "bingo": 14}


class Lien(unittest.TestCase):
    def test_un_chiffre_par_classement(self):
        self.assertEqual(fr.score(STATS), dict(ATTENDU, lang="fr"))

    def test_les_chiffres_restent_apres_le_diese(self):
        adresse, ancre = fr.lien(fr.score(STATS)).split("#")
        self.assertTrue(adresse.startswith("https://saasmadefree.com/fr/tokens/?utm_source=skill"))
        self.assertNotIn("67091", adresse)
        self.assertEqual(dict(urllib.parse.parse_qsl(ancre)), {"join": "1", **{k: str(v) for k, v in ATTENDU.items()}})
        self.assertNotIn("Secret", ancre)

    def test_en_anglais(self):
        anglais = charger("my-year-with-claude", "collect").en_anglais(STATS)
        self.assertEqual(en.score(anglais), dict(ATTENDU, lang="en"))
        self.assertTrue(en.lien(en.score(anglais)).startswith("https://saasmadefree.com/en/tokens/?"))

    def test_aucun_script_ne_parle_au_reseau(self):
        for chemin in glob.glob(os.path.join(RACINE, "m*-claude", "scripts", "*.py")):
            code = open(chemin, encoding="utf-8").read()
            self.assertIsNone(re.search(r"urllib\.request|http\.client|import (socket|requests|httpx)|urlopen", code), chemin)

    def test_le_bilan_porte_le_bouton(self):
        with tempfile.TemporaryDirectory() as d:
            stats = dict(STATS, prompts=dict(STATS["prompts"], jours_actifs=3, par_heure=[1] * 24, type={"code": "NBFP", "axes": []}),
                         bingo={"score": 14, "sur": 16, "cases": [["noel", True]]})
            json.dump(stats, open(os.path.join(d, "s.json"), "w"))
            json.dump({"titre": "2026", "slides": [{"type": "partage", "titre": "A", "profil": "B"}]}, open(os.path.join(d, "b.json"), "w"))
            script = os.path.join(RACINE, "mon-annee-avec-claude", "scripts", "monter.py")
            subprocess.run([sys.executable, script, os.path.join(d, "b.json"), os.path.join(d, "s.json"), os.path.join(d, "o.html")], check=True, capture_output=True)
            page = open(os.path.join(d, "o.html"), encoding="utf-8").read()
            carte = json.loads(re.search(r'id="donnees"[^>]*>(.*?)</script>', page, re.S).group(1))["slides"][0]
            self.assertEqual(carte["classement"], fr.lien(fr.score(stats), "recap"))


if __name__ == "__main__":
    unittest.main()
