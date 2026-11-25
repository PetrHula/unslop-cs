"""Tokenizace a značkování UDPipe 1 bez syntaxe, v jednom procesu.

Rychlejší náhrada parse.py tam, kde stačí lemma a značka (cisla_jmena.py).
Parser lemma ani značku nemění, takže výsledek je pro tyto rysy stejný.
První věta souboru dostane `# fragment = 1` jako v parse.py.

Použití:
  python3 -I znackuj.py MODEL.udpipe INDIR OUTDIR [--filtr claude-45-sonnet]
INDIR má podsložky po skupinách s *.txt (výstup sample.py). Hotové soubory přeskočí.
"""
import argparse
import os
import sys
import time


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("indir")
    ap.add_argument("outdir")
    ap.add_argument("--filtr", default="", help="jen skupiny, jejichž název obsahuje tento řetězec")
    a = ap.parse_args()

    from ufal.udpipe import Model, Pipeline, ProcessingError
    model = Model.load(a.model)
    if model is None:
        raise SystemExit(f"model se nepodařilo načíst: {a.model}")
    pipe = Pipeline(model, "tokenize", Pipeline.DEFAULT, Pipeline.NONE, "conllu")

    t0, n = time.time(), 0
    for g in sorted(os.listdir(a.indir)):
        gd = os.path.join(a.indir, g)
        if not os.path.isdir(gd) or a.filtr not in g:
            continue
        od = os.path.join(a.outdir, g)
        os.makedirs(od, exist_ok=True)
        for fn in sorted(os.listdir(gd)):
            if not fn.endswith(".txt"):
                continue
            dst = os.path.join(od, fn[:-4] + ".conllu")
            if os.path.exists(dst) and os.path.getsize(dst) > 0:
                continue
            with open(os.path.join(gd, fn), encoding="utf-8") as f:
                text = f.read()
            err = ProcessingError()
            out = pipe.process(text, err)
            if err.occurred():
                print(dst, "error:", err.message, file=sys.stderr)
                continue
            lines = out.split("\n")
            for i, line in enumerate(lines):
                if line.startswith("# sent_id"):
                    lines.insert(i + 1, "# fragment = 1")
                    break
            tmp = dst + ".part"
            with open(tmp, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))
            os.replace(tmp, dst)
            n += 1
        print(f"{g}: {n} souborů, {time.time() - t0:.0f} s", file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
