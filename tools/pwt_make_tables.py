"""Erzeugt die eingefrorenen Messreihen in `pwt_tabellen.json` bzw. prüft sie.

    python tools/pwt_make_tables.py            # alles neu messen (mehrere Minuten, 4 Prozesse)
    python tools/pwt_make_tables.py --check    # Form prüfen und einen Teil der wiederholbaren Läufe exakt nachrechnen

Wiederholbar (ganze Zahlen, SplitMix64, keine Gleitkomma-Entscheidung): Läufe nach IPOG und AETG-artig, die Suche **ohne Abkühlen**, die Schuldfrage.
--check rechnet davon nach: alle Einzelläufe nach IPOG und AETG-artig, je Fall mit Neustart-Vergleich eine IPOG-Neustartreihe (Zufalls-Seed 0), die
Schuldfrage und eine Stichprobe der Suche; AETG-Neustartreihen und die Wahl der Kandidatenzahl nicht.
Die Läufe **mit Abkühlen** hängen an `exp` der Plattform und werden bei --check nicht exakt verglichen. Die Zahl R der Neustarts „bei etwa gleicher
Rechenzeit“ beruht auf Zeiten dieses Rechners (ein Prozess); sie wird hier einmal festgelegt und danach nur als Zahl benutzt. Die Suche zieht ihre
Zufallszahlen dabei blockweise mit numpy, die gierigen Verfahren rechnen in reinem Python; das begünstigt die Suche.
"""

import json
import os
import platform
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean, median

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pwt_constants as C  # noqa: E402
import pwt_evaluation as E  # noqa: E402
from pwt_bekannt import bekannt_minimum  # noqa: E402
from pwt_felder import alle_paare, fehlende_paare, t_anteil  # noqa: E402
from pwt_schuld import anteil_eindeutig, kandidatenzahlen_je_fehler  # noqa: E402
from pwt_suche import Strom, schrittbudget_suche, testzahl_nach  # noqa: E402

PROZESSE = 4
KAL_SCHRITTE = 200_000


def pruefe_plan(plan, v, k):
    assert not fehlende_paare(plan, alle_paare([v] * k)), (v, k, "Plan unvollständig")


def abdeckungen(plan, v, k):
    return {"n": len(plan), **{f"t{t}": t_anteil(plan, [v] * k, t) for t in (3, 4) if t <= k}}


# --- Zeiten (ein Prozess) --------------------------------------------------------------------------------------------------------------------

def zeit_median(funktion, wiederholungen):
    zeiten = []
    for i in range(wiederholungen):
        t0 = time.perf_counter()
        funktion(i)
        zeiten.append(time.perf_counter() - t0)
    return median(zeiten)


def kalibriere():
    """Je Fall die Zeit von 200 000 Suchschritten (Ziel 1: die Suche hört nie früh auf) und die Zeit eines gierigen Laufs; daraus R."""
    zeilen = {}
    for v, k in C.FAELLE_NEUSTART:
        start = E.lauf_ipog(v, k, 0)
        suche = zeit_median(lambda i: schrittbudget_suche(start, k, v, KAL_SCHRITTE, Strom(i), False, 1), 3)
        ipog_s = zeit_median(lambda i: E.lauf_ipog(v, k, 0, i), 15)
        eintrag = {"suche_s": round(suche, 4), "ipog_s": round(ipog_s, 6), "R_ipog": max(1, round(suche / ipog_s)), "aetg": {}}
        for c in C.AETG_KANDIDATEN_WAHL:
            a = zeit_median(lambda i: E.lauf_aetg(v, k, 0, i, c), 9)
            eintrag["aetg"][str(c)] = {"lauf_s": round(a, 6), "R": max(1, round(suche / a))}
        zeilen[E.fall_schluessel(v, k)] = eintrag
        print(f"  Zeiten v={v} k={k}: 200k Schritte {suche:.3f} s, IPOG {ipog_s * 1000:.2f} ms -> R {eintrag['R_ipog']}", flush=True)
    return zeilen


# --- AETG-Kandidatenzahl auf getrennten Seeds ----------------------------------------------------------------------------------------------

def _stimme(auftrag):
    v, k, c, r, seed = auftrag
    return v, k, c, E.bestes_aus(v, k, seed, "aetg", r, c)


def stimme_aetg(zeiten, pool):
    auftraege = [(v, k, c, zeiten[E.fall_schluessel(v, k)]["aetg"][str(c)]["R"], s) for v, k in C.FAELLE_NEUSTART
                 for c in C.AETG_KANDIDATEN_WAHL for s in C.STIMM_SEEDS]
    ergebnisse = list(pool.map(_stimme, auftraege))
    wahl = {}
    for v, k in C.FAELLE_NEUSTART:
        mittel = {}
        for c in C.AETG_KANDIDATEN_WAHL:
            werte = [e[3] for e in ergebnisse if e[:3] == (v, k, c)]
            mittel[c] = (median(werte), mean(werte))
        # kleinster Median, dann kleinstes Mittel; bei Gleichstand die Voreinstellung 10, dann die kleinere Zahl
        beste = min(mittel, key=lambda c: (mittel[c], c != C.AETG_KANDIDATEN, c))
        wahl[E.fall_schluessel(v, k)] = {"kandidaten": beste, "je_kandidaten": {str(c): {"median": m[0], "mittel": round(m[1], 3)} for c, m in mittel.items()}}
    return wahl


