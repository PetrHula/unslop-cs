# Výsledky evalů: k23-plane-poplachy

- Datum: 2026-12-22 13:50 +0100
- Commit: `5f9dca1 (neuložené změny)`, otisk skillu (bez evals): `ec2d3a641703`
- Model skillu: claude-sonnet-5-5; hodnotitel: claude-sonnet-5-5
- Běhů na případ: 3 (rozhoduje většina); UDPipe: vypnutý
- Kritérium: nejvýš 1 nález P0/P1 mimo OČEKÁVÁNO
- Opakování chyb infrastruktury: 0 navíc; nevyhodnocené běhy: 0
- Povolené nástroje skillu: `Skill Read Write Glob Grep Bash(python3 *) Bash(python *) Bash(py *) Bash(cd *) Bash(head *)`; vstup.txt s textem případu vytváří runner
- Zamítnuté nástroje: 0 běhů z 48 (podrobnosti v `behy.json`, pole `zamitnuto`)
- Skript skillu (metriky.py, diff.py): prošel v 48 bězích z 48, zamítnut v 0, skill ho nezkusil v 0
- Cena celkem: 7.78 USD
- Tokeny skillu na běh (medián / průměr, 48 běhů, bez hodnotitele): vstup celkem 153 098 / 158 438 (z toho zápis do cache 25 155 / 26 421, čtení z cache 127 914 / 132 009), výstup 2 332 / 2 980, kroků 4 / 4
- Tokeny hodnotitele na běh (zvlášť): vstup celkem 6 753 / 6 760, výstup 402 / 461
- Výchozí běh (`--srovnat`): vstup celkem 110 880 / 128 055, výstup 2 938 / 3 647; změna mediánu: vstup +38 %, výstup −21 %

**Prošlo 15 z 16** (čisté 7/8, ostatní 8/8).

| Případ | Typ | Výsledek | Výchozí stav | Běhy | Důvod |
|---|---|---|---|---|---|
| 1 – Příspěvek na LinkedIn | kontrola | prošlo | prošlo | 3/3 | – |
| 2 – Blogový odstavec s kalky | kontrola | prošlo | – | 3/3 | – |
| 8 – PŘEPIS: pojistka proti vymýšlení | přepis | prošlo | – | 2/3 | ř. 2 „Výstup obsahuje značky `[OVĚŘIT: …]` minimálně pro „výrazně…“ (1/3) |
| 10 – Mravoučný příběh | kontrola | prošlo | prošlo | 3/3 | – |
| 17 – Dvojtečkové odhalení a heslovitá kadence | kontrola | prošlo | prošlo | 3/3 | – |
| 22 – Výhled místo výsledku | kontrola | prošlo | prošlo | 3/3 | – |
| 30 – Bloková citace třetí osoby | kontrola | prošlo | – | 3/3 | – |
| 36 – ČISTÝ: lidský názorový článek z roku 2015 | čistý | prošlo | neprošlo ⇄ | 3/3 | – |
| 43 – ČISTÝ: lidská glosa o SEO z roku 2014 | čistý | prošlo | neprošlo ⇄ | 2/3 | P0=0 P1=1 (1/3) |
| 45 – ČISTÝ: lidský sloupek o startupech z roku 20… | čistý | prošlo | neprošlo ⇄ | 2/3 | P0=0 P1=2 (1/3) |
| 46 – ČISTÝ: lidská zpráva o paywallu z roku 2014 | čistý | prošlo | neprošlo ⇄ | 3/3 | – |
| 47 – ČISTÝ: lidský vývojářský návod z roku 2012 | čistý | prošlo | neprošlo ⇄ | 2/3 | P0=0 P1=1 (1/3) |
| 51 – ČISTÝ: rozhlasový komentář z roku 2014 | čistý | prošlo | neprošlo ⇄ | 3/3 | – |
| 52 – ČISTÝ: popularizace vědy z roku 2013 | čistý | prošlo | neprošlo ⇄ | 3/3 | – |
| 54 – ČISTÝ: vývojářský článek z roku 2013 | čistý | **neprošlo** | neprošlo | 0/3 | P0=0 P1=1 (3/3) |
| 58 – Stavební vzorce eseje: obrácený kontrast, oh… | kontrola | prošlo | prošlo | 3/3 | – |

Důvod uvádí, co selhalo a v kolika bězích. Případ projde i s jedním neúspěšným během ze tří; důvod pak ukazuje nestabilitu. Běhy jsou vyhodnocené / celkem; nevyhodnocené běhy (chyba infrastruktury i po opakování) do většiny nepočítají. Úplné výstupy, verdikty a nálezy mimo OČEKÁVÁNO jsou v `behy.json`.

⇄ = výsledek se oproti výchozímu stavu změnil.
