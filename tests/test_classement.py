"""Tests of what classement.py (leaderboard.py) would send. Nothing here touches the network."""
import importlib.util
import os
import unittest

ICI = os.path.dirname(os.path.abspath(__file__))


def charger(dossier, nom):
    spec = importlib.util.spec_from_file_location(nom, os.path.join(ICI, "..", dossier, "scripts", nom + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


fr = charger("mon-annee-avec-claude", "classement")
en = charger("my-year-with-claude", "leaderboard")

STATS = {
    "periode": {"du": "2026-01-01", "au": "2027-01-01"},
    "transcripts": {"jetons": {"total": 900}, "cout_au_tarif_api_usd": 40, "couvre_du": "2026-10-06", "couvre_au": "2026-12-09"},
    "codex_sessions": {"jetons": {"total": 200}, "cout_au_tarif_api_usd": 2.6},
    "totaux_claude_code": {
        "avant_les_transcripts": {"jetons": {"total": 50}, "couvre_du": "2026-06-01", "couvre_au": "2026-07-15"},
        "annee_connue": {"jetons_total": 950, "cout_au_tarif_api_usd": 45,
                         "periodes": [["2026-06-01", "2026-07-15"], ["2026-10-06", "2026-12-09"]]},
    },
    "matiere_privee": {"secret": "never sent"},
}


class Score(unittest.TestCase):
    def test_annee_connue_plus_codex(self):
        s = fr.score(STATS)
        self.assertEqual(s, {"tokens": 1150, "costUsd": 48, "months": 5, "agent": "mixed", "lang": "fr"})

    def test_rien_de_prive(self):
        self.assertEqual(set(fr.score(STATS)), {"tokens", "costUsd", "months", "agent", "lang"})

    def test_sans_cache_prend_les_transcripts(self):
        s = dict(STATS, totaux_claude_code={}, codex_sessions=None)
        self.assertEqual(fr.score(s)["tokens"], 900)
        self.assertEqual(fr.score(s)["months"], 3)
        self.assertEqual(fr.score(s)["agent"], "claude-code")

    def test_stats_json_anglais(self):
        # collect.py writes English keys; leaderboard.py must read them back
        from_en = charger("my-year-with-claude", "collect")
        anglais = from_en.en_anglais(STATS)
        self.assertEqual(en.score(anglais)["tokens"], 1150)
        self.assertEqual(en.score(anglais)["lang"], "en")

    def test_mois_a_cheval_sur_deux_ans(self):
        self.assertEqual(len(fr.mois_entre("2025-11-20", "2026-02-01")), 4)


if __name__ == "__main__":
    unittest.main()
