import datetime
import json
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


class Confidentialite(unittest.TestCase):
    def test_agregats_et_citations(self):
        for chemin in Path(__file__).parent.parent.glob("*/scripts/collec*.py"):
            main = runpy.run_path(str(chemin))["main"]
            lignes = [(datetime.datetime(2026, 1, 2), texte, "/tmp/ClientFictif", "s", 0, "claude_code")
                      for texte in ["oui", "CLIENTFICTIF URGENT !!", "ClientFictif test@example.invalid", "/ClientFictif"]]
            with tempfile.TemporaryDirectory() as tmp, patch.dict(main.__globals__, {
                "tous_les_prompts": lambda *_: lignes, "lire_codex": lambda *_: None,
                "lire_cache_stats": lambda *_: None,
            }):
                stats, prive = Path(tmp, "stats.json"), Path(tmp, "prive.json")
                args = ["collect", "--fast", "--out", str(stats)]
                with patch("sys.argv", args):
                    main()
                self.assertFalse(prive.exists())
                with patch("sys.argv", args + ["--quotes", str(prive)]):
                    main()
                self.assertEqual(json.loads(prive.read_text()), [["oui", 1]])
                self.assertEqual(prive.stat().st_mode & 0o777, 0o600)
                self.assertNotRegex(stats.read_text(), "oui|ClientFictif|CLIENTFICTIF|example.invalid")


if __name__ == "__main__":
    unittest.main()
