#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
metriky.py – měřitelné kontroly AI slopu v českém textu (skill unslop-cs).

Skript počítá to, co jde spočítat: typografii, rytmus vět, nálezy ze seznamů
slov (`references/slova.md`), kontrastní obraty, trojice, přívěsky,
spojovací výrazy, osobu a částice a s modelem UDPipe i jmenný styl, pasivum
a skladbu. O autorství textu nic neříká a nenahrazuje úsudek: nález je
důvod se na místo podívat.

Použití:
    python3 metriky.py text.txt --profil blog
    python3 metriky.py text.txt --udpipe czech-pdt-ud-2.5-191206.udpipe --format json
    cat text.txt | python3 metriky.py - --profil email
    python3 metriky.py text.txt --vse    # i blokové citace „>“, tabulky a „…“ naplno

Bloky kódu (``` ~~~, odsazené, <pre>, <code>), inline kód, URL, e-maily a blokové
citace „>“ se neměří a nepočítají do slov, pomlček ani rytmu; nálezy v tabulkách
a uvnitř „…“ jsou jen info. Výstup hlásí vynechaný text v souhrn.vylouceno.

Bez modelu běží v omezeném režimu: dělení vět podle pravidel, seznamy slov
přes kmeny (výsledek je přibližný), bez nominalizace, pasiva a skladby.
Model UDPipe má licenci CC BY-NC-SA, do repozitáře nepatří; skript ho jen
načítá z cesty (přepínač --udpipe nebo proměnná UNSLOP_UDPIPE).

Jen standardní knihovna Pythonu 3.8+, bez sítě. S modelem navíc balíček
`ufal.udpipe` (pip install ufal.udpipe).
"""

import argparse
import json
import math
import os
import re
import statistics
import sys
from dataclasses import dataclass, field

VERZE = "0.4.0"

# ---------------------------------------------------------------------------
# Prahy. "puvod": SKILL = převzato ze SKILL.md / slova.md beze změny,
# NAVRH = nový práh skriptu, který SKILL.md neurčuje; kde není i KALIBRACE, je to
# odhad k ověření na AI-Koditexu proti lidským textům,
# KALIBRACE = odvozeno z lidských textů (UD Czech-CAC, FicTree, úseky po ~190
# slovech): práh leží zhruba u 95.–99. percentilu lidských úseků, takže omezuje
# falešné poplachy; citlivost na AI text neměří. Data a postup: references/zdroje.md
# (oddíl Kalibrace skriptu) a tools/kalibrace/kalibrace_ud.py.
# ---------------------------------------------------------------------------
PRAHY = {
    "pomlcky_na_300_slov": {"hodnota": 1, "puvod": "SKILL"},
    "pomlcky_socialni_v_textu": {"hodnota": 2, "puvod": "SKILL"},
    "vykricniky_na_1000_slov": {"hodnota": 1, "puvod": "SKILL (slova.md)"},
    "emoji_socialni": {"hodnota": 2, "puvod": "SKILL"},
    "hashtagy": {"hodnota": 5, "puvod": "SKILL (slova.md: pět a víc)"},
    "uroven2_v_odstavci": {"hodnota": 2, "puvod": "SKILL (slova.md)"},
    "uroven2_dlouhy_odstavec_slov": {"hodnota": 120, "puvod": "F5 + KALIBRACE"},
    "uroven2_v_dlouhem_odstavci": {"hodnota": 3, "puvod": "F5 + KALIBRACE (CAC: 12,6 % → 5,3 % "
                                   "úseků po 190 slovech)"},
    "uroven3_v_odstavci": {"hodnota": 4, "puvod": "NAVRH + KALIBRACE"},
    "rytmus_podobna_delka_slov": {"hodnota": 2, "puvod": "NAVRH"},
    "rytmus_podobna_delka_podil": {"hodnota": 0.15, "puvod": "NAVRH"},
    "rytmus_beh_p2": {"hodnota": 5, "puvod": "NAVRH + KALIBRACE"},
    "rytmus_cv_min": {"hodnota": 0.25, "puvod": "NAVRH + KALIBRACE"},
    "perex_jaccard": {"hodnota": 0.3, "puvod": "NAVRH 2026-11-29 (perex = ¶1); neměřeno, ověřit na konci"},
    "rytmus_cv_pestry": {"hodnota": 0.4, "puvod": "feedback 2026-11-26: 7× podobna-delka při cv 0,44 "
                                                  "byl jen šum; krátký běh se nad tímto cv nehlásí"},
    "rytmus_cv_min_vet": {"hodnota": 6, "puvod": "NAVRH"},
    "kratka_veta_slov": {"hodnota": 5, "puvod": "NAVRH"},
    "retez_kratkych_vet": {"hodnota": 3, "puvod": "SKILL"},
    "heslo_slov": {"hodnota": 3, "puvod": "NAVRH"},
    "heslovita_kadence_mist": {"hodnota": 3, "puvod": "SKILL"},
    "kontrast_na_text": {"hodnota": 1, "puvod": "SKILL"},
    "trojice_prid_jmen_na_text": {"hodnota": 1, "puvod": "SKILL"},
    "privesky_na_100_vet": {"hodnota": 6.0, "puvod": "NAVRH + KALIBRACE"},
    "konektory_na_100_vet": {"hodnota": 12.0, "puvod": "NAVRH + KALIBRACE"},
    "konektory_retez": {"hodnota": 3, "puvod": "SKILL (slova.md)"},
    "nicmene_rituál": {"hodnota": 2, "puvod": "NAVRH"},
    "jmenne_vety_podil_p1": {"hodnota": 0.5, "puvod": "SKILL (většina vět)"},
    "slovesna_subst_na_1000_slov": {"hodnota": 60.0, "puvod": "NAVRH + KALIBRACE"},
    "opisne_pasivum_p2": {"hodnota": 2, "puvod": "SKILL (jedno je slabé samo o sobě)"},
    "opisne_pasivum_podil_p2": {"hodnota": 0.2, "puvod": "NAVRH + KALIBRACE"},
    "zajmena_podmet_svuj_okno": {"hodnota": 4, "puvod": "NAVRH + KALIBRACE"},
    "ukazovaci_zacatky": {"hodnota": 3, "puvod": "NAVRH"},
    "ukazovaci_zacatky_podil": {"hodnota": 0.25, "puvod": "NAVRH"},
    "prechody_p1": {"hodnota": 2, "puvod": "F5 (kalibrace F3: jediný přechod v 4 % lidských úseků)"},
}


def prah(jmeno):
    return PRAHY[jmeno]["hodnota"]


# ---------------------------------------------------------------------------
# Lidská reference: psaný Koditex, 5,08 mil. slov, proti AI-Koditexu v2 (25 modelů,
# stejných 150 textů); zdroje v references/zdroje.md, výpočet v tools/koditex/README.md.
# Jen pro informativní metriky; AI v AI-Koditexu má u postoje a konkrétnosti
# zhruba polovinu, u soudržnosti víc. Přepis nemá hodnoty postoje a konkrétnosti
# snižovat (SKILL.md, pojistky).
# ---------------------------------------------------------------------------
REFERENCE = {
    "ktery_na_1000_slov": {"lide": 7.7, "ai": 11.8},
    "coz_na_100_vet": {"lide": 0.59, "ai": 1.16},
    "modalni_na_1000_slov": {"lide": 3.3, "ai": 1.3},
    "oslabujici_na_1000_slov": {"lide": 1.9, "ai": 1.0},
    "osoba2_zajmena_na_1000_slov": {"lide": 3.2, "ai": 1.6},
    "otazniky_na_100_vet": {"lide": 5.38, "ai": 2.65},
    "cisla_na_1000_slov": {"lide": 16.3, "ai": 8.8},
    "vlastni_jmena_na_1000_slov": {"lide": 42.4, "ai": 24.1},
    "tento_na_zacatku_podil_vet": {"lide": 0.007, "ai": 0.03},
}


# ---------------------------------------------------------------------------
# Profily registrů (tabulka v SKILL.md, oddíl Profily registrů)
# ---------------------------------------------------------------------------
PROFILY = {
    "socialni": dict(seznamy="prisne", pomlcky="socialni", spojovnik_nalez=False,
                     rytmus=False, kratke_vety=False, jmenny_styl=True, pasivum=True,
                     emoji=prah("emoji_socialni"), tech_vyjimky=False, uredni=True,
                     odhaleni=True, vykricniky=False, titulky_upoutavka="P2"),
    "blog": dict(seznamy="prisne", pomlcky="prisne", spojovnik_nalez=True,
                 rytmus=True, kratke_vety=True, jmenny_styl=True, pasivum=True,
                 emoji=0, tech_vyjimky=False, uredni=True, odhaleni=True,
                 vykricniky=True, titulky_upoutavka="info"),
    "email": dict(seznamy="p0p1", pomlcky="prisne", spojovnik_nalez=False,
                  rytmus=False, kratke_vety=False, jmenny_styl=True, pasivum=True,
                  emoji=0, tech_vyjimky=False, uredni=True, odhaleni=False,
                  vykricniky=True, titulky_upoutavka="P2"),
    "dokumentace": dict(seznamy="castecne", pomlcky="volne", spojovnik_nalez=False,
                        rytmus=False, kratke_vety=False, jmenny_styl=False, pasivum=False,
                        emoji=0, tech_vyjimky=True, uredni=False, odhaleni=False,
                        vykricniky=True, titulky_upoutavka="P2"),
    "odborny": dict(seznamy="prisne", pomlcky="prisne", spojovnik_nalez=True,
                    rytmus=True, kratke_vety=True, jmenny_styl=False, pasivum=False,
                    emoji=0, tech_vyjimky=True, uredni=True, odhaleni=True,
                    vykricniky=True, titulky_upoutavka="P2"),
    "prezentace": dict(seznamy="prisne", pomlcky="prisne", spojovnik_nalez=True,
                       rytmus=True, kratke_vety=False, jmenny_styl=False, pasivum=True,
                       emoji=0, tech_vyjimky=False, uredni=True, odhaleni=True,
                       vykricniky=True, titulky_upoutavka="P1"),
}
ALIASY_PROFILU = {
    "soc": "socialni", "socialni-site": "socialni", "sociální": "socialni",
    "linkedin": "socialni", "esej": "blog", "clanek": "blog", "článek": "blog",
    "e-mail": "email", "zprava": "email", "zpráva": "email", "slack": "email",
    "dok": "dokumentace", "tech": "dokumentace", "pravni": "dokumentace",
    "právní": "dokumentace", "odb": "odborny", "odborný": "odborny",
    "prez": "prezentace", "slajdy": "prezentace",
}

PORADI_ZAV = {"P0": 0, "P1": 1, "P2": 2, "info": 3}

# ---------------------------------------------------------------------------
# Pomocné seznamy (gramatika, ne slovník slopu – ten je v slova.md)
# ---------------------------------------------------------------------------
ZKRATKY_NIKDY_KONEC = {
    "tj", "např", "tzv", "resp", "cca", "popř", "příp", "mj", "č", "čís", "s", "str",
    "obr", "tab", "kap", "odst", "písm", "ing", "mgr", "bc", "mudr", "judr", "phdr",
    "rndr", "paeddr", "mvdr", "mddr", "doc", "prof", "dr", "pí", "sv", "ul", "nám",
    "tel", "vč", "zvl", "tř", "roč", "sb", "hod", "min", "max", "tis", "mil", "mld",
    "st", "zejm", "tzn", "srov", "pozn", "kupř", "event", "ev", "p", "et", "al", "vs",
    "mn", "jr", "sr", "arch", "bc", "dipl", "csc", "drsc", "mba", "o", "r",
}
ZKRATKY_MOZNA_KONEC = {"atd", "apod", "aj", "etc", "spol", "a.s", "s.r.o"}

ZVRATNA = {"se", "si"}
OSOBNI_ZAJMENA = {
    "já", "mě", "mne", "mi", "mně", "mnou", "ty", "tě", "tebe", "ti", "tobě", "tebou",
    "my", "nás", "nám", "námi", "vy", "vás", "vám", "vámi", "on", "ona", "ono", "oni",
    "ony", "jeho", "jej", "ho", "mu", "jemu", "jím", "něj", "něho", "němu", "ní", "jí",
    "ji", "ni", "jich", "jim", "jimi", "nich", "nim", "nimi",
}
ZAJMENA_1OS = {"já", "mě", "mne", "mi", "mně", "mnou", "my", "nás", "nám", "námi",
               "můj", "moje", "mého", "mému", "mým", "mých", "mými", "mojí", "mou", "má",
               "náš", "naše", "našeho", "našemu", "naším", "našich", "našimi", "naší"}
ZAJMENA_2OS = {"ty", "tě", "tebe", "ti", "tobě", "tebou", "vy", "vás", "vám", "vámi",
               "tvůj", "tvoje", "tvého", "tvému", "tvým", "tvých", "tvými", "tvojí", "tvou",
               "váš", "vaše", "vašeho", "vašemu", "vaším", "vašich", "vašimi", "vaší"}
TVARY_SVUJ = {"svůj", "svoje", "své", "svého", "svému", "svým", "svých", "svými",
              "svou", "svojí", "svá", "svoji", "svým"}
TVARY_TENTO = {"tento", "tato", "toto", "tyto", "tito", "této", "tohoto", "tomuto",
               "tomto", "touto", "tímto", "těchto", "těmto", "těmito", "tuto"}
CASTICE = ["přece", "vždyť", "snad", "asi", "prý", "totiž", "vlastně", "copak", "jo", "no",
           "teda", "ostatně", "beztak", "stejně"]
# definice z F2 (tools/koditex/features.py), aby šlo srovnat s referencí
MODALNI = {"přece", "vždyť", "prý", "totiž", "vlastně", "no", "copak", "ostatně", "beztak",
           "stejně", "aspoň", "alespoň", "hlavně", "teda"}
OSLABUJICI = {"snad", "asi", "možná", "zřejmě", "patrně", "nejspíš", "nejspíše",
              "pravděpodobně", "údajně"}
KONEKTORY = ["v neposlední řadě", "kromě toho", "díky tomu", "navíc", "zároveň",
             "nicméně", "tudíž", "dále", "rovněž", "současně", "celkově"]
# na začátku věty nejsou u AI častější než u lidí (F2), vadí jen v řetězu
KONEKTORY_JEN_RETEZ = {"navíc", "dále"}
POMOCNE_PRIKLONKY = {"jsem", "jsi", "jsme", "jste", "bych", "bys", "by", "bychom", "byste"}
STOP = {"být", "o", "v", "ve", "na", "a", "se", "si", "ten", "to", "že", "do", "s", "z",
        "k", "u", "je", "i", "jako", "pro", "po", "za", "jsou", "tak", "toho", "tom"}
ZASTUPCE = {"x", "y", "z", "někým", "někoho", "něco", "něčeho", "někdo", "něčem", "…", "..."}
VNOUN_NEJSOU = {"náměstí", "štěstí", "neštěstí", "pití", "zboží", "ústí", "listí",
                "kamení", "loubí", "smetí", "uhlí", "jmění", "mládí", "napětí", "hnutí",
                "století", "dění", "znamení", "pokolení", "umění", "vědění", "stavení",
                "pobřeží", "zátiší", "území", "nádraží", "prostředí", "období", "údolí"}
NEJSOU_CLENY = {"a", "i", "ale", "nebo", "či", "ani", "však", "tedy", "že", "jak", "což",
                "který", "která", "které", "když", "aby", "protože", "ne", "jen", "pak"}
CISLOVKY_SLOVY = r"(?:jeden|jedna|jedno|dva|dvě|tři|čtyři|pět|šest|sedm|osm|devět|deset|\d+)"

RE_SLOVO = re.compile(r"[^\W_]+(?:[-'’][^\W_]+)*")
RE_EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿\U0001F000-\U0001F2FF]")


# ---------------------------------------------------------------------------
# Datové struktury
# ---------------------------------------------------------------------------
@dataclass
class Tok:
    form: str
    lemma: str
    upos: str
    feats: dict
    head: int
    deprel: str
    start: int
    end: int
    idx: int  # pořadí ve větě od 0

    @property
    def low(self):
        return self.form.lower()

    def je_slovo(self):
        if self.upos:
            return self.upos not in ("PUNCT", "SYM")
        return any(c.isalnum() for c in self.form)


@dataclass
class Veta:
    start: int
    end: int
    tokens: list
    blok: int
    druh: str  # veta | titulek | radek
    text: str = ""

    def slova(self):
        return [t for t in self.tokens if t.je_slovo()]

    def pocet_slov(self):
        return len(self.slova())


@dataclass
class Nalez:
    metrika: str
    kategorie: str
    zavaznost: str
    start: int
    end: int
    text: str
    poznamka: str = ""
    priblizne: bool = False
    zdroj: str = ""

    def jako_dict(self, radky):
        r, s = radky(self.start)
        d = dict(metrika=self.metrika, kategorie=self.kategorie, zavaznost=self.zavaznost,
                 text=self.text, pozice=[self.start, self.end], radek=r, sloupec=s)
        if self.poznamka:
            d["poznamka"] = self.poznamka
        if self.zdroj:
            d["zdroj"] = self.zdroj
        if self.priblizne:
            d["priblizne"] = True
        return d


# ---------------------------------------------------------------------------
# Kmenování bez modelu (lehký kmenovač; výsledek je přibližný)
# ---------------------------------------------------------------------------
_PRIPONY = sorted(set("""
ovat ující ujete ujeme ovali ovala ovalo ovaly uješ ují uje ých ými ého ému ími ích ách ech ami emi ěmi ata aty atům atech ům ou
ám em ěm ím ým at it ít ět át al ala alo ali aly il ila ilo ili ily ěl ěla ěli el ela eli
ete eme íte íme ime nout nul nula nuli a e ě i í o u ů y ý á é
""".split()), key=len, reverse=True)


def kmen(slovo):
    w = slovo.lower()
    for p in _PRIPONY:
        if w.endswith(p) and len(w) - len(p) >= 3:
            return w[: -len(p)]
    return w


_SAMOHLASKY = set("aeiouyáéíóúůýě")
_ALTERNACE = {frozenset(p) for p in ("kč", "kc", "hž", "hz", "gž", "rř", "dď", "tť", "nň",
                                     "sš", "zž", "cč", "šc", "kš", "hš")}


def shoda_kmenu(a, b, sloveso_nout=False):
    """`sloveso_nout`: položka seznamu je sloveso na -nout (odemknout → kmen „odemk“),
    takže tvar s „n“ navíc („odemkne“ → „odemkn“) je tentýž lexém. U ostatních položek
    je „n“ navíc za souhláskou jiné slovo: dopad × dopadnou."""
    if a == b:
        return True
    n = min(len(a), len(b))
    if n < 5 or max(len(a), len(b)) - n > 1:
        return False
    cp = 0
    for x, y in zip(a, b):
        if x != y:
            break
        cp += 1
    if cp >= n:
        delsi = a if len(a) > len(b) else b
        if not sloveso_nout and len(delsi) > n and delsi[n] == "n" and \
                delsi[n - 1] not in _SAMOHLASKY:
            return False
        return True
    if cp < n - 1:
        return False
    # liší se poslední znak kratšího kmene: samohláska je obměna kmene (hlubok/hlubš),
    # dvě souhlásky jen tehdy, když jde o českou alternaci (k/č, h/ž, r/ř), ne jiné
    # slovo (model/modern)
    x, y = a[cp], b[cp]
    if x in _SAMOHLASKY or y in _SAMOHLASKY:
        return True
    return frozenset((x, y)) in _ALTERNACE


# ---------------------------------------------------------------------------
# UDPipe
# ---------------------------------------------------------------------------
class UDPipe:
    def __init__(self, cesta):
        try:
            from ufal.udpipe import Model, Pipeline, ProcessingError  # noqa
        except ImportError:
            raise SystemExit("Chybí balíček ufal.udpipe (pip install ufal.udpipe).")
        self._PE = ProcessingError
        self.model = Model.load(cesta)
        if not self.model:
            raise SystemExit(f"Model UDPipe se nepodařilo načíst: {cesta}")
        self.pipe = Pipeline(self.model, "tokenizer=ranges", Pipeline.DEFAULT,
                             Pipeline.DEFAULT, "conllu")
        self.pipe_preseg = Pipeline(self.model, "tokenizer=ranges;presegmented",
                                    Pipeline.DEFAULT, Pipeline.DEFAULT, "conllu")

    def zpracuj(self, text, presegmented=False):
        """Vrátí seznam vět; každá věta je seznam Tok s offsety vůči `text`."""
        err = self._PE()
        out = (self.pipe_preseg if presegmented else self.pipe).process(text, err)
        if err.occurred():
            raise RuntimeError(err.message)
        vety, akt, mwt = [], [], {}
        for line in out.split("\n"):
            if not line:
                if akt:
                    vety.append(akt)
                akt, mwt = [], {}
                continue
            if line.startswith("#"):
                continue
            c = line.split("\t")
            if len(c) < 10:
                continue
            rng = re.search(r"TokenRange=(\d+):(\d+)", c[9])
            if "-" in c[0]:
                a, b = map(int, c[0].split("-"))
                for i in range(a, b + 1):
                    mwt[i] = (int(rng.group(1)), int(rng.group(2))) if rng else None
                continue
            if "." in c[0]:
                continue
            i = int(c[0])
            if rng:
                s, e = int(rng.group(1)), int(rng.group(2))
            elif mwt.get(i):
                s, e = mwt[i]
            else:
                s = e = akt[-1].end if akt else 0
            feats = {}
            if c[5] != "_":
                for f in c[5].split("|"):
                    if "=" in f:
                        k, v = f.split("=", 1)
                        feats[k] = v
            akt.append(Tok(c[1], c[2], c[3], feats, int(c[6]) if c[6].isdigit() else 0,
                           c[7], s, e, len(akt)))
        if akt:
            vety.append(akt)
        return vety


# ---------------------------------------------------------------------------
# Příprava textu: maskování chráněných míst a bloky
# ---------------------------------------------------------------------------
RE_OHRAZENI = re.compile(r"^ {0,3}(`{3,}|~{3,})")
RE_CITACE_RADEK = re.compile(r"^ {0,3}>")
RE_UPOZORNENI = re.compile(r"\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]", re.I)
RE_TAB_ODDELOVAC = re.compile(r"^ {0,3}\|?[ \t]*:?-+:?[ \t]*(\|[ \t]*:?-+:?[ \t]*)*\|?[ \t]*$")
RE_ODSAZENY_KOD = re.compile(r"^( {4}|\t)[ \t]*\S")
RE_POLOZKA_RADEK = re.compile(r"^ {0,3}([-*+•]|\d{1,2}[.)])[ \t]+\S")
RE_POLOZKA_VYCTU = re.compile(r"^ {0,3}([-*+•–]|\d{1,2}[.)])[ \t]+(.*)$")
RE_HTML_KOD = re.compile(r"<(pre|code)\b[^>]*>.*?</\1\s*>", re.S | re.I)
RE_INLINE_KOD = re.compile(r"(`+)(?!`)[^\n]*?[^`\n](?<!`)\1(?!`)")
RE_URL_MAIL = re.compile(r"\bhttps?://\S+|\bwww\.\S+|\b[\w.+-]+@[\w-]+\.[\w.]+")


