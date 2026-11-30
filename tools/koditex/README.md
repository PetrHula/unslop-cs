# tools/koditex – analýza AI-Koditexu (F2)

Skripty bez dat a bez modelu. AI-Koditex v2 (LINDAT 11234/1-6189) i model UDPipe
`czech-pdt-ud-2.5-191206.udpipe` (LINDAT 11234/1-3131, CC BY-NC-SA) do repozitáře nepatří.
Python spouštějte s `-I`, data držte v samostatné složce.

## Prostředí

`-I` vypne uživatelské balíčky (`pip install --user`, na Windows i výchozí instalaci Pythonu
z Microsoft Store). `ufal.udpipe` instalovaný tam se pak nenačte: `znackuj.py` spadne na importu
a `parse.py --jobs` dřív tiše visel, protože Pool donekonečna znovu spouštěl padající workery
(teď skončí s hláškou). Balíček proto patří do virtuálního prostředí, jehož `site-packages`
`-I` načte:

```
python3 -m venv ~/kx-venv
~/kx-venv/bin/python -m pip install ufal.udpipe        # Windows: kx-venv\Scripts\python
~/kx-venv/bin/python -I -c "import ufal.udpipe"         # kontrola, nesmí nic vypsat
```

Ve všech příkazech níže pak místo `python3` volejte Python z tohoto prostředí.

## Postup

```
python3 -I sample.py AI_Koditex_v2_plain_texts.zip vzorek --per-group 150 --temps 100
python3 -I parse.py czech-pdt-ud-2.5-191206.udpipe vzorek conllu --jobs 2
python3 -I slova.py extract slova.md slova_polozky.json            # ruční opravy: slova_opravy.json
python3 -I slova.py lemmatize czech-pdt-ud-2.5-191206.udpipe slova_polozky.json slova_lemmata.json
python3 -I features.py conllu feat --phrases slova_lemmata.json
# lidská reference z KonTextu (export lemma+tag, počet vět, začátky vět, dotazy)
python3 -I kontext_ref.py feat/koditex_human_kontext.json.gz --lemma-tag lt.csv --sents N \
        --starts starts.csv --queries dotazy.json --phrases slova_lemmata.json
python3 -I compare.py feat out --ref-group koditex_human_kontext --label "Koditex (KonText)"
python3 -I slova_verdikt.py feat slova_lemmata.json slova_srovnani.csv
```

Export z KonTextu (Koditex, `within <chunk mode="wri" & class!="ver" & srclang="cs: čeština"/>`):
`[]` → frekvence víceúrovňově lemma + tag (CSV, všechny řádky), `<s>[]` → frekvence podle lemmatu
a počty pěti dotazů do `dotazy.json` (`kx_coz`, `kx_cimz`, `kx_byt_adj_ze`, `kx_korel`, `kx_qmark`).

## Čísla a vlastní jména

Hustota vlastních jmen a čísel zapsaných číslicemi proti lidské referenci (údaj „zhruba o třetinu
méně“ v `SKILL.md`, popis a omezení v `references/zdroje.md`). Stačí značky bez syntaxe, proto
`znackuj.py` (jeden proces, asi 70 s na skupinu o 150 textech) místo `parse.py`:

```
python3 -I sample.py AI_Koditex_v2_plain_texts.zip vzorek --per-group 150 --temps 100
python3 -I znackuj.py czech-pdt-ud-2.5-191206.udpipe vzorek conllu-tag   # --filtr claude-45-sonnet
python3 -I cisla_jmena.py lt.csv conllu-tag > cisla_jmena.txt
```

`lt.csv` je stejný export lemma + tag jako pro `kontext_ref.py`. Definice na obou stranách:
vlastní jméno = značka `N` a lemma s velkým písmenem, číslo = značka `C=`; UD sloupce (PROPN,
NUM s číslicí) jsou jen kontrola. Souhrn se tiskne přes všechny skupiny i jen přes instruované
modely (`chat`); údaj ve skillu je medián instruovaných. Výstup z 2026-11-24: lidé 42,4 jmen
a 16,3 čísel na 1 000 slov, medián instruovaných −37 % (jména −36 %, čísla −47 %).

## Rozhodnutí v kódu

- **Stejná ID textů** ve všech skupinách: modely se srovnávají na stejném obsahu.
- **První věta** souboru je useknutá promptem; `parse.py` ji označí, analýza ji vynechá.
- **Opakované věty** v rámci textu se počítají jednou (DeepSeek a Llama se zacyklují).
- **Lemmata se záporem a 3. stupněm.** UD lemmatizace PDT zápor i „nej-“ odstraňuje
  (nezbytný → zbytný); `lex_lemma` je vrací, jinak by se míchala opačná slova.
- **Slovesná substantiva.** Model UD 2.5 `VerbForm=Vnoun` nezná. Heuristika: středorodé
  podstatné jméno na -ní/-tí bez -ství/-stí/-letí a bez seznamu výjimek (`common.vnoun_lemma`).
- **Rysy `kx_*`** jsou definované přes poziční značky PDT (XPOS z UDPipe), stejně jako dotazy
  v KonTextu, aby obě strany srovnání měly stejnou definici. Rysy z UD závislostí
  (koordinace, zvratné pasivum, `je + adj. + že/aby` přes strom) jsou jen pro srovnání mezi modely.
- **Klíčovost:** log-ratio (Hardie 2014, +0,5) a G2; nadreprezentace u modelu = LR ≥ 1 a G2 ≥ 15,13.
  Lemma musí být aspoň v 10 % textů (`--min-df`), aby do výsledku nepronikla témata konkrétních textů.
- Ustálené fráze (FRAZE, P0) se počítají i v přesném tvaru (`id#tvar`), ostatní položky na lemmatech.
- **Sjednocení lemmatizace UD a ČNK** (`common.unify_lemma`): technické přípony PDT, množná zájmena
  na jednotná (my → já), varianty (spíš/spíše, -koliv/-koli), zkratky na plné tvary, „dále“ a „raději“.
  Krátká příčestí trpná jdou do `<VPASS>` (UD je lemmatizuje jako přídavné jméno, ČNK jako sloveso).
- Tagset ČNK (16 pozic) dává osobu i příčestí minulému; osoba se proto počítá jen u určitých tvarů.
- **Sloupec značky v exportu KonTextu** se hledá regulárním výrazem; projde jím i lemma o 15–16
  znacích (DaimlerChrysler, Rakousko-Uhersko). Bere se proto poslední shoda v řádku
  (`kontext_ref.tag_index`). Do 2026-11-24 se brala první, což posunulo asi 300 slov z 5 mil.
