#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testy pro diff.py: python3 tests/test_diff.py"""
import os
import sys
import unittest

TADY = os.path.dirname(os.path.abspath(__file__))
SKRIPTY = os.path.join(TADY, "..", "plugins", "unslop-cs", "skills", "unslop-cs", "scripts")
sys.path.insert(0, SKRIPTY)
import diff  # noqa: E402

NB = " "


def d(pred, po):
    return diff.slovni_diff(pred, po)


class SlovniDiff(unittest.TestCase):
    def test_beze_zmeny(self):
        self.assertEqual(d("Praha je velká.", "Praha je velká."), [])

    def test_interpunkce_a_uvozovky_zustanou_v_kontextu(self):
        z = d("Projekt „Nový most“ je hotový.", "Projekt „Most“ je hotový.")
        self.assertEqual(z[0]["diff"], "Projekt „[-Nový most-]{+Most+}“ je hotový.")

    def test_desetinne_cislo_jako_celek(self):
        z = d("Podíl byl 1,3" + NB + "%.", "Podíl byl 1,5" + NB + "%.")
        self.assertEqual(z[0]["diff"], "Podíl byl [-1,3-]{+1,5+}" + NB + "%.")

    def test_nezlomitelna_mezera_zustane(self):
        z = d("V" + NB + "Praze žije 3 miliony.", "V" + NB + "Brně žije 3 miliony.")
        self.assertIn("V" + NB + "[-Praze-]{+Brně+}", z[0]["diff"])

    def test_pomlcka_se_nemeni(self):
        z = d("Byl to rok 2019 – a pak 2020.", "Byl to rok 2021 – a pak 2020.")
        self.assertIn(" – a pak", z[0]["diff"])

    def test_kazda_zmenena_veta_ma_vlastni_zaznam(self):
        z = d("Jedna věta. Druhá věta.", "Jiná věta. Třetí věta.")
        self.assertEqual(len(z), 2)

    def test_kod_se_neporovnava(self):
        z = d("Text.\n\n```\na = 1\n```\n", "Text.\n\n```\nb = 2\n```\n")
        self.assertEqual(z, [])

    def test_bez_locale_nezavisi(self):
        # Diff je čistý Python, v kódu není volání locale ani gitu.
        zdroj = open(os.path.join(SKRIPTY, "diff.py"), encoding="utf-8").read()
        self.assertNotIn("subprocess", zdroj)
        self.assertNotIn("setlocale", zdroj)


class Ztraty(unittest.TestCase):
    def test_pravopis_prepisu(self):
        z = diff.ztraty("Píšu mateřštinou.", "Píši maťeřštinou.")
        self.assertEqual(z["pravopis"], ["maťeřštinou"])

    def test_pravopis_na_zacatku_vety(self):
        z = diff.ztraty("Mateřština je krásná.", "Maťeřština je krásná.")
        self.assertEqual(z["pravopis"], ["maťeřština"])

    def test_pravopis_jen_nova_slova_a_bez_jmen(self):
        z = diff.ztraty("Děti jedou na Ťan-šan.", "Děti jedou na Ťan-šan a koně běží.")
        self.assertEqual(z["pravopis"], [])

    def test_ztrata_cisla(self):
        z = diff.ztraty("Ušetřili jsme 12 tisíc.", "Ušetřili jsme hodně.")
        self.assertEqual(z["cisla"], ["12"])

    def test_cislo_zustalo(self):
        z = diff.ztraty("Ušetřili jsme 12 tisíc.", "Šetří se 12 tisíc.")
        self.assertEqual(z["cisla"], [])

    def test_sklonovane_jmeno_se_nehlasi(self):
        z = diff.ztraty("Žijeme v Praze.", "Pracuji v Praha.")
        self.assertEqual(z["jmena"], [])

    def test_chybejici_jmeno(self):
        z = diff.ztraty("Jel do Brna.", "Jel do města.")
        self.assertEqual(z["jmena"], ["Brna"])

    def test_zacatek_vety_neni_jmeno(self):
        z = diff.ztraty("Dnes prší.", "Venku prší.")
        self.assertEqual(z["jmena"], [])

    def test_smazana_castice_a_jisteni(self):
        z = diff.ztraty("Je to asi pravda, přece.", "Je to pravda.")
        self.assertEqual(sorted(z["castice"]), ["asi", "přece"])

    def test_pocet_vyskytu(self):
        z = diff.ztraty("Asi ano, asi ne.", "Asi ano, ne.")
        self.assertEqual(z["castice"], ["asi"])

    def test_sila_tvrzeni_jen_info(self):
        z = diff.ztraty("To způsobuje růst.", "To ovlivňuje růst.")
        self.assertEqual(z["zesilovace_sily"], ["způsobuje"])
        self.assertTrue(diff._prazdne(z))

    def test_kod_a_citace_se_nepocitaji(self):
        zdroj = "Text.\n\n```\n42 Brno\n```\n\n> Citace 7 Ostrava.\n"
        z = diff.ztraty(zdroj, "Text.\n")
        self.assertEqual((z["cisla"], z["jmena"]), ([], []))


