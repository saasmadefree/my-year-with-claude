"""Counting across agents, and the cards that monter.py (build.py) fills by itself.

Each case below is a bug that a previous version had, or a file format that is easy to misread.
"""
import collections
import datetime as dt
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ICI = os.path.dirname(os.path.abspath(__file__))


def charger(dossier, nom):
    spec = importlib.util.spec_from_file_location(nom, os.path.join(ICI, "..", dossier, "scripts", nom + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


collecter = charger("mon-annee-avec-claude", "collecter")
monter = charger("mon-annee-avec-claude", "monter")
classement = charger("mon-annee-avec-claude", "classement")
DEBUT, FIN = dt.datetime(2026, 1, 1), dt.datetime(2027, 1, 1)


class Serie:
    """multiprocessing.Pool without processes: the module under test is not importable by name."""
    def __init__(self, *_):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def imap_unordered(self, f, args, chunksize=1):
        return map(f, args)


def ecrire(chemin, lignes):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(l, separators=(",", ":")) + "\n" for l in lignes)


class Dossier(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        p = patch.object(collecter, "Pool", Serie)
        p.start()
        self.addCleanup(p.stop)


class Claude(Dossier):
    def test_reponse_recopiee_dans_deux_sessions_compte_une_fois(self):
        # Reprendre une session recopie ses réponses dans un nouveau fichier : 12 % de jetons en trop.
        r = {"parentUuid": "x", "type": "assistant", "timestamp": "2026-03-02T10:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-opus-5-5", "usage": {"output_tokens": 200}, "content": []}}
        for nom in ("a", "b"):
            ecrire(os.path.join(self.tmp, "projects", "p", nom + ".jsonl"), [r])
        with patch.object(collecter, "CLAUDE", self.tmp):
            t = collecter.analyser_transcripts(DEBUT, FIN)
        self.assertEqual((t["reponses_de_claude"], t["jetons"]["total"]), (1, 200))


def appel(total, entree, cache, sortie, ts="2026-09-03T10:00:00.000Z"):
    return {"timestamp": ts, "type": "event_msg", "payload": {"type": "token_count", "info": {
        "total_token_usage": {"total_tokens": total},
        "last_token_usage": {"input_tokens": entree, "cached_input_tokens": cache, "output_tokens": sortie}}}}


CONTEXTE = {"timestamp": "2026-09-03T09:59:00.000Z", "type": "turn_context", "payload": {"model": "gpt-6-astra"}}


class Codex(Dossier):
    def lire(self):
        with patch.dict(os.environ, {"CODEX_HOME": self.tmp}):
            return collecter.lire_codex(DEBUT, FIN)

    def test_session_reprise_ne_recompte_pas_sa_mere(self):
        # La session dérivée part du compteur de sa mère (1 000 100) : seuls ses propres appels comptent.
        ecrire(os.path.join(self.tmp, "sessions", "mere.jsonl"), [CONTEXTE, appel(6100, 6000, 5000, 100)])
        ecrire(os.path.join(self.tmp, "sessions", "fille.jsonl"), [CONTEXTE, appel(6100, 6000, 5000, 100), appel(13300, 7000, 6000, 200)])
        c = self.lire()
        self.assertEqual(c["jetons"]["total"], 6100 + 7200)
        self.assertEqual(c["jetons_par_mois"], {"2026-09": 13300})

    def test_ligne_repetee_comptee_une_fois(self):
        ecrire(os.path.join(self.tmp, "sessions", "s.jsonl"), [CONTEXTE, appel(150, 100, 0, 50), appel(150, 100, 0, 50)])
        self.assertEqual(self.lire()["jetons"]["total"], 150)

    def test_cout_au_tarif_openai(self):
        # gpt-6-astra : 10 $ en entrée, 1 $ en cache, 50 $ en sortie, par million
        self.assertAlmostEqual(collecter.cout_openai("gpt-6-astra", 2_000_000, 1_000_000, 1_000_000), 10 + 1 + 50)

    @unittest.skipUnless(shutil.which("zstd"), "needs the zstd command to write the fixture")
    def test_sessions_compressees(self):
        # Codex compresse ses vieilles sessions : la version précédente en lisait 10 sur 10 777.
        p = os.path.join(self.tmp, "sessions", "s.jsonl")
        ecrire(p, [CONTEXTE, appel(150, 100, 0, 50)])
        subprocess.run(["zstd", "-q", "--rm", p], check=True)
        c = self.lire()
        self.assertEqual((c["jetons"]["total"], c["sessions_compressees_non_lues"]), (150, 0))

    def test_compressees_illisibles_sont_annoncees(self):
        os.makedirs(os.path.join(self.tmp, "sessions"))
        open(os.path.join(self.tmp, "sessions", "s.jsonl.zst"), "wb").close()
        with patch.object(collecter, "ouvre_zst", lambda: None):
            c = self.lire()
        self.assertEqual(c["sessions_compressees_non_lues"], 1)
        self.assertIn("zstd", c["a_faire"])


class Gemini(Dossier):
    def test_jetons_par_reponse(self):
        # Même format que ~/.gemini/tmp/<projet>/chats/session-*.json ; « input » contient déjà « cached »
        m = {"id": "1", "type": "gemini", "timestamp": "2026-04-10T10:00:00.000Z",
             "tokens": {"input": 1000, "cached": 400, "output": 50, "thoughts": 25, "total": 1075}}
        d = os.path.join(self.tmp, ".gemini", "tmp", "p", "chats")
        os.makedirs(d)
        for nom in ("session-1.json", "session-2.json"):  # la même réponse dans deux fichiers
            with open(os.path.join(d, nom), "w") as f:
                json.dump({"messages": [{"id": "0", "type": "user", "timestamp": "2026-04-10T09:59:00.000Z", "content": "x"}, m]}, f)
        with patch.object(collecter, "HOME", self.tmp):
            g = collecter.lire_gemini(DEBUT, FIN)
        self.assertEqual(g["jetons"], {"entree": 600, "lecture_du_cache": 400, "sortie": 75, "total": 1075})
        self.assertEqual(g["jetons_par_mois"], {"2026-04": 1075})


class Personnalite(unittest.TestCase):
    def test_paques(self):
        self.assertEqual([collecter.paques(a) for a in (2024, 2025, 2026, 2027)],
                         [dt.date(2024, 3, 31), dt.date(2025, 4, 20), dt.date(2026, 4, 5), dt.date(2027, 3, 28)])

    def test_type(self):
        self.assertEqual(collecter.type_de_codeur(100, 28, 71, 94, 6.5)["code"], "NBFP")


def stats_d_essai():
    t0 = dt.datetime(2026, 12, 25, 3)
    lignes = [(t0 + dt.timedelta(minutes=i), "ça marche toujours pas !!" if i == 7 else "ok" if i % 3 else "merci pour le menu", "/tmp/p%d" % (i % 2), "s", 0, "codex" if i % 4 == 0 else "claude_code") for i in range(80)]
    p, _ = collecter.analyser_prompts(lignes)
    j = {"total": 2_000_000_000, "cout_au_tarif_api_usd": 900, "par_agent": {"claude_code": 1_500_000_000, "codex": 500_000_000},
         "cout_par_agent_usd": {"claude_code": 700, "codex": 200}, "imprime": {"pages": 3_000_000, "hauteur_m": 150.0}}
    return {"periode": {"du": "2026-01-01", "au": "2027-01-01"}, "prompts": p, "transcripts": {"git_commits": 5},
            "jetons_tous_agents": j, "bingo": collecter.bingo(p, {}, j)}


class Bingo(unittest.TestCase):
    def test_seize_cases_et_un_score_juste(self):
        b = stats_d_essai()["bingo"]
        ok = {cle for cle, x in b["cases"] if x}
        self.assertEqual((len(b["cases"]), b["score"]), (16, len(ok)))
        self.assertLessEqual({"noel", "milliard", "infidele"}, ok)
        self.assertFalse({"commits", "quota", "juron"} & ok)


class Montage(unittest.TestCase):
    def test_les_cartes_calculees_se_remplissent(self):
        slides = [{"type": t} for t in ("calendrier", "horloge", "alibis", "sismo", "mots", "course", "tour", "facture", "arcade", "bingo")]
        slides += [{"type": "profil", "titre": "x"}, {"type": "partage", "titre": "x"}]
        for s in slides:
            if s["type"] in ("alibis", "sismo"):
                s["titre"] = "x"
        monter.remplir(slides, stats_d_essai())
        self.assertEqual(monter.verifier({"titre": "x", "slides": slides}), [])
        self.assertIn("16", slides[-1]["tweet"])

    def test_un_champ_ecrit_a_la_main_est_garde(self):
        s = {"type": "facture", "total": 12}
        monter.remplir([s], stats_d_essai())
        self.assertEqual(s["total"], 12)

    def test_carte_sans_donnees_a_retirer(self):
        # un seul agent : pas de course ; rien en stock : le message dit de retirer la carte
        st = stats_d_essai()
        st["prompts"]["par_agent_par_mois"] = {"claude_code": {"2026-12": 80}}
        slides = [{"type": "course"}, {"type": "partage", "titre": "x"}]
        monter.remplir(slides, st)
        self.assertEqual(monter.verifier({"titre": "x", "slides": slides}), ["carte 1 (course) : rien dans stats.json pour cette carte, la retirer"])

    def test_trop_de_cartes(self):
        slides = [{"type": "chiffre", "valeur": 1, "unite": "x"}] * 15 + [{"type": "partage", "titre": "x", "chiffres": [[1, "x"]]}]
        self.assertTrue(any("16" in e for e in monter.verifier({"titre": "x", "slides": slides})))

    def test_la_reponse_du_quiz_est_un_des_choix(self):
        slides = [{"type": "quiz", "question": "?", "choix": [1, 2], "reponse": 3}, {"type": "partage", "titre": "x", "chiffres": [[1, "x"]]}]
        self.assertTrue(any("quiz" in e for e in monter.verifier({"titre": "x", "slides": slides})))


class Classement(unittest.TestCase):
    def test_les_autres_agents_comptent(self):
        s = {"periode": {}, "transcripts": {"jetons": {"total": 900}, "cout_au_tarif_api_usd": 4, "couvre_du": "2026-11-01", "couvre_au": "2026-12-09"},
             "codex_sessions": {"jetons": {"total": 100}, "jetons_par_mois": {"2026-09": 100}, "cout_au_tarif_api_usd": 1},
             "autres_agents": {"gemini_cli": {"jetons": {"total": 500}, "jetons_par_mois": {"2026-04": 500}, "cout_au_tarif_api_usd": 0}, "opencode": None}}
        self.assertEqual(classement.score(s), {"tokens": 1500, "costUsd": 5, "months": 4, "agent": "mixed", "lang": "fr"})


if __name__ == "__main__":
    unittest.main()