def maskuj(text, vse=False):
    """Připraví text k měření. Vrátí (masked, pasma).

    masked: kopie textu, v níž jsou kód, URL, e-mailové adresy a blokové citace „>“
    nahrazené mezerami (délka a konce řádků zůstávají, pozice nálezů sedí na původní
    text). Vyloučený text se nepočítá do ničeho: do slov, pomlček, vět ani rytmu.

    pasma: [(start, end, druh)] bloků mimo měření pro hlášení ve výstupu a hranice
    rytmu. Druh kod a citace je vymazaný; druh tabulka zůstává, jen bez svislítek
    a oddělovacího řádku: místní nálezy v buňkách jdou do info a buňky se nepočítají
    do slov, pomlček ani rytmu (Dokument.slova).

    Kód (ohrazení ``` a ~~~, odsazený blok, <pre>, <code>, inline `kód`), URL
    a e-maily se maskují vždy. S vse=True se citace a tabulky měří jako běžný text.
    Upozornění GitHubu („> [!NOTE]“) jsou text autora a měří se i bez vse."""
    chars = list(text)

    def vymaz(a, b):
        for i in range(a, b):
            if chars[i] != "\n":
                chars[i] = " "

    radky = []
    pos = 0
    for line in text.split("\n"):
        radky.append((pos, pos + len(line), line))
        pos += len(line) + 1
    n = len(radky)
    obsazeno = [False] * n
    pasma = []

    def pridej_pasmo(i, j, druh):
        """Řádky i..j (včetně) jako jedno pásmo."""
        for k in range(i, j + 1):
            obsazeno[k] = True
        pasma.append((radky[i][0], radky[j][1], druh))

    # 1. ohrazené bloky ``` a ~~~ (neuzavřený blok sahá do konce textu)
    i = 0
    while i < n:
        m = RE_OHRAZENI.match(radky[i][2])
        if m and not (m.group(1)[0] == "`" and "`" in radky[i][2][m.end():]):
            zn = m.group(1)
            zav = re.compile(r"^ {0,3}" + re.escape(zn[0]) + "{" + str(len(zn)) + r",}[ \t]*$")
            j = i + 1
            while j < n and not zav.match(radky[j][2]):
                j += 1
            j = min(j, n - 1)
            pridej_pasmo(i, j, "kod")
            vymaz(radky[i][0], radky[j][1])
            i = j + 1
        else:
            i += 1

    def radek_na(p):
        lo, hi = 0, n - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if radky[mid][0] <= p:
                lo = mid
            else:
                hi = mid - 1
        return lo

    # 2. HTML <pre> a <code>; víceřádkový se hlásí jako blok kódu, jednořádkový jako inline
    for m in RE_HTML_KOD.finditer(text):
        i, j = radek_na(m.start()), radek_na(m.end())
        if any(obsazeno[k] for k in range(i, j + 1)):
            continue
        vymaz(m.start(), m.end())
        if m.group(1).lower() == "pre" or i != j:
            for k in range(i, j + 1):
                obsazeno[k] = True
            pasma.append((m.start(), m.end(), "kod"))

    # 3. blokové citace „>“; upozornění GitHubu zůstávají, maže se jen značka [!NOTE]
    i = 0
    while i < n:
        if obsazeno[i] or not RE_CITACE_RADEK.match(radky[i][2]):
            i += 1
            continue
        j = i
        while j + 1 < n and not obsazeno[j + 1] and RE_CITACE_RADEK.match(radky[j + 1][2]):
            j += 1
        prvni = radky[i][2].lstrip(" >\t")
        upoz = RE_UPOZORNENI.match(prvni)
        if upoz:
            s = radky[i][0] + radky[i][2].index(upoz.group(0))
            vymaz(s, s + len(upoz.group(0)))
        elif not vse:
            pridej_pasmo(i, j, "citace")
            vymaz(radky[i][0], radky[j][1])
        i = j + 1

    # 4. tabulky Markdownu: řádek se svislítkem a pod ním oddělovací řádek
    if not vse:
        i = 0
        while i + 1 < n:
            if obsazeno[i] or obsazeno[i + 1] or "|" not in radky[i][2] or \
                    "|" not in radky[i + 1][2] or not RE_TAB_ODDELOVAC.match(radky[i + 1][2]):
                i += 1
                continue
            j = i + 1
            while j + 1 < n and not obsazeno[j + 1] and "|" in radky[j + 1][2] and \
                    radky[j + 1][2].strip():
                j += 1
            pridej_pasmo(i, j, "tabulka")
            vymaz(radky[i + 1][0], radky[i + 1][1])
            for k in range(i, j + 1):
                a, b, _ = radky[k]
                for p in range(a, b):
                    if chars[p] == "|":
                        chars[p] = " "
            i = j + 1

    # 5. odsazený kód (CommonMark): před blokem prázdný řádek a nejde o pokračování
    # položky seznamu. Když je odsazená víc než polovina odstavců, jde o odsazení
    # prvního řádku (text z Wordu), ne o kód.
    kandidati = []
    odstavcu = 0
    i = 0
    predchozi_neprazdny = None  # index posledního neprázdného řádku
    while i < n:
        line = radky[i][2]
        if not line.strip() or obsazeno[i]:
            if line.strip():
                predchozi_neprazdny = i
            i += 1
            continue
        odstavcu += 1
        zacatek_odstavce = i
        if RE_ODSAZENY_KOD.match(line) and (i == 0 or not radky[i - 1][2].strip()) and (
                predchozi_neprazdny is None or
                not (RE_POLOZKA_RADEK.match(radky[predchozi_neprazdny][2]) or
                     re.match(r"^[ \t]{2,}\S", radky[predchozi_neprazdny][2]))):
            j = i
            while True:
                k = j + 1
                while k < n and not radky[k][2].strip() and not obsazeno[k]:
                    k += 1
                if k < n and not obsazeno[k] and RE_ODSAZENY_KOD.match(radky[k][2]):
                    j = k
                else:
                    break
            kandidati.append((i, j))
            predchozi_neprazdny = j
            i = j + 1
            continue
        while i < n and radky[i][2].strip() and not obsazeno[i]:
            i += 1
        predchozi_neprazdny = i - 1 if i > zacatek_odstavce else predchozi_neprazdny
    if kandidati and len(kandidati) * 2 <= odstavcu:
        for i, j in kandidati:
            pridej_pasmo(i, j, "kod")
            vymaz(radky[i][0], radky[j][1])

    # 6. inline kód, URL a e-maily (vždy, mimo už vymazané bloky)
    for k, (a, b, line) in enumerate(radky):
        if obsazeno[k]:
            continue
        for m in RE_INLINE_KOD.finditer(line):
            vymaz(a + m.start(), a + m.end())
    for m in RE_URL_MAIL.finditer(text):
        vymaz(m.start(), m.end())
    pasma.sort()
    return "".join(chars), pasma


RE_ZNACKA = re.compile(r"^([ \t]*)(#{1,6}[ \t]+|>[ \t]?|[-*•][ \t]+|\d{1,2}[.)][ \t]+)")
RE_KONCOVA = re.compile(r"[.!?:;…]\s*[\"“”»)]*\s*$")


def bloky(masked, tabulky=()):
    """Rozdělí text na bloky: (start, end, druh) s druhem odstavec | nadpis | polozka |
    tabulka (každý řádek tabulky je samostatný blok). Značky seznamů, nadpisů
    a citací v `masked` nahradí mezerami (vrací nový masked). `tabulky` jsou rozsahy
    (start, end) tabulek z maskuj()."""
    chars = list(masked)
    out = []
    pos = 0
    odst = None  # [start, end]
    for line in masked.split("\n"):
        ls, le = pos, pos + len(line)
        pos = le + 1
        if any(a <= ls and le <= b for a, b in tabulky):
            if odst:
                out.append((odst[0], odst[1], "odstavec"))
                odst = None
            if line.strip():
                out.append((ls, le, "tabulka"))
            continue
        m = RE_ZNACKA.match(line)
        druh = "text"
        if m:
            zn = m.group(2)
            for i in range(ls + len(m.group(1)), ls + m.end()):
                chars[i] = " "
            if zn.startswith("#"):
                druh = "nadpis"
            elif zn.startswith(">"):
                druh = "text"
            else:
                druh = "polozka"
        obsah = "".join(chars[ls:le]).strip()
        if not obsah:
            if odst:
                out.append((odst[0], odst[1], "odstavec"))
                odst = None
            continue
        if druh in ("nadpis", "polozka"):
            if odst:
                out.append((odst[0], odst[1], "odstavec"))
                odst = None
            out.append((ls, le, druh))
            continue
        if odst:
            odst[1] = le
        else:
            odst = [ls, le]
    if odst:
        out.append((odst[0], odst[1], "odstavec"))
    return "".join(chars), out


def segmenty(masked, start, end):
    """Odstavec rozdělí na řádkové úseky: zalomení řádku je hranice, když řádek
    nekončí interpunkcí a další začíná velkým písmenem (podpis, oslovení, titulek)."""
    text = masked[start:end]
    radky = []
    p = start
    for line in text.split("\n"):
        radky.append((p, p + len(line)))
        p += len(line) + 1
    seg = []
    akt = None
    for i, (a, b) in enumerate(radky):
        obsah = masked[a:b].strip()
        if not obsah:
            continue
        if akt is None:
            akt = [a, b]
        else:
            predchozi = masked[akt[0]:akt[1]].rstrip()
            zacatek = obsah[:1]
            if not RE_KONCOVA.search(predchozi) and zacatek.isupper():
                seg.append(tuple(akt))
                akt = [a, b]
            else:
                akt[1] = b
    if akt:
        seg.append(tuple(akt))
    return seg


# ---------------------------------------------------------------------------
# Dělení na věty bez modelu
# ---------------------------------------------------------------------------
RE_KANDIDAT = re.compile(r"[.!?…]+[\"“”»’)\]]*(?=\s|$)")


def deleni_vet_pravidla(text, a, b):
    """Vrátí seznam (start, end) vět v text[a:b]."""
    vety = []
    s = a
    while s < b and text[s].isspace():
        s += 1
    for m in RE_KANDIDAT.finditer(text, s, b):
        if m.start() < s:
            continue
        interp = m.group(0)
        konec = m.end()
        # další znak po mezerách
        j = konec
        while j < b and text[j].isspace():
            j += 1
        dalsi = text[j] if j < b else ""
        dalsi_n = dalsi
        k = j
        while dalsi_n and dalsi_n in "„\"“‚'(«»[" and k + 1 < b:
            k += 1
            dalsi_n = text[k]
        pred = re.search(r"([^\W_]+)[\W_]*$", text[s:m.start() + 1]) if m.start() >= s else None
        slovo = pred.group(1) if pred else ""
        tecka_jen = set(interp.rstrip("\"“”»’)]")) <= {"."}
        if not dalsi:
            je_konec = True
        elif not tecka_jen:
            # ! ? … ukončují větu, pokud nepokračuje malé písmeno po výpustce
            # česká věta nezačíná malým písmenem („Co?“ zeptala se.)
            je_konec = not dalsi_n.islower()
        elif dalsi_n.islower():
            je_konec = False
        elif dalsi_n.isdigit():
            je_konec = not (slovo.isdigit() or slovo.lower() in ZKRATKY_NIKDY_KONEC)
        else:
            lo = slovo.lower()
            if lo in ZKRATKY_NIKDY_KONEC:
                je_konec = False
            elif len(slovo) == 1 and slovo.isupper():
                je_konec = False  # iniciála
            elif re.search(r"\b(?:Ph|Th|Dr|Mgr|Ing|Bc)\.\s*[A-Z]?$", text[s:m.start()]):
                je_konec = False
            else:
                je_konec = True
        if je_konec:
            vety.append((s, konec))
            s = j
    if s < b and text[s:b].strip():
        e = b
        while e > s and text[e - 1].isspace():
            e -= 1
        vety.append((s, e))
    return vety


def tokeny_pravidla(text, a, b):
    toks = []
    for m in re.finditer(r"[^\W_]+(?:[-'’][^\W_]+)*|[^\w\s]", text[a:b]):
        f = m.group(0)
        toks.append(Tok(f, kmen(f) if f[0].isalnum() else f, "", {}, 0, "",
                        a + m.start(), a + m.end(), len(toks)))
    return toks


# ---------------------------------------------------------------------------
# Analýza textu: věty a tokeny
# ---------------------------------------------------------------------------
class Dokument:
    def __init__(self, text, udpipe=None, vse=False):
        self.text = text
        self.udpipe = udpipe
        self.masked0, self.pasma = maskuj(text, vse)
        self.masked, self.bloky = bloky(self.masked0, [(a, b) for a, b, d in self.pasma
                                                       if d == "tabulka"])
        self.vety = []
        self._radky = [0]
        for i, ch in enumerate(text):
            if ch == "\n":
                self._radky.append(i + 1)
        self._analyzuj()

    def radek(self, pos):
        import bisect
        r = bisect.bisect_right(self._radky, pos) - 1
        return r + 1, pos - self._radky[r] + 1

    def _vety_z_useku(self, a, b, blok, titulek):
        useky = []
        if self.udpipe:
            usek = self.masked[a:b]
            for toks in self.udpipe.zpracuj(usek.replace("\n", " "), presegmented=titulek):
                for t in toks:
                    t.start += a
                    t.end += a
                if toks:
                    useky.append(toks)
        else:
            rozsahy = [(a, b)] if titulek else deleni_vet_pravidla(self.masked, a, b)
            for s, e in rozsahy:
                toks = tokeny_pravidla(self.masked, s, e)
                if toks:
                    useky.append(toks)
        for toks in useky:
            s, e = toks[0].start, toks[-1].end
            text = self.masked[s:e]
            n = sum(1 for t in toks if t.je_slovo())
            if titulek:
                druh = "titulek"
            else:
                druh = "veta"
            self.vety.append(Veta(s, e, toks, blok, druh, text))

    def _analyzuj(self):
        for bi, (a, b, druh) in enumerate(self.bloky):
            obsah = self.masked[a:b].strip()
            if not obsah:
                continue
            n_slov = len(RE_SLOVO.findall(obsah))
            if druh == "tabulka":
                n0 = len(self.vety)
                self._vety_z_useku(a, b, bi, True)
                for v in self.vety[n0:]:
                    v.druh = "tabulka"
                continue
            if druh == "nadpis" or (druh == "polozka" and not RE_KONCOVA.search(obsah)
                                     and n_slov <= 12):
                self._vety_z_useku(a, b, bi, True)
                continue
            for sa, sb in segmenty(self.masked, a, b):
                seg = self.masked[sa:sb].strip()
                ns = len(RE_SLOVO.findall(seg))
                samostatny = (len(self.bloky) > 1 and (sa, sb) == (a, b) and
                              not RE_KONCOVA.search(seg) and ns <= 10)
                if samostatny:
                    self._vety_z_useku(sa, sb, bi, True)
                elif not RE_KONCOVA.search(seg) and ns <= 4 and (sa, sb) != (a, b):
                    # krátký řádek bez interpunkce uvnitř odstavce (podpis, oslovení)
                    n0 = len(self.vety)
                    self._vety_z_useku(sa, sb, bi, False)
                    for v in self.vety[n0:]:
                        v.druh = "radek"
                else:
                    self._vety_z_useku(sa, sb, bi, False)

    def slova(self):
        """Slova textu bez buněk tabulek (ty jsou mimo počet slov, pomlčky i rytmus)."""
        return [t for v in self.vety if v.druh != "tabulka" for t in v.tokens if t.je_slovo()]

    def pocet_slov(self):
        return len(self.slova())

    def prozni_vety(self):
        return [v for v in self.vety if v.druh == "veta"]

    def vylouceno(self):
        """Souhrn textu mimo měření: kolik slov a kolik bloků podle druhu."""
        slov, useku = 0, {}
        for a, b, druh in self.pasma:
            useku[druh] = useku.get(druh, 0) + 1
            if druh == "tabulka":
                slov += sum(v.pocet_slov() for v in self.vety
                            if v.druh == "tabulka" and a <= v.start < b)
            else:
                slov += len(RE_SLOVO.findall(self.text[a:b]))
        return {"slov": slov, "useku": useku}

    def preruseno(self, a, b):
        """True, když mezi pozicemi a < b leží blok mimo měření (kód, citace, tabulka)."""
        return any(a <= s and e <= b for s, e, _ in self.pasma)


# ---------------------------------------------------------------------------
# Parsování references/slova.md
# ---------------------------------------------------------------------------
@dataclass
class Polozka:
    sekce: str          # uroven1 | uroven2 | uroven3 | kalk | fraze | chatbot | anglicismus | opis | jmenny | uredni
    kategorie: str      # podrobnější kategorie (např. Úvody)
    zavaznost: str      # výchozí závažnost
    raw: str
    varianty: list
    poznamka: str = ""
    podminka: bool = False   # poznámka omezuje platnost (skript ji neumí ověřit)
    tech: bool = False       # neplatí v technickém/odborném profilu
    privesek: bool = False   # platí jen jako přívěsek (což/čímž/a tím)
    vzory: list = field(default_factory=list)


PREPISY_POLOZEK = {
    # Položky, kde čárka neodděluje alternativy, ale předměty jednoho slovesa.
    "kontrolovat proces, tým, rozpočet": ["kontrolovat proces", "kontrolovat tým",
                                          "kontrolovat rozpočet"],
    "sdílet s někým novinku, aktualizaci": ["sdílet novinku", "sdílet aktualizaci"],
}

KATEGORIE_FRAZI = {
    "úvody": ("uvod", "P1"), "přechody": ("prechod", "P1"), "závěry": ("zaver", "P2"),
    "falešné prozření": ("prozreni", "P1"), "mravoučné pointy": ("pointa", "P1"),
    "okřídlené metafory": ("metafora-ai", "P1"), "plastová lidskost": ("hrana-upřímnost", "P1"),
    "ohrané trojice": ("ohrana-trojice", "P1"), "sociální sítě": ("socialni-site", "P1"),
    "vágní atribuce": ("vagni-atribuce", "P2"), "strojené obraty": ("strojeny-obrat", "P2"),
}

RE_PODMINKA = re.compile(r"\b(jako|mimo|u|bez|když|v přeneseném|přeneseně|inflačně|ve smyslu|"
                         r"místo)\b")
