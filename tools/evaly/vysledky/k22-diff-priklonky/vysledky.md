# Výsledky evalů: k22-diff-priklonky

- Datum: 2026-12-15 16:20 +0100
- Commit: `fd61839`, otisk skillu (bez evals): `44233527f965`
- Model skillu: claude-sonnet-5-5; hodnotitel: claude-sonnet-5-5
- Běhů na případ: 1 (rozhoduje většina); UDPipe: C:/Users/petr.hula/unslop-cs-data/model/czech-pdt-ud-2.5-191206.udpipe
- Kritérium: nejvýš 1 nález P0/P1 mimo OČEKÁVÁNO
- Opakování chyb infrastruktury: 0 navíc; nevyhodnocené běhy: 0
- Povolené nástroje skillu: `Skill Read Write Glob Grep Bash(python3 *) Bash(python *) Bash(py *) Bash(cd *) Bash(head *)`; vstup.txt s textem případu vytváří runner
- Zamítnuté nástroje: 3 běhů z 12 (podrobnosti v `behy.json`, pole `zamitnuto`)
- Skript skillu (metriky.py, diff.py): prošel v 12 bězích z 12, zamítnut v 0, skill ho nezkusil v 0
- Cena celkem: 1.74 USD
- Tokeny skillu na běh (medián / průměr, 12 běhů, bez hodnotitele): vstup celkem 148 458 / 165 219 (z toho zápis do cache 23 494 / 24 995, čtení z cache 125 010 / 140 216), výstup 1 467 / 1 910, kroků 4 / 4
- Tokeny hodnotitele na běh (zvlášť): vstup celkem 6 280 / 6 307, výstup 308 / 328
- Výchozí běh (`--srovnat`): vstup celkem 92 559 / 102 899, výstup 2 508 / 2 697; změna mediánu: vstup +60 %, výstup −42 %

**Prošlo 11 z 12** (čisté 5/6, ostatní 6/6).

| Případ | Typ | Výsledek | Výchozí stav | Běhy | Důvod |
|---|---|---|---|---|---|
| 6 – ČISTÝ: věcný odstavec s českou typografií | čistý | prošlo | – | 1/1 | – |
| 8 – PŘEPIS: pojistka proti vymýšlení | přepis | prošlo | – | 1/1 | – |
| 12 – ČISTÝ: slabé signály jednotlivě | čistý | prošlo | – | 1/1 | – |
| 16 – PŘEPIS: zachování síly významu | přepis | prošlo | – | 1/1 | – |
| 19 – ČISTÝ: legitimní kontrast a trojice | čistý | prošlo | – | 1/1 | – |
| 23 – PŘEPIS: postoj a konkrétnost zůstávají | přepis | prošlo | – | 1/1 | – |
| 25 – PŘEPIS: sloučení vět bez nových chyb | přepis | prošlo | – | 1/1 | – |
| 36 – ČISTÝ: lidský názorový článek z roku 2015 | čistý | **neprošlo** | – | 0/1 | P0=1 P1=1 (1/1) |
| 50 – ČISTÝ: rozhlasový komentář z roku 2014 | čistý | prošlo | prošlo | 1/1 | – |
| 59 – PŘEPIS: smíšený text, lidský odstavec a odst… | přepis | prošlo | prošlo | 1/1 | – |
| 60 – PŘEPIS: krátké věty se rozdělí stavbou, ne s… | přepis | prošlo | neprošlo ⇄ | 1/1 | – |
| 61 – ČISTÝ: hodnoticí slova autora | čistý | prošlo | prošlo | 1/1 | – |

Důvod uvádí, co selhalo a v kolika bězích. Případ projde i s jedním neúspěšným během ze tří; důvod pak ukazuje nestabilitu. Běhy jsou vyhodnocené / celkem; nevyhodnocené běhy (chyba infrastruktury i po opakování) do většiny nepočítají. Úplné výstupy, verdikty a nálezy mimo OČEKÁVÁNO jsou v `behy.json`.

⇄ = výsledek se oproti výchozímu stavu změnil.
