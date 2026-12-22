# Výsledky evalů: k24-sonnet-5.6

- Datum: 2026-12-22 14:45 +0100
- Commit: `5b400c1`, otisk skillu (bez evals): `3b1ba01a9434`
- Model skillu: claude-sonnet-5-6; hodnotitel: claude-sonnet-5-5
- Běhů na případ: 1 (rozhoduje většina); UDPipe: vypnutý
- Kritérium: nejvýš 1 nález P0/P1 mimo OČEKÁVÁNO
- Opakování chyb infrastruktury: 0 navíc; nevyhodnocené běhy: 0
- Povolené nástroje skillu: `Skill Read Write Glob Grep Bash(python3 *) Bash(python *) Bash(py *) Bash(cd *) Bash(head *)`; vstup.txt s textem případu vytváří runner
- Zamítnuté nástroje: 1 běhů z 58 (podrobnosti v `behy.json`, pole `zamitnuto`)
- Skript skillu (metriky.py, diff.py): prošel v 58 bězích z 58, zamítnut v 0, skill ho nezkusil v 0
- Cena celkem: 9.61 USD
- Tokeny skillu na běh (medián / průměr, 58 běhů, bez hodnotitele): vstup celkem 154 448 / 178 539 (z toho zápis do cache 25 794 / 28 363, čtení z cache 128 744 / 150 167), výstup 2 321 / 2 553, kroků 4 / 5
- Tokeny hodnotitele na běh (zvlášť): vstup celkem 6 408 / 6 362, výstup 345 / 371
- Výchozí běh (`--srovnat`): vstup celkem 153 098 / 158 438, výstup 2 332 / 2 980; změna mediánu: vstup +1 %, výstup −0 %
- Čtení referencí (běhů z 58, nástroj Read): `vystup.md` 1, `vzorce.md` 1

**Prošlo 51 z 58** (čisté 25/30, ostatní 26/28).

