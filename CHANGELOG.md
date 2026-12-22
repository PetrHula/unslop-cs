# Změny

## 1.0.6 – 2026-12-22

Méně planých poplachů na lidské publicistice, nový režim Čtivost a kontrola ručních úprav.

- **Režim Čtivost** na vyžádání („zkontroluj čtivost“): samostatný průchod, který hledá slepené věty, nejasné odkazy, obrazná slovesa, vazby, vynechaná slova a slovosled, který čtenáře svede. Vypíše 5 až 20 míst podle délky textu, opraví je jen na přání.
- **Kontrola ruční úpravy:** když skill dostane starou i novou verzi textu, posuzuje jen to, co úprava přinesla (`diff.py --nalezy`).
- **Méně planých poplachů:** chybějící odkaz u určeného zdroje, závěr, který autor vyvodil z vlastního popisu, jediné „nejen A, ale i B“ s údajem v obou částech, osobní věta na konci a „došlo mi“ po skutečné scéně. Skript nehlásí krátké repliky v dialogu, „sdílet fotky“, „krádež identity“ ani větu, která jmenuje mluvčího („zákon říká, že“).
- **Přepis:** `diff.py` upozorní na příklonku za podmětem (s modelem UDPipe), přesunutý údaj, rozdělenou větu s visící spojkou nebo zájmenem a obecné slovo, které mohlo nahradit konkrétní věc.
- **Psaní a volání z jiného skillu:** nejasný odkaz zájmena se rovnou opraví.
- **Spouštění skriptu:** jeden jednoduchý příkaz, který prostředí nezamítá.

### Změřeno

- **Benchmark na dev sadě, párově s 1.0.5** (stejných 97 AI textů, Claude Sonnet 5.5, 1 běh): texty s nálezem P0 nebo P1 66 → 65. Lidské texty dev sady se znovu neměřily.
- **Lidská publicistika z let 2008–2015:** osm textů, které dřív neprošly, má na Sonnetu 5.5 místo 43 nálezů P0 a P1 sedm (24 běhů). Výjimky vznikly z týchž textů, na jiných čekejte menší zlepšení.
- **Regresní případy na Claude Sonnet 5.6** (58 případů, 1 běh): prošlo 51. Opakovaně neprochází šest lidských komentářů a článků, většinou proto, že v nich hledané vzorce opravdu jsou.
- **Režim Čtivost** najde na dvou esejích zhruba čtvrtinu míst, která autor opravil, asi dvakrát víc než běžná kontrola. Vlastní čtení nenahradí.

## 1.0.5 – 2026-11-30

Nové stavební vzorce z redakce esejí a článků, méně planých poplachů.

- **Nové vzorce:** refrén (stejná věta na konci několika odstavců), ozvěna perexu v závěru, perex, který opakuje první odstavec, symetrický závěr „ať X, nebo Y“, otevírací výčet, obrácený kontrastní obrat („To už není X, to je Y“), ohlášená věta před dvojtečkou, pointa na konci oddílu, kontrastní obraty ve dvou větách, šablonovitá vyváženost „Kdo X… Kdo Y…“.
- **Slova a fráze:** kalky s AI („text z AI“, „AI psaní“), vágní atribuce („mnozí tvrdí“, „říká se, že“), strojené obraty, „typicky“ ve smyslu „obvykle“.
- **Méně planých poplachů:** hovorový mezititulek v blogu, „představit“, „spletou“, trojice jmen a zkratek, vágní autorita se jménem zdroje („podle studie MIT“), slovesa a podstatná jména se stejným kmenem, procenta v 7. pádě.
- **Jiné vady (jen informace):** opakované slovo, tučná návěstí, zkratka bez vysvětlení, dvojznačný podmět („AI používá přes třetinu firem“), nejednotné uvozovky.
- **Přepis:** nespojuje samostatné věty čárkou, zachová základ čísla; `diff.py` hlásí pravopisné chyby, které přepis přidal. Při volání z jiného skillu a v režimu psaní se gramatické chyby rovnou opraví.
- **Čísla a jména:** údaj o tom, o kolik méně čísel a jmen píše česká AI, je přepočtený na AI-Koditexu (zhruba o třetinu).

### Změřeno

- **Benchmark na dev sadě, párově s 1.0.4** (stejných 164 textů, Claude Sonnet 5.5, 1 běh): lidské texty s nálezem 7,5 % → 3,0 %, změněné lidské texty 6,0 % → 1,5 %, AI texty s nálezem 74 % → 72 %, ztracená čísla 1,5 % → 0,4 %. Rozdíly nejsou průkazné.
- **Regresní případy** (10 případů, 3 běhy): prošlo 8; neprošel lidský případ 46, který kolísá i v dřívějších verzích, a případ 60, jehož zadání bylo přísnější než pravidlo (upraveno).

## 1.0.4 – 2026-11-23

