"""Tests of the token and cost counting in collecter.py (the French source; collect.py is a copy).

Run: python3 -m unittest discover tests

If you fix a counting bug, add the case that exposed it here first: a test that fails before
your change and passes after it is the fastest way to get a pull request merged.
"""
import importlib.util
import json
import os
import tempfile
import unittest

ICI = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("collecter", os.path.join(ICI, "..", "mon-annee-avec-claude", "scripts", "collecter.py"))
collecter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(collecter)

PERIODE = ("2026-01-01T00:00:00", "2027-01-01T00:00:00")


def reponse(message_id, modele="claude-opus-5-5", ts="2026-03-02T10:00:00.000Z", usage=None, contenu=None):
    """One assistant line, as Claude Code writes it in ~/.claude/projects/**/*.jsonl."""
    return {"parentUuid": "x", "type": "assistant", "timestamp": ts,
            "message": {"id": message_id, "model": modele, "usage": usage or {}, "content": contenu or []}}


def transcript(lignes):
    f = tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False, encoding="utf-8")
    for l in lignes:
        f.write((l if isinstance(l, str) else json.dumps(l, separators=(",", ":"))) + "\n")
    f.close()
    return f.name


class Tarifs(unittest.TestCase):
    def test_modele_connu(self):
        self.assertEqual(collecter.tarif_claude("claude-opus-4-1-20250805"), ((15, 75, 1.5), True))

    def test_version_inconnue_prend_la_precedente(self):
        tarif, exact = collecter.tarif_claude("claude-fable-5-2")
        self.assertEqual(tarif, collecter.TARIFS_CLAUDE["fable-5-1"])
        self.assertFalse(exact)

    def test_pas_un_modele_claude(self):
        self.assertEqual(collecter.tarif_claude("gpt-5.6-luna"), (None, False))

    def test_formule_du_cout(self):
        # opus-4-1 : 15 $ en entrée, 75 $ en sortie, 1,5 $ en lecture du cache, par million
        jetons = {("claude-opus-4-1", "entree"): 1_000_000, ("claude-opus-4-1", "sortie"): 1_000_000,
                  ("claude-opus-4-1", "cache_lu"): 1_000_000, ("claude-opus-4-1", "cache5m"): 1_000_000,
                  ("claude-opus-4-1", "cache1h"): 1_000_000}
        usd, sans_tarif, voisins, _ = collecter.cout_claude(jetons)
        self.assertAlmostEqual(usd, 15 + 75 + 1.5 + 15 * 1.25 + 15 * 2)
        self.assertEqual((sans_tarif, voisins), (0, []))

    def test_jetons_sans_tarif_comptes_a_part(self):
        usd, sans_tarif, _, _ = collecter.cout_claude({("mystery-model", "sortie"): 500})
        self.assertEqual((usd, sans_tarif), (0, 500))


class Transcript(unittest.TestCase):
    def lire(self, lignes):
        chemin = transcript(lignes)
        self.addCleanup(os.remove, chemin)
        return collecter.analyser_fichier((chemin, *PERIODE))

    def test_une_reponse_ecrite_en_plusieurs_lignes_compte_une_fois(self):
        # Claude Code écrit une ligne par bloc de contenu, chacune avec le même usage : on ne garde que le dernier.
        u = {"input_tokens": 10, "output_tokens": 200, "cache_read_input_tokens": 5000}
        r = self.lire([reponse("msg_1", usage=u), reponse("msg_1", usage=u), reponse("msg_1", usage=u)])
        self.assertEqual(r["reponses"], 1)
        self.assertEqual(r["jetons"][("claude-opus-5-5", "sortie")], 200)
        self.assertEqual(r["jetons"][("claude-opus-5-5", "cache_lu")], 5000)

    def test_ecriture_du_cache_separee_en_5_min_et_1_h(self):
        u = {"cache_creation_input_tokens": 1000, "cache_creation": {"ephemeral_1h_input_tokens": 300}}
        r = self.lire([reponse("msg_1", usage=u)])
        self.assertEqual(r["jetons"][("claude-opus-5-5", "cache1h")], 300)
        self.assertEqual(r["jetons"][("claude-opus-5-5", "cache5m")], 700)

    def test_hors_periode_ignore(self):
        r = self.lire([reponse("msg_1", ts="2025-12-31T23:59:00.000Z", usage={"output_tokens": 99})])
        self.assertEqual(r["reponses"], 0)
        self.assertEqual(sum(r["jetons"].values()), 0)

    def test_commit_et_outils(self):
        contenu = [{"type": "tool_use", "name": "Bash", "input": {"command": "git commit -m 'x'"}},
                   {"type": "tool_use", "name": "mcp__github__create_pr", "input": {}}]
        r = self.lire([reponse("msg_1", contenu=contenu)])
        self.assertEqual(r["commits"], 1)
        self.assertEqual(r["outils"]["MCP github"], 1)

    def test_interruption(self):
        r = self.lire(['{"parentUuid":"x","type":"user","message":{"content":"[Request interrupted by user]"}}'])
        self.assertEqual(r["interruptions"], 1)


if __name__ == "__main__":
    unittest.main()
