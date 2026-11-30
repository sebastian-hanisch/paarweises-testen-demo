"""Orakel: dieselben Aussagen auf einem unabhängigen Rechenweg (itertools-Aufzählung, vollständige Suche, HiGHS, CP-SAT)."""

import itertools
import math

import numpy as np
import pytest
from scipy.optimize import linprog

import pwt_evaluation as E
import pwt_felder as F
from conftest import paare_unabhaengig, vollstaendig
from pwt_bekannt import SELBST, bekannt_minimum
from pwt_konstruktion import feld_v2
from pwt_rng import SplitMix64


def test_paarzaehlung_gegen_itertools():
    rng = SplitMix64(3)
    for _ in range(200):
        werte = [2 + rng.below(3) for _ in range(2 + rng.below(4))]
        feld = [tuple(rng.below(w) for w in werte) for _ in range(rng.below(8))]
        gedeckt = {((p, a), (q, b)) for (p, q), (a, b) in paare_unabhaengig(feld)}
        assert F.gedeckte_paare(feld) == gedeckt
        for t in range(1, len(werte) + 1):
            gesamt = sum(math.prod(werte[i] for i in f) for f in itertools.combinations(range(len(werte)), t))
            assert F.t_anteil(feld, werte, t) == pytest.approx(len(paare_unabhaengig(feld, t)) / gesamt)


def _groesste_clique(nb, n):
    beste = 0

    def rek(g, kandidaten):
        nonlocal beste
        farben, offen, farbe = [], kandidaten, 0
        while offen:
            farbe += 1
            q = offen
            while q:
                x = (q & -q).bit_length() - 1
                q &= ~nb[x] & ~(1 << x)
                offen &= ~(1 << x)
                farben.append((x, farbe))
        for x, c in reversed(farben):
            if g + c <= beste:
                return
            beste = max(beste, g + 1)
            rek(g + 1, kandidaten & nb[x])
            kandidaten &= ~(1 << x)

    rek(0, (1 << n) - 1)
    return beste


@pytest.mark.parametrize("zeilen,erwartet", [(4, 3), (5, 4), (6, 10), (7, 15)])
def test_zwei_werte_spaltensicht_gegen_die_formel(zeilen, erwartet):
    """Ein Parameter ist ein 0/1-Wort der Länge N (erstes Bit 0, sonst umbenennen); zwei passen, wenn alle vier Wertepaare vorkommen."""
    woerter = [w for w in itertools.product(range(2), repeat=zeilen) if w[0] == 0]
    nb = [sum(1 << j for j, y in enumerate(woerter) if len(set(zip(x, y))) == 4) for x in woerter]
    k_max = _groesste_clique(nb, len(woerter))
    assert k_max == erwartet == math.comb(zeilen - 1, math.ceil(zeilen / 2))


def test_binaere_werte_sind_bis_15_parameter_selbst_bewiesen():
    """Aus den vier Cliquensuchen folgt: bei N Zeilen höchstens 3, 4, 10, 15 Parameter. Daraus die kleinste Testzahl bis k = 15."""
    hoechstens = {4: 3, 5: 4, 6: 10, 7: 15}
    for k in range(2, 16):
        n = min(z for z, m in hoechstens.items() if m >= k)
        b = bekannt_minimum(2, k)
        assert b.unten == b.oben == n
        if k >= 4:
            assert b.beleg == SELBST


def test_vier_ja_nein_parameter_brauchen_fuenf_tests():
    alle = list(itertools.product(range(2), repeat=4))
    assert not any(vollstaendig(w, 4, 2) for w in itertools.combinations(alle, 4))
    assert bekannt_minimum(2, 4).unten == 5