Termíny se nepřekládají ani nevymýšlejí, samotná dlouhá pomlčka už není P1.

- **Termíny:** zavedený termín, i anglický (prompt, pull request, feedback), zůstává, jak ho autor napsal; skill ho nepřekládá ani nepočešťuje. Překlad, který mění význam („úvodní stránka“ místo landing page), a vymyšlený český termín („mrtvé adresy“) jsou P1. Česká podoba, kterou lidé v oboru píší („platební zeď“), nález není.
- **Anglicismy:** seznam je kratší (insight, mindset, win-win, out of the box, next level) a P2 jsou jen v textu pro obecné publikum. Slova s heslem v IJP nebo ASSČ (feedback, deadline, benefit) nález nejsou.
- **Dlouhá pomlčka „—“:** sama o sobě P2, P1 jen v textu s dalším nálezem P0 nebo P1. V lidských textech je častější než v AI.
- **Názor autora** v komentáři nebo sloupku („realita je tristní“) není tvrzení o výsledku a nedostane `[OVĚŘIT]`.
- **Výčty:** smíšená interpunkce v jednom seznamu je jiná vada, ne znak AI (podle IJP jsou správně věty s tečkou, položky s čárkou i jmenné položky bez interpunkce).
- **Psaní a přepis:** bez vymyšleného hodnocení a motivace autora; termíny podle čtenáře (pro laiky zavedený český výraz nebo vysvětlení).
- **`metriky.py`:** kontrola výčtů (jen informace), technická výjimka nekryje reklamní shluk („robustní, škálovatelnou a bezešvou platformu“), opravené dvě fráze, které skript nenašel.
- **Regresní případy 37–57**, z toho 15 skutečných lidských textů z let 2008–2015 z různých médií.

### Změřeno

- **Benchmark na dev sadě, párově s 1.0.3** (stejných 164 textů, Claude Sonnet 5.5): AI texty s nálezem P0/P1 66 → 68 z 97; lidské texty 0 → 3 z 67, nálezy podle pravidel, která se neměnila (rozptyl jednoho běhu).
- **Lidské texty 2008–2015** (17 textů, 3 běhy): s nálezem 9 → 8. Zprávy, fejeton a e-maily prošly; komentáře, sloupky a nadšené vývojářské články skill často hlásí, protože autoři používají stejné obraty, jaké hledá u AI.

## 1.0.3 – 2026-11-19

Kontrola a přepis končí nabídkou, jak opravy zapsat do zdroje. Dlouhé texty mají pozice podle oddílů.

- **Nabídka oprav:** výstup končí jednou otázkou, kam a v jakém rozsahu opravy zapsat (soubor nebo kopie, artefakt či dokument, .docx jako sledované změny, u webu čistá verze ke zkopírování). Zapisuje se až po souhlasu a jen podle sloupce „návrh“.
- **Opakovaný obrat a opakované slovo:** opakovaný obrat je víceslovná figura („jako by“), opakované jedno slovo („přitom“) patří do Jiných vad.
- **Pozice v dlouhém textu:** nad zhruba 1000 slov s nadpisy je pozice oddíl a odstavec od jeho nadpisu.
- **Titulek s otázkou** mimo prezentace skript nehlásí jako nález.
- **README:** přeformulovaná omezení, použití i na text bez AI, vysvětlení nižšího záchytu AI textů.

## 1.0.2 – 2026-11-19

Vady, které nejsou znakem AI, mají vlastní tabulku, a legenda vysvětluje písmeno P.

- **Jiné vady:** překlepy, neobratnosti, germanismy, nejednotné uvozovky nebo velké a malé V a věcné nesrovnalosti, které nejsou vzorcem AI, skill nehlásí jako nálezy, ale zapíše je do samostatné tabulky „Jiné vady (nejsou znakem AI)“: bez priority, nejvýš pět řádků, přepis je neopravuje. Dosud je buď hlásil jako AI nález, nebo zamlčel.
- **Legenda:** „P = priorita úpravy: P0 ničí důvěru, P1 zřetelný AI tik, P2 drobnost“.
- **Regresní případy 35 a 36:** první skutečné lidské texty, sloupky z Lupa.cz z let 2008 a 2015 (před generativní AI). V repozitáři je jen odkaz a otisk; runner text stáhne (`tools/evaly/zdroje_web.py`).

### Změřeno

- **Evaly** (Claude Sonnet 5.5): 30 z 32 při jednom běhu; po třech bězích prošly případy 4, 7, 21, 23 a 35. Případ 36 neprochází: skill v lidském názorovém článku hlásí „Ti, kdo informatice rozumí, se shodují“ jako vágní autoritu (P0) a „Zastavte se a promyslete…“ jako výklad pro čtenáře (P1), stejně jako ve verzi 1.0.1.
- **Benchmark na dev sadě:** lidské texty s nálezem beze změny (1 ze 40), tabulku jiných vad má 49 z 50 výstupů (průměrně 2,3 řádku), cena na text +6,5 % (0,147 USD).

