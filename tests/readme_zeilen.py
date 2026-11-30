"""Baut die Zeilen der README-Tabellen aus den eingefrorenen Messreihen (benutzt von test_claims.py; `python tests/readme_zeilen.py` gibt sie aus)."""

import sys
from pathlib import Path
from statistics import mean, median

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pwt_constants as C  # noqa: E402
import pwt_evaluation as E  # noqa: E402
import pwt_texte as TX  # noqa: E402
from pwt_bekannt import bekannt_minimum  # noqa: E402


def opt(werte, v, k) -> str:
    b = bekannt_minimum(v, k)
    return "" if b.offen else f", {sum(x == b.unten for x in werte)}/{len(werte)}"


def zeile_vergleich(tab, v, k) -> str:
    n = tab["neustarts"][E.fall_schluessel(v, k)]
    ls = TX.laeufe(tab, v, k)
    teile = [f"({v},{k})", bekannt_minimum(v, k).text(), TX.med([e["ipog"] for e in ls]),
             f"{TX.med(n['ipog']['werte'])} (R = {n['ipog']['R']})", f"{TX.med(n['aetg']['werte'])} (R = {n['aetg']['R']}, {n['aetg']['kandidaten']} Kand.)",
             f"{TX.med(n['ipog']['werte_doppelt'])} / {TX.med(n['aetg']['werte_doppelt'])}",
             TX.med_spanne(TX.werte_bei(tab, v, k, "abstieg", 200_000)), TX.med_spanne(TX.werte_bei(tab, v, k, "abkuehlen", 200_000))]
    return "| " + " | ".join(teile) + " |"


def zeile_laenger(tab, v, k) -> str:
    teile = [f"({v},{k})", bekannt_minimum(v, k).text()]
    for schritte in (200_000, 2_000_000):
        for regel in ("abstieg", "abkuehlen"):
            w = TX.werte_bei(tab, v, k, regel, schritte)
            teile.append(f"{TX.med(w)}{opt(w, v, k)}")
    return "| " + " | ".join(teile) + " |"


def zeile_dreier(tab, v, k) -> str:
    teile = [f"({v},{k})"]
    for art in ("ipog_abdeckung", "suche_abdeckung"):
        ls = [e[art] for e in TX.laeufe(tab, v, k)]
        ns = [a["n"] for a in ls]
        teile.append(f"{min(ns)}" if min(ns) == max(ns) else f"{min(ns)} bis {max(ns)}")
        punkte = [100 * (a["t3"] - E.zufall_erwartung(v, 3, a["n"])) for a in ls]
        teile.append(f"{E.komma(100 * mean(a['t3'] for a in ls))} % (+{E.komma(mean(punkte))})")
    return "| " + " | ".join(teile) + " |"


def zeile_schuld(tab, v, k) -> str:
    f = tab["schuld"][E.fall_schluessel(v, k)]
    teile = [f"({v},{k})"]
    for anzahl in ("1", "2"):
        x = f[anzahl]
        teile.append(f"{min(x['tests'])} bis {max(x['tests'])}")
        teile.append(f"{E.komma(mean(x['eindeutig_prozent']))} %")
        teile.append(TX.med([median(x["median_kandidaten"])]))
    return "| " + " | ".join(teile) + " |"


def alle_zeilen(tab) -> dict:
    return {
        "vergleich": [zeile_vergleich(tab, *f) for f in C.FAELLE_NEUSTART],
        "laenger": [zeile_laenger(tab, *f) for f in C.FAELLE],
        "dreier": [zeile_dreier(tab, v, k) for v, k in C.FAELLE if k >= 3],
        "schuld": [zeile_schuld(tab, *f) for f in C.FAELLE_SCHULD],
    }


if __name__ == "__main__":
    for name, zeilen in alle_zeilen(E.lade_tabellen()).items():
        print(name)
        print("\n".join(zeilen))
