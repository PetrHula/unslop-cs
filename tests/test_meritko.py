import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "vlastni"))
import meritko as m  # noqa: E402

PRED = "Kočka spala na okně celé dopoledne. Pes, který ji hlídal, taky usnul. Zahrada zůstala prázdná.\n"
PO = "Kočka spala na okně celé dopoledne. Pes hlídal kočku a taky usnul. Zahrada zůstala prázdná.\n"
OPRAVY = [{"usek": "který ji hlídal", "druh": "odkaz", "dosah": "jina"},
          {"usek": "taky usnul", "druh": "vkus", "dosah": "mimo"}]
MD = """| # | kde | P | původně | návrh | proč |
|---|---|---|---|---|---|
| 1 | ¶1.3 | P1 | Zahrada zůstala prázdná. | (smazat) | pointa |

| kde | původně | návrh | co |
|---|---|---|---|
| ¶1.2 | …který ji hlídal… | … | nejasný odkaz |

[2] ¶1 · P2 · rytmus · proč
před: Kočka spala na okně
po: x
"""


class Meritko(unittest.TestCase):
    def test_tabulky(self):
        self.assertEqual([(z, p) for z, p, _ in m.nalezy_vystupu(MD)],
                         [("ai", "P1"), ("jina", "–"), ("ai", "P2")])

    def test_vypustka_a_uvozovky(self):
        self.assertEqual(len(m.najdi('Řekl „dobrý den“ a potom odešel domů.', '"dobrý den"… odešel domů')), 2)

    def test_dve_mista_v_jedne_bunce(self):
        self.assertEqual(len(m.najdi(PRED, "Kočka spala na okně / Zahrada zůstala prázdná.")), 2)

    def test_zachyt_a_osud(self):
        n = [(z, p, m.najdi(PRED, u), u) for z, p, u in m.nalezy_vystupu(MD)]
        v = m.zmer(PRED, PO, OPRAVY, n)
        self.assertEqual(v["zachyt"], {"jina": [1, 1], "mimo": [0, 1]})
        self.assertEqual(v["osud"]["jina"]["oprava"], 1)
        self.assertEqual(v["osud"]["ai"]["autor nechal"], 2)

    def test_chybny_usek_v_opravach(self):
        with self.assertRaises(ValueError):
            m.zmer(PRED, PO, [{"usek": "tohle tam není", "druh": "", "dosah": "ai"}], [])


if __name__ == "__main__":
    unittest.main()
