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