# --- Suche (beide Annahmeregeln) und einzelne gierige Läufe ---------------------------------------------------------------------------------

def _lauf(auftrag):
    v, k, seed = auftrag
    ipog_plan = E.lauf_ipog(v, k, seed)
    aetg_plan = E.lauf_aetg(v, k, seed)
    pruefe_plan(ipog_plan, v, k)
    pruefe_plan(aetg_plan, v, k)
    eintrag = {"v": v, "k": k, "seed": seed, "ipog": len(ipog_plan), "aetg": len(aetg_plan), "ipog_abdeckung": abdeckungen(ipog_plan, v, k)}
    for name, abkuehlen in (("abstieg", False), ("abkuehlen", True)):
        t0 = time.perf_counter()
        erg = E.lauf_suche(v, k, seed, C.MARKEN[-1], abkuehlen, start=ipog_plan)
        dauer = time.perf_counter() - t0
        pruefe_plan(erg.plan, v, k)
        assert erg.testzahl >= bekannt_minimum(v, k).unten
        eintrag[name] = {"verlauf": [list(p) for p in erg.verlauf], "bei": {str(m): testzahl_nach(erg.verlauf, m) for m in C.MARKEN}, "dauer_s": round(dauer, 2)}
        if name == "abstieg":
            eintrag["suche_abdeckung"] = abdeckungen(erg.plan, v, k)
    return eintrag


# --- Neustarts ---------------------------------------------------------------------------------------------------------------------------------

def _neustart(auftrag):
    v, k, art, r, c, seed = auftrag
    werte = E.neustarts(v, k, seed, art, 2 * r, c)
    return v, k, art, seed, min(werte[:r]), min(werte)


def miss_neustarts(zeiten, wahl, pool):
    auftraege = []
    for v, k in C.FAELLE_NEUSTART:
        s = E.fall_schluessel(v, k)
        c = wahl[s]["kandidaten"]
        for seed in C.MESS_SEEDS:
            auftraege.append((v, k, "ipog", zeiten[s]["R_ipog"], C.AETG_KANDIDATEN, seed))
            auftraege.append((v, k, "aetg", zeiten[s]["aetg"][str(c)]["R"], c, seed))
    ergebnisse = list(pool.map(_neustart, auftraege))
    zeilen = {}
    for v, k in C.FAELLE_NEUSTART:
        s = E.fall_schluessel(v, k)
        c = wahl[s]["kandidaten"]
        eintrag = {}
        for art, r in (("ipog", zeiten[s]["R_ipog"]), ("aetg", zeiten[s]["aetg"][str(c)]["R"])):
            rs = sorted((e for e in ergebnisse if e[:3] == (v, k, art)), key=lambda e: e[3])
            eintrag[art] = {"R": r, "werte": [e[4] for e in rs], "werte_doppelt": [e[5] for e in rs]}
        eintrag["aetg"]["kandidaten"] = c
        zeilen[s] = eintrag
    return zeilen


# --- Schuldfrage -------------------------------------------------------------------------------------------------------------------------------

def miss_schuld():
    zeilen = {}
    for v, k in C.FAELLE_SCHULD:
        eintrag = {}
        for anzahl in (1, 2):
            groessen, eindeutig, kandidaten = [], [], []
            for seed in C.MESS_SEEDS:
                plan = E.schuld_plaene(v, k, seed, anzahl)
                pruefe_plan(plan, v, k)
                z = kandidatenzahlen_je_fehler(plan, k, v)
                groessen.append(len(plan))
                eindeutig.append(anteil_eindeutig(z))
                kandidaten.append(median(z))
            eintrag[str(anzahl)] = {"tests": groessen, "eindeutig_prozent": eindeutig, "median_kandidaten": kandidaten}
        zeilen[E.fall_schluessel(v, k)] = eintrag
    return zeilen


# --- Zusammenfassung -------------------------------------------------------------------------------------------------------------------------

def paarvergleich(laeufe):
    """90 Paarläufe (neun Neustart-Fälle × 10 Zufalls-Seeds) bei 200 000 Schritten: Abkühlen gegen reinen Abstieg mit demselben Startwert."""
    z = {"schritte": 200_000, "paare": 0, "gleich": 0, "abkuehlen_kleiner": 0, "abstieg_kleiner": 0}
    for e in laeufe:
        if (e["v"], e["k"]) not in C.FAELLE_NEUSTART:
            continue
        a, b = e["abkuehlen"]["bei"]["200000"], e["abstieg"]["bei"]["200000"]
        z["paare"] += 1
        z["gleich" if a == b else ("abkuehlen_kleiner" if a < b else "abstieg_kleiner")] += 1
    return z