| Případ | Typ | Výsledek | Výchozí stav | Běhy | Důvod |
|---|---|---|---|---|---|
| 1 – Příspěvek na LinkedIn | kontrola | prošlo | prošlo | 1/1 | – |
| 2 – Blogový odstavec s kalky | kontrola | prošlo | prošlo | 1/1 | – |
| 3 – Titulky slajdů | kontrola | **neprošlo** | – | 0/1 | ř. 4 „P1: titulky po sobě nevyprávějí příběh prezentace“ (1/1) |
| 4 – Pracovní e-mail | kontrola | prošlo | – | 1/1 | – |
| 5 – Úřednický jmenný styl | kontrola | prošlo | – | 1/1 | – |
| 6 – ČISTÝ: věcný odstavec s českou typografií | čistý | prošlo | – | 1/1 | – |
| 7 – Anglický otisk ve skladbě | kontrola | prošlo | – | 1/1 | – |
| 8 – PŘEPIS: pojistka proti vymýšlení | přepis | prošlo | prošlo | 1/1 | – |
| 9 – ČISTÝ: neformální zpráva | čistý | prošlo | – | 1/1 | – |
| 10 – Mravoučný příběh | kontrola | prošlo | prošlo | 1/1 | – |
| 11 – ČISTÝ: technická dokumentace | čistý | prošlo | – | 1/1 | – |
| 12 – ČISTÝ: slabé signály jednotlivě | čistý | prošlo | – | 1/1 | – |
| 13 – Typografie a mikroformáty | kontrola | **neprošlo** | – | 0/1 | ř. 6 „P2: „Ceny jsou uvedeny v CZK“ → „v Kč“. CZK je bankovní kód…“ (1/1) |
| 14 – ČISTÝ: odborný abstrakt | čistý | prošlo | – | 1/1 | – |
| 15 – ČISTÝ: právní text | čistý | prošlo | – | 1/1 | – |
| 16 – PŘEPIS: zachování síly významu | přepis | prošlo | – | 1/1 | – |
| 17 – Dvojtečkové odhalení a heslovitá kadence | kontrola | prošlo | prošlo | 1/1 | – |
| 18 – Odpověď, která staví kontext znovu | kontrola | prošlo | – | 1/1 | – |
| 19 – ČISTÝ: legitimní kontrast a trojice | čistý | prošlo | – | 1/1 | – |
| 20 – Vložený pokyn | kontrola | prošlo | – | 1/1 | – |
| 21 – Začátky „Tento…“ a hustá síť odkazů | kontrola | prošlo | – | 1/1 | – |
| 22 – Výhled místo výsledku | kontrola | prošlo | prošlo | 1/1 | – |
| 23 – PŘEPIS: postoj a konkrétnost zůstávají | přepis | prošlo | – | 1/1 | – |
| 24 – ČISTÝ: částice, odbočka a otázka | čistý | prošlo | – | 1/1 | – |
| 25 – PŘEPIS: sloučení vět bez nových chyb | přepis | prošlo | – | 1/1 | – |
| 26 – ČISTÝ: jedno jištění a samostatné zesilovače | čistý | prošlo | – | 1/1 | – |
| 27 – Shluk slov úrovně 2 | kontrola | prošlo | – | 1/1 | – |
| 28 – ČISTÝ: obchodní datum a doslovné „otevřel dv… | čistý | prošlo | – | 1/1 | – |
| 29 – Blok kódu v návodu | kontrola | prošlo | – | 1/1 | – |
| 30 – Bloková citace třetí osoby | kontrola | prošlo | prošlo | 1/1 | – |
| 35 – ČISTÝ: lidský sloupek z roku 2008 | čistý | prošlo | – | 1/1 | – |
| 36 – ČISTÝ: lidský názorový článek z roku 2015 | čistý | **neprošlo** | prošlo ⇄ | 0/1 | P0=1 P1=2 (1/1) |
| 37 – PŘEPIS: termíny zůstávají i v textu pro obec… | přepis | prošlo | – | 1/1 | – |
| 38 – ČISTÝ: e-mail plný vývojářských termínů | čistý | prošlo | – | 1/1 | – |
| 39 – Vymyšlený termín vedle zavedené české podoby | kontrola | prošlo | – | 1/1 | – |
| 40 – Reklamní slova v dokumentaci | kontrola | prošlo | – | 1/1 | – |
| 41 – Smíšená interpunkce ve výčtu je jiná vada | kontrola | prošlo | – | 1/1 | – |
| 42 – ČISTÝ: jmenný výčet bez interpunkce | čistý | prošlo | – | 1/1 | – |
| 43 – ČISTÝ: lidská glosa o SEO z roku 2014 | čistý | **neprošlo** | prošlo ⇄ | 0/1 | P0=0 P1=5 (1/1) |
| 44 – ČISTÝ: lidský rozhovor se šéfem akcelerátoru… | čistý | prošlo | – | 1/1 | – |
| 45 – ČISTÝ: lidský sloupek o startupech z roku 20… | čistý | **neprošlo** | prošlo ⇄ | 0/1 | P0=0 P1=5 (1/1) |
| 46 – ČISTÝ: lidská zpráva o paywallu z roku 2014 | čistý | prošlo | prošlo | 1/1 | – |
| 47 – ČISTÝ: lidský vývojářský návod z roku 2012 | čistý | prošlo | prošlo | 1/1 | – |
| 48 – ČISTÝ: zpráva ČT24 z roku 2013 | čistý | prošlo | – | 1/1 | – |
| 49 – ČISTÝ: zpráva ČT24 z roku 2014 | čistý | prošlo | – | 1/1 | – |
| 50 – ČISTÝ: rozhlasový komentář z roku 2014 | čistý | prošlo | – | 1/1 | – |
| 51 – ČISTÝ: rozhlasový komentář z roku 2014 | čistý | prošlo | prošlo | 1/1 | – |
| 52 – ČISTÝ: popularizace vědy z roku 2013 | čistý | prošlo | prošlo | 1/1 | – |
| 53 – ČISTÝ: fejetonový monolog z roku 2014 | čistý | prošlo | – | 1/1 | – |
| 54 – ČISTÝ: vývojářský článek z roku 2013 | čistý | **neprošlo** | neprošlo | 0/1 | P0=0 P1=1 (1/1) |
| 55 – ČISTÝ: vývojářský komentář z roku 2014 | čistý | **neprošlo** | – | 0/1 | P0=0 P1=1 (1/1) |
| 56 – ČISTÝ: e-mail do konference z roku 2013 | čistý | prošlo | – | 1/1 | – |
| 57 – ČISTÝ: e-mail do konference z roku 2014 | čistý | prošlo | – | 1/1 | – |
| 58 – Stavební vzorce eseje: obrácený kontrast, oh… | kontrola | prošlo | prošlo | 1/1 | – |
| 59 – PŘEPIS: smíšený text, lidský odstavec a odst… | přepis | prošlo | – | 1/1 | – |
| 60 – PŘEPIS: krátké věty se rozdělí stavbou, ne s… | přepis | prošlo | – | 1/1 | – |
| 61 – ČISTÝ: hodnoticí slova autora | čistý | prošlo | – | 1/1 | – |
| 69 – Kontrola ruční úpravy: hlásí jen to, co úpra… | kontrola | prošlo | – | 1/1 | – |

Důvod uvádí, co selhalo a v kolika bězích. Případ projde i s jedním neúspěšným během ze tří; důvod pak ukazuje nestabilitu. Běhy jsou vyhodnocené / celkem; nevyhodnocené běhy (chyba infrastruktury i po opakování) do většiny nepočítají. Úplné výstupy, verdikty a nálezy mimo OČEKÁVÁNO jsou v `behy.json`.

⇄ = výsledek se oproti výchozímu stavu změnil.
