#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testy runneru evalů bez modelu a bez sítě: python -m unittest tests.test_runner"""
import os
import sys
import unittest

TADY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(TADY, "..", "tools", "evaly"))
import runner  # noqa: E402

PRIKAZ = 'cd "C:/tmp/x" && (python "C:/s/scripts/metriky.py" vstup.txt --profil blog 2>&1) | head -80'


class JedenBeh(unittest.TestCase):
    """Celý běh s náhradou za model: zadání, předané soubory a vyhodnocení."""

    def beh(self, cislo):
        import argparse
        from unittest import mock
        p = next(x for x in runner.nacti_pripady() if x.cislo == cislo)
        a = argparse.Namespace(bez_vstupu=False, opakovani=0, pauza=0, max_mimo=1)
        videno = {}

        def spust(zadani, a, vstup=None, nastroje=None, pred=None):
            videno.update(zadani=zadani, vstup=vstup, pred=pred)
            return {"text": "čisté\nSOUHRN: P0=0 P1=0 P2=0", "skill": True, "nastroje": [],
                    "model": "m", "cena": 0.0, "chyba": None, "prikazy": [], "zamitnuto": [],
                    "tokeny": None, "cteni": []}

        def hodnotitel(pripad, text, radky, a):
            return ({r.id: {"splneno": True, "duvod": ""} for r in radky}, [], 0.0, None, None)
        with mock.patch.object(runner, "spust_skill", spust), \
                mock.patch.object(runner, "spust_hodnotitele", hodnotitel):
            return runner.jeden_beh(p, 1, a), videno

    def test_bezny_pripad(self):
        z, v = self.beh(6)
        self.assertTrue(z["proslo"], z["chyby"])
        self.assertFalse(v["pred"])

    def test_rucni_uprava_dostane_starou_verzi(self):
        z, v = self.beh(69)
        self.assertTrue(z["proslo"], z["chyby"])
        self.assertIn("Nájem sice stojí jen 200 korun ročně, čekací listina", v["pred"])
        self.assertIn("<pred>", v["zadani"])
        self.assertNotIn("<pred>", v["vstup"])


class SkriptVBehu(unittest.TestCase):
    def test_nezkusil(self):
        self.assertIsNone(runner.skript_v_behu({"prikazy": [], "zamitnuto": []}))
        self.assertIsNone(runner.skript_v_behu({"prikazy": ["python -c 'print(1)'"], "zamitnuto": []}))
        self.assertIsNone(runner.skript_v_behu({}))

    def test_zamitnut(self):
        z = {"prikazy": [PRIKAZ], "zamitnuto": [{"nastroj": "Bash", "vstup": PRIKAZ[:300], "chyba": "denied"}]}
        self.assertIs(runner.skript_v_behu(z), False)

    def test_prosel(self):
        self.assertIs(runner.skript_v_behu({"prikazy": [PRIKAZ], "zamitnuto": []}), True)

    def test_druhy_pokus_prosel(self):
        z = {"prikazy": [PRIKAZ, "python C:/s/scripts/metriky.py vstup.txt"],
             "zamitnuto": [{"nastroj": "Bash", "vstup": PRIKAZ[:300], "chyba": "denied"}]}
        self.assertIs(runner.skript_v_behu(z), True)

    def test_zamitnuty_zapis_se_nepocita(self):
        z = {"prikazy": ["python C:/s/scripts/diff.py pred.txt po.txt"],
             "zamitnuto": [{"nastroj": "Write", "vstup": "po.txt", "chyba": "denied"}]}
        self.assertIs(runner.skript_v_behu(z), True)



class Prostredi(unittest.TestCase):
    """Zadání a seznam nástrojů, se kterými skript skillu projde oprávněními CLI."""

    def test_nastroje_pokryvaji_cd_a_head(self):
        for n in ("Bash(python *)", "Bash(cd *)", "Bash(head *)"):
            self.assertIn(n, runner.NASTROJE_SKILLU)

    def test_popis_prostredi(self):
        self.assertIn("bez závorek", runner.PROSTREDI)
        self.assertTrue(runner.PROSTREDI.endswith("\n"))
        self.assertNotIn("{", runner.PROSTREDI)  # prochází přes str.format v zadání


if __name__ == "__main__":
    unittest.main()