def test_drei_werte_fuenf_parameter_brauchen_elf_tests():
    """Spaltensicht für 10 Zeilen: Jeder Wert steht in jeder Spalte mindestens dreimal (4, 3, 3). Erste Spalte 0000111222; es gibt keine vier
    weiteren paarweise passenden Spalten. Ein 11-Zeilen-Feld zeigt, dass 11 reichen."""
    elf = [tuple(map(int, z)) for z in "00011 00100 01201 02222 10221 11112 12000 20002 21020 22121 22210".split()]
    assert len(elf) == 11 and vollstaendig(elf, 5, 3)

    def umbenannt(wort):
        nr = {}
        return tuple(nr.setdefault(x, len(nr)) for x in wort)

    spalten = set()
    for vierer in itertools.combinations(range(10), 4):
        rest = [i for i in range(10) if i not in vierer]
        for dreier in itertools.combinations(rest, 3):
            w = [2] * 10
            for i in vierer:
                w[i] = 0
            for i in dreier:
                w[i] = 1
            spalten.add(umbenannt(w))
    erste = (0, 0, 0, 0, 1, 1, 1, 2, 2, 2)
    passt = lambda x, y: len(set(zip(x, y))) == 9  # noqa: E731
    kandidaten = sorted(s for s in spalten if passt(erste, s))
    nb = [sum(1 << j for j, y in enumerate(kandidaten) if passt(x, y)) for x in kandidaten]
    # Höchstens 3 weitere Spalten: also Felder mit 4 Spalten (Positivkontrolle der Suche), aber keines mit 5
    assert _groesste_clique(nb, len(kandidaten)) == 3
    assert bekannt_minimum(3, 5).unten == 11 and bekannt_minimum(3, 5).beleg == SELBST


@pytest.mark.parametrize("v,k", [(2, 4), (2, 6), (3, 4), (3, 5), (4, 3), (5, 3)])
def test_lp_ueber_alle_tests_ist_v_quadrat(v, k):
    tests = list(itertools.product(range(v), repeat=k))
    paare = [(p, a, q, b) for p, q in itertools.combinations(range(k), 2) for a in range(v) for b in range(v)]
    matrix = np.array([[1.0 if t[p] == a and t[q] == b else 0.0 for t in tests] for p, a, q, b in paare])
    erg = linprog(np.ones(len(tests)), A_ub=-matrix, b_ub=-np.ones(len(paare)), bounds=(0, None), method="highs")
    assert erg.status == 0 and erg.fun == pytest.approx(v * v, abs=1e-7)


def test_zufallsformel_gegen_vollstaendige_aufzaehlung():
    dreier = list(itertools.product(range(2), repeat=3))
    mittel = np.mean([len(paare_unabhaengig([x, y], 3)) / 8 for x in dreier for y in dreier])
    assert mittel == pytest.approx(E.zufall_erwartung(2, 3, 2))
    zwei = list(itertools.product(range(3), repeat=3))
    mittel = np.mean([len(paare_unabhaengig([x, y, z], 2)) / 27 for x in zwei[::5] for y in zwei for z in zwei])
    assert mittel == pytest.approx(E.zufall_erwartung(3, 2, 3), abs=0.01)


def test_v2_felder_decken_den_bewiesenen_anteil():
    for v, k in ((3, 4), (4, 5), (5, 6), (10, 4)):
        feld = feld_v2(v, k)
        for t in (3, 4):
            assert F.t_anteil(feld, [v] * k, t) == pytest.approx(E.anteil_v2_feld(v, t))


def test_cp_sat_bestaetigt_kleine_faelle():
    cp_model = pytest.importorskip("ortools.sat.python.cp_model")

    def moeglich(n, k, v):
        m = cp_model.CpModel()
        b = [[[m.NewBoolVar(f"b{r}_{i}_{a}") for a in range(v)] for i in range(k)] for r in range(n)]
        for r in range(n):
            for i in range(k):
                m.AddExactlyOne(b[r][i])
        for i, j in itertools.combinations(range(k), 2):
            for x in range(v):
                for y in range(v):
                    paar = []
                    for r in range(n):
                        q = m.NewBoolVar(f"p{r}_{i}_{j}_{x}_{y}")
                        m.AddImplication(q, b[r][i][x])
                        m.AddImplication(q, b[r][j][y])
                        paar.append(q)
                    m.AddBoolOr(paar)
        for i in range(k):
            m.AddBoolOr([b[0][i][0]])
        loeser = cp_model.CpSolver()
        loeser.parameters.num_workers = 1
        status = loeser.Solve(m)
        assert status in (cp_model.OPTIMAL, cp_model.FEASIBLE, cp_model.INFEASIBLE)
        return status != cp_model.INFEASIBLE

    for k, v in ((4, 2), (5, 2), (4, 3)):
        n = bekannt_minimum(v, k).unten
        assert moeglich(n, k, v) and not moeglich(n - 1, k, v)
