"""Randfälle: kleinste und größte Reglerwerte, zwei Parameter, Budget 0, die Suche am Ziel, ungültige Eingaben."""

import pytest

import pwt_constants as C
import pwt_evaluation as E
import pwt_felder as F
from conftest import vollstaendig
from pwt_bekannt import bekannt_minimum
from pwt_konstruktion import feld_v2


@pytest.mark.parametrize("v", C.V_WERTE)
def test_zwei_parameter_brauchen_v_quadrat(v):
    assert bekannt_minimum(v, 2).unten == v * v
    assert len(E.lauf_ipog(v, 2, 0)) == v * v and len(E.lauf_aetg(v, 2, 0)) == v * v
    erg = E.lauf_suche(v, 2, 0, 1000, False)
    assert erg.testzahl == v * v and erg.schritte == 0 and erg.am_ziel


def test_bekannt_minimum_ueber_das_ganze_reglerraster():
    for v in C.V_WERTE:
        lo, hi = C.K_BEREICH[v]
        vorher = v * v
        for k in range(2, hi + 1):
            b = bekannt_minimum(v, k)
            assert v * v <= b.unten <= b.oben and b.beleg
            assert b.unten >= vorher      # mehr Parameter brauchen nie weniger Tests
            vorher = b.unten
        assert bekannt_minimum(v, hi).text()


@pytest.mark.parametrize("v,k", [(2, 20), (3, 20), (4, 10), (5, 10), (10, 4)])
def test_groesste_reglerwerte_laufen(v, k):
    plan = E.lauf_ipog(v, k, 999)
    assert vollstaendig(plan, k, v)
    erg = E.lauf_suche(v, k, 999, 2_000, False)
    assert vollstaendig(erg.plan, k, v)


def test_t_anteil_t_gleich_k():
    assert F.t_anteil([(0, 0, 0)], [2, 2, 2], 3) == pytest.approx(1 / 8)


def test_zufaelliger_fehler_ist_gueltig():
    for v in C.V_WERTE:
        for k in range(*C.K_BEREICH[v]) or [4]:
            for s in range(20):
                (p, a), (q, b) = E.zufaelliger_fehler(v, k, s)
                assert 0 <= p < q < k and 0 <= a < v and 0 <= b < v


def test_konstruktion_deckt_alle_v2_faelle_des_reglers():
    for v in C.V_WERTE:
        for k in range(3, C.K_BEREICH[v][1] + 1):
            b = bekannt_minimum(v, k)
            hat = feld_v2(v, k) is not None
            assert hat == (b.unten == v * v)
