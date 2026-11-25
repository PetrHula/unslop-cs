"""Hustota vlastních jmen a čísel zapsaných číslicemi: AI-Koditex proti Koditexu z KonTextu.

Obě strany mají stejnou definici přes poziční značky PDT (XPOS z UDPipe, značky z KonTextu):
  slovo         = značka nezačíná Z a lemma obsahuje písmeno či číslici (common.pdt_is_word)
  vlastní jméno = podstatné jméno (N) s lemmatem s velkým počátečním písmenem
  číslo         = značka C= (číslovka zapsaná číslicemi)
Na AI straně se pro kontrolu počítá i podle UD (PROPN, NUM s číslicí).

Použití:
  python3 -I cisla_jmena.py LEMMA_TAG.csv CONLLU_DIR [--filtr claude-45-sonnet]
LEMMA_TAG.csv: export víceúrovňové frekvence dotazu [] (lemma, tag, četnost), jako u kontext_ref.py.
CONLLU_DIR: výstup znackuj.py nebo parse.py, podsložky po skupinách.

Souhrn se tiskne dvakrát: přes všechny skupiny a jen přes instruované modely (režim chat,
bez doplňování textu davinci-002 a complete_gpt-35-turbo). Bootstrap převzorkuje texty
(stejná ID ve všech skupinách) a zachytí jen nejistotu AI strany.
"""
import argparse
import os
import random
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import is_word, parse_group, pdt_is_word, read_conllu  # noqa: E402
from kontext_ref import rows as kontext_rows, tag_index  # noqa: E402


def pdt(lemma, tag):
    """(slovo, vlastní jméno, číslo) podle značky PDT."""
    word = pdt_is_word(tag, lemma)
    return word, word and tag[:1] == "N" and lemma[:1].isupper(), word and tag[:2] == "C="


def human(path):
    w = p = n = 0
    for row, freq in kontext_rows(path):
        ti = tag_index(row)
        if not ti:
            continue
        isw, isp, isn = pdt(row[ti - 1], row[ti])
        w += freq * isw
        p += freq * isp
        n += freq * isn
    return w, p, n


def group_counts(gdir):
    """Součty za skupinu a po textech. Opakované věty (> 3 tokeny) v textu jen jednou."""
    per_doc = []
    ud_w = ud_p = ud_n = 0
    for fn in sorted(os.listdir(gdir)):
        if not fn.endswith(".conllu"):
            continue
        dw = dp = dn = 0
        seen = set()
        for comments, toks in read_conllu(os.path.join(gdir, fn)):
            if "# fragment = 1" in comments:
                continue
            key = " ".join(t["form"].lower() for t in toks)
            if len(toks) > 3 and key in seen:
                continue
            seen.add(key)
            for t in toks:
                w, p, n = pdt(t["lemma"], t["xpos"])
                dw += w
                dp += p
                dn += n
                if is_word(t):
                    ud_w += 1
                    ud_p += t["upos"] == "PROPN"
                    ud_n += t["upos"] == "NUM" and any(c.isdigit() for c in t["form"])
        per_doc.append((dw, dp, dn))
    return per_doc, ud_w, ud_p, ud_n


def summary(label, rows, hp, hn):
    """rows: (info, W, jména/1000, čísla/1000, per_doc)."""
    if not rows:
        return
    ratios = [(r[0]["model"], (r[2] + r[3]) / (hp + hn), r[2] / hp, r[3] / hn) for r in rows]
    all_w = sum(r[1] for r in rows)
    pp = sum(r[1] * r[2] for r in rows) / all_w
    nn = sum(r[1] * r[3] for r in rows) / all_w
    med = statistics.median
    print(f"\n{label} ({len(rows)} skupin)")
    print(f"  dohromady: jména {pp:.1f} ({pp / hp - 1:+.0%}), čísla {nn:.1f} ({nn / hn - 1:+.0%}), "
          f"dohromady {(pp + nn) / (hp + hn) - 1:+.0%}")
    print(f"  medián poměru přes skupiny: jm+čís {med(r[1] for r in ratios) - 1:+.0%}, "
          f"jména {med(r[2] for r in ratios) - 1:+.0%}, čísla {med(r[3] for r in ratios) - 1:+.0%}")
    print(f"  rozpětí: {min(r[1] for r in ratios) - 1:+.0%} až {max(r[1] for r in ratios) - 1:+.0%}; "
          f"méně než lidé: {sum(r[1] < 1 for r in ratios)} z {len(ratios)}")
    cl = [r for r in ratios if r[0].startswith("claude")]
    if cl:
        print(f"  jen Claude ({len(cl)}): medián jm+čís {med(r[1] for r in cl) - 1:+.0%}")

    random.seed(1)
    n_docs = len(rows[0][4])
    if any(len(r[4]) != n_docs for r in rows):
        print("  bootstrap vynechán: skupiny nemají stejný počet textů")
        return
    boot = []
    for _ in range(1000):
        idx = [random.randrange(n_docs) for _ in range(n_docs)]
        w = p = n = 0
        for r in rows:
            for i in idx:
                dw, dp, dn = r[4][i]
                w += dw
                p += dp
                n += dn
        boot.append(((p + n) / w * 1000) / (hp + hn) - 1)
    boot.sort()
    print(f"  bootstrap 95 % souhrnu (po textech, jen nejistota AI strany): {boot[25]:+.0%} až {boot[974]:+.0%}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lemma_tag")
    ap.add_argument("conllu_dir")
    ap.add_argument("--filtr", default="", help="jen skupiny, jejichž název obsahuje tento řetězec")
    a = ap.parse_args()

    hw, hpc, hnc = human(a.lemma_tag)
    hp, hn = 1000 * hpc / hw, 1000 * hnc / hw
    print(f"LIDÉ Koditex: slov {hw}, vlastní jména {hp:.1f}/1000, čísla {hn:.1f}/1000, dohromady {hp + hn:.1f}")

    rows = []
    print(f"\n{'skupina':45} {'slov':>8} {'jm':>6} {'čís':>6} {'jm+čís':>7} {'poměr':>6}  UD jm  UD čís")
    for g in sorted(os.listdir(a.conllu_dir)):
        info = parse_group(g)
        if not info or a.filtr not in g:
            continue
        per_doc, ud_w, ud_p, ud_n = group_counts(os.path.join(a.conllu_dir, g))
        w = sum(d[0] for d in per_doc)
        p = 1000 * sum(d[1] for d in per_doc) / w
        n = 1000 * sum(d[2] for d in per_doc) / w
        rows.append((info, w, p, n, per_doc))
        print(f"{g:45} {w:8d} {p:6.1f} {n:6.1f} {p + n:7.1f} {(p + n) / (hp + hn):6.2f}  "
              f"{1000 * ud_p / ud_w:5.1f}  {1000 * ud_n / ud_w:5.1f}")

    summary("VŠECHNY SKUPINY", rows, hp, hn)
    summary("JEN INSTRUOVANÉ MODELY (chat)", [r for r in rows if r[0]["mode"] == "chat"], hp, hn)


if __name__ == "__main__":
    main()