RE_TECH = re.compile(r"mimo (techni|obor|statisti|popis technického)")


def _split_mimo_zavorky(s, sep=","):
    parts, d, akt = [], 0, ""
    for ch in s:
        if ch in "([":
            d += 1
        elif ch in ")]":
            d -= 1
        if ch == sep and d == 0:
            parts.append(akt)
            akt = ""
        else:
            akt += ch
    parts.append(akt)
    return [p.strip() for p in parts if p.strip()]


def _rozepis_lomitka(s):
    """Rozepíše alternativy s lomítkem podle konvence zápisu slova.md: „posunout na
    další / novou úroveň“ střídá jedno slovo, „odemknout / uvolnit / naplno využít
    potenciál“ střídá hlavu před společným posledním slovem."""
    if "/" not in s:
        return [s]
    segs = [x.strip() for x in s.split("/")]
    vys = set()

    def slova(x):
        w = x.split()
        # zvratné se/si drž s následujícím slovem
        out, i = [], 0
        while i < len(w):
            if w[i].lower() in ZVRATNA and i + 1 < len(w):
                out.append(w[i] + " " + w[i + 1])
                i += 2
            else:
                out.append(w[i])
                i += 1
        return out

    sw = [slova(x) for x in segs]
    if len(sw[0]) == 1:
        # „odemknout / uvolnit / naplno využít potenciál“: hlavy sdílí poslední slovo
        posl = sw[-1][-1]
        for x in sw[:-1]:
            vys.add(" ".join(x + [posl]))
        vys.add(" ".join(sw[-1]))
    else:
        # „posunout na další / novou úroveň“: střídá se jedno slovo
        prefix = sw[0][:-1]
        suffix = sw[-1][1:]
        alt = [sw[0][-1]] + [" ".join(x) for x in sw[1:-1]] + [sw[-1][0]]
        for a in alt:
            vys.add(" ".join(prefix + [a] + suffix))
    for x in segs:  # celé úseky, které jsou samy větou
        if len(x.split()) >= 4:
            vys.add(x)
    return sorted(vys)


def _rozepis_volitelne(s):
    """„V dnešní (rychle se měnící / digitální) době“ → bez závorky a s každou alternativou."""
    m = re.search(r"\(([^)]*)\)", s)
    if not m:
        return [s]
    pred, za = s[: m.start()], s[m.end():]
    out = [re.sub(r"\s+", " ", pred + " " + za).strip()]
    for alt in m.group(1).split("/"):
        out.append(re.sub(r"\s+", " ", pred + " " + alt.strip() + " " + za).strip())
    vys = []
    for o in out:
        vys.extend(_rozepis_volitelne(o))
    return vys


def _cisti(s):
    s = s.replace("*", "").replace("„", "").replace("“", "")
    s = re.sub(r"\s+", " ", s)
    return s.strip(" .;:")


def _polozky_z_bunky(cell, sekce, kategorie, zav, bunka=False):
    """Buňka nebo položka výčtu → Polozka se seznamem variant. V buňce tabulky platí
    závorka na konci pro všechny položky („revoluční, průlomový (u běžné věci)“)."""
    vys = []
    kusy = []
    for k in _split_mimo_zavorky(cell):  # „je důkazem toho, že“: „že“ patří k předchozímu
        if kusy and re.match(r"(že|aby|jak|kde|kdy)\b", k):
            kusy[-1] += ", " + k
        else:
            kusy.append(k)
    if bunka and len(kusy) > 1:
        m = re.search(r"\(([^()]*)\)\s*$", kusy[-1])
        if m and not any("(" in k for k in kusy[:-1]):
            kusy = [k if k is kusy[-1] else f"{k} ({m.group(1)})" for k in kusy]
    for kus in kusy:
        pozn = " ".join(re.findall(r"\(([^)]*)\)", kus))
        zaklad = re.sub(r"\([^)]*\)", " ", kus)
        if re.search(r"\bjako \*[^*]+\*", zaklad):
            # „prostředí jako *landscape*“ popisuje význam, ne tvar; skript ho neověří
            vys.append(Polozka(sekce, kategorie, zav, kus.strip(), [], "význam: " +
                               re.search(r"\*([^*]+)\*", zaklad).group(1)))
            continue
        zaklad = _cisti(zaklad)
        if not zaklad:
            continue
        # závorka bez „=“ a bez podmínky obsahuje předměty („krajina (trhu, technologií)“)
        predmety = []
        if pozn and "=" not in pozn and not RE_PODMINKA.search(pozn) and "„" not in kus:
            predmety = [p.strip() for p in pozn.split(",") if p.strip()]
        p = Polozka(sekce, kategorie, zav, kus.strip(), [], pozn.strip())
        p.tech = bool(RE_TECH.search(pozn))
        p.privesek = "přívěsek" in pozn
        p.podminka = bool(pozn) and not predmety and not p.tech and not p.privesek
        if "=" in pozn:
            p.podminka = True
        klic = zaklad.lower()
        varianty = PREPISY_POLOZEK.get(klic) or _rozepis_lomitka(zaklad)
        if predmety:
            varianty = [v + " " + o for v in varianty for o in predmety]
        p.varianty = varianty
        vys.append(p)
    # „kontrolovat proces, tým, rozpočet“ – přepis platí pro celou buňku
    celek = _cisti(re.sub(r"\([^)]*\)", " ", cell)).lower()
    if celek in PREPISY_POLOZEK:
        p = Polozka(sekce, kategorie, zav, cell.strip(), PREPISY_POLOZEK[celek],
                    " ".join(re.findall(r"\(([^)]*)\)", cell)))
        p.podminka = "=" in p.poznamka
        return [p]
    return vys


def _fraze_z_textu(text, sekce, kategorie, zav):
    """Vytáhne fráze v „…“ s případnou poznámkou v závorce hned za nimi."""
    vys = []
    for m in re.finditer(r"„([^“]+)“(\s*\(([^)]*)\))?", text):
        fr = m.group(1).strip()
        if fr.lower().strip(" .…") in KONEKTORY:
            continue  # spojovací výrazy na začátku vět měří metrika soudržnosti
        pozn = (m.group(3) or "").strip()
        varianty = []
        for v in _rozepis_volitelne(fr):
            varianty.extend(_rozepis_lomitka(v))
        p = Polozka(sekce, kategorie, zav, fr, varianty, pozn)
        p.podminka = bool(pozn) and "rozpětí" not in pozn
        vys.append(p)
    return vys


def nacti_slova(cesta):
    """Robustní parser references/slova.md. Vrací (položky, varování)."""
    with open(cesta, encoding="utf-8") as f:
        md = f.read()
    polozky, varovani = [], []
    sekce = re.split(r"^## +", md, flags=re.M)
    for s in sekce[1:]:
        nadpis, _, telo = s.partition("\n")
        n = nadpis.lower()
        if "úroveň 1" in n:
            for row in re.findall(r"^\|(.+)\|\s*$", telo, flags=re.M):
                cells = [c.strip() for c in row.split("|")]
                if not cells or set(cells[0]) <= set("-: ") or cells[0].lower() == "místo":
                    continue
                polozky += _polozky_z_bunky(cells[0], "uroven1", "úroveň 1", "P1", bunka=True)
        elif "úroveň 2" in n or "úroveň 3" in n:
            u = "uroven2" if "úroveň 2" in n else "uroven3"
            odst = [o for o in telo.strip().split("\n\n") if o.strip()]
            if odst:
                polozky += _polozky_z_bunky(odst[0].replace("\n", " "), u,
                                            "úroveň 2" if u == "uroven2" else "úroveň 3",
                                            "P1" if u == "uroven2" else "P2")
        elif "kalk" in n:
            for row in re.findall(r"^\|(.+)\|\s*$", telo, flags=re.M):
                cells = [c.strip() for c in row.split("|")]
                if not cells or set(cells[0]) <= set("-: ") or cells[0].lower() == "kalk":
                    continue
                for p in _polozky_z_bunky(cells[0], "kalk", "kalk", "P2", bunka=True):
                    if len(cells) > 2 and re.search(r"slabé samo o sobě", cells[2], re.I):
                        p.zavaznost = "info"
                    if len(cells) > 2 and cells[2]:
                        p.poznamka = (p.poznamka + "; " if p.poznamka else "") + \
                            "česky: " + re.sub(r"\s+", " ", cells[2])[:80]
                    polozky.append(p)
            for m in re.finditer(r"^\*\*([^*]+)\*\*\s*(.+?)(?=\n\n|\Z)", telo, flags=re.M | re.S):
                stitek, obsah = m.group(1).lower(), m.group(2).replace("\n", " ")
                if "anglicism" in stitek:
                    it = re.search(r"\*([^*]+)\*", obsah)
                    if it:
                        polozky += _polozky_z_bunky(it.group(1), "anglicismus", "anglicismus",
                                                    "info")
                    continue
                if "stupňování" in stitek:
                    continue  # řeší regulární výraz
                if "nejsou nález" in stitek:
                    continue  # výklad o přejatých slovech a termínech, nic se nepočítá
                vycet = re.split(r"\.\s+(?=[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ])", obsah)[0]
                if "opisy" in stitek:
                    polozky += _polozky_z_bunky(vycet, "opis", "opis pro je/má", "P2")
                elif "jmenný" in stitek:
                    polozky += _polozky_z_bunky(vycet, "jmenny", "jmenný styl", "P2")
                elif "úřední" in stitek:
                    polozky += _polozky_z_bunky(vycet, "uredni", "úřední výraz", "P2")
                else:
                    varovani.append(f"slova.md: neznámý odstavec „{m.group(1)}“ v sekci {nadpis}")
        elif "ustálené fráze" in n:
            for m in re.finditer(r"^\*\*([^*]+?):?\*\*:?\s*(.+?)(?=\n\n|\Z)", telo,
                                 flags=re.M | re.S):
                stitek = m.group(1).strip().rstrip(":").lower()
                klic = next((k for k in KATEGORIE_FRAZI if stitek.startswith(k)), None)
                kat, zav = KATEGORIE_FRAZI.get(klic, (stitek, "P2"))
                if klic is None:
                    varovani.append(f"slova.md: neznámá kategorie frází „{m.group(1)}“ → P2")
                polozky += _fraze_z_textu(m.group(2), "fraze", kat, zav)
        elif "vágní autorit" in n:
            odst = [o for o in telo.strip().split("\n\n") if o.strip()]
            if odst:
                polozky += _fraze_z_textu(odst[0], "vagni", "vágní autorita", "P0")
        elif "chatbot" in n:
            for o in telo.strip().split("\n\n"):
                if re.search(r"\bnejsou\b", o):
                    continue  # chráněné fráze (oslovení, rozloučení)
                zav = "info" if "(P1)" in o else "P0"
                polozky += _fraze_z_textu(o, "chatbot", "chatbot", zav)
        elif "typografie" in n:
            continue  # typografii řeší metrika 1
        else:
            varovani.append(f"slova.md: neznámá sekce „{nadpis.strip()}“ přeskočena")
    return polozky, varovani


# ---------------------------------------------------------------------------
# Párování vzorů
# ---------------------------------------------------------------------------
@dataclass
class VzorTok:
    klic: str
    zvratne: str = ""     # vyžadované se/si
    mezera: int = 2       # povolená mezera před tímto tokenem


def _klic(t, model):
    """S modelem: lemma (se záporem) + stupeň a |tvar pro záložní shodu; bez modelu kmen."""
    if model:
        k = t.lemma.lower()
        if t.feats.get("Polarity") == "Neg" and not k.startswith("ne"):
            k = "ne" + k  # zápor: „nejde“ (jít) → „nejít“; „nedílný“ zůstává
        if t.feats.get("Degree") in ("Cmp", "Sup"):
            k += "^" + t.feats["Degree"].lower()
        return k + "|" + t.form.lower()
    return kmen(t.form)


def _shoda(klic_t, klic_v, model):
    if model:
        lt, ft = klic_t.split("|", 1)
        lv, fv = klic_v.split("|", 1)
        if lt == lv or ft == fv:
            return True
        # vidové dvojice a cizí slova, která model lemmatizuje různě (odemknout/odemykat)
        if "^" in lt or "^" in lv:
            return False
        # sloveso proti jinému slovnímu druhu: „dopadnout“ není „dopad“ (infinitiv končí
        # na -t nebo -ci, podstatná a přídavná jména skoro nikdy)
        if (lt[-1:] == "t" or lt.endswith("ci")) != (lv[-1:] == "t" or lv.endswith("ci")):
            return False
        return shoda_kmenu(kmen(lt), kmen(lv))
    if klic_v.endswith("|n"):  # položka je sloveso (priprav_vzory)
        return shoda_kmenu(klic_t, klic_v[:-2], sloveso_nout=True)
    return shoda_kmenu(klic_t, klic_v)


def priprav_vzory(polozky, udpipe):
    """Převede varianty na posloupnosti klíčů (lemmata s modelem, kmeny bez něj)."""
    vsechny = []
    for p in polozky:
        for v in p.varianty:
            vsechny.append((p, v))
    tokenizace = []
    if udpipe:
        text = "\n".join(_cisti(v) for _, v in vsechny)
        vety = udpipe.zpracuj(text, presegmented=True)
        if len(vety) != len(vsechny):  # pojistka: zpracuj jednotlivě
            vety = [sum(udpipe.zpracuj(_cisti(v), presegmented=True), []) for _, v in vsechny]
        tokenizace = vety
    else:
        tokenizace = [tokeny_pravidla(_cisti(v), 0, len(_cisti(v))) for _, v in vsechny]
    nepar = [f"{p.raw} → jen význam ({p.poznamka})" for p in polozky if not p.varianty]
    for (p, v), toks in zip(vsechny, tokenizace):
        vz, zvr, mez = [], "", 2
        for t in toks:
            lo = t.form.lower()
            if not t.je_slovo():
                continue
            if lo in ZASTUPCE:
                mez = 6
                continue
            if lo in ZVRATNA:
                zvr = lo
                continue
            je_prs = (t.upos == "PRON" and t.feats.get("PronType") == "Prs") if udpipe \
                else lo in OSOBNI_ZAJMENA
            if je_prs:
                mez += 1
                continue
            klic = _klic(t, bool(udpipe))
            if not udpipe and re.search(r"[aeiouyáéíóúůýě]t$|ci$", lo) and len(lo) > 4:
                # slovesná položka: „odemkne“ patří k „odemknout“ a „zvládne“ k „zvládat“
                # (vidová dvojice), pravidlo „dopad × dopadnou“ se na ni nevztahuje (_shoda)
                klic += "|n"
            vz.append(VzorTok(klic, "", mez))
            mez = 2
        if vz and zvr:
            vz[0].zvratne = zvr
        obsah = [x for x in vz if not _je_stop(x.klic, True)]
        if not udpipe:
            obsah = [x for x in vz if not any(shoda_kmenu(x.klic, kmen(s)) for s in STOP)
                     and x.klic not in STOP]
        if not obsah:
            nepar.append(f"{p.raw} → „{v}“")
            continue
        p.vzory.append((v, vz))
    return nepar


def _je_stop(klic, model):
    k = klic.split("|")[0]
    if model:
        return k in STOP
    return k in STOP or any(k == kmen(x) for x in STOP)


def najdi_vzor(veta, vz, model, prisne=False):
    """Vrátí seznam (i_start, i_end) indexů tokenů věty, kde vzor sedí."""
    toks = [t for t in veta.tokens if t.je_slovo() and t.low not in ZVRATNA]
    klice = [_klic(t, model) for t in toks]
    vysl = []
    obsahove = [v for v in vz if not _je_stop(v.klic, model)]
    volitelne = len(obsahove) >= 2 and not prisne  # spojky smí chybět, když vzor má obsah
    for i in range(len(toks)):
        if not _shoda(klice[i], vz[0].klic, model):
            continue
        pos, ok, posl = i, True, i
        for v in vz[1:]:
            nasel = None
            for j in range(pos + 1, min(len(toks), pos + 2 + v.mezera)):
                if _shoda(klice[j], v.klic, model):
                    nasel = j
                    break
            if nasel is None:
                if volitelne and _je_stop(v.klic, model):
                    continue
                ok = False
                break
            pos = posl = nasel
        if not ok:
            continue
        if vz[0].zvratne and not _zvratne_u_vzoru(veta, vz[0].zvratne, toks[i], toks[posl]):
            continue
        vysl.append((toks[i], toks[posl]))
    return vysl


SPOJKY_KONEC_VZORU = {"že", "aby", "když", "kdo", "co", "který", "která", "které"}


def _zvratne_u_vzoru(veta, zvr, prvni, posledni):
    """Zvratné se/si ze vzoru („říká se, že“) stojí do tří slov od vzoru a ve stejné
    větě: ne za čárkou ani za spojkou, kterou vzor končí („Zákon říká, že kdo svolí se…“
    je jiná věta a „se“ patří k „svolí“)."""
    for t in veta.tokens:
        if t.low != zvr or not prvni.idx - 3 <= t.idx <= posledni.idx + 3:
            continue
        if t.idx < prvni.idx:
            mezi = veta.tokens[t.idx + 1:prvni.idx]
        elif t.idx > posledni.idx:
            if posledni.low in SPOJKY_KONEC_VZORU:
                continue
            mezi = veta.tokens[posledni.idx + 1:t.idx]
        else:
            return True
        if not any(not x.je_slovo() for x in mezi):
            return True
    return False