class Rozhrani(unittest.TestCase):
    def _soubory(self, a, b):
        import tempfile
        self.tmp = tempfile.mkdtemp()
        pa, pb = os.path.join(self.tmp, "a.txt"), os.path.join(self.tmp, "b.txt")
        open(pa, "w", encoding="utf-8").write(a)
        open(pb, "w", encoding="utf-8").write(b)
        return pa, pb

    def test_prisne_vraci_1_pri_ztrate(self):
        pa, pb = self._soubory("Je to 12 %.", "Je to málo.")
        import io
        import contextlib
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(diff.main([pa, pb, "--prisne"]), 1)
            self.assertEqual(diff.main([pa, pb]), 0)

    def test_prisne_vraci_0_bez_ztraty(self):
        pa, pb = self._soubory("Je to 12 %.", "Činí to 12 %.")
        import io
        import contextlib
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(diff.main([pa, pb, "--prisne"]), 0)

    def test_json_a_metriky(self):
        import io
        import json
        import contextlib
        pa, pb = self._soubory("Praha je asi velká. Žije tu 3 lidé.", "Praha je velká.")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            diff.main([pa, pb, "--format", "json", "--metriky"])
        v = json.loads(buf.getvalue())
        self.assertEqual(set(v), {"zmeny", "ztraty", "priklonky", "presuny", "metriky"})
        self.assertIn("radek", v["metriky"])
        self.assertTrue(v["metriky"]["radek"].startswith("Metriky před → po:"))

    def test_md_bez_zmeny(self):
        pa, pb = self._soubory("Stejné.", "Stejné.")
        import io
        import contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            diff.main([pa, pb])
        self.assertIn("Beze změny.", buf.getvalue())



class PresunutyUdaj(unittest.TestCase):
    def test_udaj_zmenil_sousedy(self):
        v = diff.presunute_udaje(d("Ptal se, jestli firma prodává mléko od farmářů z kraje "
                                   "od roku 2015.",
                                   "Ptal se, jestli firma od roku 2015 prodává mléko od "
                                   "farmářů z kraje."))
        self.assertEqual([p["udaj"] for p in v], ["od roku 2015"])

    def test_udaj_na_miste(self):
        self.assertEqual(diff.presunute_udaje(d("Firma od roku 2015 prodává mléko.",
                                                "Firma od roku 2015 vyrábí mléko.")), [])

    def test_zmena_jen_na_jedne_strane(self):
        self.assertEqual(diff.presunute_udaje(d("Ve městě žije 3 000 lidí.",
                                                "V obci žije 3 000 lidí.")), [])

    def test_md_ukaze_info(self):
        zm = d("Prodává mléko z kraje od roku 2015.", "Od roku 2015 prodává mléko z kraje.")
        out = diff.md(zm, diff.ztraty("a", "a"), None, None, diff.presunute_udaje(zm))
        self.assertIn("přesunutý údaj", out)


class PriklonkyBezModelu(unittest.TestCase):
    def test_bez_modelu_neni_mereno(self):
        zmeny = d("Úřad varuje: staré zálohy firem se ztratí.",
                  "Úřad varuje, že staré zálohy firem se ztratí.")
        self.assertIsNone(diff.priklonky_prepisu(zmeny, None))


_MODEL = os.environ.get("UNSLOP_UDPIPE")


@unittest.skipUnless(_MODEL and os.path.exists(_MODEL), "model UDPipe není k dispozici "
                     "(nastav UNSLOP_UDPIPE)")
class PriklonkySModelem(unittest.TestCase):
    def p(self, pred, po):
        return diff.priklonky_prepisu(d(pred, po), _MODEL)

    def test_dvojtecka_na_ze_nechala_se_za_podmetem(self):
        v = self.p("Úřad varuje: staré zálohy firem se ztratí.",
                   "Úřad varuje, že staré zálohy firem se ztratí.")
        self.assertEqual(len(v), 1)
        self.assertTrue(v[0]["usek"].startswith("že"))

    def test_pomocna_priklonka_za_predmetem(self):
        v = self.p("Ukázal nám tabulku. Ten rozpočet jsme schválili.",
                   "Ukázal nám, že ten rozpočet jsme schválili.")
        self.assertEqual(len(v), 1)

    def test_spravne_za_spojkou(self):
        self.assertEqual(self.p("Úřad varuje: staré zálohy firem se ztratí.",
                                "Úřad varuje, že se staré zálohy firem ztratí."), [])

    def test_vyskyt_ze_zdroje_se_nehlasi(self):
        self.assertEqual(self.p("Myslím, že knihovna se může přestěhovat do centra.",
                                "Myslím, že knihovna se může přestěhovat na sídliště."), [])

    def test_nezmenena_veta_se_nekontroluje(self):
        self.assertEqual(self.p("Myslím, že knihovna se může přestěhovat. Je to blízko.",
                                "Myslím, že knihovna se může přestěhovat. Je to daleko."), [])

    def test_prislovce_pred_priklonkou_je_v_poradku(self):
        self.assertEqual(self.p("Odešel. Už se nevrátil.",
                                "Odešel, protože už se nevrátil."), [])

    def test_md_a_prisne(self):
        import io
        import contextlib
        import tempfile
        cesty = []
        for t in ("Úřad varuje: staré zálohy firem se ztratí.",
                  "Úřad varuje, že staré zálohy firem se ztratí."):
            f = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8")
            f.write(t)
            f.close()
            self.addCleanup(os.unlink, f.name)
            cesty.append(f.name)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(diff.main(cesty + ["--udpipe", _MODEL, "--prisne"]), 1)
        self.assertIn("Příklonka po přepisu", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