## 1.0.1 – 2026-11-19

Srozumitelnější výstup: u každého nálezu je vidět, kde v textu je, co tam stojí a co skill navrhuje místo toho.

- **Tabulka nálezů** `# | kde | P | původně | návrh | proč` v kontrole i přepisu, řádky v pořadí textu. „Původně“ je úsek zkopírovaný ze zdroje, takže jde najít hledáním, „návrh“ je tentýž úsek po úpravě. Jedna věta má jeden řádek; přestavba celého odstavce má pod tabulkou blok „před:“ a „po:“.
- **Pozice:** řádek souboru jako odkaz (`clanek.md:62`), v textu z chatu odstavec a věta (`¶3.2`); vlastní číslování textu (§, body) a u prezentací číslo slajdu mají přednost.
- **Kontrola navrhuje úpravu**, text dál nemění.
- **Legenda** pod verdiktem vysvětluje závažnost P0–P2 a zápis pozic.
- **`diff.py`** slouží ke kontrole, že každá změna má řádek v tabulce a nic tiše nezmizelo; blok diffu se do výstupu dává jen na vyžádání.
- **Volání z jiného skillu** dál dostává seznam změn bez tabulky, nově s pozicí.
- Regresní případy 31–34 (formát výstupu) upravené na tabulku s pozicí.

## 1.0.0 – 2026-11-19

První veřejná verze skillu `unslop-cs`: kontrola a přepis českého textu proti AI slopu.

- **Tři úrovně:** slova (slovník, fráze, kalky, typografie), věta (rytmus, skladba, česká stavba) a obsah se strukturou (věty bez nové informace, výhled místo výsledku, opakovaná pointa, mravoučný závěr).
- **Režimy:** kontrola, přepis, úprava souboru a psaní, ve kterém skill běží potichu na výzvu uživatele nebo jiného skillu. Spouští se jen na vyžádání.
- **Profily registrů:** sociální sítě, blog, esej a článek, e-mail, dokumentace, odborný text a prezentace; profil určuje přísnost každého pravidla.
- **Závažnost P0–P2** a filtr přesnosti: nález je vzorec AI, ne jakákoli vada textu; co skill ponechává, uvádí zvlášť.
- **Pojistky proti přepisování:** žádná vymyšlená čísla, jména ani zdroje, osobnost a síla významu zůstávají, chybějící fakt nahradí značka `[OVĚŘIT: …]`.
- **Skripty:** `scripts/metriky.py` počítá měřitelné vzorce (typografie, rytmus, shluky slov, přechody, trojice; s volitelným modelem UDPipe i jmenný styl, pasivum a příklonky) a `scripts/diff.py` dělá slovní diff po větách a hlídá tichou ztrátu čísel, jmen a jištění.
- **Regresní případy:** 34 případů v `evals/pripady.md`, deset z nich čistých, které skill označit nesmí. Runner `tools/evaly/runner.py` je pouští přes `claude -p`.
- **Podklady:** analýza AI-Koditexu (`tools/koditex`) a kalibrace prahů na lidských textech UD (`tools/kalibrace`).

### Změřeno

- **Regresní evaly veřejné podoby:** 29 z 30 případů, z toho čisté texty 10 z 10 (3 běhy na případ, model Claude Sonnet 5.5).
- **Benchmark na skutečných textech** (132 textů: lidské z Wikizdrojů, Wikipedie a tiskových zpráv ČSÚ a jejich AI protějšky; srovnání s jinými českými skilly a s modelem bez skillu): lidské texty s nálezem 9,1 % proti 45,5–69,7 %, změna lidských textů 0,1 % slov proti 1,3–6,0 %, přidaná jména při přepisu 3 % proti 9–18 %, AI texty s nálezem 65 % proti 98–100 %, cena 0,136 USD na text. Skill tedy málo plaší a nevymýšlí, ale nechytá všechno.
- **Známá omezení:** případ 29 (komentář v bloku kódu) je nestabilní, skill ho správně nehodnotí, ale v Ponechaných občas navrhne přepsat nebo smazat. Skript `metriky.py` se v evalech spouští zřídka (1 běh z 90), seznamy slov tedy většinou posuzuje model sám.
- **Čtenářské testy:** ve slepém testu s úryvky o 2–3 větách poznal člověk AI text ve 14 z 30 dvojic (na úrovni náhody), model v 95 % dvojic; žádný skill dojem z textu měřitelně nezměnil. Skill proto slibuje dobrý text, ne neodhalitelnost.

Podrobná historie vývoje, včetně neúspěšných pokusů, je ve [vývojové větvi](https://github.com/PetrHula/unslop-cs/blob/develop/CHANGELOG.md).
