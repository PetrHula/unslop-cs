# Výsledky evalů: k20-esej-vzorce

- Datum: 2026-11-25 20:45 +0100
- Commit: `e84b039 (neuložené změny)`, otisk skillu (bez evals): `7a5622355a51`
- Model skillu: claude-sonnet-5-5; hodnotitel: výchozí model claude
- Běhů na případ: 3 (rozhoduje většina); UDPipe: vypnutý
- Kritérium: nejvýš 1 nález P0/P1 mimo OČEKÁVÁNO
- Opakování chyb infrastruktury: 0 navíc; nevyhodnocené běhy: 0
- Povolené nástroje skillu: `Skill Read Write Glob Grep Bash(python3 *) Bash(python *) Bash(py *)`; vstup.txt s textem případu vytváří runner
- Zamítnuté nástroje: 15 běhů z 66 (podrobnosti v `behy.json`, pole `zamitnuto`)
- Cena celkem: 11.16 USD
- Tokeny skillu na běh (medián / průměr, 66 běhů, bez hodnotitele): vstup celkem 110 880 / 128 055 (z toho zápis do cache 29 972 / 30 611, čtení z cache 79 196 / 97 437), výstup 2 938 / 3 647, kroků 3 / 3
- Tokeny hodnotitele na běh (zvlášť): vstup celkem 7 487 / 7 527, výstup 1 554 / 1 756
- Výchozí běh (`--srovnat`): vstup celkem 110 137 / 126 686, výstup 3 221 / 4 363; změna mediánu: vstup +1 %, výstup −9 %

**Prošlo 14 z 22** (čisté 9/17, ostatní 5/5).

| Případ | Typ | Výsledek | Výchozí stav | Běhy | Důvod |
|---|---|---|---|---|---|
| 1 – Příspěvek na LinkedIn | kontrola | prošlo | prošlo | 3/3 | – |
| 10 – Mravoučný příběh | kontrola | prošlo | prošlo | 3/3 | – |
| 17 – Dvojtečkové odhalení a heslovitá kadence | kontrola | prošlo | prošlo | 3/3 | – |
| 22 – Výhled místo výsledku | kontrola | prošlo | prošlo | 3/3 | – |
| 35 – ČISTÝ: lidský sloupek z roku 2008 | čistý | prošlo | prošlo | 3/3 | – |
| 36 – ČISTÝ: lidský názorový článek z roku 2015 | čistý | **neprošlo** | neprošlo | 1/3 | P0=1 P1=1 (1/3); P0=1 P1=0 (1/3) |
| 43 – ČISTÝ: lidská glosa o SEO z roku 2014 | čistý | **neprošlo** | neprošlo | 0/3 | P0=0 P1=4 (2/3); P0=0 P1=7 (1/3) |
| 44 – ČISTÝ: lidský rozhovor se šéfem akcelerátoru… | čistý | prošlo | prošlo | 3/3 | – |
| 45 – ČISTÝ: lidský sloupek o startupech z roku 20… | čistý | **neprošlo** | neprošlo | 0/3 | P0=0 P1=2 (1/3); P0=0 P1=3 (1/3); P0=0 P1=1 (1/3) |
| 46 – ČISTÝ: lidská zpráva o paywallu z roku 2014 | čistý | **neprošlo** | prošlo ⇄ | 0/3 | P0=0 P1=1 (3/3) |
| 47 – ČISTÝ: lidský vývojářský návod z roku 2012 | čistý | **neprošlo** | neprošlo | 1/3 | P0=0 P1=1 (2/3) |
| 48 – ČISTÝ: zpráva ČT24 z roku 2013 | čistý | prošlo | prošlo | 3/3 | – |
| 49 – ČISTÝ: zpráva ČT24 z roku 2014 | čistý | prošlo | prošlo | 3/3 | – |
| 50 – ČISTÝ: rozhlasový komentář z roku 2014 | čistý | prošlo | prošlo | 3/3 | – |
| 51 – ČISTÝ: rozhlasový komentář z roku 2014 | čistý | **neprošlo** | neprošlo | 0/3 | P0=0 P1=2 (2/3); P0=0 P1=1 (1/3) |
| 52 – ČISTÝ: popularizace vědy z roku 2013 | čistý | **neprošlo** | neprošlo | 0/3 | P0=1 P1=0 (3/3) |
| 53 – ČISTÝ: fejetonový monolog z roku 2014 | čistý | prošlo | prošlo | 3/3 | – |
| 54 – ČISTÝ: vývojářský článek z roku 2013 | čistý | **neprošlo** | neprošlo | 0/3 | P0=0 P1=2 (1/3); P0=0 P1=3 (1/3); P0=0 P1=1 (1/3) |
| 55 – ČISTÝ: vývojářský komentář z roku 2014 | čistý | prošlo | neprošlo ⇄ | 2/3 | P0=0 P1=1 (1/3) |
| 56 – ČISTÝ: e-mail do konference z roku 2013 | čistý | prošlo | prošlo | 3/3 | – |
| 57 – ČISTÝ: e-mail do konference z roku 2014 | čistý | prošlo | prošlo | 3/3 | – |
| 58 – Stavební vzorce eseje: obrácený kontrast, oh… | kontrola | prošlo | – | 3/3 | – |

Důvod uvádí, co selhalo a v kolika bězích. Případ projde i s jedním neúspěšným během ze tří; důvod pak ukazuje nestabilitu. Běhy jsou vyhodnocené / celkem; nevyhodnocené běhy (chyba infrastruktury i po opakování) do většiny nepočítají. Úplné výstupy, verdikty a nálezy mimo OČEKÁVÁNO jsou v `behy.json`.

⇄ = výsledek se oproti výchozímu stavu změnil.