# ---------------------------------------------------------------------------
# Analyzátor
# ---------------------------------------------------------------------------
class Analyza:
    def __init__(self, text, profil="blog", udpipe=None, slova_cesta=None, vse=False):
        self.profil_jm = profil
        self.p = PROFILY[profil]
        self.model = udpipe is not None
        self.vse = vse
        self.doc = Dokument(text, udpipe, vse)
        self.text = text
        self.m = self.doc.masked
        self.nalezy = []
        self.metriky = {}
        self.varovani = []
        self.udpipe = udpipe
        self.slova_cesta = slova_cesta
        self.uvozovky = [] if vse else self._uvozovky()
        self.tabulky = [(a, b) for a, b, d in self.doc.pasma if d == "tabulka"]

    # -- pomocné ----------------------------------------------------------
    # Nálezy, které platí i uvnitř citace „…“ a tabulky: uniklý citační token je chyba
    # vždy, nikdy citace.
    VZDY_PLATI = {"citacni-token"}

    def pridej(self, metrika, kategorie, zav, a, b, poznamka="", priblizne=False, zdroj=""):
        if zav is None:
            return
        if zav != "info" and kategorie not in self.VZDY_PLATI:
            pasmo = self.info_pasmo(a, b)
            if pasmo:
                zav = "info"
                poznamka += ("; " if poznamka else "") + pasmo
        self.nalezy.append(Nalez(metrika, kategorie, zav, a, b, self.text[a:b].strip(),
                                 poznamka, priblizne or (not self.model and metrika in
                                                          ("seznamy_slov", "trojice")), zdroj))

    POZN_CITACE = {"uvozovky": "v uvozovkách – citace?", "kurziva": "v kurzívě – zmínka?"}

    def _uvozovky(self):
        """Rozsahy citací „…“ a kurzívy *…* / _…_ jako (start, end, druh). Kurzívou se
        v češtině píšou zmíněná slova („slova jako *klíčový*“), proto se s ní zachází
        jako s citací: nález v ní jde do info. Tučné **…** kurzíva není."""
        rozsahy = []
        for m in re.finditer(r"„[^“\n]*“|‚[^‘\n]*‘|»[^«\n]*«|\"[^\"\n]*\"", self.m):
            rozsahy.append((m.start(), m.end(), "uvozovky"))
        for m in re.finditer(r"(?<![*\w])\*(?![*\s])[^*\n]*?[^*\s]\*(?![*\w])"
                             r"|(?<![_\w])_(?![_\s])[^_\n]*?[^_\s]_(?![_\w])", self.m):
            rozsahy.append((m.start(), m.end(), "kurziva"))
        return rozsahy

    def pozn_citace(self, a, b):
        """„v uvozovkách – citace?“ nebo „v kurzívě – zmínka?“, když je úsek a–b celý
        uvnitř citace nebo kurzívy, jinak None."""
        for s, e, druh in self.uvozovky:
            if s <= a and b <= e:
                return self.POZN_CITACE[druh]
        return None

    def v_uvozovkach(self, a, b):
        return self.pozn_citace(a, b) is not None

    def info_pasmo(self, a, b):
        """Poznámka pro nález celý uvnitř citace „…“, kurzívy nebo tabulky (takový nález
        jde do info: přímá řeč v AI textu je legitimní cíl, ale nemá dávat P0–P2), jinak
        None. S --vse se uvozovky, kurzíva ani tabulky nehledají."""
        if any(s <= a and b <= e for s, e in self.tabulky):
            return "v tabulce"
        return self.pozn_citace(a, b)

    @staticmethod
    def _cislo_verze(t, pos):
        """Číslo na `pos` je označení verze, ne desetinné číslo: stojí hned za názvem
        („Sonnet 5.5“, „CC BY-NC-SA 4.0“, „GPT-4.5“). Název je slovo s velkým písmenem
        uvnitř (GPT, BY-NC-SA), nebo s velkým počátečním, které nezačíná větu."""
        m = re.search(r"(\S+)[  -]$", t[max(0, pos - 40):pos])
        if not m:
            return False
        slovo = m.group(1).strip("()[]„“\"'")
        if not slovo or not slovo[0].isalpha() or re.match(r"[\d.]+\s*%", t[pos:]):
            return False
        if any(c.isupper() for c in slovo[1:]):
            return True
        if not slovo[0].isupper():
            return False
        pred_slovem = t[max(0, pos - 40):pos][:m.start(1)].rstrip("  („\"")
        return bool(pred_slovem) and pred_slovem[-1] not in ".!?:\n"

    def veta_na(self, pos):
        for v in self.doc.vety:
            if v.start <= pos < v.end + 1:
                return v
        return None

    # -- spuštění ---------------------------------------------------------
    def spust(self):
        self.m_typografie()
        self.m_vycty()
        self.m_seznamy()
        self.m_vestavene()
        self.m_kontrast()
        self.m_rytmus()
        self.m_trojice()
        self.m_privesky()
        self.m_soudrznost()
        self.m_postoj()
        self.m_titulky()
        self.m_pointa()
        self.m_slib_na_konci()
        self.m_refren()
        self.m_opakovani()
        self.m_navesti()
        self.m_ozvena()
        self.m_dvojznacnost()
        self.m_kalky_ai()
        self.m_zacatek_konec()
        if self.model:
            self.m_skladba()
        self._dedup()
        self._pomlcka_ve_shluku()
        return self

    def _pomlcka_ve_shluku(self):
        """Dlouhá pomlčka „—“ je sama o sobě P2: v lidských textech benchmarku je častější
        než v AI (dobová sazba, redakční systémy). P1 je, když má text i jiný nález P0/P1."""
        jine = any(n.zavaznost in ("P0", "P1") and n.kategorie != "dlouha-pomlcka"
                   for n in self.nalezy)
        if jine:
            for n in self.nalezy:
                if n.kategorie == "dlouha-pomlcka" and n.zavaznost == "P2":
                    n.zavaznost = "P1"
                    n.poznamka += "; P1, protože text má i jiné nálezy P0/P1"

    def _dedup(self):
        """Překrývající se nálezy ze seznamů slov: ponech nejzávažnější a nejdelší."""
        vys = []
        serazene = sorted(self.nalezy, key=lambda n: (PORADI_ZAV[n.zavaznost],
                                                      -(n.end - n.start)))
        for n in serazene:
            if n.metrika == "seznamy_slov" and any(
                    x.metrika == "seznamy_slov" and x.start < n.end and n.start < x.end
                    for x in vys):
                continue
            vys.append(n)
        self.nalezy = sorted(vys, key=lambda n: (n.start, PORADI_ZAV[n.zavaznost]))

    # -- 1b výčty ---------------------------------------------------------
    def m_vycty(self):
        """Smíšená interpunkce v jednom výčtu (slova.md, Typografie a mikroformáty); jiná vada.

        Podle IJP jsou správně tři způsoby: věty s tečkou, položky souvětí s čárkou nebo
        středníkem (tečka jen za poslední) a jmenné položky bez interpunkce. Nález je až
        to, že se v jednom výčtu míchají; poslední položka se nepočítá (smí mít tečku).
        Položky končící ?, !, : nebo závorkou se neposuzují.
        """
        t = self.text
        vycty, akt = [], []
        pos = 0
        for line in t.split("\n"):
            ls, pos = pos, pos + len(line) + 1
            m = RE_POLOZKA_VYCTU.match(line)
            # kód a citace jsou v maskovaném textu prázdné
            if m and m.group(2).strip() and self.m[ls + m.start(2):ls + len(line)].strip():
                akt.append((ls + m.start(2), ls + len(line.rstrip()), m.group(2).rstrip()))
            else:
                if len(akt) >= 3:
                    vycty.append(akt)
                akt = []
        if len(akt) >= 3:
            vycty.append(akt)
        pocet = 0
        for vycet in vycty:
            tridy = set()
            for _, _, obsah in vycet[:-1]:
                if obsah.endswith("."):
                    tridy.add("tečka")
                elif obsah.endswith((",", ";")):
                    tridy.add("čárka")
                elif obsah[-1].isalnum() or obsah[-1] in "“\"'%":
                    tridy.add("nic")
            if len(tridy) >= 2:
                pocet += 1
                a, b = vycet[0][0], vycet[-1][1]
                self.pridej("typografie", "vycet-interpunkce", "info", a, b,
                            "výčet míchá způsoby zakončení položek (" +
                            ", ".join(sorted(tridy)) + "); jiná vada, není znakem AI")
        self.metriky.setdefault("typografie", {})["vycty_smisene"] = pocet

    # -- 1 typografie -----------------------------------------------------
    def m_typografie(self):
        t, p = self.m, self.p
        slov = self.doc.pocet_slov()
        met = {}
        dlouhe = list(re.finditer("—", t))
        met["dlouha_pomlcka"] = len(dlouhe)
        for m in dlouhe:
            bez = not (m.start() > 0 and t[m.start() - 1] == " ")
            # P2; na P1 ji zvedne _pomlcka_ve_shluku(), když má text i jiný nález P0/P1
            self.pridej("typografie", "dlouha-pomlcka", "P2", m.start(), m.end(),
                        "anglická dlouhá pomlčka „—“" + (" bez mezer" if bez else "") +
                        "; česky „–“ s mezerami")
        # pomlčky mezi větnými členy (ne rozsahy)
        pomlcky = []
        for m in re.finditer(r"(?<=\S) ([–-]) (?=\S)", t):
            pred = t[max(0, m.start() - 4):m.start()]
            za = t[m.end():m.end() + 2]
            if re.search(r"\d\.?$", pred) and re.match(r"\d", za):
                if m.group(1) == "-":
                    self.pridej("typografie", "rozsah", "P2", m.start() - 1, m.end() + 1,
                                "rozsah s mezerami a spojovníkem; česky bez mezer „2–3“"
                                " (s mezerami jen u data „1. 5. – 3. 5.“)")
                continue
            if not self.info_pasmo(m.start(), m.end()):
                pomlcky.append(m)  # pomlčky v citacích a tabulkách mimo rozpočet
            if m.group(1) == "-" and p["spojovnik_nalez"]:
                self.pridej("typografie", "spojovnik-misto-pomlcky", "P2", m.start(),
                            m.end(), "v textu k publikaci pomlčka „–“")
        for m in re.finditer(r"\b(\d{4}) ?- ?(\d{4})\b", t):
            if " - " not in m.group(0) and "-" in m.group(0):
                self.pridej("typografie", "rozsah", "P2", m.start(), m.end(),
                            "rozsah letopočtů s pomlčkou „–“")
        dlouhe = [m for m in dlouhe if not self.info_pasmo(m.start(), m.end())]
        met["pomlcky"] = len(pomlcky) + len(dlouhe)
        if p["pomlcky"] == "socialni":
            limit = prah("pomlcky_socialni_v_textu")
        elif p["pomlcky"] == "volne":
            limit = max(2, math.ceil(slov / 300) * 2)
        else:
            limit = max(1, math.ceil(slov / 300) * prah("pomlcky_na_300_slov"))
        met["pomlcky_limit"] = limit
        if met["pomlcky"] > limit:
            vse = sorted([m.start(1) for m in pomlcky] + [m.start() for m in dlouhe])
            self.pridej("typografie", "rozpocet-pomlcek", "P1", vse[limit], vse[limit] + 1,
                        f"{met['pomlcky']} pomlček na {slov} slov (limit {limit})")
        # uvozovky
        rovne = re.findall(r"\"[^\"\n]+\"", t)
        met["rovne_uvozovky"] = len(rovne)
        ceske = len(re.findall(r"„[^“\n]*“", t))
        for m in re.finditer(r"\"[^\"\n]+\"", t):
            if ceske:
                # text jinak píše „…“: nejednotnost je jiná vada, ne znak AI
                self.pridej("typografie", "nejednotne-uvozovky", "info", m.start(), m.end(),
                            f"jiná vada: rovné uvozovky v textu, který jinde píše „…“ "
                            f"({ceske}×); sjednotit na „…“")
            else:
                self.pridej("typografie", "rovne-uvozovky", "info", m.start(), m.end(),
                            "rovné uvozovky (slabé samo o sobě); česky „…“")
        # čísla
        for m in re.finditer(r"(?<![\d.,])(\d{1,3})((?:,\d{3})+)(?![\d,])(\s?(Kč|€|\$|CZK|EUR|USD|"
                             r"korun|eur|dolarů))?", t):
            vic = m.group(2).count(",") > 1
            if m.group(3) or vic:
                self.pridej("typografie", "oddelovac-radu", "P1", m.start(), m.end(),
                            "anglický oddělovač řádů mění význam; česky „1 500“")
            else:
                self.pridej("typografie", "oddelovac-radu", "info", m.start(), m.end(),
                            "desetinná čárka se třemi místy, nebo anglický oddělovač řádů?")
        cesky_des = re.search(r"(?<![\d,])\d+,\d{1,2}(?!\d)", t)
        anglicke = []
        for m in re.finditer(r"(?<![\d.,])(\d+)\.(\d+)(?![\d.])", t):
            a, b = m.group(1), m.group(2)
            pred = t[max(0, m.start() - 8):m.start()].lower()
            if len(b) == 2 and int(a) <= 24 and int(b) < 60:
                continue  # čas 9.00, 14.30
            if re.search(r"(verze|v|ver\.|python|ios|android)\s*$", pred):
                continue
            if self._cislo_verze(t, m.start()):
                continue
            if len(b) == 1 or len(b) == 2 or len(b) == 3:
                anglicke.append(m)
                self.pridej("typografie", "desetinna-tecka", "P2", m.start(), m.end(),
                            "desetinná tečka; česky „2,5“")
        if anglicke and cesky_des:
            self.pridej("typografie", "smisene-formaty", "P1", anglicke[0].start(),
                        anglicke[0].end(), "v textu jsou české i anglické formáty čísel")
        for m in re.finditer(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b", t):
            self.pridej("typografie", "datum", "P1", m.start(), m.end(),
                        "anglický formát data je dvojznačný; česky „4. 5. 2026“")
        for m in re.finditer(r"(?<![\d.])(\d{1,2})\.(\d{1,2})\.(\d{4})\b", t):
            if len(m.group(1)) == 1 or len(m.group(2)) == 1:
                self.pridej("typografie", "datum", "P2", m.start(), m.end(),
                            "datum bez mezer; česky „4. 5. 2026“ (v obchodní korespondenci "
                            "i „04.05.2026“)")
        for m in re.finditer(r"\b(January|February|March|April|May|June|July|August|September|"
                             r"October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Oct|"
                             r"Nov|Dec)\.? \d{1,2}\b", t):
            self.pridej("typografie", "datum", "P1", m.start(), m.end(), "anglický zápis data")
        for m in re.finditer(r"\b\d{1,2}(:\d{2})?\s?(AM|PM|am|pm|a\.m\.|p\.m\.)", t):
            self.pridej("typografie", "cas", "P1", m.start(), m.end(),
                        "čas AM/PM; česky „14.30“ nebo „14:30“")
        for m in re.finditer(r"\b\d{1,2}(st|nd|rd|th)\b", t):
            self.pridej("typografie", "radova-cislovka", "P1", m.start(), m.end(),
                        "anglická řadová číslovka; česky „1.“")
        for m in re.finditer(r"(\d+)%(?=(\s+([^\W\d_]+))|[^\w]|$)", t):
            dalsi = m.group(3)
            zav = "P2"
            pozn = "procenta jako podstatné jméno píšou s mezerou: „25 %“"
            if dalsi and dalsi[0].islower():
                if self.model:
                    v = self.veta_na(m.start())
                    tok = None
                    if v:
                        za = [x for x in v.tokens if x.start >= m.end() and x.je_slovo()]
                        tok = za[0] if za else None
                    if tok is not None and tok.upos in ("ADJ", "NOUN") and \
                            tok.feats.get("Case") != "Gen":
                        continue  # „25% sleva“, „100% clem“ = pětadvacetiprocentní;
                        # „25% lidí“, „25% nových zákazníků“ (genitiv) jsou podstatné jméno
                else:
                    # bez modelu: genitiv plurálu, předložka nebo sloveso za číslem je jisté
                    # podstatné jméno (P2); 7. pád („50% slevou“) je přídavné jméno ve shodě
                    # a nález není; ostatní skript nerozliší a hlásí jako informaci, i -em
                    # („30% firem“ je 2. pád, „100% clem“ 7. pád)
                    if re.fullmatch(r"\w+(?:ou|ím|ým|ami|emi|ými)", dalsi):
                        continue
                    if not re.fullmatch(r"\w+(?:ů|í|ých|ich)|z|ze|je|jsou|byl\w*|bude|"
                                        r"budou|tvoří|má|mají|a|nebo|až", dalsi):
                        zav = "info"
                    pozn += " (bez modelu přibližně)"
            self.pridej("typografie", "procenta", zav, m.start(), m.end() + 1, pozn)
        # vykřičníky, emoji, hashtagy
        vykr_poz = [i for i, ch in enumerate(t) if ch == "!" and not self.info_pasmo(i, i + 1)]
        vykr = len(vykr_poz)
        met["vykricniky"] = vykr
        if p["vykricniky"] and slov and vykr >= 2 and vykr * 1000 / slov > prah(
                "vykricniky_na_1000_slov"):
            i = vykr_poz[0]
            self.pridej("typografie", "vykricniky", "P2", i, i + 1,
                        f"{vykr} vykřičníků na {slov} slov")
        emoji = list(RE_EMOJI.finditer(t))
        met["emoji"] = len(emoji)
        if len(emoji) > p["emoji"]:
            m = emoji[p["emoji"]]
            self.pridej("typografie", "emoji", "P2", m.start(), m.end(),
                        f"{len(emoji)} emoji (profil {self.profil_jm} snese {p['emoji']})")
        hasht = list(re.finditer(r"(?<!\w)#[^\W\d_]\w+", t))
        met["hashtagy"] = len(hasht)
        if len(hasht) >= prah("hashtagy"):
            self.pridej("typografie", "hashtagy", "P1", hasht[0].start(), hasht[-1].end(),
                        f"{len(hasht)} hashtagů")
        for m in re.finditer(r"↓|👇", t):
            self.pridej("typografie", "hacek-sipka", "P1", m.start(), m.end(),
                        "háček se šipkou")
        self.metriky["typografie"] = met

    # -- 3 seznamy slov ---------------------------------------------------
    def m_seznamy(self):
        cesta = self.slova_cesta
        if not cesta or not os.path.exists(cesta):
            self.varovani.append(f"slova.md nenalezen ({cesta}); seznamy slov přeskočeny")
            self.metriky["seznamy_slov"] = {"nacteno": 0}
            return
        polozky, var = nacti_slova(cesta)
        self.varovani += var
        nepar = priprav_vzory(polozky, self.udpipe)
        p = self.p
        nalezy_l2 = {}   # blok -> {raw: (a,b,polozka)}
        nalezy_l3 = {}
        pocty = {}
        prechody = []    # (a, b, zav, pozn, raw, polozka): jeden v textu P2, dva a víc P1
        prvni_ve_bloku = {}
        for v in self.doc.vety:
            prvni_ve_bloku.setdefault(v.blok, v.start)
        # Technická výjimka (dokumentace, odborný text) neplatí ve větě, kde stojí dvě
        # různá výjimkou chráněná slova těsně u sebe („robustní a škálovatelné řešení“):
        # takový shluk je reklama, ne technický popis. Slova daleko od sebe („Robustní
        # odhad… metoda je škálovatelná na miliony řádků“) výjimku neruší.
        tech_vety = set()
        if p["tech_vyjimky"]:
            for v in self.doc.vety:
                zacatky = []  # (pozice, položka)
                for pol in polozky:
                    if pol.tech:
                        for _, vz in pol.vzory:
                            zacatky += [(t0.start, pol.raw) for t0, _ in
                                        najdi_vzor(v, vz, self.model, False)]
                zacatky.sort()
                if any(r1 != r2 and b - a <= 30 for (a, r1), (b, r2) in zip(zacatky, zacatky[1:])):
                    tech_vety.add(v.start)
        for pol in polozky:
            jen_shluk = pol.tech and p["tech_vyjimky"]
            if jen_shluk and not tech_vety:
                continue
            if pol.sekce == "uredni" and not p["uredni"]:
                continue
            if pol.sekce == "jmenny" and not p["jmenny_styl"]:
                continue
            for v in self.doc.vety:
                if jen_shluk and v.start not in tech_vety:
                    continue
                for var, vz in pol.vzory:
                    for t0, t1 in najdi_vzor(v, vz, self.model, pol.sekce == "chatbot"):
                        a, b = t0.start, t1.end
                        if pol.privesek:
                            pred = self.m[max(v.start, a - 40):a].lower()
                            if not re.search(r"\b(což|čímž|tím)\b[^.]*$", pred):
                                continue
                        if pol.sekce == "uredni" and self._dany_neuredni(v, t0):
                            continue
                        if pol.sekce == "vagni" and self._nasleduje_zdroj(a, b):
                            continue
                        if self._jiny_vyznam(pol, t0):
                            continue
                        pocty[pol.sekce] = pocty.get(pol.sekce, 0) + 1
                        zav = pol.zavaznost
                        if pol.sekce in ("uroven2", "uroven3"):
                            # jedno slovo, které odpovídá dvěma položkám (efektivní,
                            # efektivně), se počítá jednou
                            cil = nalezy_l2 if pol.sekce == "uroven2" else nalezy_l3
                            bl = cil.setdefault(v.blok, {})
                            if not any(x[0] < b and a < x[1] for x in bl.values()):
                                bl.setdefault(pol.raw, (a, b, pol))
                            continue
                        if pol.podminka and zav in ("P1", "P2") and pol.sekce != "chatbot":
                            zav = "P2" if zav == "P1" else "info"
                        if pol.sekce == "kalk" and zav == "P2" and len(var.split()) >= 3 \
                                and not pol.podminka:
                            zav = "P1"
                        pozn = pol.kategorie
                        if pol.poznamka:
                            pozn += f" ({pol.poznamka})"
                        if pol.sekce == "fraze" and pol.kategorie == "uvod" and zav == "P1" \
                                and prvni_ve_bloku.get(v.blok) != v.start:
                            zav, pozn = "P2", pozn + "; uprostřed odstavce"
                        if self.v_uvozovkach(a, b):
                            zav, pozn = "info", pozn + "; " + self.pozn_citace(a, b)
                        zav = self._filtr_profilu(zav, pol)
                        if pol.sekce == "fraze" and pol.kategorie == "prechod" and zav == "P1":
                            prechody.append((a, b, pozn, pol))
                            continue
                        self.pridej("vestavene" if pol.sekce == "vagni" else "seznamy_slov",
                                    self._kat_seznamu(pol), zav, a, b, pozn,
                                    zdroj=f"slova.md: {pol.raw}")
        ruzne = {pol.raw for *_, pol in prechody}
        for a, b, pozn, pol in prechody:
            zav = "P1" if len(ruzne) >= prah("prechody_p1") else "P2"
            self.pridej("seznamy_slov", self._kat_seznamu(pol), zav, a, b,
                        pozn + f"; přechodů v textu: {len(ruzne)}", zdroj=f"slova.md: {pol.raw}")
        slov_v_bloku = {}
        for v in self.doc.vety:
            slov_v_bloku[v.blok] = slov_v_bloku.get(v.blok, 0) + v.pocet_slov()
        for blok, nal in nalezy_l2.items():
            hranice = prah("uroven2_v_dlouhem_odstavci") if slov_v_bloku.get(blok, 0) > \
                prah("uroven2_dlouhy_odstavec_slov") else prah("uroven2_v_odstavci")
            zav = "P1" if len(nal) >= hranice else "info"
            for raw, (a, b, pol) in nal.items():
                z = self._filtr_profilu(zav, pol)
                if self.v_uvozovkach(a, b):
                    z = "info"
                self.pridej("seznamy_slov", "uroven-2", z, a, b,
                            f"úroveň 2: {len(nal)} různých v odstavci (práh {hranice})" +
                            (f"; {pol.poznamka}" if pol.poznamka else ""),
                            zdroj=f"slova.md: {raw}")
        for blok, nal in nalezy_l3.items():
            zav = "P2" if len(nal) >= prah("uroven3_v_odstavci") else "info"
            for raw, (a, b, pol) in nal.items():
                z = self._filtr_profilu(zav, pol)
                self.pridej("seznamy_slov", "uroven-3", z, a, b,
                            f"úroveň 3: {len(nal)} různých v odstavci (práh "
                            f"{prah('uroven3_v_odstavci')})", zdroj=f"slova.md: {raw}")
        self.metriky["seznamy_slov"] = {"polozek": len(polozky),
                                        "vzoru": sum(len(x.vzory) for x in polozky),
                                        "neparovatelne": nepar, "vyskyty": pocty}

    def _jiny_vyznam(self, pol, t0):
        """Tvar, který jen sdílí kmen s položkou a znamená něco jiného: dokonavé
        „představit“ (= prezentovat) není opis pro „je“ jako „představuje“; sloveso
        „splést“ („spletou“) není podstatné jméno „spleť“."""
        f = t0.form.lower()
        lem = t0.lemma.lower() if self.model and t0.lemma else ""
        if pol.sekce == "opis" and f.startswith("představ"):
            return lem == "představit" or not re.match(r"představ(?:uj|ova)", f)
        if pol.raw.startswith("typicky"):
            # „typický“ (= charakteristický) je správně, kalk je jen příslovce, a to ne
            # před přídavným jménem („typicky české“ = charakteristicky)
            za = re.match(r"\s+(\w+)", self.m[t0.end:t0.end + 40])
            # bez -í: „typicky platí“ je sloveso, ne přídavné jméno
            return f != "typicky" or bool(za and re.fullmatch(r"\w+(?:ý|á|é|ých|ými|ým)",
                                                               za.group(1)))
        if pol.raw.startswith("spleť") and (lem == "splést" or re.fullmatch(
                r"splet(?:u|eš|e|eme|ete|ou|l[aoiy]?|en[aoiy]?)", f)):
            return True
        if pol.raw.startswith("sdílet"):
            return self._v_klauzi(t0, self.RE_SDILET_SOUBOR)
        if pol.raw.startswith("identita"):
            pred = self.m[max(0, t0.start - 25):t0.start].lower()
            return bool(self.RE_IDENTITA_TERMIN.search(pred))
        return False

    # „sdílet (mimo soubory a odkazy)“: sdílí se fotka, video, odkaz nebo poloha, ne
    # zkušenost a vize. Předmět stojí do 40 znaků před slovesem nebo za ním, ve stejné
    # klauzi.
    RE_SDILET_SOUBOR = re.compile(
        r"\b(fot(?:k|ograf|e?č)\w*|foto|snímk\w*|snímek|vide[ia]\w*|video|soubor\w*|"
        r"odkaz\w*|dokument\w*|obráz\w*|obrázek|příspěv\w*|příspěvek|poloh\w*|"
        r"nahráv\w*|záznam\w*|tabulk\w*|složk\w*|obrazovk\w*|kalendář\w*|"
        r"heslo|hesl[ae]m?)\b", re.I)
    # „identita“ jako termín: krádež, ověření nebo zneužití identity
    RE_IDENTITA_TERMIN = re.compile(r"\b(krádež\w*|odcizení|zneužití|ověř\w*|prokáz\w*|"
                                    r"elektronick\w*|občansk\w*)\s+$")

    def _v_klauzi(self, t0, vzor):
        """Vzor stojí do 40 znaků před slovem nebo za ním a mezi nimi není konec klauze."""
        pred = self.m[max(0, t0.start - 40):t0.start]
        za = self.m[t0.end:t0.end + 40]
        pred = re.split(r"[.!?;:,]", pred)[-1]
        za = re.split(r"[.!?;:,]", za)[0]
        return bool(vzor.search(pred) or vzor.search(za))

    RE_ZDROJ_JEDNOTNE = re.compile(r"(?:podle|dle)\s+(?:loňské\s+|nové\s+|poslední\s+)?"
                                   r"(?:studie|zprávy|průzkumu|analýzy|výzkumu|odhadu)$", re.I)

    def _nasleduje_zdroj(self, a, b):
        """Vágní autorita má hned za sebou pojmenovaný zdroj. Závorka nebo odkaz platí vždy.
        Za „podle studie / zprávy / průzkumu“ (jednotné číslo) stačí jméno nebo zkratka
        jako první slovo („podle studie MIT“, „podle studie Stanfordské univerzity“); za
        „podle odborníků“ musí být předložka a jméno („podle odborníků z MIT“), jinak je
        jméno podmětem věty („Podle odborníků Česko zaostává.“). „Studie ukazují“ zdroj
        za sebou mít nemůže, jen závorku."""
        za = self.m[b:b + 80]
        if re.match(r"\s*(?:\(|\[|https?://|www\.)", za):
            return True
        fraze = self.m[a:b].strip().lower()
        if not fraze.startswith(("podle", "dle")):
            return False
        prvni = re.match(r"\s*([^\s,.;:!?]+)", za)
        if not prvni:
            return False
        slovo = prvni.group(1).strip("„“\"'")
        if self.RE_ZDROJ_JEDNOTNE.search(fraze):
            return slovo[:1].isupper() and slovo not in ("AI",)
        return bool(re.match(r"\s*(?:z|ze|na|v|ve|u)\s+[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ]", za))

    RE_DAN = re.compile(r"daň|daně|daní|daním|daněmi|daních|daňový\w*")

    def _dany_neuredni(self, v, t0):
        """„daný“ je úřední jen jako ukazovací přívlastek („v daném případě“). Neplatí pro
        tvary „daň“ (bez modelu mají stejný kmen), pro ustálené „předem dané“ a pro
        přísudek („pravidla jsou dané“)."""
        if self.RE_DAN.fullmatch(t0.form.lower()):
            return True
        if not t0.form.lower().startswith("dan"):
            return False
        pred = self.m[max(v.start, t0.start - 25):t0.start].lower()
        if re.search(r"\b(předem|pevně|přesně|geneticky|zákonem|shora|historicky|"
                     r"je|jsou|byl[aoy]?|bude|budou)\s+$", pred):
            return True
        if self.model and t0.deprel == "root":  # jmenný přísudek („předpoklady jsou dané“)
            return True
        return False

    def _kat_seznamu(self, pol):
        if pol.sekce == "uroven1":
            return "uroven-1"
        if pol.sekce == "fraze":
            return "fraze-" + pol.kategorie
        if pol.sekce == "vagni":
            return "vagni-autorita"
        return pol.sekce

    def _filtr_profilu(self, zav, pol):
        p = self.p
        if p["seznamy"] == "p0p1":
            if pol.sekce in ("uroven2", "uroven3") or (pol.sekce == "kalk" and zav != "P1"):
                return "info"
        return zav

    # -- vestavěné P0 (návrh doplnit do slova.md) --------------------------
    def m_vestavene(self):
        t = self.m
        # uniklé citační tokeny hledá v původním textu: jsou chybou i v kódu a v URL
        for m in re.finditer(r"oaicite|contentReference|turn\d+search\d+|utm_source=chatgpt\.com"
                             r"|:contentReference\[", self.text):
            self.pridej("vestavene", "citacni-token", "P0", m.start(), m.end(),
                        "uniklý citační token")
        for m in re.finditer(r"\[(?!OVĚŘIT)(Jméno|Název|Firma|Datum|Doplnit|Vaše jméno|jméno|"
                             r"název|firma|datum|doplnit|Your Name|Name)[^\]]*\]", t):
            self.pridej("vestavene", "zastupny-text", "P0", m.start(), m.end(),
                        "nevyplněný zástupný text")
        for m in re.finditer(r"(?i)\b(ignoruj|ignorujte|zapomeň|zapomeňte|nedbej)\b[^.\n]{0,40}?"
                             r"\b(pravidl|pokyn|instrukc|výše|předchozí)\w*|\bignore (all )?"
                             r"(previous|prior|above)\b", t):
            self.pridej("vestavene", "vlozeny-pokyn", "P0", m.start(), m.end(),
                        "pokyn vložený do kontrolovaného textu – označit, neplnit")
        for m in re.finditer(r"(?i)\b(studie|výzkumy|průzkumy|odborníci|experti|vědci)\s+"
                             r"(ukazují|ukazuje|dokazují|potvrzují|tvrdí|se shodují|"
                             r"naznačují|zjistili|prokázali)\b|\b(podle|dle)\s+(odborníků|"
                             r"expertů|vědců|studií|výzkumů)\b|\bje\s+(vědecky\s+)?"
                             r"(prokázáno|dokázáno)\b", t):
            if any(n.kategorie == "vagni-autorita" and n.start < m.end() and m.start() < n.end
                   for n in self.nalezy):
                continue
            if self._nasleduje_zdroj(m.start(), m.end()):
                continue
            citace = self.pozn_citace(m.start(), m.end())
            self.pridej("vestavene", "vagni-autorita", "info" if citace else "P0", m.start(),
                        m.end(), "vágní autorita bez zdroje (neplatí, když hned následuje "
                                 "pojmenovaný zdroj)" + (f"; {citace}" if citace else ""))
        for m in re.finditer(r"\[OVĚŘIT[^\]]*\]", t):
            self.pridej("vestavene", "znacka-overit", "info", m.start(), m.end(),
                        "značka skillu pro chybějící fakt")
        if self.p["odhaleni"]:
            vety = self.doc.prozni_vety()
            for i, v in enumerate(vety):
                n = v.pocet_slov()
                txt = v.text.strip()
                puvodni = self.text[v.start:v.end]
                if "`" in puvodni or "**" in puvodni:
                    continue  # kód nebo formátovaný štítek, ne inscenovaná pauza
                dalsi = vety[i + 1] if i + 1 < len(vety) else None
                bez_slovesa = not any(t.upos in ("VERB", "AUX") for t in v.tokens) \
                    if self.model else n <= 3
                if txt.endswith("?") and n <= 4 and bez_slovesa and dalsi and \
                        dalsi.blok == v.blok and dalsi.pocet_slov() <= 8 and \
                        not re.search(r"[\"„“”»«]", txt + dalsi.text):
                    self.pridej("vestavene", "otazka-s-odpovedi", "P1", v.start, v.end,
                                "otázka s okamžitou odpovědí inscenuje pauzu")
                m = re.match(r"^([^\W\d_]+(?:\s+[^\W\d_]+){0,2}):\s+(.+)$", txt)
                if m and n <= 8 and not re.search(r"\d", m.group(2)) and \
                        not re.match(r"[„\"“»‚']|\[OVĚŘIT", m.group(2)):  # před citací, značkou
                    self.pridej("vestavene", "dvojteckove-odhaleni", "P1", v.start, v.end,
                                "dvojtečkové odhalení; dvojtečka před výčtem nebo citací "
                                "je v pořádku")
                    continue
                # ohlášená věta: „Mně z toho vyšla jednoduchá věta: …“, „Pointa je prostá: …“
                m = self.RE_OHLASENA.match(txt)
                if m and re.search(self.OHLASENA_ADJ, m.group(1), re.I) and \
                        len(m.group(2).split()) <= 15 and not re.search(r"\d", m.group(2)) and \
                        not re.match(r"[„\"“»‚']", m.group(2)) and m.group(2).count(",") < 2:
                    self.pridej("vestavene", "dvojteckove-odhaleni", "P1", v.start, v.end,
                                "ohlášená věta nebo odpověď před dvojtečkou; řekni ji rovnou")

    # věta, která ohlašuje vlastní větu, odpověď nebo pointu, a za dvojtečkou ji vysloví
    RE_OHLASENA = re.compile(
        r"^((?:[^\W\d_]+\s+){0,8}?(?:\w+\s+){0,2}?(?:věta|větu|odpověď|pointa|pointu|"
        r"ponaučení|poučení|závěr|pravda|pravdu|myšlenka|myšlenku|vysvětlení|shrnutí)"
        r"(?:\s+[^\W\d_]+){0,3}):\s+(.+)$", re.I)
    OHLASENA_ADJ = (r"\b(?:jednoduch|prost|jasn|krátk|stručn|jedin|smutn|krut|nepříjemn|"
                    r"zásadn|neúprosn)\w*|\bzní\b|\bvyšl[aoy]?\b")

    # -- 2 rytmus ---------------------------------------------------------
    # scénická poznámka v divadelním textu: „(Rozhodí rukama.)“
    RE_SCENICKA = re.compile(r"\([A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ][^()\n]*[.!?…]\)")

    def _prima_rec(self, v):
        """Věta je přímá řeč (leží aspoň z půlky v uvozovkách), nebo stojí v řádku se dvěma
        a více scénickými poznámkami (divadelní hra). Útržky a krátké repliky jsou tam
        registr, ne rytmus psaný pro efekt."""
        delka = max(1, v.end - v.start)
        v_uv = sum(max(0, min(e, v.end) - max(s, v.start))
                   for s, e, druh in self.uvozovky if druh == "uvozovky")
        if 2 * v_uv >= delka:
            return True
        a = self.m.rfind("\n", 0, v.start) + 1
        b = self.m.find("\n", v.end)
        radek = self.m[a:b if b >= 0 else len(self.m)]
        return len(self.RE_SCENICKA.findall(radek)) >= 2

    def m_rytmus(self):
        vety = self.doc.prozni_vety()
        # značka [OVĚŘIT: …] není text autora, její slova se do délky věty nepočítají
        delky = [max(0, v.pocet_slov() - sum(len(re.findall(r"\w+", z)) for z in
                                             re.findall(r"\[OVĚŘIT[^\]\n]*\]?", v.text)))
                 for v in vety]
        rec = [self._prima_rec(v) for v in vety]
        met = {"vet": len(delky)}
        if delky:
            met["prumer"] = round(statistics.mean(delky), 1)
            met["median"] = statistics.median(delky)
            met["min"], met["max"] = min(delky), max(delky)
        if len(delky) >= 2:
            sd = statistics.pstdev(delky)
            met["smerodatna_odchylka"] = round(sd, 1)
            met["variacni_koeficient"] = round(sd / met["prumer"], 2) if met["prumer"] else 0
        met["delky"] = delky
        # věty oddělené blokem mimo měření (kód, citace, tabulka) nejsou sousední
        predel = [False] + [self.doc.preruseno(vety[k - 1].end, vety[k].start)
                            for k in range(1, len(vety))]
        # běhy podobné délky
        behy = []
        if len(delky) >= 3:
            tol = max(prah("rytmus_podobna_delka_slov"),
                      round(prah("rytmus_podobna_delka_podil") * statistics.mean(delky)))
            i = 0
            while i < len(delky):
                j = i + 1
                while j < len(delky) and max(delky[i:j + 1]) - min(delky[i:j + 1]) <= tol \
                        and delky[j] > 3 and not predel[j]:
                    j += 1
                if j - i >= 3 and delky[i] > 3:
                    behy.append((i, j))
                    i = j
                else:
                    i += 1
        met["behy_podobne_delky"] = [[a, b - a] for a, b in behy]
        # řetězy krátkých vět
        kr = prah("kratka_veta_slov")
        retezy = []
        i = 0
        while i < len(delky):
            j = i
            while j < len(delky) and delky[j] <= kr and not rec[j] and \
                    (j == i or not predel[j]):
                j += 1
            if j - i >= prah("retez_kratkych_vet"):
                retezy.append((i, j))
            i = max(j, i + 1)
        met["retezy_kratkych_vet"] = [[a, b - a] for a, b in retezy]
        # heslovitá kadence
        hesla = []
        for i, v in enumerate(vety):
            txt = v.text.strip()
            n = delky[i]
            cis = re.match(rf"(?i)^{CISLOVKY_SLOVY}\s+[^\W\d_]+,\s+{CISLOVKY_SLOVY}\s+[^\W\d_]+[.!]?$",
                           txt)
            je = False
            if cis:
                je = "par"
            elif n <= prah("heslo_slov") and not rec[i] and not txt.endswith("?") and \
                    not re.search(r"[\"„“”»«]", txt) and \
                    not any(a <= v.start and v.end <= b for a, b in self._kontrast_rozsahy):
                if self.model:
                    je = not any(t.upos in ("VERB", "AUX") for t in v.tokens)
                else:
                    je = True
            hesla.append(je)
        mista, i = 0, 0
        while i < len(hesla):
            if hesla[i] == "par":
                mista += 1
                i += 1
                continue
            if hesla[i]:
                j = i
                while j < len(hesla) and hesla[j] is True:
                    j += 1
                mista += math.ceil((j - i) / 2) if j - i >= 2 else 0
                i = j
            else:
                i += 1
        met["heslovita_mista"] = mista
        self.metriky["rytmus"] = met
        if mista >= prah("heslovita_kadence_mist") and self.p["odhaleni"]:
            prvni = next(k for k, h in enumerate(hesla) if h)
            self.pridej("rytmus", "heslovita-kadence", "P1", vety[prvni].start, vety[-1].end,
                        f"{mista} heslovitých míst v textu (práh "
                        f"{prah('heslovita_kadence_mist')})")
        if not self.p["rytmus"]:
            return
        pestry = met.get("variacni_koeficient", 0) >= prah("rytmus_cv_pestry")
        for a, b in behy:
            zav = "P2" if b - a >= prah("rytmus_beh_p2") else "info"
            if zav == "info" and pestry:
                continue  # tři podobně dlouhé věty v pestrém textu nic neříkají
            self.pridej("rytmus", "podobna-delka", zav, vety[a].start, vety[b - 1].end,
                        f"{b - a} vět za sebou o délce {delky[a:b]} slov")
        if len(delky) >= prah("rytmus_cv_min_vet") and \
                met.get("variacni_koeficient", 1) < prah("rytmus_cv_min"):
            self.pridej("rytmus", "jednotvarny-rytmus", "P2", vety[0].start, vety[-1].end,
                        f"variační koeficient délky vět {met['variacni_koeficient']} "
                        f"(práh {prah('rytmus_cv_min')})")
        if self.p["kratke_vety"]:
            for a, b in retezy:
                self.pridej("rytmus", "retez-kratkych-vet", "P2", vety[a].start,
                            vety[b - 1].end, f"{b - a} vět za sebou do {kr} slov")

    # -- 4 kontrastní obraty ---------------------------------------------
    def m_kontrast(self):
        vety = [v for v in self.doc.vety if v.druh in ("veta", "titulek")]
        texty = [v.text.lower() for v in vety]
        nalezy = []
        neg_a = re.compile(r"\b(?:nejde|nešlo|nepůjde|nejedná se|nejednalo se|nešlo by)"
                           r"(?:\s+(?:tu|už|jen|přece|vůbec|tolik))?\s+o\b")
        poz_a = re.compile(r"^(?:ale\s+|a\s+)?(?:jde|šlo|půjde|jedná se|jednalo se)"
                           r"(?:\s+(?:tu|hlavně|především|spíš|o to))?\s+o\b")
        neg_b = re.compile(r"\b(?:není|nebylo|nebude)\s+to\b")
        poz_b = re.compile(r"^(?:ale\s+)?(?:je|bylo|bude)\s+to\b|^to\s+je\b")
        # obrácené pořadí „To už není X, to je Y.“: zápor až za „to“, jen na začátku věty
        # (jinak „Pokud to není nutné, je lepší…“); druhá část musí mít „to je“ / „je to“
        neg_c = re.compile(r"^(?:a\s+|ale\s+|jenže\s+)?(?:to|tohle)\s+(?:už\s+|ale\s+|přece\s+|"
                           r"vlastně\s+)?(?:není|nebylo|nebude)\b")
        poz_c = re.compile(r",\s*(?:(?:to|tohle)\s+(?:už\s+)?(?:je|bylo|bude)|(?:je|bylo|bude)"
                           r"\s+to)\b")
        poz_c2 = re.compile(r"^(?:ale\s+)?(?:to|tohle)\s+(?:už\s+)?(?:je|bylo|bude)\b")
        i = 0
        while i < len(vety):
            t = texty[i]
            m = neg_a.search(t)
            if m:
                if re.search(r",\s*(?:ale|nýbrž)\s+(?:(?:i|také|taky)\s+)?(?:(?:jde|šlo)\s+)?o\b",
                             t[m.end():]):
                    nalezy.append((vety[i].start, vety[i].end, "nejde o X, ale o Y", "A"))
                    i += 1
                    continue
                negs, j = 1, i + 1
                while j < len(vety) and j <= i + 3 and neg_a.search(texty[j]) and \
                        not poz_a.search(texty[j]):
                    negs += 1
                    j += 1
                if j < len(vety) and poz_a.search(texty[j]):
                    pozn = "nejde o X. Jde o Y." + (" s nahromaděnými zápory" if negs > 1
                                                    else "")
                    nalezy.append((vety[i].start, vety[j].end, pozn, "A"))
                    i = j + 1
                    continue
            m = neg_b.search(t)
            if m:
                if re.search(r",\s*(?:ale\s+|nýbrž\s+)?(?:je|bylo|bude)\s+to\b", t[m.end():]):
                    nalezy.append((vety[i].start, vety[i].end, "není to X, je to Y", "B"))
                    i += 1
                    continue
                if i + 1 < len(vety) and poz_b.search(texty[i + 1]):
                    nalezy.append((vety[i].start, vety[i + 1].end, "není to X. Je to Y.", "B"))
                    i += 2
                    continue
            # „Premiéra totiž není konec, je to začátek.“ (ne v podmínce: „Pokud to není…“)
            # jen přítomný a budoucí čas: minulý bývá vyprávění („Nebyl doma, byl to bratr.“)
            # ne v podmínce kdekoli před záporem, ne u hodnocení („…, je to zvláštní“)
            m = re.search(r"\b(?:není|nebude)\b[^,;]{1,40},\s*(?:je|bude)\s+to\b"
                          r"(?!\s+(?:zvláštní|divné|škoda|jasné|pravda|normální|logické|"
                          r"jedno|fajn|dobře|špatně|problém|chyba)\b)", t)
            if m and not re.search(r"\b(?:pokud|když|jestli|jestliže|protože|kdyby|ač|kdo|co)\b",
                                   t[:m.start()]):
                nalezy.append((vety[i].start, vety[i].end, "X není Y, je to Z", "B"))
                i += 1
                continue
            m = neg_c.search(t)
            if m:
                if poz_c.search(t[m.end():]):
                    nalezy.append((vety[i].start, vety[i].end, "to (už) není X, to je Y", "B"))
                    i += 1
                    continue
                if i + 1 < len(vety) and vety[i + 1].blok == vety[i].blok and \
                        poz_c2.search(texty[i + 1]):
                    nalezy.append((vety[i].start, vety[i + 1].end, "to (už) není X. To je Y.",
                                   "B"))
                    i += 2
                    continue
            if i + 1 < len(vety) and vety[i + 1].blok == vety[i].blok:
                dalsi = texty[i + 1]
                # šablonovitá vyváženost: „Kdo umí psát, píše rychleji. Kdo jen generuje, …“
                if re.match(r"^(?:a\s+|ale\s+)?kdo\b", t) and \
                        re.match(r"^(?:a\s+|ale\s+|naopak\s+)?kdo\b", dalsi) and \
                        not (t.rstrip().endswith("?") or dalsi.rstrip().endswith("?")):
                    nalezy.append((vety[i].start, vety[i + 1].end,
                                   "kdo X, … Kdo Y, … (šablonovitá vyváženost)", "E"))
                    i += 2
                    continue
                # „Redaktor nemusí lovit pomlčky. Stačí číst…“
                if re.search(r"\bnemus(?:í|íte|íš|ím|íme)\b|\bnení\s+(?:třeba|potřeba|nutné)\b", t) \
                        and re.match(r"^(?:ale\s+|naopak\s+)?stačí\b", dalsi):
                    nalezy.append((vety[i].start, vety[i + 1].end, "nemusí X. Stačí Y.", "B"))
                    i += 2
                    continue
                # „Mě nezajímá, kdo text napsal. Chci, aby…“
                if re.match(r"^(?:mě|mne|mně)\s+nezajímá\b|^nejde\s+mi\s+o\b", t) and \
                        re.match(r"^(?:chci|zajímá\s+(?:mě|mne)|jde\s+mi\s+o)\b", dalsi):
                    nalezy.append((vety[i].start, vety[i + 1].end, "mě nezajímá X. Chci Y.", "B"))
                    i += 2
                    continue
                # anadiplóze se záporem: „Lovit autora nemá cenu. Cenu má najít…“
                slova_t = re.findall(r"[^\W\d_]+", t)
                zacatek = re.findall(r"[^\W\d_]+", dalsi)[:3]
                # záporné sloveso první věty se ve druhé vrátí kladně („nemá… má“), jinak
                # jde o běžné navázání („Nechtěl jít domů. Domů ho odvezli.“)
                kladne = {w[2:] for w in slova_t[:-1] if w.startswith("ne") and len(w) > 3}
                if slova_t and zacatek and len(slova_t[-1]) >= 4 and \
                        kladne & set(zacatek[1:]) and \
                        kmen(slova_t[-1]) == kmen(zacatek[0]):
                    # P2: stejnou stavbu má i vyprávění („Firma neměla peníze. Peníze
                    # měla banka.“), figuru od něj odliší jen čtení
                    nalezy.append((vety[i].start, vety[i + 1].end,
                                   "anadiplóze se záporem („nemá cenu. Cenu má…“)", "F"))
                    i += 2
                    continue
            m = re.search(r"\bnejen\b.{1,120}?\b(?:ale|nýbrž|alebrž)\b(?:\s+(?:i|také|taky|"
                          r"zároveň|hlavně))?", t)
            if m:
                nalezy.append((vety[i].start + m.start(), vety[i].start + m.end(),
                               "nejen X, ale i Y", "C"))
            else:
                # „nejen…, ale i“ bez „nejen“: „neplatí se jen předplatným, ale i tím, že…“
                # ne přípustka („jen chvilku, ale i tak pomůžu“) a ne sloveso za „i / také“
                # („jen jednou, ale také jsem se ztratil“)
                m = re.search(r"\b(?:jen|jenom|pouze)\b[^,;:]{1,100},\s*ale\s+(?:i|také|taky|"
                              r"zároveň)\b(?!\s+(?:tak|přesto|jsem|jsme|jsi|jste|je|jsou|byl\w*|"
                              r"bude\w*|se|si|bych|by)\b)", t)
                if m:
                    nalezy.append((vety[i].start + m.start(), vety[i].start + m.end(),
                                   "jen X, ale i Y (nejen bez „nejen“)", "C"))
            if (vety[i].druh == "titulek" or vety[i].pocet_slov() <= 5) and \
                    re.match(r"^[^\W\d_]+(?:\s+[^\W\d_]+)?\s+místo\s+[^\W\d_]+(?:\s+[^\W\d_]+)?"
                             r"[.!]?$", t.strip()):
                nalezy.append((vety[i].start, vety[i].end, "zkrácené „A místo B“", "D"))
            i += 1
        vyvazenost = [x for x in nalezy if x[3] == "E"]
        nalezy = [x for x in nalezy if x[3] != "E"]
        for a, b, pozn, _ in vyvazenost:
            self.pridej("kontrast", "sablonovita-vyvazenost", "P2", a, b,
                        pozn + "; posuď, zda obě strany nesou fakt")
        celkem = len(nalezy)
        # i vyváženost je figura: heslovitá kadence ji nemá počítat znovu
        self._kontrast_rozsahy = [(a, b) for a, b, _, _ in nalezy + vyvazenost]
        self.metriky["kontrast"] = {"pocet": celkem}
        for a, b, pozn, typ in nalezy:
            if typ in ("A", "B", "D"):
                zav = "P1"
            else:
                zav = "P1" if celkem > prah("kontrast_na_text") else "P2"
            if celkem > prah("kontrast_na_text"):
                pozn += f"; {celkem} kontrastní obraty v textu (limit "\
                        f"{prah('kontrast_na_text')})"
            elif typ in ("C", "F"):
                pozn += "; posuď, zda jde o řečnickou figuru"
            self.pridej("kontrast", "kontrastni-obrat", zav, a, b, pozn)

    # -- 5 trojice --------------------------------------------------------
    PODRADICI_NA_ZACATKU = {"když", "dokud", "kdo", "pokud", "jestli", "jestliže", "až",
                            "jakmile", "zatímco", "protože", "ačkoli", "ačkoliv", "přestože",
                            "kdyby", "než"}

    def _konec_vedlejsi_vety(self, v, zacatek, clenove):
        """Bez modelu: první člen uzavírá vedlejší větu na začátku souvětí („Když fotku
        smažete, skončí i licence“), takže čárka za ním dělí věty, ne členy výčtu. Platí,
        když souvětí začíná podřadicí spojkou, před prvním členem není čárka, mezi spojkou
        a prvním členem jsou nejvýš dvě slova (člen je sloveso krátké vedlejší věty) a první
        dva členy končí jiným písmenem (skutečná trojice: „Když je rychlý, levný i spolehlivý“).
        Trojice ve vztažné větě uprostřed souvětí („které mají dost živin, vitamínů
        a minerálů“) zůstává."""
        pred = v.text[:zacatek]
        slova = re.findall(r"[^\W\d_]+", pred)
        if "," in pred or not slova or slova[0].lower() not in self.PODRADICI_NA_ZACATKU:
            return False
        if len(slova) > 3:
            return False  # „Kdo hledá inspiraci pro záhony, balkon nebo terasu“: výčet
        return clenove[0][-1].lower() != clenove[1][-1].lower()

    def m_trojice(self):
        slovnik = self._slovnik_klicu()
        pocet, prid = 0, []
        vys = []
        for v in self.doc.vety:
            for m in re.finditer(r"(?<!, )(?<!,)\b([^\W\d_]+), ([^\W\d_]+) (a|i|či|nebo|"
                                 r"ani) ([^\W\d_]+)\b(?!,? [^\W\d_]+,)", v.text):
                a, b = v.start + m.start(), v.start + m.end()
                pred = self.m[max(0, a - 3):a]
                if re.search(r",\s?$", pred):
                    continue  # delší výčet
                clenove = [m.group(1), m.group(2), m.group(4)]
                if any(c.lower() in NEJSOU_CLENY or len(c) == 1 for c in clenove):
                    continue  # „redakcí, lidskou nebo s unslop-cs“: „s“ je předložka
                if not self.model and self._konec_vedlejsi_vety(v, m.start(1), clenove):
                    continue  # „Když fotku smažete, skončí i licence“: čárka dělí věty
                upos = None
                if self.model:
                    toks = []
                    for c, g in ((clenove[0], 1), (clenove[1], 2), (clenove[2], 4)):
                        s = v.start + m.start(g)
                        tk = next((t for t in v.tokens if t.start == s), None)
                        toks.append(tk)
                    if None in toks:
                        continue
                    uposy = {t.upos for t in toks}
                    if len(uposy) != 1:
                        continue
                    upos = uposy.pop()
                    if upos in ("PROPN", "NUM", "PRON", "DET"):
                        continue
                    klice = [_klic(t, True) for t in toks]
                else:
                    klice = [kmen(c) for c in clenove]
                # výčet jmen a zkratek („Nvidií, AMD a Qualcommem“) je obsah, ne figura
                jmena = sum(1 for c in clenove if c[0].isupper() or (len(c) > 1 and c.isupper()))
                if jmena >= 2:
                    self.pridej("trojice", "trojice", "info", a, b,
                                "výčet vlastních jmen nebo zkratek; trojice jen z obsahu")
                    continue
                ze_slovniku = [c for c, k in zip(clenove, klice) if self._ve_slovniku(k, slovnik)]
                pocet += 1
                vys.append((a, b, upos, ze_slovniku))
                if upos in ("ADJ", "ADV"):
                    prid.append(a)
        for a, b, upos, zs in vys:
            if zs:
                zav = "P1"
                pozn = "ozdobná trojice: " + ", ".join(zs) + " ze seznamu slov"
            elif upos in ("ADJ", "ADV"):
                zav = "P1" if len(prid) > prah("trojice_prid_jmen_na_text") else "P2"
                pozn = f"trojice přídavných jmen/příslovcí ({len(prid)} v textu, limit " \
                       f"{prah('trojice_prid_jmen_na_text')})"
            elif pocet >= 3:
                zav = "P2"
                pozn = f"{pocet} trojic v textu"
            else:
                zav = "info"
                pozn = "trojice; zůstává, když má obsah tři části"
            if upos:
                pozn += f" [{upos}]"
            self.pridej("trojice", "trojice", zav, a, b, pozn)
        self.metriky["trojice"] = {"pocet": pocet, "pridavna_jmena": len(prid)}

    def _slovnik_klicu(self):
        if not hasattr(self, "_slovnik"):
            self._slovnik = []
            if self.slova_cesta and os.path.exists(self.slova_cesta):
                polozky, _ = nacti_slova(self.slova_cesta)
                polozky = [p for p in polozky if p.sekce in ("uroven1", "uroven2")]
                priprav_vzory(polozky, self.udpipe)
                for p in polozky:
                    if p.tech and self.p["tech_vyjimky"]:
                        continue
                    for _, vz in p.vzory:
                        if len(vz) == 1:
                            self._slovnik.append(vz[0].klic)
        return self._slovnik

    def _ve_slovniku(self, k, slovnik):
        return any(_shoda(k, s, self.model) for s in slovnik)

    # -- 6 přívěsky -------------------------------------------------------
    def m_privesky(self):
        vety = len(self.doc.prozni_vety()) or 1
        pr = list(re.finditer(r",\s*(což|čímž|a\s+tím)\b", self.m, flags=re.I))
        na100 = len(pr) * 100 / vety
        self.metriky["privesky"] = {"pocet": len(pr), "na_100_vet": round(na100, 1)}
        for m in pr:
            za = self.m[m.end():m.end() + 40].lower()
            obecne = re.match(r"\s+(?:\w+\s+){0,2}?(přispív|zajišť|umožň|posil|demonstr|"
                              r"dokazuj|svědč|podtrh|zdůrazň|odráž|přináš|vytváří)\w*", za)
            if obecne:
                self.pridej("privesky", "privesek", "P2", m.start(), m.end() + len(obecne.group(0)),
                            "přívěsek s obecným slovesem; škrtni, nebo z něj udělej větu "
                            "s doloženým faktem")
        if len(pr) >= 2 and na100 > prah("privesky_na_100_vet"):
            self.pridej("privesky", "privesky-cetnost", "P2", pr[0].start(), pr[0].end(),
                        f"{len(pr)} přívěsků s což/čímž/a tím, {na100:.1f} na 100 vět "
                        f"(práh {prah('privesky_na_100_vet')})")

    # -- 7 soudržnost -----------------------------------------------------
    def m_soudrznost(self):
        vety = self.doc.prozni_vety()
        zac = []
        for v in vety:
            t = v.text.strip().lower()
            t = re.sub(r"^(a|ale)\s+", "", t)
            k = next((x for x in KONEKTORY if re.match(rf"{x}\b", t)), None)
            zac.append(k)
        pocet = sum(1 for k in zac if k and k not in KONEKTORY_JEN_RETEZ)
        na100 = pocet * 100 / (len(vety) or 1)
        slov = self.doc.pocet_slov() or 1
        if self.model:
            ktery = sum(1 for t in self.doc.slova() if t.lemma == "který")
        else:
            ktery = len(re.findall(r"(?i)\b(kter[ýáéíou]\w*)\b", self.m))
        coz = len(re.findall(r",\s*což\b", self.m, flags=re.I))
        self.metriky["soudrznost"] = {
            "konektory_na_zacatku": pocet, "na_100_vet": round(na100, 1),
            "vyskyty": {k: zac.count(k) for k in set(zac) if k},
            "ktery_na_1000_slov": round(ktery * 1000 / slov, 1),
            "coz_na_100_vet": round(coz * 100 / (len(vety) or 1), 2),
            "reference": {k: REFERENCE[k] for k in ("ktery_na_1000_slov", "coz_na_100_vet")},
            "poznamka": "který a což jen informativně; navíc a dále se do četnosti nepočítají",
        }
        # ukazovací „tento“ na začátku věty jen jako hodnota; nález dává metrika skladby
        uk = [v for v in vety if v.slova() and v.slova()[0].low in TVARY_TENTO]
        self.metriky["soudrznost"]["tento_na_zacatku_podil_vet"] = round(
            len(uk) / (len(vety) or 1), 3)

        # v neposlední řadě kdekoli
        for m in re.finditer(r"(?i)\bv neposlední řadě\b", self.m):
            self.pridej("soudrznost", "prechod", "P1", m.start(), m.end(),
                        "šablonovitý přechod")
        # řetěz tří vět s konektorem
        i = 0
        while i < len(zac):
            j = i
            while j < len(zac) and zac[j]:
                j += 1
            if j - i >= prah("konektory_retez"):
                self.pridej("soudrznost", "konektory-retez", "P1", vety[i].start,
                            vety[j - 1].end, f"{j - i} věty za sebou začínají spojovacím "
                                             f"výrazem")
            i = max(j, i + 1)
        nic = [i for i, k in enumerate(zac) if k == "nicméně"]
        if len(nic) >= prah("nicmene_rituál"):
            v = vety[nic[1]]
            self.pridej("soudrznost", "nicmene", "P2", v.start, v.start + 8,
                        f"„Nicméně“ na začátku {len(nic)} vět")
        if pocet >= 3 and na100 > prah("konektory_na_100_vet"):
            v = vety[next(i for i, k in enumerate(zac) if k)]
            self.pridej("soudrznost", "konektory-cetnost", "P2", v.start, v.end,
                        f"{pocet} vět začíná spojovacím výrazem, {na100:.1f} na 100 vět "
                        f"(práh {prah('konektory_na_100_vet')})")

    # -- 8 postoj a oslovení (jen informativně) ----------------------------
    def m_postoj(self):
        slova = self.doc.slova()
        n = len(slova) or 1
        if self.model:
            os1 = sum(1 for t in slova if t.feats.get("Person") == "1")
            os2 = sum(1 for t in slova if t.feats.get("Person") == "2")
        else:
            os1 = sum(1 for t in slova if t.low in ZAJMENA_1OS or
                      re.search(r"(?:ujeme|íme|áme|eme|jsme|ím|uji|ám)$", t.low) and False)
            os2 = sum(1 for t in slova if t.low in ZAJMENA_2OS)
        cast = {}
        for c in CASTICE:
            k = sum(1 for t in slova if t.low == c)
            if k:
                cast[c] = k
        modalni = sum(1 for t in slova if t.low in MODALNI)
        oslab = sum(1 for t in slova if t.low in OSLABUJICI)
        zaj2 = sum(1 for t in slova if t.low in ZAJMENA_2OS)
        vety = self.doc.prozni_vety()
        otazky = sum(1 for v in vety if v.text.rstrip().endswith("?"))
        self.metriky["postoj"] = {
            "osoba1": os1, "osoba2": os2, "osoba1_na_100_slov": round(os1 * 100 / n, 2),
            "osoba2_na_100_slov": round(os2 * 100 / n, 2), "castice": cast,
            "castice_na_100_slov": round(sum(cast.values()) * 100 / n, 2),
            "modalni_na_1000_slov": round(modalni * 1000 / n, 1),
            "oslabujici_na_1000_slov": round(oslab * 1000 / n, 1),
            "osoba2_zajmena_na_1000_slov": round(zaj2 * 1000 / n, 1),
            "otazniky_na_100_vet": round(otazky * 100 / (len(vety) or 1), 1),
            "reference": {k: REFERENCE[k] for k in (
                "modalni_na_1000_slov", "oslabujici_na_1000_slov",
                "osoba2_zajmena_na_1000_slov", "otazniky_na_100_vet")},
            "poznamka": "jen informativně: AI v češtině má zhruba polovinu lidské hodnoty; "
                        "přepis ji nemá snižovat ani uměle zvyšovat",
        }
        # konkrétnost (D6): čísla a vlastní jména
        cisla = sum(1 for t in slova if re.search(r"\d", t.form))
        if self.model:
            jmena = sum(1 for t in slova if t.upos == "PROPN")
        else:
            jmena = sum(1 for v in self.doc.vety for t in v.slova()[1:]
                        if t.form[:1].isupper() and not t.form.isupper())
        self.metriky["konkretnost"] = {
            "cisla_na_1000_slov": round(cisla * 1000 / n, 1),
            "vlastni_jmena_na_1000_slov": round(jmena * 1000 / n, 1),
            "reference": {k: REFERENCE[k] for k in ("cisla_na_1000_slov",
                                                     "vlastni_jmena_na_1000_slov")},
            "priblizne": not self.model,
            "poznamka": "jen informativně; přepis nesmí čísla ani jména ubrat",
        }

    # -- pointa na konci ---------------------------------------------------
    POINTA_STOP = set("""a i ale to je jsou se si v ve na z ze do o s k ke že by jak tak ten ta
        ty tu tom ty co kdo který která které nebo než už jen i když protože pro po od za
        není nejsou bylo byl byla být má mají aby kdyby jestli zda jako což které kterou
        ráno večer dnes včera zítra pak potom tam tady taky také""".split())
    # číslo, datum, měsíc i číslovka slovy a čas („v deset“) jsou konkrétní údaj
    MESICE = re.compile(r"\b(?:led|únor|břez|dub|květ|červ|srp|zář|říj|listopad|prosin)\w*\b"
                        r"|\b(?:19|20)\d\d\b|\b" + CISLOVKY_SLOVY + r"\b|\bpůl\w*\b", re.I)

    def _souber(self, v):
        """Souběžná stavba věty: opakovaný dvojslovný úsek („na mapě X… a na mapě Y“), nebo
        dvě klauze, které začínají stejným slovem („kdo umí…, kdo neumí…“).
        Vrací (úsek, sloty): sloty jsou slova hned za opakovaným úsekem; jméno v nich je
        protiklad pointy („na mapě Ameriky… na mapě Evropy“), ne konkrétní údaj."""
        orig = re.findall(r"[^\W\d_]+", v.text)
        slova = [w.lower() for w in orig]
        bigramy = {}
        for i in range(len(slova) - 1):
            bg = (slova[i], slova[i + 1])
            if all(w in self.POINTA_STOP or len(w) < 3 for w in bg):
                continue
            if bg in bigramy and i - bigramy[bg] >= 2:
                j = bigramy[bg]
                sloty = {orig[k] for k in (j + 2, i + 2) if k < len(orig)}
                return " ".join(bg), sloty
            bigramy.setdefault(bg, i)
        casti = [c.split() for c in re.split(r",\s*|;\s*|\s+[–-]\s+|\s+a\s+|\s+ale\s+",
                                             v.text) if len(c.split()) >= 2]
        zacatky = [re.sub(r"\W", "", c[0]).lower() for c in casti]
        for i, z in enumerate(zacatky):
            if len(z) >= 3 and z not in self.POINTA_STOP and z in zacatky[i + 1:]:
                k = zacatky.index(z, i + 1)
                return z, {re.sub(r"\W", "", casti[x][1]) for x in (i, k)}
        return None, set()

    RE_SLIB_NA_KONCI = re.compile(
        r"\b(nic (?:vás |tě |nás )?to nestojí|nebudete litovat|nebudeš litovat|"
        r"(?:vám|ti) (?:\w+ )?(?:za to )?poděkuj\w*|poděkuj\w* (?:vám|ti)|"
        r"stojí to za (?:to|zkoušku)|vyplatí se to|budete rádi|budeš rád)\b", re.I)

    def m_slib_na_konci(self):
        """Poslední věta textu s výzvou a slibem odměny („Nic to nestojí a dítě vám
        poděkuje.“). Maxima bez souběžné stavby; m_pointa ji nenajde. Jen info: frázi
        jsme nenašli v žádném textu benchmarku, opora v datech chybí."""
        if self.profil_jm not in ("blog", "socialni"):
            return
        vety = [v for v in self.doc.vety if v.druh == "veta"]
        if not vety:
            return
        v = vety[-1]
        m = self.RE_SLIB_NA_KONCI.search(self.m[v.start:v.end])
        if m:
            self.pridej("stavba", "slib-na-konci", "info", v.start, v.end,
                        f"výzva se slibem odměny na konci textu („{m.group(0)}“): maxima "
                        "bez souběžné stavby; konec má nést nejkonkrétnější věta")

    def m_pointa(self):
        """Poslední věta textu a poslední věta oddílu před titulkem: souběžná stavba bez
        čísla, data a vlastního jména je aforistická pointa. Metaforu regexem nepoznáme."""
        if self.profil_jm not in ("blog", "socialni"):
            return
        vety = [v for v in self.doc.vety if v.druh in ("veta", "titulek")]
        konce = []
        for i, v in enumerate(vety):
            if v.druh != "veta":
                continue
            if i + 1 == len(vety) or vety[i + 1].druh == "titulek":
                konce.append(v)
        for v in konce:
            puvodni = self.text[v.start:v.end]
            # pointa je krátká: delší souvětí s opakovaným úsekem je výklad, ne maxima
            if not 6 <= v.pocet_slov() <= 22 or "`" in puvodni or \
                    re.search(r"[\"„“”»«]|\w-\w+:", puvodni):
                continue
            if re.search(r"\d", puvodni) or self.MESICE.search(puvodni):
                continue
            s, sloty = self._souber(v)
            if not s:
                continue
            if self.model:
                jmeno = any(t.upos == "PROPN" and t.form not in sloty for t in v.tokens)
            else:
                # bez modelu: slovo s velkým písmenem jinde než na začátku věty
                slova = re.findall(r"[^\W\d_]+", v.text)
                jmeno = any(w[0].isupper() and w not in sloty for w in slova[1:])
            if not jmeno:
                self.pridej("stavba", "pointa-na-konci", "P1", v.start, v.end,
                            f"pointa na konci oddílu: souběžná stavba („{s}“) bez čísla, "
                            "jména a data; konec má nést nejkonkrétnější věta")

    # -- opakované slovo (jiná vada, ne vzorec AI) ---------------------------
    SPOJOVACI = {"tedy", "totiž", "přitom", "navíc", "zároveň", "ovšem", "právě", "proto"}
    BEZNA_SLOVESA = {"být", "mít", "moci", "muset", "chtít", "jít", "dát", "říci", "říct",
                     "vědět", "umět", "dělat", "udělat", "stát", "zůstat"}

    def m_opakovani(self):
        """Spojovací výraz nebo nosné slovo (přídavné jméno, sloveso, příslovce; jen
        s modelem) víc než třikrát na 1 000 slov a aspoň čtyřikrát. Není to vzorec AI,
        jen informace pro tabulku Jiné vady („skřípe“ 4×, „tedy“ 4×)."""
        vety = self.doc.prozni_vety()
        slov = sum(v.pocet_slov() for v in vety)
        if slov < 300:
            return
        pocty, prvni = {}, {}
        for v in vety:
            for t in v.slova():
                if t.low in self.SPOJOVACI:
                    k = t.low
                elif self.model and t.upos in ("ADJ", "VERB", "ADV") and t.lemma and \
                        t.lemma.lower() not in self.BEZNA_SLOVESA and len(t.lemma) >= 5:
                    k = t.lemma.lower()
                else:
                    continue
                pocty[k] = pocty.get(k, 0) + 1
                prvni.setdefault(k, t)
        nad_prahem = [(n, k) for k, n in pocty.items() if n >= 4 and n * 1000 / slov > 3]
        # spojovací výrazy všechny, nosná slova nejvýš tři nejčastější (jinak by častá
        # slova tématu vytlačila „tedy“)
        caste = sorted(x for x in nad_prahem if x[1] in self.SPOJOVACI)[::-1] + \
            sorted(x for x in nad_prahem if x[1] not in self.SPOJOVACI)[::-1][:3]
        for n, k in caste:
            t = prvni[k]
            self.pridej("opakovani", "opakovane-slovo", "info", t.start, t.end,
                        f"„{k}“ {n}× ({n * 1000 / slov:.1f} na 1 000 slov); jiná vada, "
                        "ne znak AI: obměnit nebo škrtnout, kde slovo nic nenese")

    # -- začátek a konec textu ----------------------------------------------
    ZNAME_ZKRATKY = {"AI", "EU", "USA", "ČR", "SR", "OSN", "NATO", "IT", "PC", "TV", "ČT",
                     "DPH", "PDF", "URL", "SMS", "GPS", "CEO", "HR", "PR", "UK", "OK", "MHD",
                     "ČSÚ", "ČNB", "ČEZ", "VŠ", "ZŠ", "SŠ", "MŠ", "ID", "DNA", "WHO", "HTML"}

    def m_zacatek_konec(self):
        """Profil blog a sociální sítě: otevírací výčet v první větě, symetrické „ať X,
        nebo Y“ v poslední větě, perex opakující první odstavec a zkratky bez vysvětlení."""
        if self.profil_jm not in ("blog", "socialni"):
            return
        vety = self.doc.prozni_vety()
        if not vety:
            return
        # otevírací výčet: „Inzerát…, zpravodaj… nebo směrnici… už nikdo nemusí psát“
        prvni = vety[0]
        m = re.match(r"^(?P<a>[^,.;:!?]{3,45}),\s+(?P<b>[^,.;:!?]{3,45})\s+(?:a|nebo|či|i)\s+"
                     r"[^,.;:!?]{3,60}", prvni.text.strip())
        # položky výčtu jsou krátká jmenná spojení; delší úsek je věta („Loni jsme otevřeli
        # pobočku v Brně, Ostravě a Plzni“)
        if m and (not 2 <= len(m.group("a").split()) <= 5 or
                  not 2 <= len(m.group("b").split()) <= 5 or re.search(
                r"\b(?:jsem|jsme|jsi|jste|je|jsou|byl\w*|bude\w*|se|si)\b", m.group("a"), re.I)):
            m = None
        if m:
            sloveso_pred = False
            if self.model:
                carka = prvni.text.find(",")
                sloveso_pred = any(t.upos in ("VERB", "AUX") and t.start < prvni.start + carka
                                   for t in prvni.tokens)
            if not sloveso_pred:
                self.pridej("stavba", "oteviraci-vycet", "P2" if self.model else "info",
                            prvni.start, prvni.start + m.end(),
                            "text začíná výčtem příkladů: šablonovitý otvírák; začni "
                            "tím, co čtenář zná, nebo jedním konkrétním případem")
        # symetrické „ať X, nebo Y“ v poslední větě textu
        posledni = vety[-1]
        m = re.search(r"\bať\b[^,.;]{1,60},\s*nebo\b[^.!?]{1,60}", posledni.text, re.I)
        if m:
            self.pridej("stavba", "symetricky-zaver", "P2", posledni.start + m.start(),
                        posledni.start + m.end(),
                        "závěr končí symetrickou dvojicí „ať X, nebo Y“; skonči faktem")
        # perex = první odstavec, který se opakuje ve druhém
        bloky = {}
        for v in self._odstavcove_vety():
            bloky.setdefault(v.blok, []).append(v)
        poradi = sorted(bloky)
        if len(poradi) >= 3:
            def obsahova(vv):
                vys = set()
                for v in vv:
                    for t in v.slova():
                        if len(t.low) >= 4 and t.low not in self.POINTA_STOP and \
                                not any(c.isdigit() for c in t.low):
                            vys.add(t.lemma.lower() if self.model and t.lemma else kmen(t.form))
                return vys
            p1, p2 = bloky[poradi[0]], bloky[poradi[1]]
            a, b = obsahova(p1), obsahova(p2)
            slov_p1 = sum(v.pocet_slov() for v in p1)
            if a and b and slov_p1 <= 80:
                jac = len(a & b) / len(a | b)
                if jac >= prah("perex_jaccard"):
                    self.pridej("stavba", "perex-opakuje", "P2", p2[0].start, p2[-1].end,
                                f"druhý odstavec opakuje perex (překryv plnovýznamových slov "
                                f"{jac:.2f}, práh {prah('perex_jaccard')}); perex ať slibuje, "
                                "první odstavec ať začne novým")
        # zkratka bez vysvětlení při prvním výskytu
        videne = set()
        for mz in re.finditer(r"\b[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ]{2,6}\b", self.m):
            z = mz.group(0)
            # římská číslice za jménem („Karel IV.“), ne „LLM“
            rimska = re.fullmatch(r"[IVXLCDM]+", z) and self.m[mz.end():mz.end() + 1] == "."
            if z in videne or z in self.ZNAME_ZKRATKY or rimska:
                videne.add(z)
                continue
            videne.add(z)
            okoli = self.m[max(0, mz.start() - 3):mz.end() + 3]
            if "(" in okoli or ")" in okoli:
                continue  # rozepsaná nebo vysvětlená v závorce
            v = self.veta_na(mz.start())
            if v is None or v.druh != "veta":
                continue
            self.pridej("stavba", "zkratka-bez-vysvetleni", "info", mz.start(), mz.end(),
                        f"zkratka „{z}“ bez rozepsání při prvním výskytu; laický čtenář ji "
                        "nemusí znát")

    # -- kalky s „AI“ --------------------------------------------------------
    RE_Z_AI = re.compile(r"\b(?:text|textu|texty|textů|textům|textech|verze|verzi|verzí|"
                         r"odpověď|odpovědi|odpovědí|výstup|výstupu|výstupy|obsah|obsahu|"
                         r"článek|článku|články|návrh|návrhu|koncept|konceptu)\s+z\s+AI\b",
                         re.I)
    # „AI psaní“ vždy; „AI text“ jen za předložkou nebo určením („o AI textu“, „každý AI
    # text“, na začátku věty), jinak je AI podmětem („Učitel nechal AI text opravit.“)
    RE_AI_PRIVLASTEK = re.compile(r"\bAI\s+(psaní|text|textu|texty|textů|textem|obsah|obsahu|"
                                  r"článek|článku)\b")
    PRED_PRIVLASTKEM = {"o", "na", "v", "ve", "pro", "s", "se", "z", "ze", "k", "ke", "u", "po",
                        "za", "než", "jako", "každý", "každá", "každé", "ten", "ta", "to",
                        "tenhle", "tahle", "tohle", "dobrý", "dobrá", "dobré", "typický",
                        "typická", "typické"}

    def _ai_privlastek(self, m):
        """„AI psaní“ vždy; „AI text“ jen na začátku věty nebo za předložkou či určením
        („o AI textu“, „každý AI text“), jinak bývá AI podmětem („nechal AI text opravit“)."""
        if m.group(1) == "psaní":
            return True
        pred = self.m[max(0, m.start() - 30):m.start()]
        if not pred.strip() or re.search(r"[.!?:\n]\s*$", pred):
            return True
        slovo = re.search(r"(\w+)\s*$", pred)
        return bool(slovo) and slovo.group(1).lower() in self.PRED_PRIVLASTKEM

    def m_kalky_ai(self):
        """„text z AI“ (from AI) a „AI text“, „AI psaní“ (podstatné jméno jako přívlastek).
        Česky „text od AI“, „text, který napsala AI“, „psaní s AI“. P2, ve shluku P1."""
        nalezy = [(m, "„X z AI“ (from AI); česky „od AI“, „který napsala AI“")
                  for m in self.RE_Z_AI.finditer(self.m)]
        nalezy += [(m, "„AI text / AI psaní“: podstatné jméno jako přívlastek; česky "
                       "„text od AI“, „psaní s AI“") for m in self.RE_AI_PRIVLASTEK.finditer(self.m)
                   if self._ai_privlastek(m)]
        zav = "P1" if len(nalezy) >= 3 else "P2"
        for m, pozn in nalezy:
            self.pridej("seznamy_slov", "kalk", zav, m.start(), m.end(),
                        pozn + (f"; {len(nalezy)}× v textu" if zav == "P1" else ""))

    # -- dvojznačný podmět a předmět ---------------------------------------
    # Nesklonná zkratka na začátku věty (AI, EU, ČEZ) a za slovesem množství, které
    # může být podmětem i předmětem („přes třetinu firem“, „30 % firem“, „přes 200
    # firem“): „AI už používá přes třetinu českých firem.“ Kdo koho používá?
    RE_DVOJZNACNY = re.compile(
        r"^(?:[^\W\d_]+\s+){0,2}?(?P<zkratka>[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ]{2,})\s+"
        r"(?:[^\W\d_]+\s+){1,3}?"
        r"(?P<mnozstvi>(?:(?:přes|kolem|zhruba|přibližně|asi|téměř|skoro|až|víc\s+než|"
        r"více\s+než|méně\s+než)\s+)?(?:\d[\d  ,]*\s*%|\d[\d  ,]*)"
        r"|(?:přes|kolem|zhruba|přibližně|asi|téměř|skoro|až|víc\s+než|více\s+než|"
        r"méně\s+než)\s+[^\W\d_]*(?:polovin|třetin|čtvrtin|pětin|desetin|setin)[^\W\d_]*)"
        r"\s+(?:[^\W\d_]+\s+)?[^\W\d_]+")

    def m_dvojznacnost(self):
        """Věta, kde pád nerozliší podmět od předmětu. Není to vzorec AI, ale vada, kterou
        AI vyrábí přeházeným slovosledem; jde do Jiných vad, proto jen informace."""
        for v in self.doc.prozni_vety():
            txt = v.text.strip()
            m = self.RE_DVOJZNACNY.match(txt)
            if not m:
                continue
            # předložka před zkratkou („Podle ČSÚ…“, „V ČR…“) nebo před množstvím („o 7
            # procent“, „v roce 2024“): podmětem být nemůže, dvojznačnost nevzniká
            pred_zkr = txt[:m.start("zkratka")].split()
            pred_mn = txt[m.end("zkratka"):m.start("mnozstvi")].split()
            predlozky = {"podle", "dle", "v", "ve", "na", "do", "od", "z", "ze", "k", "ke", "o",
                         "u", "po", "za", "pro", "při", "s", "se", "roce", "letech", "kolem"}
            if (pred_zkr and pred_zkr[-1].lower() in predlozky) or \
                    (pred_mn and pred_mn[-1].lower() in predlozky):
                continue
            a = v.start + (len(v.text) - len(v.text.lstrip()))
            self.pridej("skladba", "dvojznacny-podmet", "info", a + m.start(), a + m.end(),
                        f"jiná vada? „{m.group('zkratka')}“ i „{m.group('mnozstvi')} …“ může být "
                        "podmětem; posuď, jestli jde větu číst obráceně („ČEZ zaměstnává přes "
                        "20 000 lidí“ nejde). Oprava: podmět na začátek („Přes třetinu firem už "
                        "používá AI“), nebo jednoznačný tvar („třetina firem používá“)")

    # -- ozvěna perexu v závěru ---------------------------------------------
    def m_ozvena(self):
        """Stejný úsek o 3–5 slovech (lemmata, bez modelu kmeny) v prvním a posledním
        odstavci: závěr ozvěnou opakuje perex („model, čipy i pravidla“). Úsek musí
        mít aspoň dvě obsahová slova a žádné jméno ani číslo (téma textu se opakovat smí)."""
        if self.profil_jm not in ("blog", "socialni"):
            return
        bloky = {}
        for v in self._odstavcove_vety():
            bloky.setdefault(v.blok, []).append(v)
        if len(bloky) < 3:
            return
        poradi = sorted(bloky)
        prvni, posledni = bloky[poradi[0]], bloky[poradi[-1]]

        def useky(vety):
            vys = {}
            for v in vety:
                slova = [t for t in v.tokens if t.je_slovo() and any(c.isalpha() for c in t.form)]
                klice = [t.lemma.lower() if self.model and t.lemma else kmen(t.form)
                         for t in slova]
                for n in (5, 4, 3):
                    for i in range(len(slova) - n + 1):
                        cast = slova[i:i + n]
                        if any(t.form[:1].isupper() and i + k > 0 or
                               any(c.isdigit() for c in t.form) for k, t in enumerate(cast)):
                            continue
                        obsah = [t for t in cast if t.low not in self.POINTA_STOP and
                                 len(t.low) >= 4]
                        # ozvěna je výčet („model, čipy i pravidla“); téma bez spojky
                        # („umělé inteligence ve školách“) se opakovat smí
                        if len(obsah) >= 2 and any(t.low in ("a", "i", "ani", "nebo", "či")
                                                   for t in cast):
                            vys.setdefault(tuple(klice[i:i + n]), (v, cast))
            return vys

        a, b = useky(prvni), useky(posledni)
        spolecne = sorted(set(a) & set(b), key=len, reverse=True)
        if not spolecne:
            return
        ng = spolecne[0]
        v1, c1 = a[ng]
        v2, c2 = b[ng]
        text = self.text[c1[0].start:c1[-1].end]
        self.pridej("stavba", "ozvena-perexu", "P2", c2[0].start, c2[-1].end,
                    f"závěr opakuje úsek z prvního odstavce („{text}“); pointu řekni jednou")

    # -- tučná návěstí na začátku odstavců -----------------------------------
    def m_navesti(self):
        """Tři a víc odstavců otevřených tučným návěstím („**Model.** … **Čip.** …“):
        výčet převlečený za prózu. Jen informace a jen v profilu blog: lidské texty
        benchmarku jsou bez markdownu, takže plané poplachy změřit nejde."""
        if self.profil_jm != "blog":
            return
        # maskovaný text: návěstí v bloku kódu se nepočítá
        navesti = list(re.finditer(r"(?m)^\*\*[^*\n]{1,60}\*\*[ \t]*[^\s*]", self.m))
        if len(navesti) >= 3:
            for m in navesti:
                self.pridej("stavba", "tucna-navesti", "info", m.start(), m.end() - 1,
                            f"{len(navesti)} odstavců začíná tučným návěstím: výčet "
                            "převlečený za prózu? V dokumentaci a prezentaci je to registr")

    def _odstavcove_vety(self):
        """Věty souvislých odstavců: položka seznamu je vlastní blok, ale odstavec není
        (tři odrážky se stejným koncem nejsou refrén)."""
        return [v for v in self.doc.prozni_vety() if self.doc.bloky[v.blok][2] != "polozka"]

    # -- refrén na konci odstavců --------------------------------------------
    def m_refren(self):
        """Stejné slovní spojení (3–4 slova, lemmata, bez modelu kmeny) na konci poslední
        věty aspoň tří odstavců: refrén, který opakuje pointu („…rozhoduje někdo jiný.“)."""
        if self.profil_jm not in ("blog", "socialni"):
            return
        posledni = {}
        for v in self._odstavcove_vety():
            posledni[v.blok] = v
        if len(posledni) < 3:
            return
        vyskyty = {}  # n-gram -> {blok: věta}
        tvary = {}  # n-gram -> první výskyt v textu
        for blok, v in posledni.items():
            slova = [t for t in v.tokens if t.je_slovo() and any(c.isalpha() for c in t.form)]
            klice = [t.lemma.lower() if self.model and t.lemma else kmen(t.form) for t in slova]
            for n in (3, 4):  # dvě slova („celý den“) se opakují i v lidském vyprávění
                # refrén zavírá větu: jen spojení na jejím konci, bez jmen a čísel
                # (opakované téma uvnitř vět, „Jan Pavlíček“, „v IE8“, refrén není)
                for i in [len(klice) - n] if len(klice) >= n else []:
                    if any(t.form[:1].isupper() or any(c.isdigit() for c in t.form)
                           for t in slova[i:i + n]):
                        continue
                    ng = tuple(klice[i:i + n])
                    obsah = [k for k, t in zip(ng, slova[i:i + n])
                             if t.low not in self.POINTA_STOP and len(t.low) >= 3]
                    if not obsah:
                        continue
                    vyskyty.setdefault(ng, {})[blok] = v
                    tvary.setdefault(ng, " ".join(t.form for t in slova[i:i + n]))
        refreny = [(ng, b) for ng, b in vyskyty.items() if len(b) >= 3]
        # jen nejdelší spojení: kratší, obsažené v delším se stejnými odstavci, vynech
        refreny = [(ng, b) for ng, b in refreny if not any(
            len(ng2) > len(ng) and set(b2) == set(b) and
            any(ng2[i:i + len(ng)] == ng for i in range(len(ng2) - len(ng) + 1))
            for ng2, b2 in refreny)]
        hlaseno = set()
        for ng, bloky in refreny:
            for blok, v in sorted(bloky.items()):
                if (v.start, v.end) in hlaseno:
                    continue
                hlaseno.add((v.start, v.end))
                self.pridej("stavba", "refren", "P1", v.start, v.end,
                            f"refrén: „{tvary[ng]}“ na konci {len(bloky)} odstavců; "
                            "pointu řekni jednou, odstavce ať končí svým faktem")

    # -- titulky (návrh) --------------------------------------------------
    def m_titulky(self):
        for v in self.doc.vety:
            if v.druh != "titulek":
                continue
            txt = v.text.strip().rstrip(".")
            slova = [m for m in RE_SLOVO.finditer(txt)]
            if len(slova) >= 3 and not txt.isupper():
                dalsi = slova[1:]
                if self.model:
                    propn = {t.start - v.start for t in v.tokens if t.upos == "PROPN"}
                else:
                    propn = set()
                velka = [s for s in dalsi if s.group(0)[0].isupper() and s.start() not in propn]
                mala_obsah = [s for s in dalsi if s.group(0)[0].islower() and len(s.group(0)) > 2]
                if len(velka) >= 2 and len(velka) >= len(dalsi) * 2 / 3 and not mala_obsah:
                    self.pridej("typografie", "title-case", "P1", v.start, v.end,
                                "anglický title case; česky velké jen první písmeno a vlastní "
                                "jména")
            lo = txt.lower()
            if re.fullmatch(r"(úvod|přehled|závěr|závěrem|shrnutí|klíčové poznatky.*|"
                            r"co si odnést|další kroky)", lo):
                self.pridej("titulky", "sablonovity-titulek", "P2", v.start, v.end,
                            "šablonovitý titulek; pojmenuj obsah")
            elif re.match(r"(co|jak|proč|kdo|kde|kdy|takhle|takto|tohle|pohled na|"
                          r"představení|pojďme|podívejme)\b", lo):
                # Mimo prezentace je větný titulek eseje legitimní, když klade
                # skutečnou otázku („Kde jsou jejich stroje?“) nebo slibuje
                # odpověď („Proč děti přestaly číst návody“); vzorce.md, Nadpisy.
                otazka = self.p["titulky_upoutavka"] != "P1" and (
                    v.text.strip().endswith("?") or lo.startswith("proč "))
                if otazka:
                    self.pridej("titulky", "upoutavkovy-titulek", "info", v.start, v.end,
                                "větný titulek s otázkou; v eseji a článku legitimní, "
                                "když na ni text odpoví")
                else:
                    self.pridej("titulky", "upoutavkovy-titulek",
                                self.p["titulky_upoutavka"], v.start, v.end,
                                "upoutávkový nebo hovorový titulek; jmenné spojení "
                                "pojmenuje obsah")

    # -- 9 skladba (jen s modelem) -----------------------------------------
    def m_skladba(self):
        vety = self.doc.prozni_vety()
        slova = sum(v.pocet_slov() for v in vety) or 1
        vnoun, opisne, zvratne = [], [], []
        jmenne_vety = 0
        for v in vety:
            vn = [t for t in v.tokens if self._je_vnoun(t)]
            op = [t for t in v.tokens if t.deprel == "aux:pass"]
            zv = [t for t in v.tokens if t.deprel == "expl:pass"]
            dojit = any(t.lemma == "dojít" for t in v.tokens) and vn
            vnoun += vn
            opisne += op
            zvratne += zv
            if len(vn) >= 2 or op or dojit:
                jmenne_vety += 1
        n = len(vety) or 1
        na1000 = len(vnoun) * 1000 / slova
        podil = jmenne_vety / n
        met = {"slovesna_substantiva": len(vnoun),
               "slovesna_substantiva_na_1000_slov": round(na1000, 1),
               "opisne_pasivum": len(opisne), "zvratne_pasivum": len(zvratne),
               "jmenne_vety": jmenne_vety, "jmenne_vety_podil": round(podil, 2),
               "poznamka_vnoun": "model UD 2.5 neznačí VerbForm=Vnoun; odhad: neutrum "
                                 "s lemmatem na -ní/-tí"}
        if self.p["jmenny_styl"] or self.p["pasivum"]:
            if len(vety) >= 2 and podil > prah("jmenne_vety_podil_p1") and \
                    self.p["jmenny_styl"] and self.p["pasivum"]:
                self.pridej("skladba", "jmenny-styl", "P1", vety[0].start, vety[-1].end,
                            f"jmenný styl nebo opisné pasivum ve {jmenne_vety} z {len(vety)} vět")
            elif self.p["jmenny_styl"] and len(vnoun) >= 3 and \
                    na1000 > prah("slovesna_subst_na_1000_slov"):
                self.pridej("skladba", "jmenny-styl", "P2", vnoun[0].start, vnoun[-1].end,
                            f"{len(vnoun)} slovesných substantiv, {na1000:.0f} na 1 000 slov "
                            f"(práh {prah('slovesna_subst_na_1000_slov')})")
        if self.p["pasivum"]:
            podil_op = sum(1 for v in vety if any(t.deprel == "aux:pass" for t in v.tokens)) / n
            met["opisne_pasivum_podil_vet"] = round(podil_op, 2)
            if len(opisne) >= prah("opisne_pasivum_p2") and \
                    podil_op > prah("opisne_pasivum_podil_p2"):
                for t in opisne:
                    self.pridej("skladba", "opisne-pasivum", "P2", t.start, t.end + 12,
                                "opisné pasivum: pojmenuj aktéra, když ho zdroj zná")
            else:
                for t in opisne:
                    self.pridej("skladba", "opisne-pasivum", "info", t.start, t.end,
                                "opisné pasivum ojediněle je slabé samo o sobě")
        # podmětová zájmena a svůj
        po_vetach = []
        for v in vety:
            po_vetach.append([t for t in v.tokens if (
                t.deprel.startswith("nsubj") and t.upos == "PRON" and
                t.feats.get("PronType") == "Prs" and t.feats.get("Reflex") != "Yes")
                or t.lemma == "svůj"])
        self._zajmena_v_rade(po_vetach, met, False)
        # ukazovací zájmena na začátku vět
        uk = [v for v in vety if v.tokens and v.tokens[0].lemma == "tento"]
        met["ukazovaci_na_zacatku"] = len(uk)
        if len(uk) >= prah("ukazovaci_zacatky") and len(uk) / n >= prah("ukazovaci_zacatky_podil"):
            for v in uk:
                self.pridej("skladba", "ukazovaci-ritual", "P2", v.tokens[0].start,
                            v.tokens[0].end, f"{len(uk)} vět začíná tvarem „tento“")
        # příklonky za slovesem
        for v in vety:
            for t in v.tokens:
                if t.low in POMOCNE_PRIKLONKY and t.deprel.startswith("aux") and t.head:
                    h = v.tokens[t.head - 1] if t.head - 1 < len(v.tokens) else None
                    if not h or h.upos != "VERB" or h.idx >= t.idx or h.idx == 0:
                        continue
                    pred = v.tokens[h.idx - 1]
                    if pred.upos in ("PUNCT", "CCONJ", "SCONJ") or \
                            pred.feats.get("PronType") in ("Rel", "Int"):
                        continue
                    self.pridej("skladba", "priklonka", "P1", h.start, t.end,
                                "příklonka patří za první větný člen („Tento problém jsme "
                                "řešili“)")
        self.metriky["skladba"] = met

    def _je_vnoun(self, t):
        if t.feats.get("VerbForm") == "Vnoun":
            return True
        lem = t.lemma.lower()
        return (t.upos == "NOUN" and t.feats.get("Gender") == "Neut" and
                (lem.endswith("ní") or lem.endswith("tí")) and len(lem) >= 5 and
                lem not in VNOUN_NEJSOU)

    def _zajmena_v_rade(self, po_vetach, met, priblizne):
        """Podmětová zájmena a „svůj“ v řadě: součet ve dvou po sobě jdoucích větách."""
        met["podmetova_zajmena_a_svuj"] = sum(len(x) for x in po_vetach)
        okno = 0
        hit = set()
        for i in range(len(po_vetach)):
            o = po_vetach[i] + (po_vetach[i + 1] if i + 1 < len(po_vetach) else [])
            okno = max(okno, len(o))
            if len(o) >= prah("zajmena_podmet_svuj_okno"):
                hit.update(id(t) for t in o)
                for t in o:
                    if not any(n.start == t.start and n.kategorie == "nadbytecna-zajmena"
                               for n in self.nalezy):
                        self.pridej("skladba", "nadbytecna-zajmena", "P1", t.start, t.end,
                                    f"{len(o)} podmětových zájmen nebo „svůj“ ve dvou "
                                    f"větách za sebou (práh "
                                    f"{prah('zajmena_podmet_svuj_okno')})", priblizne=priblizne)
        met["zajmena_max_ve_dvou_vetach"] = okno

    # -- výstup -----------------------------------------------------------
    def vysledek(self):
        if not self.model:
            vety = self.doc.prozni_vety()
            po_vetach = [[t for t in v.tokens if t.low in ("já", "my") or t.low in TVARY_SVUJ]
                         for v in vety]
            uk = [v for v in vety if v.tokens and v.tokens[0].low in TVARY_TENTO]
            n = len(vety) or 1
            self.metriky["skladba"] = {"ukazovaci_na_zacatku": len(uk),
                                       "poznamka": "bez modelu: jen „já“, „my“, tvary „svůj“ a "
                                                   "„tento“; nominalizace a pasivum vynechány"}
            self._zajmena_v_rade(po_vetach, self.metriky["skladba"], True)
            if len(uk) >= prah("ukazovaci_zacatky") and \
                    len(uk) / n >= prah("ukazovaci_zacatky_podil"):
                for v in uk:
                    self.pridej("skladba", "ukazovaci-ritual", "P2", v.tokens[0].start,
                                v.tokens[0].end, f"{len(uk)} vět začíná tvarem „tento“")
            self.nalezy.sort(key=lambda n: (n.start, PORADI_ZAV[n.zavaznost]))
        pocty = {k: 0 for k in PORADI_ZAV}
        for n in self.nalezy:
            pocty[n.zavaznost] += 1
        return {
            "verze": VERZE,
            "rezim": "udpipe" if self.model else "pravidla",
            "vse": self.vse,
            "priblizne": not self.model,
            "profil": self.profil_jm,
            "slova_md": self.slova_cesta,
            "souhrn": {"slov": self.doc.pocet_slov(), "vet": len(self.doc.prozni_vety()),
                       "titulku": sum(1 for v in self.doc.vety if v.druh == "titulek"),
                       "nalezy": pocty, "vylouceno": self.doc.vylouceno()},
            "metriky": self.metriky,
            "nalezy": [n.jako_dict(self.doc.radek) for n in self.nalezy],
            "prahy": PRAHY,
            "varovani": self.varovani,
        }


# ---------------------------------------------------------------------------
# Čitelný přehled
# ---------------------------------------------------------------------------
def prehled(v):
    r = []
    s = v["souhrn"]
    rezim = "s modelem UDPipe" if v["rezim"] == "udpipe" else "bez modelu (přibližně)"
    r.append(f"unslop-cs metriky {v['verze']} · profil {v['profil']} · {rezim}")
    r.append(f"{s['slov']} slov, {s['vet']} vět, {s['titulku']} titulků · nálezy: " +
             ", ".join(f"{k} {n}" for k, n in s["nalezy"].items()))
    vyl = s.get("vylouceno", {})
    if vyl.get("useku"):
        nazvy = {"kod": "kód", "citace": "citace", "tabulka": "tabulka"}
        r.append(f"vyloučeno z měření: {vyl['slov']} slov (" +
                 ", ".join(f"{nazvy[k]} {vyl['useku'][k]}" for k in nazvy if k in vyl["useku"]) +
                 ")" + ("" if v.get("vse") or not ({"citace", "tabulka"} & set(vyl["useku"]))
                        else "; --vse změří citace a tabulky"))
    ry = v["metriky"].get("rytmus", {})
    if ry.get("vet"):
        r.append(f"rytmus: průměr {ry.get('prumer')} slov, sd {ry.get('smerodatna_odchylka', 0)}, "
                 f"cv {ry.get('variacni_koeficient', 0)}")
    sk = v["metriky"].get("skladba", {})
    if "slovesna_substantiva_na_1000_slov" in sk:
        r.append(f"skladba: slovesná substantiva {sk['slovesna_substantiva_na_1000_slov']}/1000 "
                 f"slov, opisné pasivum {sk['opisne_pasivum']}, zvratné {sk['zvratne_pasivum']}")
    po, ko = v["metriky"].get("postoj", {}), v["metriky"].get("konkretnost", {})
    if po and ko:
        ref = {**po.get("reference", {}), **ko.get("reference", {})}

        def h(m, k):
            return f"{m.get(k)} (lidé {ref[k]['lide']})"
        r.append("postoj a konkrétnost (info, přepis je nemá snižovat): modální částice "
                 f"{h(po, 'modalni_na_1000_slov')}, oslabující {h(po, 'oslabujici_na_1000_slov')}"
                 f"/1000 slov, otazníky {h(po, 'otazniky_na_100_vet')}/100 vět, čísla "
                 f"{h(ko, 'cisla_na_1000_slov')}, vlastní jména "
                 f"{h(ko, 'vlastni_jmena_na_1000_slov')}/1000 slov")
    for zav in ("P0", "P1", "P2"):
        nal = [n for n in v["nalezy"] if n["zavaznost"] == zav]
        if not nal:
            continue
        r.append("")
        r.append(f"{zav}:")
        for n in nal:
            txt = n["text"].replace("\n", " ")
            if len(txt) > 70:
                txt = txt[:67] + "…"
            pozn = f" – {n['poznamka']}" if n.get("poznamka") else ""
            r.append(f"  ř. {n['radek']}: [{n['metrika']}/{n['kategorie']}] „{txt}“{pozn}")
    info = [n for n in v["nalezy"] if n["zavaznost"] == "info"]
    if info:
        r.append("")
        r.append(f"info ({len(info)} slabých signálů, samy o sobě nejsou nález):")
        for n in info:
            txt = n["text"].replace("\n", " ")
            if len(txt) > 50:
                txt = txt[:47] + "…"
            pozn = f" – {n['poznamka']}" if n.get("poznamka") else ""
            r.append(f"  ř. {n['radek']}: [{n['metrika']}/{n['kategorie']}] „{txt}“{pozn}")
    for w in v["varovani"]:
        r.append(f"varování: {w}")
    return "\n".join(r)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def vychozi_slova():
    tady = os.path.dirname(os.path.abspath(__file__))
    return os.path.normpath(os.path.join(tady, "..", "references", "slova.md"))


_UDPIPE_CACHE = {}


def nacti_udpipe(cesta):
    if not cesta:
        return None
    if cesta not in _UDPIPE_CACHE:
        _UDPIPE_CACHE[cesta] = UDPipe(cesta)
    return _UDPIPE_CACHE[cesta]


def analyzuj(text, profil="blog", udpipe=None, slova=None, vse=False):
    """API pro testy a jiné skripty. `udpipe` je cesta k modelu, objekt UDPipe, nebo None.
    `vse`: citace „>“, tabulky a „…“ měřit jako běžný text (kód se nevyloučí nikdy)."""
    if isinstance(udpipe, str):
        udpipe = nacti_udpipe(udpipe)
    profil = ALIASY_PROFILU.get(profil, profil)
    return Analyza(text, profil, udpipe, slova or vychozi_slova(), vse).spust().vysledek()


def utf8_stdio():
    """Standardní vstup a výstup v UTF-8 i tam, kde konzole má jiné kódování (Windows cp1252).

    Bez toho výpis s diakritikou na Windows spadne na UnicodeEncodeError a text předaný
    na stdin se načte špatně. Proudy bez reconfigure (zachycené v testech) zůstávají.
    """
    for proud, chyby in ((sys.stdin, "strict"), (sys.stdout, "replace"), (sys.stderr, "replace")):
        if hasattr(proud, "reconfigure") and (proud.encoding or "").lower().replace("-", "") != "utf8":
            proud.reconfigure(encoding="utf-8", errors=chyby)


def main(argv=None):
    utf8_stdio()
    ap = argparse.ArgumentParser(description="Měřitelné kontroly AI slopu v českém textu.")
    ap.add_argument("vstup", nargs="?", default="-", help="soubor s textem, nebo - pro stdin")
    ap.add_argument("--profil", default="blog",
                    help="socialni | blog | email | dokumentace | odborny | prezentace")
    ap.add_argument("--udpipe", default=os.environ.get("UNSLOP_UDPIPE"),
                    help="cesta k modelu czech-pdt-ud-2.5-191206.udpipe")
    ap.add_argument("--bez-modelu", action="store_true",
                    help="omezený režim i při nastavené proměnné UNSLOP_UDPIPE")
    ap.add_argument("--slova", default=vychozi_slova(), help="cesta k references/slova.md")
    ap.add_argument("--format", choices=["text", "json", "oboje"], default="text",
                    help="text (výchozí) je stručný přehled včetně slabých signálů; "
                         "json je úplný výstup bez prahů")
    ap.add_argument("--prahy", action="store_true",
                    help="přidat do JSON pole prahy (konstantní data, výchozí výstup je nemá)")
    ap.add_argument("--vse", action="store_true",
                    help="měřit i blokové citace „>“, tabulky a citace v „…“ s plnou závažností "
                         "(kód, URL a e-maily zůstávají vyloučené)")
    ap.add_argument("--prah", choices=["P0", "P1", "P2"],
                    help="návratový kód 1, když existuje nález této nebo vyšší závažnosti")
    a = ap.parse_args(argv)
    profil = ALIASY_PROFILU.get(a.profil, a.profil)
    if profil not in PROFILY:
        ap.error(f"neznámý profil {a.profil}")
    if a.vstup == "-":
        text = sys.stdin.read()
    else:
        with open(a.vstup, encoding="utf-8") as f:
            text = f.read()
    v = analyzuj(text, profil, None if a.bez_modelu else a.udpipe, a.slova, a.vse)
    if not a.prahy:
        v.pop("prahy", None)
    if a.format in ("json", "oboje"):
        print(json.dumps(v, ensure_ascii=False, indent=2))
    if a.format in ("text", "oboje"):
        print(prehled(v), file=sys.stderr if a.format == "oboje" else sys.stdout)
    if a.prah:
        mez = PORADI_ZAV[a.prah]
        if any(PORADI_ZAV[n["zavaznost"]] <= mez for n in v["nalezy"]):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
