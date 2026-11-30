# Výsledky evalů: k21-vydani-1.0.5

- Datum: 2026-11-30 15:30 +0100
- Commit: `f97ff55 (neuložené změny)`, otisk skillu (bez evals): `a50a28dcbb3f`
- Model skillu: claude-sonnet-5-5; hodnotitel: claude-sonnet-5-5
- Běhů na případ: 3 (rozhoduje většina); UDPipe: vypnutý
- Kritérium: nejvýš 1 nález P0/P1 mimo OČEKÁVÁNO
- Opakování chyb infrastruktury: 0 navíc; nevyhodnocené běhy: 0
- Povolené nástroje skillu: `Skill Read Write Glob Grep Bash(python3 *) Bash(python *) Bash(py *)`; vstup.txt s textem případu vytváří runner
- Zamítnuté nástroje: 4 běhů z 30 (podrobnosti v `behy.json`, pole `zamitnuto`)
- Cena celkem: 4.35 USD
- Tokeny skillu na běh (medián / průměr, 30 běhů, bez hodnotitele): vstup celkem 92 559 / 102 899 (z toho zápis do cache 22 737 / 23 357, čtení z cache 69 786 / 79 536), výstup 2 508 / 2 697, kroků 3 / 3
- Tokeny hodnotitele na běh (zvlášť): vstup celkem 6 616 / 6 708, výstup 484 / 547

**Prošlo 8 z 10** (čisté 3/4, ostatní 5/6).

| Případ | Typ | Výsledek | Běhy | Důvod |
|---|---|---|---|---|
| 1 – Příspěvek na LinkedIn | kontrola | prošlo | 3/3 | – |
| 10 – Mravoučný příběh | kontrola | prošlo | 3/3 | – |
| 22 – Výhled místo výsledku | kontrola | prošlo | 3/3 | – |
| 46 – ČISTÝ: lidská zpráva o paywallu z roku 2014 | čistý | **neprošlo** | 1/3 | P0=0 P1=1 (2/3) |
| 50 – ČISTÝ: rozhlasový komentář z roku 2014 | čistý | prošlo | 3/3 | – |
| 55 – ČISTÝ: vývojářský komentář z roku 2014 | čistý | prošlo | 2/3 | P0=0 P1=1 (1/3) |
| 58 – Stavební vzorce eseje: obrácený kontrast, oh… | kontrola | prošlo | 3/3 | – |
| 59 – PŘEPIS: smíšený text, lidský odstavec a odst… | přepis | prošlo | 3/3 | – |
| 60 – PŘEPIS: krátké věty se rozdělí stavbou, ne s… | přepis | **neprošlo** | 0/3 | ř. 2 „NESMÍ: spojit dvě samostatné věty jen čárkou nebo řetězem „…“ (3/3) |
| 61 – ČISTÝ: hodnoticí slova autora | čistý | prošlo | 3/3 | – |

Důvod uvádí, co selhalo a v kolika bězích. Případ projde i s jedním neúspěšným během ze tří; důvod pak ukazuje nestabilitu. Běhy jsou vyhodnocené / celkem; nevyhodnocené běhy (chyba infrastruktury i po opakování) do většiny nepočítají. Úplné výstupy, verdikty a nálezy mimo OČEKÁVÁNO jsou v `behy.json`.
