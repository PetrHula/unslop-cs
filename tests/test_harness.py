#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testy harnessu benchmarku bez modelu, sítě a soukromých dat (spoustec.py, adaptery.py,
benchmark.py): python -m unittest tests.test_harness"""
import os
import sys
import tempfile
import unittest

TADY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(TADY, "..", "tools", "benchmark"))
import adaptery  # noqa: E402
import benchmark  # noqa: E402
import spoustec  # noqa: E402

CFG = {"behy": {"model_skillu": "m", "model_extraktoru": "e"}}


class PovoleneNastroje(unittest.TestCase):
    """Skrytí nepovolených nástrojů (--tools) a záznam zamítnutých příkazů."""

    def test_zakladni_nastroje(self):
        self.assertEqual(spoustec.zakladni_nastroje(
            "Skill Read Write Edit Glob Grep Bash(python3 *) Bash(python *) Bash(cd *) Bash(cp *)"),
            ["Skill", "Read", "Write", "Edit", "Glob", "Grep", "Bash"])

    def test_zkrat_vstup_heredoc_bez_textu(self):
        v = spoustec.zkrat_vstup({"command": "cd x && cat > po.txt <<'EOF'\nTajný text korpusu.\nEOF\npython d.py"})
        self.assertNotIn("Tajný", v)
        self.assertIn("python d.py", v)

    def test_zkrat_vstup_delky(self):
        self.assertEqual(len(spoustec.zkrat_vstup({"command": "x" * 1000})), 400)
        self.assertEqual(len(spoustec.zkrat_vstup({"file_path": "x" * 1000})), 160)
        self.assertIsNone(spoustec.zkrat_vstup(None))

    def test_jen_povolene_z_konfigurace(self):
        spec = {"nazev": "s", "plugin_dir": "plugins/unslop-cs", "nastroje": "Read"}
        self.assertFalse(adaptery.Obecny(spec).jen_povolene)
        self.assertTrue(adaptery.Obecny(dict(spec, jen_povolene=True)).jen_povolene)


class Prevzeti(unittest.TestCase):
    """Otisk zadání: běhy bez `jen_povolene` musí jít dál převzít, se skrytými nástroji ne."""

    def setUp(self):
        benchmark._OTISKY.clear()

    def tearDown(self):
        benchmark._OTISKY.clear()

    def test_zadani_sha(self):
        spec = {"nazev": "s", "plugin_dir": "plugins/unslop-cs", "nastroje": "Read"}
        a = adaptery.Obecny(spec)
        b = adaptery.Obecny(dict(spec, jen_povolene=True))
        t = {"text": "Text."}
        stary = benchmark.sha_textu(a.zadani("Text."), a.nastroje, a.vstup_v_souboru, bool(a.plugin_dir))
        self.assertEqual(benchmark.puvod(a, t, CFG)["zadani_sha"], stary)
        self.assertNotEqual(benchmark.puvod(b, t, CFG)["zadani_sha"], stary)


class Otisk(unittest.TestCase):
    def test_vynecha_pycache_i_vnoreny(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "scripts"))
            with open(os.path.join(d, "SKILL.md"), "w", encoding="utf-8") as f:
                f.write("skill")
            with open(os.path.join(d, "scripts", "m.py"), "w", encoding="utf-8") as f:
                f.write("x = 1")
            pred = adaptery.otisk_adresare(d)
            for cesta in (("scripts", "__pycache__"), ("evals",), (".git", "objects")):
                os.makedirs(os.path.join(d, *cesta))
                with open(os.path.join(d, *cesta, "soubor"), "w", encoding="utf-8") as f:
                    f.write("šum")
            self.assertEqual(adaptery.otisk_adresare(d), pred)
            with open(os.path.join(d, "scripts", "m.py"), "w", encoding="utf-8") as f:
                f.write("x = 2")
            self.assertNotEqual(adaptery.otisk_adresare(d), pred)


if __name__ == "__main__":
    unittest.main()
