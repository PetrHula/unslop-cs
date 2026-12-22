#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Slovní diff po větách a kontrola tiché ztráty pro přepis českého textu.

    python3 diff.py pred.txt po.txt [--format md|json|oboje] [--metriky] [--nalezy]
                    [--profil blog] [--udpipe cesta] [--prisne]

Jen standardní knihovna. Nezávisí na locale ani na gitu. Věty, maskování kódu a citací,
kmeny pro skloňovaná jména a seznamy slov bere z metriky.py ve stejné složce.

Výstup md: slovní diff (jen změněné věty, značky [-smazáno-] a {+přidáno+}), oddíl
Tichá ztráta a s --metriky řádek metrik před → po. Výstup json: zmeny, ztraty, metriky.
Návratový kód je 0; s --prisne 1, když ztraty nejsou prázdné, přepis zanesl příklonku
nebo (s --nalezy) přibyl nález P0 či P1.

S --nalezy oddíl Nálezy v upravených větách vypíše nálezy metriky.py, které leží ve
změněných nebo nových větách a v odpovídajícím úseku zdroje neměly dvojče (stejná metrika,
kategorie a text, u titulků stačí metrika a kategorie). Slouží ke kontrole ruční
úpravy: co úprava zdědila, nehlásí. json má klíč nalezy (bez přepínače null).

Kontrola ztráty porovnává počty výskytů ve zdroji a v nové verzi: čísla (přesná shoda),
vlastní jména (shoda kmene, bez modelu jen přibližně), částice a jištění ze seznamů
metriky.py a markery síly tvrzení (příčina, míra, absolutnost; jen info). Co leží v kódu,
citacích „>“ a URL, se nepočítá. Slova, která v nové verzi přibyla a porušují český
pravopis (ťe, kě, ůl na začátku, žy), hlásí oddíl Pravopis přepisu jako P0; slovník
nemá, takže pravopisně možný neexistující tvar nepozná.

