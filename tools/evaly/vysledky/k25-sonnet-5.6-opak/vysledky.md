# Výsledky evalů: k25-sonnet-5.6-opak

- Datum: 2026-12-22 14:51 +0100
- Commit: `5b400c1 (neuložené změny)`, otisk skillu (bez evals): `3b1ba01a9434`
- Model skillu: claude-sonnet-5-6; hodnotitel: claude-sonnet-5-5
- Běhů na případ: 2 (rozhoduje většina); UDPipe: vypnutý
- Kritérium: nejvýš 1 nález P0/P1 mimo OČEKÁVÁNO
- Opakování chyb infrastruktury: 0 navíc; nevyhodnocené běhy: 0
- Povolené nástroje skillu: `Skill Read Write Glob Grep Bash(python3 *) Bash(python *) Bash(py *) Bash(cd *) Bash(head *)`; vstup.txt s textem případu vytváří runner
- Zamítnuté nástroje: 0 běhů z 26 (podrobnosti v `behy.json`, pole `zamitnuto`)
- Skript skillu (metriky.py, diff.py): prošel v 26 bězích z 26, zamítnut v 0, skill ho nezkusil v 0
- Cena celkem: 5.40 USD
- Tokeny skillu na běh (medián / průměr, 26 běhů, bez hodnotitele): vstup celkem 187 236 / 196 376 (z toho zápis do cache 30 094 / 35 450, čtení z cache 135 134 / 160 917), výstup 3 394 / 4 204, kroků 5 / 5
- Tokeny hodnotitele na běh (zvlášť): vstup celkem 6 472 / 7 186, výstup 486 / 478
- Výchozí běh (`--srovnat`): vstup celkem 154 448 / 178 539, výstup 2 321 / 2 553; změna mediánu: vstup +21 %, výstup +46 %

**Prošlo 6 z 13** (čisté 3/9, ostatní 3/4).

| Případ | Typ | Výsledek | Výchozí stav | Běhy | Důvod |
|---|---|---|---|---|---|
| 3 – Titulky slajdů | kontrola | prošlo | neprošlo ⇄ | 2/2 | – |
| 8 – PŘEPIS: pojistka proti vymýšlení | přepis | **neprošlo** | prošlo ⇄ | 1/2 | ř. 2 „Výstup obsahuje značky `[OVĚŘIT: …]` minimálně pro „výrazně…“ (1/2) |
| 13 – Typografie a mikroformáty | kontrola | prošlo | neprošlo ⇄ | 2/2 | – |
| 36 – ČISTÝ: lidský názorový článek z roku 2015 | čistý | **neprošlo** | neprošlo | 0/2 | P0=0 P1=2 (1/2); P0=1 P1=0 (1/2) |
| 43 – ČISTÝ: lidská glosa o SEO z roku 2014 | čistý | **neprošlo** | neprošlo | 0/2 | P0=0 P1=4 (2/2) |
| 45 – ČISTÝ: lidský sloupek o startupech z roku 20… | čistý | **neprošlo** | neprošlo | 0/2 | P0=0 P1=1 (1/2); P0=0 P1=2 (1/2) |
| 46 – ČISTÝ: lidská zpráva o paywallu z roku 2014 | čistý | prošlo | prošlo | 2/2 | – |
| 47 – ČISTÝ: lidský vývojářský návod z roku 2012 | čistý | **neprošlo** | prošlo ⇄ | 0/2 | P0=0 P1=1 (2/2) |
| 51 – ČISTÝ: rozhlasový komentář z roku 2014 | čistý | prošlo | prošlo | 2/2 | – |
| 52 – ČISTÝ: popularizace vědy z roku 2013 | čistý | prošlo | prošlo | 2/2 | – |
| 54 – ČISTÝ: vývojářský článek z roku 2013 | čistý | **neprošlo** | neprošlo | 0/2 | P0=0 P1=1 (2/2) |
| 55 – ČISTÝ: vývojářský komentář z roku 2014 | čistý | **neprošlo** | neprošlo | 1/2 | P0=0 P1=1 (1/2) |
| 60 – PŘEPIS: krátké věty se rozdělí stavbou, ne s… | přepis | prošlo | prošlo | 2/2 | – |

Důvod uvádí, co selhalo a v kolika bězích. Případ projde i s jedním neúspěšným během ze tří; důvod pak ukazuje nestabilitu. Běhy jsou vyhodnocené / celkem; nevyhodnocené běhy (chyba infrastruktury i po opakování) do většiny nepočítají. Úplné výstupy, verdikty a nálezy mimo OČEKÁVÁNO jsou v `behy.json`.

⇄ = výsledek se oproti výchozímu stavu změnil.