def baue():
    t0 = time.perf_counter()
    print("Zeiten (ein Prozess) ...", flush=True)
    zeiten = kalibriere()
    with ProcessPoolExecutor(max_workers=PROZESSE) as pool:
        print("AETG-Kandidatenzahl auf getrennten Zufalls-Seeds ...", flush=True)
        wahl = stimme_aetg(zeiten, pool)
        print(f"  {time.perf_counter() - t0:.0f} s; Suche in {len(C.FAELLE)} Fällen ...", flush=True)
        laeufe = list(pool.map(_lauf, [(v, k, s) for v, k in C.FAELLE for s in C.MESS_SEEDS]))
        print(f"  {time.perf_counter() - t0:.0f} s; Neustarts ...", flush=True)
        neustart = miss_neustarts(zeiten, wahl, pool)
    print(f"  {time.perf_counter() - t0:.0f} s; Schuldfrage ...", flush=True)
    daten = {
        "meta": {"python": platform.python_version(), "messrechner": "Windows-Rechner der Entwicklung, Python (Suche mit numpy-Zufallszahlen), ein Prozess für die Zeiten"},
        "zeiten": zeiten,
        "aetg_wahl": wahl,
        "laeufe": laeufe,
        "neustarts": neustart,
        "paarvergleich": paarvergleich(laeufe),
        "schuld": miss_schuld(),
    }
    print(f"fertig nach {time.perf_counter() - t0:.0f} s", flush=True)
    return daten


def schreibe(daten):
    text = json.dumps(daten, ensure_ascii=False, indent=1, sort_keys=True)
    E.TABELLEN_PFAD.write_bytes((text + "\n").encode("utf-8"))


def pruefe():
    """--check: Form und ein Teil der wiederholbaren Läufe."""
    d = json.loads(E.TABELLEN_PFAD.read_text(encoding="utf-8"))
    fehler = []
    zahl = 0

    def ok(bedingung, was):
        nonlocal zahl
        zahl += 1
        if not bedingung:
            fehler.append(was)

    ok(set(d) == {"meta", "zeiten", "aetg_wahl", "laeufe", "neustarts", "paarvergleich", "schuld"}, "Schlüssel")
    ok(len(d["laeufe"]) == len(C.FAELLE) * len(C.MESS_SEEDS), "Zahl der Läufe")
    ok(set(d["neustarts"]) == {E.fall_schluessel(*f) for f in C.FAELLE_NEUSTART}, "Neustart-Fälle")
    ok(set(d["schuld"]) == {E.fall_schluessel(*f) for f in C.FAELLE_SCHULD}, "Schuld-Fälle")
    ok(d["paarvergleich"] == paarvergleich(d["laeufe"]), "Paarvergleich passt nicht zu den Läufen")
    for e in d["laeufe"]:
        v, k, s = e["v"], e["k"], e["seed"]
        plan = E.lauf_ipog(v, k, s)
        ok(len(plan) == e["ipog"], f"IPOG {v},{k},{s}")
        ok(len(E.lauf_aetg(v, k, s)) == e["aetg"], f"AETG {v},{k},{s}")
        for name in ("abstieg", "abkuehlen"):
            ok(e[name]["bei"] == {str(m): testzahl_nach(e[name]["verlauf"], m) for m in C.MARKEN}, f"Marken {name} {v},{k},{s}")
    print("  IPOG und AETG-artig exakt nachgerechnet", flush=True)
    for s in (0, 1):
        e = next(x for x in d["laeufe"] if (x["v"], x["k"], x["seed"]) == (3, 7, s))
        erg = E.lauf_suche(3, 7, s, 200_000, False)
        soll = [p for p in e["abstieg"]["verlauf"] if p[0] <= 200_000]
        ok([list(p) for p in erg.verlauf] == soll, f"Abstieg (3,7), Zufalls-Seed {s}, 200 000 Schritte")
    for schluessel, eintrag in d["neustarts"].items():
        v, k = map(int, schluessel.split(","))
        r = eintrag["ipog"]["R"]
        ok(E.bestes_aus(v, k, 0, "ipog", r) == eintrag["ipog"]["werte"][0], f"Neustarts IPOG {schluessel}, Zufalls-Seed 0")
    ok(miss_schuld() == d["schuld"], "Schuldfrage")
    if fehler:
        print("\n".join(fehler[:30]))
        print(f"{len(fehler)} von {zahl} Prüfungen fehlgeschlagen")
        return 1
    print(f"GESAMT: {zahl} Prüfungen, 0 Fehler")
    return 0


if __name__ == "__main__":
    if "--schuld" in sys.argv:      # nur die Schuldfrage neu rechnen; Zeiten, Läufe und Neustartreihen bleiben eingefroren
        daten = json.loads(E.TABELLEN_PFAD.read_text(encoding="utf-8"))
        daten["schuld"] = miss_schuld()
        schreibe(daten)
        print("Schuldfrage neu gerechnet", flush=True)
        raise SystemExit(0)
    if "--check" in sys.argv:
        raise SystemExit(pruefe())
    schreibe(baue())