S modelem UDPipe (--udpipe nebo UNSLOP_UDPIPE) hlásí oddíl Příklonka po přepisu příklonku,
kterou přepis ve vedlejší větě nechal za podmětem („že obec se může“). Kontroluje jen
změněné věty a jen výskyt, který ve zdrojové větě nebyl; json má klíč priklonky (bez
modelu null). Info „přesunutý údaj“ hlásí číslo nebo datum, které ve změněné větě
zůstalo, ale změnilo sousedy na obou stranách (json: presuny). Info „rozdělená věta“ hlásí
novou větu, která po rozdělení začíná spojkou nebo zájmenem, a párovou spojku bez protějšku
(json: rozdelene); info „zobecnění“ obecné slovo místo konkrétního (json: zobecneni).
"""
import argparse
import difflib
import json
import os
import re
import sys
from collections import Counter

TADY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TADY)
import metriky  # noqa: E402

SLOVO = re.compile(r"\w+(?:[.,]\d+)*|\S|\s+")
CISLO = re.compile(r"\d")
NAHRAZKA = {" ": " "}

# Markery síly tvrzení (příčina, míra, absolutnost). Jen info: ztráta tu může být záměrná.
SILA = {"způsobuje", "způsobil", "způsobují", "protože", "kvůli", "třikrát", "dvakrát",
        "čtyřikrát", "vždy", "nikdy", "nesmí", "musí", "každý", "žádný", "všichni", "výhradně",
        "pouze", "jedině"}
CASTICE_JISTENI = (set(metriky.CASTICE) | set(metriky.MODALNI) | set(metriky.OSLABUJICI))


def _maskuj(text, vse=False):
    masked, _ = metriky.maskuj(text, vse)
    return masked


def deleni_na_vety(text):
    """Věty z textu bez kódu a citací; masku nahradí prázdným místem, takže věty jsou čisté."""
    masked = _maskuj(text)
    vety = []
    for a, b in metriky.deleni_vet_pravidla(masked, 0, len(masked)):
        v = re.sub(r"[ \t\r\n]+", " ", masked[a:b]).strip()
        if v:
            vety.append(v)
    return vety


def _spoj(tokeny):
    return "".join(tokeny)


def _zmeny(x, y):
    """Opkódy difflib; mezera mezi dvěma změnami patří ke změně, sousední změny se slučují."""
    ops = difflib.SequenceMatcher(None, x, y, autojunk=False).get_opcodes()
    for n, (o, k1, k2, l1, l2) in enumerate(ops):
        if 0 < n < len(ops) - 1 and o == "equal" and _spoj(x[k1:k2]).isspace():
            ops[n] = ("replace", k1, k2, l1, l2)
    sloucene = []
    for o, k1, k2, l1, l2 in ops:
        if sloucene and o != "equal" and sloucene[-1][0] != "equal":
            sloucene[-1] = ("replace", sloucene[-1][1], k2, sloucene[-1][3], l2)
        else:
            sloucene.append((o, k1, k2, l1, l2))
    return sloucene


def slovni_diff(pred, po):
    """Vrátí seznam změn: {veta_pred, veta_po, diff, useky:[{pred, po}]}."""
    a, b = deleni_na_vety(pred), deleni_na_vety(po)
    vysledek = []
    for o, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if o == "equal":
            continue
        if i2 - i1 == j2 - j1:  # stejný počet vět: změnu přiřaď každé větě zvlášť
            dvojice = [(a[i1 + k], b[j1 + k]) for k in range(i2 - i1)]
        else:
            dvojice = [("\n".join(a[i1:i2]), "\n".join(b[j1:j2]))]
        for vp, vn in dvojice:
            vysledek.append(_diff_vety(vp, vn))
    return vysledek


def _diff_vety(vp, vn):
    x, y = SLOVO.findall(vp), SLOVO.findall(vn)
    radek, useky = [], []
    for o2, k1, k2, l1, l2 in _zmeny(x, y):
        if o2 == "equal":
            radek.append(_spoj(x[k1:k2]))
            continue
        smaz, pridej = _spoj(x[k1:k2]), _spoj(y[l1:l2])
        if smaz:
            radek.append("[-" + smaz + "-]")
        if pridej:
            radek.append("{+" + pridej + "+}")
        useky.append({"pred": smaz, "po": pridej})
    return {"veta_pred": vp, "veta_po": vn, "diff": "".join(radek), "useky": useky}


def _tokeny(text):
    """Slova a čísla z textu bez kódu a citací; vrací (token, je_na_zacatku_vety)."""
    masked = _maskuj(text)
    out = []
    for a, b in metriky.deleni_vet_pravidla(masked, 0, len(masked)):
        prvni = True
        for m in re.finditer(r"\w+(?:[.,]\d+)*", masked[a:b]):
            out.append((m.group(0), prvni))
            prvni = False
    return out


def _je_jmeno(tok, zacatek):
    return (not zacatek and tok[:1].isupper() and not tok.isupper()
            and not CISLO.search(tok) and len(tok) > 1)


def _shoda_jmena(a, b):
    """Shoda kmene z metriky.py, rozšířená o střídání koncovky (Praha/Praze, Brno/Brně):
    společný začátek aspoň ze tří znaků a rozdíl nejvýš dva znaky na konci."""
    if metriky.shoda_kmenu(a, b):
        return True
    cp = 0
    for x, y in zip(a, b):
        if x != y:
            break
        cp += 1
    n = min(len(a), len(b))
    return cp >= 3 and cp >= n - 2 and abs(len(a) - len(b)) <= 2


def _chybi_podle_kmene(zdroj, nova):
    """Jména ze zdroje, ke kterým v nové verzi nezbývá jméno se shodným kmenem."""
    volna = [metriky.kmen(t) for t in nova]
    chybi = []
    for t in zdroj:
        k = metriky.kmen(t)
        for i, n in enumerate(volna):
            if _shoda_jmena(k, n):
                del volna[i]
                break
        else:
            chybi.append(t)
    return chybi


def _ubylo(zdroj, nova, filtr):
    a = Counter(t for t in zdroj if filtr(t))
    b = Counter(t for t in nova if filtr(t))
    return sorted((a - b).elements())


# Pravopisná pravidla, která česká slova neporušují: ď/ť/ň před e, i, í (píše se dě, ti,
# ni), ě po jiné souhlásce než b, p, v, f, m, d, t, n, ů na začátku slova a y po ž, š, č,
# ř, j. Model při přepisu občas zanese neexistující tvar („maťeřštinou“).
PRAVOPIS = re.compile(r"[ďťň][eéií]|(?<![bpvfmdtnBPVFMDTN])ě|^ů|[žščřj]y", re.I)


def _pravopis(zdroj, nova):
    """Slova, která přibyla v nové verzi a porušují pravopis. Velké písmeno uvnitř věty
    (jméno, zkratka) se přeskakuje, cizí jména pravidla neznají; na začátku věty se slovo
    kontroluje."""
    znama = {t.lower() for t, _ in zdroj}
    vys = []
    for t, zacatek in nova:
        lo = t.lower()
        if lo in znama or (t[:1].isupper() and not zacatek) or t.isupper() or \
                CISLO.search(t) or lo in vys:
            continue
        if PRAVOPIS.search(lo):
            vys.append(lo)
    return vys


# Příklonky ve vedlejší větě. Spojka stojí na prvním místě, příklonka patří hned za ni
# („že se obec může“). Přepis ji při dělení věty nebo převodu dvojtečky na „že“ nechá
# za podmětem („že obec se může“). Lidé to píšou taky (dev sada benchmarku 4,1 na 1 000
# vět, AI 4–10), proto se hlásí jen výskyt, který ve zdrojové větě nebyl.
PRIKLONKY_ZAJMENA = {"mi", "ti", "mu", "ho"}
SPOJKY_S_PRIKLONKOU = {"aby", "kdyby"}  # příklonku nesou samy (a-by, kdy-by)


def _je_priklonka(t):
    if t.low in ("se", "si"):
        return t.deprel.startswith("expl")
    if t.low in metriky.POMOCNE_PRIKLONKY:
        return t.deprel.startswith("aux")
    return t.low in PRIKLONKY_ZAJMENA and t.upos == "PRON" and \
        t.deprel in ("obj", "iobj", "obl")


def _priklonky_ve_vete(v):
    """Příklonky, které ve vedlejší větě stojí za podmětem nebo předmětem místo hned za
    spojkou. Vrací (klíč, úsek) pro každý výskyt; klíč porovnává zdroj s novou verzí."""
    out = []
    for t in v:
        if not _je_priklonka(t) or not t.head or t.head > len(v):
            continue
        sloveso = v[t.head - 1]
        kandidati = [sloveso]
        if sloveso.deprel == "xcomp" and sloveso.head and sloveso.head <= len(v):
            kandidati.append(v[sloveso.head - 1])
        spojka = None
        for k in kandidati:
            spojka = next((x for x in v if x.head == k.idx + 1 and x.deprel == "mark"
                           and x.upos == "SCONJ" and x.idx < t.idx), None)
            if spojka:
                break
        if not spojka or spojka.low in SPOJKY_S_PRIKLONKOU or t.idx == spojka.idx + 1:
            continue
        mezi = v[spojka.idx + 1:t.idx]
        if any(x.upos in ("PUNCT", "VERB", "AUX", "SCONJ") for x in mezi):
            continue  # vložená věta nebo jiná klauze
        if all(_je_priklonka(x) or x.low in ("se", "si") or x.upos == "ADV" for x in mezi):
            continue  # shluk příklonek nebo „protože už se“
        if not any(x.deprel.startswith("nsubj") or (x.deprel == "obj" and x.upos == "NOUN")
                   for x in mezi):
            continue
        klic = (spojka.low, tuple(x.low for x in mezi), t.low)
        usek = " ".join(x.form for x in v[spojka.idx:t.idx + 1])
        out.append((klic, usek))
    return out


def priklonky_prepisu(zmeny, udpipe):
    """Příklonky za podmětem ve vedlejší větě, které přibyly v přepisu. Kontroluje jen
    změněné věty a hlásí výskyt, který ve zdrojové větě nebyl. Bez modelu vrací None."""
    model = metriky.nacti_udpipe(udpipe) if isinstance(udpipe, str) else udpipe
    if not model:
        return None
    vys = []
    for z in zmeny:
        def nalezy(text):
            vety = model.zpracuj(text.replace("\n", " ")) if text.strip() else []
            return [n for v in vety for n in _priklonky_ve_vete(v)]
        zdroj = Counter(k for k, _ in nalezy(z["veta_pred"]))
        for klic, usek in nalezy(z["veta_po"]):
            if zdroj[klic]:
                zdroj[klic] -= 1
                continue
            vys.append({"usek": usek, "veta": z["veta_po"]})
    return vys


# Přesunutý údaj. Přesun čísla nebo data ve větě může změnit, k čemu patří: „trénuje AI
# na příspěvcích od roku 2007“ (příspěvky od roku 2007) → „trénuje od roku 2007 AI na
# příspěvcích“ (trénuje od roku 2007). Čísla zůstanou, tichá ztráta nic nehlásí.
# Na přepisech dev sady benchmarku (555 změněných vět) se ozval jednou, proto jen info.
UDAJ_PRED = {"od", "do", "v", "ve", "za", "po", "před", "na", "o", "k", "ke", "s", "se",
             "z", "ze", "u", "kolem", "přes", "asi", "zhruba", "až", "roku", "roce"}
UDAJ_ZA = {"%", "procent", "let", "lety", "roků", "lidí", "korun", "kč", "eur", "dolarů"}


def _udaje(veta):
    """Údaje ve větě: číslo s předložkou a jednotkou („od roku 2007“, „asi 30 %“) a jeho
    sousedé vlevo a vpravo."""
    t = SLOVO_UDAJ.findall(veta)
    out = {}
    for i, x in enumerate(t):
        if not CISLO.search(x):
            continue
        j = i
        while j > 0 and t[j - 1].lower() in UDAJ_PRED:
            j -= 1
        k = i + 1
        while k < len(t) and t[k].lower() in UDAJ_ZA:
            k += 1
        udaj = " ".join(t[j:k]).lower()
        okoli = (t[j - 1].lower() if j > 0 else "", t[k].lower() if k < len(t) else "")
        out.setdefault(udaj, []).append(okoli)
    return out


SLOVO_UDAJ = re.compile(r"\w+(?:[.,]\d+)*|%")


def presunute_udaje(zmeny):
    """Údaj, který ve změněné větě zůstal, ale změnil sousedy na obou stranách."""
    vys = []
    for z in zmeny:
        a, b = _udaje(z["veta_pred"]), _udaje(z["veta_po"])
        for udaj, okoli in a.items():
            if len(okoli) != 1 or len(b.get(udaj, [])) != 1:
                continue
            (l1, r1), (l2, r2) = okoli[0], b[udaj][0]
            if l1 != l2 and r1 != r2:
                vys.append({"udaj": udaj, "veta": z["veta_po"]})
    return vys


# Rozdělená věta. Když přepis rozdělí souvětí, může druhá část začínat spojkou nebo zájmenem,
# které ztratily oporu („Podmínky sice platí. Rodiče ale…“, „…pokutu. Té se nevyhnul.“). Jen info:
# věta začínající „Ale“ nebo „To“ je často v pořádku, rozhodne čtení.
SPOJKY_VISICI = {"ale", "avšak", "nýbrž", "protože", "neboť", "přičemž", "zatímco", "takže",
                 "aby", "který", "která", "které", "kterou", "kterého", "kterým"}
ZAJMENA_VISICI = {"ten", "ta", "ti", "té", "tu", "tím", "tomu", "ji", "jí", "jím", "jim", "ho",
                  "mu", "jej", "jeho", "její", "jejich", "ní", "něj", "něm", "nich", "nimi"}
PAROVE = (("sice", {"ale", "avšak", "jenže", "ovšem", "však"}), ("buď", {"nebo", "anebo"}),
          ("nejen", {"ale", "nýbrž"}))


def _vety_radku(s):
    return [v for v in s.split("\n") if v]


def _slova(s):
    return [w.lower() for w in re.findall(r"[^\W\d_]+", s)]


def rozdelene_vety(zmeny):
    """Věty, které vznikly rozdělením a začínají spojkou nebo zájmenem, nebo přišly
    o protějšek párové spojky. Vrací [{duvod, veta}]."""
    vys = []
    for z in zmeny:
        a, b = _vety_radku(z["veta_pred"]), _vety_radku(z["veta_po"])
        if len(b) <= len(a) or not a:
            continue
        zacatky = {(_slova(v) or [""])[0] for v in a}
        for i, v in enumerate(b):
            s = _slova(v)
            if not s:
                continue
            if i and s[0] not in zacatky and s[0] in SPOJKY_VISICI | ZAJMENA_VISICI:
                vys.append({"duvod": "začíná „%s“" % s[0], "veta": v})
            for prvni, druhe in PAROVE:
                if prvni in s and not druhe & set(s[s.index(prvni):]) and any(
                        prvni in w and druhe & set(w[w.index(prvni):]) for w in map(_slova, a)):
                    vys.append({"duvod": "„%s“ bez protějšku" % prvni, "veta": v})
    return vys


# Zobecnění: ve změněné větě přibylo obecné slovo a ubylo konkrétní („škola a knihovna“ →
# „instituce“). Čísla a jména hlídá tichá ztráta, tohle hlídá obyčejná podstatná jména.
OBECNA = ("instituc", "subjekt", "organizac", "aktivit", "záležitost", "prostředí", "zařízení",
          "problemati", "skutečnost", "okolnost", "faktor", "aspekt")


def zobecneni(zmeny):
    """[{obecne, ubylo, veta}]: ve stejném úseku diffu přibylo obecné slovo, které ve zdrojové
    větě nebylo, a ubylo slovo o pěti a více písmenech bez protějšku v nové větě."""
    vys = []
    for z in zmeny:
        pred = {metriky.kmen(w) for w in _slova(z["veta_pred"])}
        po = {metriky.kmen(w) for w in _slova(z["veta_po"])}
        for u in z["useky"]:
            nova = [w for w in _slova(u["po"]) if w.startswith(OBECNA)
                    and metriky.kmen(w) not in pred]
            ubylo = [w for w in _slova(u["pred"]) if len(w) >= 5 and metriky.kmen(w) not in po
                     and not w.startswith(OBECNA)]
            if nova and ubylo:
                vys.append({"obecne": nova[0], "ubylo": ubylo[:4], "veta": z["veta_po"]})
    return vys


# Nálezy v upravených větách (--nalezy). Kontrola ruční úpravy: metriky.py běží na celém
# textu (kvůli opakování a pozici v oddílu), ale hlásí se jen nález, který leží ve větě,
# jež ve zdroji není, a který v odpovídajícím úseku zdroje neměl dvojče. Úseky páruje
# difflib po větách jako slovni_diff. Dvojče je nález se stejnou metrikou, kategorií
# a textem; u titulků stačí stejná metrika a kategorie, protože nález nese celý titulek.
# Slop, který úprava zdědila, nehlásí; ten patří do běžné kontroly.
def _vety_s_pozici(text):
    masked = _maskuj(text)
    out = []
    for a, b in metriky.deleni_vet_pravidla(masked, 0, len(masked)):
        v = re.sub(r"[ \t\r\n]+", " ", masked[a:b]).strip()
        if v:
            out.append((v, a, b))
    return out


def _zmenene_bloky(pred, po):
    """Dvojice (rozsahy vět zdroje, rozsahy vět nové verze) pro každý změněný úsek.
    Věta, která beze změny stojí i ve druhé verzi (jen se přesunula), do úseku nepatří."""
    a, b = _vety_s_pozici(pred), _vety_s_pozici(po)
    va, vb = [v for v, _, _ in a], [v for v, _, _ in b]
    sa, sb = set(va), set(vb)
    bloky = []
    for o, i1, i2, j1, j2 in difflib.SequenceMatcher(None, va, vb, autojunk=False).get_opcodes():
        if o == "equal":
            continue
        up = [(x, y) for v, x, y in a[i1:i2] if v not in sb]
        un = [(x, y) for v, x, y in b[j1:j2] if v not in sa]
        if un:
            bloky.append((up, un))
    return bloky


def _v_usecich(n, useky):
    s, e = n["pozice"]
    return any(s < b and a < e for a, b in useky)


def _klice_nalezu(n):
    klice = [(n["metrika"], n["kategorie"], re.sub(r"\s+", " ", n["text"]).lower())]
    if n["metrika"] == "titulky":
        klice.append((n["metrika"], n["kategorie"], None))
    return klice


PORADI = {"P0": 0, "P1": 1, "P2": 2, "info": 3}


def nove_nalezy(pred, po, vp, vn):
    """Nálezy metriky.py z nové verze, které leží ve změněných větách a v odpovídajícím
    úseku zdroje nebyly. vp a vn jsou výsledky metriky.analyzuj pro zdroj a novou verzi."""
    vys = []
    for useky_pred, useky_po in _zmenene_bloky(pred, po):
        zdroj = Counter(k for n in vp["nalezy"] if _v_usecich(n, useky_pred)
                        for k in _klice_nalezu(n))
        for n in vn["nalezy"]:
            if not _v_usecich(n, useky_po):
                continue
            k = next((k for k in _klice_nalezu(n) if zdroj[k]), None)
            if k:
                zdroj[k] -= 1
                continue
            vys.append(n)
    return sorted(vys, key=lambda n: (PORADI.get(n["zavaznost"], 9), n["pozice"][0]))


def _vazne(nalezy):
    return [n for n in nalezy or [] if n["zavaznost"] in ("P0", "P1")]


def ztraty(pred, po, model=False):
    tp, tn = _tokeny(pred), _tokeny(po)
    slova_p, slova_n = [t.lower() for t, _ in tp], [t.lower() for t, _ in tn]
    jmena_p = [t for t, z in tp if _je_jmeno(t, z)]
    jmena_n = [t for t, z in tn if _je_jmeno(t, z)]
    return {
        "cisla": _ubylo([t for t, _ in tp], [t for t, _ in tn], CISLO.search),
        "jmena": _chybi_podle_kmene(jmena_p, jmena_n),
        "castice": _ubylo(slova_p, slova_n, lambda t: t in CASTICE_JISTENI),
        "zesilovace_sily": _ubylo(slova_p, slova_n, lambda t: t in SILA),
        "pravopis": _pravopis(tp, tn),
        "priblizne_jmena": not model,
    }


def _prazdne(z):
    return not any(z.get(k) for k in ("cisla", "jmena", "castice", "pravopis"))


def _radek_metrik(mp, mn):
    def hodnota(m, oddil, klic):
        return m["metriky"][oddil][klic]
    polozky = [("částice", "postoj", "modalni_na_1000_slov"),
               ("jištění", "postoj", "oslabujici_na_1000_slov"),
               ("otázky", "postoj", "otazniky_na_100_vet"),
               ("čísla", "konkretnost", "cisla_na_1000_slov"),
               ("jména", "konkretnost", "vlastni_jmena_na_1000_slov")]

    def fmt(x):
        return ("%g" % x).replace(".", ",")
    return "Metriky před → po: " + " · ".join(
        "%s %s → %s" % (n, fmt(hodnota(mp, o, k)), fmt(hodnota(mn, o, k)))
        for n, o, k in polozky)


def metriky_pred_po(pred, po, profil, udpipe, mp=None, mn=None):
    mp = mp or metriky.analyzuj(pred, profil, udpipe)
    mn = mn or metriky.analyzuj(po, profil, udpipe)
    return {"pred": {o: mp["metriky"][o] for o in ("postoj", "konkretnost")},
            "po": {o: mn["metriky"][o] for o in ("postoj", "konkretnost")},
            "radek": _radek_metrik(mp, mn)}


def _md_nalezy(nalezy):
    out = ["", "**Nálezy v upravených větách**", ""]
    if not nalezy:
        return out + ["Upravené věty nemají nový nález metriky.py."]
    for n in nalezy:
        txt = n["text"].replace("\n", " ")
        if len(txt) > 70:
            txt = txt[:67] + "…"
        pozn = " – %s" % n["poznamka"] if n.get("poznamka") else ""
        out.append("- %s ř. %d: [%s/%s] „%s“%s" % (n["zavaznost"], n["radek"], n["metrika"],
                                                  n["kategorie"], txt, pozn))
    return out


def md(zmeny, z, met, prikl=None, presuny=None, nalezy=None, rozdelene=None, obecne=None):
    out = []
    if zmeny:
        out += ["```text"]
        out += ["[%d] %s" % (i, s["diff"]) for i, s in enumerate(zmeny, 1)]
        out += ["```"]
    else:
        out += ["Beze změny."]
    if z.get("pravopis"):
        out += ["", "**Pravopis přepisu (P0)**", "",
                "Přepis zanesl slovo, které porušuje pravopis: %s. Oprav ho, nebo vrať tvar "
                "ze zdroje." % ", ".join(z["pravopis"])]
    if prikl:
        out += ["", "**Příklonka po přepisu**", "",
                "Přepis postavil příklonku ve vedlejší větě za podmět. Přesuň ji hned za "
                "spojku („že se obec může“), nebo vrať slovosled ze zdroje:"]
        out += ["- „%s“" % p["usek"] for p in prikl]
    if nalezy is not None:
        out += _md_nalezy(nalezy)
    out += ["", "**Tichá ztráta**", ""]
    if not any(z[k] for k in ("cisla", "jmena", "castice")):
        out += ["Nic nechybí: čísla, jména, částice ani jištění."]
    else:
        for klic, popis in (("cisla", "čísla"), ("jmena", "jména"),
                            ("castice", "částice a jištění")):
            if z[klic]:
                out += ["- %s: %s" % (popis, ", ".join(z[klic]))]
        if z["jmena"] and z["priblizne_jmena"]:
            out += ["- jména jsou bez modelu přibližná, ověř v diffu"]
    if z["zesilovace_sily"]:
        out += ["- info, síla tvrzení: ubylo %s (ověř, že změna není oslabení)"
                % ", ".join(z["zesilovace_sily"])]
    for p in presuny or []:
        out += ["- info, přesunutý údaj: „%s“ (ověř, že patří ke stejnému slovu jako ve "
                "zdroji)" % p["udaj"]]
    for r in rozdelene or []:
        out += ["- info, rozdělená věta %s: „%s“ (ověř, že spojka má protějšek a zájmeno "
                "ukazuje tam co dřív)" % (r["duvod"], r["veta"][:80])]
    for o in obecne or []:
        out += ["- info, zobecnění: přibylo „%s“ (ověř, že nenahradilo konkrétní věc ze zdroje)"
                % o["obecne"]]
    if met:
        out += ["", met["radek"]]
    return "\n".join(out) + "\n"


def main(argv=None):
    metriky.utf8_stdio()
    ap = argparse.ArgumentParser(description="Slovní diff po větách a tichá ztráta.")
    ap.add_argument("pred", help="zdrojový text")
    ap.add_argument("po", help="nová verze")
    ap.add_argument("--format", choices=["md", "json", "oboje"], default="md")
    ap.add_argument("--metriky", action="store_true", help="přidá metriky před → po")
    ap.add_argument("--profil", default="blog")
    ap.add_argument("--udpipe", default=os.environ.get("UNSLOP_UDPIPE"))
    ap.add_argument("--nalezy", action="store_true",
                    help="nálezy metriky.py, které přibyly ve změněných větách")
    ap.add_argument("--prisne", action="store_true",
                    help="návratový kód 1 při ztrátě, zanesené příklonce nebo novém P0/P1")
    a = ap.parse_args(argv)
    pred = open(a.pred, encoding="utf-8").read()
    po = open(a.po, encoding="utf-8").read()
    zmeny = slovni_diff(pred, po)
    z = ztraty(pred, po, bool(a.udpipe))
    mp = mn = None
    if a.metriky or a.nalezy:
        mp = metriky.analyzuj(pred, a.profil, a.udpipe)
        mn = metriky.analyzuj(po, a.profil, a.udpipe)
    met = metriky_pred_po(pred, po, a.profil, a.udpipe, mp, mn) if a.metriky else None
    nal = nove_nalezy(pred, po, mp, mn) if a.nalezy else None
    prikl = priklonky_prepisu(zmeny, a.udpipe)
    presuny = presunute_udaje(zmeny)
    rozdelene, obecne = rozdelene_vety(zmeny), zobecneni(zmeny)
    if a.format in ("md", "oboje"):
        sys.stdout.write(md(zmeny, z, met, prikl, presuny, nal, rozdelene, obecne))
    if a.format in ("json", "oboje"):
        print(json.dumps({"zmeny": zmeny, "ztraty": z, "priklonky": prikl,
                          "presuny": presuny, "rozdelene": rozdelene,
                          "zobecneni": obecne, "nalezy": nal, "metriky": met},
                         ensure_ascii=False, indent=2))
    return 1 if a.prisne and (not _prazdne(z) or prikl or _vazne(nal)) else 0


if __name__ == "__main__":
    sys.exit(main())
