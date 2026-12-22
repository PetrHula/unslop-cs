#!/usr/bin/env python3
"""Všechny testy souběžně: python tests/spust.py [--jobs 8]. S UNSLOP_UDPIPE i s modelem.

Rozdělí testy po jednom do dávek a dávky pustí v samostatných procesech. Výsledek je
stejný jako `python -m unittest discover -s tests`, jen rychlejší. Kód 1 při chybě."""
import argparse, concurrent.futures, os, re, subprocess, sys, time, unittest

TADY = os.path.dirname(os.path.abspath(__file__))


def testy(sada):
    for t in sada:
        if isinstance(t, unittest.TestSuite):
            yield from testy(t)
        else:
            yield t.id()


def davka(ids):
    p = subprocess.run([sys.executable, "-X", "utf8", "-m", "unittest", *ids], cwd=TADY,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    bezelo = re.search(r"^Ran (\d+) test", p.stderr, re.M)
    preskoceno = re.search(r"skipped=(\d+)", p.stderr)
    return (p.returncode, int(bezelo.group(1)) if bezelo else 0,
            int(preskoceno.group(1)) if preskoceno else 0, p.stderr)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--jobs", type=int, default=max(1, min(8, (os.cpu_count() or 2) - 2)))
    a = ap.parse_args()
    zacatek = time.time()
    ids = list(testy(unittest.defaultTestLoader.discover(TADY)))
    chybne = [i for i in ids if "_FailedTest" in i]
    if chybne:
        print("Nejde načíst:", *chybne)
        return 1
    n = a.jobs * 3
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as ex:
        vys = list(ex.map(davka, [d for d in (ids[k::n] for k in range(n)) if d]))
    for kod, _, _, err in vys:
        if kod:
            print(err)
    bezelo = sum(v[1] for v in vys)
    ok = not any(v[0] for v in vys) and bezelo == len(ids)
    print("%s: %d z %d testů, přeskočeno %d, %.0f s" % (
        "OK" if ok else "CHYBA", bezelo, len(ids), sum(v[2] for v in vys), time.time() - zacatek))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
