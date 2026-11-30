"""Eigenschaften, die gelten müssen, ohne dass man das richtige Ergebnis kennt."""

import itertools
import subprocess
import sys
from pathlib import Path

import pytest

import pwt_constants as C
import pwt_evaluation as E
import pwt_felder as F
from conftest import vollstaendig
from pwt_bekannt import bekannt_minimum
from pwt_rng import SplitMix64


def _zufallsfeld(rng, n, k, v):
    return [tuple(rng.below(v) for _ in range(k)) for _ in range(n)]


def test_umbenennen_und_umsortieren_aendert_keine_abdeckung():
    rng = SplitMix64(17)
    for _ in range(40):
        k, v, n = 3 + rng.below(3), 2 + rng.below(3), 3 + rng.below(8)
        feld = _zufallsfeld(rng, n, k, v)
        werte = [list(range(v)) for _ in range(k)]
        for w in werte:
            rng.shuffle(w)
        spalten = list(range(k))
        rng.shuffle(spalten)
        zeilen = list(range(n))
        rng.shuffle(zeilen)
        neu = [tuple(werte[s][feld[z][s]] for s in spalten) for z in zeilen]
        for t in (1, 2, 3):
            assert F.t_anteil(neu, [v] * k, t) == pytest.approx(F.t_anteil(feld, [v] * k, t))


def test_eine_zeile_mehr_senkt_keine_abdeckung():
    rng = SplitMix64(23)
    for _ in range(40):
        k, v, n = 3 + rng.below(3), 2 + rng.below(3), 1 + rng.below(8)
        feld = _zufallsfeld(rng, n, k, v)
        mehr = feld + _zufallsfeld(rng, 1, k, v)
        for t in (2, 3):
            assert F.t_anteil(mehr, [v] * k, t) >= F.t_anteil(feld, [v] * k, t)


def test_gleicher_zufalls_seed_gleicher_plan_und_verschiedene_seeds_verschiedene():
    for funktion in (lambda s: E.lauf_ipog(3, 10, s), lambda s: E.lauf_aetg(3, 10, s),
                     lambda s: E.lauf_suche(3, 7, s, 20_000, False).plan, lambda s: E.lauf_suche(3, 7, s, 20_000, True).plan):
        assert funktion(4) == funktion(4)
    assert len({tuple(E.lauf_ipog(3, 10, s)) for s in range(10)}) > 1
    assert len({tuple(E.lauf_aetg(3, 10, s)) for s in range(10)}) > 1


def test_gleiches_ergebnis_in_einem_zweiten_prozess():
    code = ("import sys; sys.path.insert(0, r'{root}'); import pwt_evaluation as E; "
            "print(E.lauf_ipog(3, 8, 3), E.lauf_aetg(3, 8, 3), E.lauf_suche(3, 8, 3, 20000, False).verlauf)").format(root=Path(__file__).resolve().parent.parent)
    ausgaben = set()
    for hashseed in ("1", "2"):
        r = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, timeout=300, env={**__import__("os").environ, "PYTHONHASHSEED": hashseed},
                           stdin=subprocess.DEVNULL)
        assert r.returncode == 0, r.stderr
        ausgaben.add(r.stdout)
    assert len(ausgaben) == 1


@pytest.mark.parametrize("v", C.V_WERTE)
def test_jeder_erzeugte_plan_ist_vollstaendig_und_nie_unter_dem_kleinsten_bekannten(v):
    lo, hi = C.K_BEREICH[v]
    for k in range(lo, hi + 1):
        unten = bekannt_minimum(v, k).unten
        for plan in (E.lauf_ipog(v, k, 1), E.lauf_aetg(v, k, 1), list(E.lauf_suche(v, k, 1, 5_000, False).plan)):
            assert vollstaendig(plan, k, v)
            assert len(plan) >= unten >= v * v


def test_suche_nie_schlechter_als_ihr_start():
    for seed in range(10):
        start = E.lauf_ipog(3, 10, seed)
        for abkuehlen in (False, True):
            erg = E.lauf_suche(3, 10, seed, 20_000, abkuehlen, start=start)
            assert erg.testzahl <= len(start)
            zahlen = [n for _, n in erg.verlauf]
            assert zahlen == sorted(zahlen, reverse=True) and len(set(zahlen)) == len(zahlen)


def test_die_beiden_annahmeregeln_weichen_irgendwo_ab():
    """Zweig-Test: Die Regel „mit Abkühlen“ wird ausgeführt und liefert auf mindestens einem Fall etwas anderes als der reine Abstieg."""
    verschieden = [E.lauf_suche(3, 7, s, 50_000, False).verlauf != E.lauf_suche(3, 7, s, 50_000, True).verlauf for s in range(5)]
    assert any(verschieden)


def test_die_gierigen_verfahren_weichen_voneinander_ab():
    assert any(len(E.lauf_ipog(3, 10, s)) != len(E.lauf_aetg(3, 10, s)) for s in range(5))


def test_mehr_neustarts_sind_nie_schlechter():
    for art in ("ipog", "aetg"):
        zahlen = E.neustarts(3, 7, 2, art, 40)
        assert [min(zahlen[:i]) for i in range(1, 41)] == sorted((min(zahlen[:i]) for i in range(1, 41)), reverse=True)
        assert E.bestes_aus(3, 7, 2, art, 10) >= E.bestes_aus(3, 7, 2, art, 40)


def test_kandidaten_enthalten_immer_den_fehler():
    for seed in range(5):
        plan = E.schuld_plaene(3, 6, seed, 2)
        from pwt_schuld import ergebnisse_bei_fehler, kandidaten_schuld

        for fehler in itertools.islice(sorted(F.alle_paare([3] * 6)), 0, None, 7):
            assert fehler in kandidaten_schuld(plan, ergebnisse_bei_fehler(plan, fehler))
