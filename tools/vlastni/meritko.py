#!/usr/bin/env python3
"""Měřítko z autorových oprav: kolik míst, která autor v textu opravil, skill označí,
a kolik označených míst autor nechal být.

    python -X utf8 tools/vlastni/meritko.py <složka textu> [výstup.md …] [--udpipe model] [--podrobne]

Složka textu (mimo repozitář, texty jsou soukromé) má pred.txt, po.txt a opravy.json:
[{"usek": "doslovný úsek z pred.txt", "druh": "nejasný odkaz", "dosah": "ai" | "jina" | "mimo"}].
Dosah: ai = vzorec, který má skill hlásit; jina = vada čtivosti (tabulka Jiné vady);
mimo = obsah a vkus, do záchytu se nepočítá. Záchyt porovnává místo, ne důvod: skill mohl
totéž místo označit kvůli něčemu jinému. Bez výstupů skillu se měří samotný metriky.py.
"""
import argparse, json, os, re, statistics, sys

KOREN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(KOREN, "plugins", "unslop-cs", "skills", "unslop-cs", "scripts"))
import diff  # noqa: E402
import metriky  # noqa: E402

UVOZOVKY = str.maketrans({c: '"' for c in "„“”«»"})
MIN_ZNAKU = 8


def norma(s):
    """Text pro hledání se stejnou délkou jako předloha (pozice zůstávají platné)."""
    return re.sub(r"\s", " ", s.translate(UVOZOVKY)).lower()


def najdi(text, usek):
    """Rozsahy kusů úseku v textu; „…“ a „ / “ dělí úsek na kusy. Kus, který v textu není, se vynechá."""
    t, rozsahy = norma(text), []
    for kus in re.split(r"…|\.\.\.| / ", usek.replace("\\|", "|")):
        kus = re.sub(r" +", " ", norma(kus)).strip(' *`"')
        i = t.find(kus) if len(kus) >= MIN_ZNAKU else -1
        if i >= 0:
            rozsahy.append((i, i + len(kus)))
    return rozsahy


def nalezy_vystupu(md):
    """Řádky tabulek z výstupu skillu: (zdroj, P, původně). Zdroj je „ai“ (sloupec P), nebo „jina“."""
    vys, hlava = [], None
    for r in md.splitlines():
        if not r.lstrip().startswith("|"):
            hlava = None
            continue
        bunky = [b.strip() for b in re.split(r"(?<!\\)\|", r.strip())[1:-1]]
        if hlava is None:
            hlava = [b.lower() for b in bunky]
            continue
        if "původně" not in hlava or len(bunky) != len(hlava) or set("".join(bunky)) <= set("-: "):
            continue
        b = dict(zip(hlava, bunky))
        vys.append(("ai" if "p" in b else "jina", b.get("p", "–"), b["původně"]))
    # Velká změna: v tabulce je „viz pod tabulkou“, úsek je na řádku „před:“.
    bloky = re.findall(r"^\[\d+\][^\n]*?\b(P[012])\b[^\n]*\n+před: *(.+)$", md, re.M)
    return [v for v in vys if "pod tabulkou" not in v[2]] + [("ai", p, u) for p, u in bloky]


def prekryv(a, b):
    return any(x < d and c < y for x, y in a for c, d in b)


def zmer(pred, po, opravy, nalezy):
    """nalezy: [(zdroj, P, rozsahy, text)]. Vrátí záchyt oprav a osud označených míst."""
    zlate = []
    for o in opravy:
        r = najdi(pred, o["usek"])
        if not r:
            raise ValueError("úsek není v pred.txt: " + o["usek"])
        zlate.append((o, r))
    nove = {norma(v) for v, _, _ in diff._vety_s_pozici(po)}
    zmenene = [(a, b) for v, a, b in diff._vety_s_pozici(pred) if norma(v) not in nove]
    vys = {"zachyt": {}, "chycene": [], "minute": [], "osud": {}, "nechal": [], "nenalezeno": []}
    for o, r in zlate:
        ok = any(prekryv(r, n[2]) for n in nalezy)
        z = vys["zachyt"].setdefault(o["dosah"], [0, 0])
        z[0] += ok
        z[1] += 1
        vys["chycene" if ok else "minute"].append(o)
    for zdroj, p, r, text in nalezy:
        if not r:
            vys["nenalezeno"].append((zdroj, p, text))
            continue
        osud = ("oprava" if any(prekryv(r, z) for _, z in zlate)
                else "jiná změna věty" if prekryv(r, zmenene) else "autor nechal")
        s = vys["osud"].setdefault(zdroj, {"oprava": 0, "jiná změna věty": 0, "autor nechal": 0})
        s[osud] += 1
        if osud == "autor nechal":
            vys["nechal"].append((zdroj, p, text))
    return vys


def radek(nazev, v):
    z = v["zachyt"]
    casti = ["%s %d/%d" % (d, *z[d]) for d in ("ai", "jina") if d in z]
    for zdroj, o in sorted(v["osud"].items()):
        casti.append("označil %s %d (nechal %d)" % (zdroj, sum(o.values()), o["autor nechal"]))
    if v["nenalezeno"]:
        casti.append("nenalezené citace %d" % len(v["nenalezeno"]))
    return "%s: %s" % (nazev, " · ".join(casti))


def main(argv=None):
    metriky.utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("slozka")
    ap.add_argument("vystupy", nargs="*", help="výstupy skillu (.md); bez nich se měří metriky.py")
    ap.add_argument("--profil", default="blog")
    ap.add_argument("--udpipe", default=os.environ.get("UNSLOP_UDPIPE"))
    ap.add_argument("--podrobne", action="store_true", help="vypíše minuté opravy a co autor nechal")
    a = ap.parse_args(argv)

    def cti(jmeno):
        with open(jmeno, encoding="utf-8") as f:
            return f.read()
    pred, po = cti(os.path.join(a.slozka, "pred.txt")), cti(os.path.join(a.slozka, "po.txt"))
    opravy = json.loads(cti(os.path.join(a.slozka, "opravy.json")))
    behy = []
    if a.vystupy:
        for cesta in a.vystupy:
            n = [(z, p, najdi(pred, u), u) for z, p, u in nalezy_vystupu(cti(cesta))]
            behy.append(("/".join(os.path.normpath(cesta).split(os.sep)[-2:]), zmer(pred, po, opravy, n)))
    else:
        nal = metriky.analyzuj(pred, a.profil, a.udpipe)["nalezy"]
        for nazev, skup in (("metriky.py P0–P2", ("P0", "P1", "P2")), ("metriky.py i info", None)):
            n = [("ai", x["zavaznost"], [tuple(x["pozice"])], x["text"]) for x in nal
                 if skup is None or x["zavaznost"] in skup]
            behy.append((nazev, zmer(pred, po, opravy, n)))
    for nazev, v in behy:
        print(radek(nazev, v))
        if a.podrobne:
            for o in v["minute"]:
                if o["dosah"] != "mimo":
                    print("   minul [%s] %s: %s" % (o["dosah"], o["druh"], o["usek"][:90]))
            for z, p, t in v["nenalezeno"]:
                print("   citace není v textu [%s %s] %s" % (z, p, t[:90]))
            for z, p, t in v["nechal"]:
                print("   autor nechal [%s %s] %s" % (z, p, t[:90]))
    if len(a.vystupy) > 1:
        for d in ("ai", "jina"):
            h = [v["zachyt"][d][0] for _, v in behy if d in v["zachyt"]]
            if h:
                print("průměr %s: %.1f z %d" % (d, statistics.mean(h), behy[0][1]["zachyt"][d][1]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
