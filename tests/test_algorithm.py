"""Jede Einheit des Kerns an einer Mini-Instanz, die sich von Hand nachrechnen lässt."""

from fractions import Fraction
from itertools import product

import pytest

import pwt_aetg as AE
import pwt_evaluation as E
import pwt_felder as F
import pwt_ipog as IP
import pwt_konstruktion as KO
import pwt_schuld as SCH
import pwt_suche as SU
from conftest import FesterZufall, paare_unabhaengig, vollstaendig
from pwt_bekannt import SELBST, binaer_minimum, bekannt_minimum
from pwt_rng import SplitMix64


# --- Baustein -----------------------------------------------------------------------------------------------------------------------------

def test_alle_paare_und_paare_eines_tests():
    assert len(F.alle_paare([2, 3, 2])) == 6 + 4 + 6                # P1·P2, P1·P3, P2·P3
    assert F.paare_eines_tests((1, 2, 0)) == {((0, 1), (1, 2)), ((0, 1), (2, 0)), ((1, 2), (2, 0))}
    assert len(F.alle_paare([3] * 4)) == 54 and len(F.paare_eines_tests((0, 0, 0, 0))) == 6


def test_fehlende_paare_am_neuntestfeld(neun_tests):
    ziel = F.alle_paare([3] * 4)
    assert F.fehlende_paare(neun_tests, ziel) == set()
    assert len(F.fehlende_paare(neun_tests[1:], ziel)) == 6        # jeder Test steuert 6 Paare bei, die sonst nirgends stehen
    assert F.fehlende_paare([], ziel) == set(ziel)


def test_t_anteil_am_neuntestfeld(neun_tests):
    assert F.t_anteil(neun_tests, [3] * 4, 2) == 1.0
    assert F.t_anteil(neun_tests, [3] * 4, 3) == pytest.approx(Fraction(1, 3))
    assert F.t_anteil(neun_tests, [3] * 4, 4) == pytest.approx(Fraction(9, 81))
    with pytest.raises(ValueError):
        F.t_anteil(neun_tests, [3] * 4, 5)


def test_gemischte_wertebereiche():
    feld = [(0, 0, 0), (1, 2, 1)]
    assert F.t_anteil(feld, [2, 3, 2], 2) == pytest.approx(6 / 16)
    assert F.gedeckte_paare(feld) == F.paare_eines_tests((0, 0, 0)) | F.paare_eines_tests((1, 2, 1))


def test_zufall_erwartung_von_hand():
    assert E.zufall_erwartung(2, 3, 2) == pytest.approx(1 - (7 / 8) ** 2)
    assert E.zufall_erwartung(3, 3, 9) == pytest.approx(1 - (26 / 27) ** 9)
    assert E.anteil_v2_feld(3, 3) == pytest.approx(1 / 3) and E.anteil_v2_feld(10, 4) == pytest.approx(0.01)


# --- nach IPOG ------------------------------------------------------------------------------------------------------------------------------

def test_ipog_waagrecht_von_hand():
    """3 Ja/Nein-Parameter, Gleichstände immer „erste Wahl“: 4 Tests, jeder Schritt nachgerechnet."""
    tests = IP.ipog_start(2)
    assert tests == [[0, 0], [0, 1], [1, 0], [1, 1]]
    offen = IP.offene_paare_neu(2, 2)
    assert len(offen) == 8
    IP.ipog_waagrecht(tests, 2, 2, offen, FesterZufall())
    # Test 00: beide Werte decken 2 → 0. Test 01: Wert 1 deckt 2, Wert 0 nur 1 → 1. Test 10: 1. Test 11: 0.
    assert [t[2] for t in tests] == [0, 1, 1, 0]
    assert offen == set()


def test_ipog_senkrecht_haengt_an_und_fuellt_freie_felder():
    tests = [[0, 0, 0], [1, 1, 1]]
    offen = {(0, 0, 1), (1, 0, 1)}          # (Parameter 1 = 0, Parameter 3 = 1) und (Parameter 2 = 0, Parameter 3 = 1)
    IP.ipog_senkrecht(tests, 2, offen)
    assert tests == [[0, 0, 0], [1, 1, 1], [0, 0, 1]]      # erstes Paar: neuer Test mit freiem Feld, zweites füllt es
    assert offen == set()
    tests = [[None, 1, 0]]
    offen = {(0, 1, 0)}
    IP.ipog_senkrecht(tests, 2, offen)
    assert tests == [[1, 1, 0]]


def _alle_zufallswege(k, v):
    """Alle Wege, die sich durch die Wahl bei Gleichständen und beim Auffüllen ergeben (Tiefensuche über below())."""
    groessen = set()
    stapel = [()]
    while stapel:
        folge = stapel.pop()
        zufall = FesterZufall(folge)
        plan = IP.ipog(k, v, zufall)
        assert vollstaendig(plan, k, v)
        groessen.add(len(plan))
        for stelle in range(len(folge), len(zufall.grenzen)):
            for wahl in range(1, zufall.grenzen[stelle]):
                stapel.append(folge + (0,) * (stelle - len(folge)) + (wahl,))
    return groessen


def test_ipog_bei_drei_ja_nein_parametern_ueber_alle_gleichstaende():
    assert _alle_zufallswege(3, 2) == {4}


def test_ipog_fuellt_und_bleibt_vollstaendig():
    for k, v in ((2, 3), (4, 3), (6, 2), (4, 5)):
        plan = IP.ipog(k, v, SplitMix64(1))
        assert vollstaendig(plan, k, v) and all(0 <= x < v for t in plan for x in t)
    assert len(IP.ipog(2, 5, SplitMix64(3))) == 25
    with pytest.raises(ValueError):
        IP.ipog(1, 3, SplitMix64(0))


# --- AETG-artig ---------------------------------------------------------------------------------------------------------------------------------

def test_paarnummern_hin_und_zurueck():
    n = AE.PaarNummern(4, 3)
    assert n.zahl == 54
    for nr in range(n.zahl):
        assert n.nummer(*n.zerlegen(nr)) == nr
    assert n.nummer(2, 1, 0, 2) == n.nummer(0, 2, 2, 1)
    assert len(set(n.im_test((0, 1, 2, 0)))) == 6


def test_aetg_erster_test_deckt_alle_paare_neu():
    n = AE.PaarNummern(5, 3)
    offen = bytearray([1]) * n.zahl
    for seed in range(20):
        test, gewinn = AE.aetg_kandidat(n, offen, list(range(n.zahl)), SplitMix64(seed))
        assert gewinn == 10 and len(set(n.im_test(test))) == 10


def test_aetg_kandidat_gewinn_stimmt_mit_der_neuzaehlung():
    n = AE.PaarNummern(5, 3)
    rng = SplitMix64(5)
    offen = bytearray(rng.below(2) for _ in range(n.zahl))
    offene = [i for i in range(n.zahl) if offen[i]]
    for _ in range(50):
        test, gewinn = AE.aetg_kandidat(n, offen, offene, rng)
        assert gewinn == sum(offen[x] for x in n.im_test(test)) >= 1


def test_aetg_waehle_nimmt_den_ersten_besten():
    assert AE.aetg_waehle([([0], 3), ([1], 5), ([2], 5)]) == ([1], 5)


def test_aetg_plan_vollstaendig():
    for k, v in ((2, 3), (4, 3), (8, 2), (5, 4)):
        assert vollstaendig(AE.aetg(k, v, SplitMix64(2)), k, v)
    assert len(AE.aetg(2, 4, SplitMix64(0))) == 16          # zwei Parameter: jedes Wertepaar braucht einen eigenen Test
    with pytest.raises(ValueError):
        AE.aetg(3, 3, SplitMix64(0), kandidaten=0)


# --- Suche bei fester Testzahl --------------------------------------------------------------------------------------------------------------

def test_strom_stimmt_mit_splitmix64():
    for seed in (0, 7, 12345, 2**63 + 5):
        a, s = SplitMix64(seed), SU.Strom(seed)
        assert [a.next_u64() for _ in range(500)] == s.u64(200).tolist() + s.u64(300).tolist()
    a, s = SplitMix64(99), SU.Strom(99)
    assert [a.below(7) for _ in range(50)] == s.unter(7, 50)
    a, s = SplitMix64(99), SU.Strom(99)
    assert [a.random() for _ in range(50)] == s.zufall(50)


def test_temper_delta_gleich_neuzaehlung():
    rng = SplitMix64(11)
    for _ in range(200):
        k, v, n = 3 + rng.below(4), 2 + rng.below(3), 2 + rng.below(8)
        feld = [[rng.below(v) for _ in range(k)] for _ in range(n)]
        zaehler = SU.zaehler_aufbauen(feld, k, v)
        assert SU.fehlende_zahl(zaehler, k) == len(F.fehlende_paare(feld, F.alle_paare([v] * k)))
        r, i, neu = rng.below(n), rng.below(k), rng.below(v)
        andere = [j for j in range(k) if j != i]
        vorher = SU.fehlende_zahl(zaehler, k)
        delta = SU.temper_delta(zaehler, feld[r], i, neu, v, andere)
        if neu != feld[r][i]:
            SU.temper_anwenden(zaehler, feld[r], i, neu, v, andere)
        assert delta == SU.fehlende_zahl(zaehler, k) - vorher
        assert zaehler == SU.zaehler_aufbauen(feld, k, v)


def test_temper_annahme_von_hand():
    assert SU.temper_annahme(-2, 0.15, 0.999, False) and SU.temper_annahme(0, 0.15, 0.999, False)
    assert not SU.temper_annahme(1, 0.15, 0.0, False)                      # ohne Abkühlen nie eine Verschlechterung
    schwelle = 2.718281828459045 ** (-1 / 0.15)
    assert SU.temper_annahme(1, 0.15, schwelle * 0.99, True) and not SU.temper_annahme(1, 0.15, schwelle * 1.01, True)


@pytest.mark.parametrize("abkuehlen", [False, True])
def test_temper_lauf_gegen_einfache_nachrechnung(abkuehlen):
    """Die ersten Schritte noch einmal mit Neuzählen aller Paare statt Zählern (gleiche Zufallsfolge)."""
    n, k, v, schritte = 5, 4, 3, 60
    protokoll = []
    ergebnis, benutzt = SU.temper_lauf(n, k, v, SU.Strom(4), schritte, abkuehlen, lauflaenge=60, protokoll=protokoll)
    strom = SU.Strom(4)
    werte = strom.unter(v, n * k)
    feld = [werte[r * k:(r + 1) * k] for r in range(n)]
    zeilen, spalten, spruenge, muenzen = strom.unter(n, 60), strom.unter(k, 60), strom.unter(v - 1, 60), strom.zufall(60)

    def fehlend(f):
        return k * (k - 1) // 2 * v * v - len(paare_unabhaengig(f))

    soll = [fehlend(feld)]
    temperatur = 0.15
    for s in range(schritte):
        neu = [list(t) for t in feld]
        i, r = spalten[s], zeilen[s]
        neu[r][i] = (feld[r][i] + 1 + spruenge[s]) % v
        d = fehlend(neu) - fehlend(feld)
        if d <= 0 or (abkuehlen and muenzen[s] < 2.718281828459045 ** (-d / temperatur)):
            feld = neu
            soll.append(soll[-1] + d)
            if soll[-1] == 0:
                break
        temperatur *= (0.02 / 0.15) ** (1 / 60)
    assert protokoll == soll
    assert (ergebnis is None) == (soll[-1] != 0) and (ergebnis is None or vollstaendig(ergebnis, k, v))


def test_ohne_abkuehlen_steigt_die_zahl_fehlender_paare_nie():
    rng = SplitMix64(8)
    for lauf in range(200):
        k, v = 3 + rng.below(5), 2 + rng.below(3)
        n = v * v + rng.below(4)
        protokoll = []
        SU.temper_lauf(n, k, v, SU.Strom(lauf), 300, False, lauflaenge=300, protokoll=protokoll)
        assert all(b <= a for a, b in zip(protokoll, protokoll[1:]))


def test_budget_null_laesst_den_plan_unveraendert():
    start = IP.ipog(5, 3, SplitMix64(0))
    erg = SU.schrittbudget_suche(start, 5, 3, 0, SU.Strom(0), False, 9)
    assert list(erg.plan) == [tuple(t) for t in start] and erg.verlauf == ((0, len(start)),) and erg.schritte == 0 and erg.gefunden_nach == 0


def test_schritte_werden_genau_gezaehlt():
    start = IP.ipog(7, 3, SplitMix64(0))
    erg = SU.schrittbudget_suche(start, 7, 3, 1234, SU.Strom(1), False, 1, lauflaenge=500)    # Ziel 1 ist unerreichbar: alle Schritte werden verbraucht
    assert erg.schritte == 1234 and not erg.am_ziel


def test_am_ziel_hoert_die_suche_auf():
    start = KO.feld_v2(3, 4)
    erg = SU.schrittbudget_suche(start, 4, 3, 10_000, SU.Strom(1), False, 9)
    assert erg.schritte == 0 and erg.am_ziel and erg.testzahl == 9


@pytest.mark.parametrize("abkuehlen", [False, True])
def test_groesseres_budget_setzt_die_kleinere_suche_fort(abkuehlen):
    start = IP.ipog(10, 3, SplitMix64(2))
    klein = SU.schrittbudget_suche(start, 10, 3, 7_000, SU.Strom(5), abkuehlen, 14, lauflaenge=2_000)
    gross = SU.schrittbudget_suche(start, 10, 3, 20_000, SU.Strom(5), abkuehlen, 14, lauflaenge=2_000)
    assert gross.verlauf[:len(klein.verlauf)] == klein.verlauf
    assert SU.testzahl_nach(gross.verlauf, 7_000) == klein.testzahl


def test_testzahl_nach():
    verlauf = ((0, 12), (100, 11), (500, 10))
    assert [SU.testzahl_nach(verlauf, s) for s in (0, 99, 100, 499, 500, 10**6)] == [12, 12, 11, 11, 10, 10]


# --- Schuldfrage, Konstruktion, bekannte Zahlen ------------------------------------------------------------------------------------------------

def test_neuntestfeld_ein_roter_test_sechs_kandidaten(neun_tests):
    for fehler in F.alle_paare([3] * 4):
        rot = SCH.ergebnisse_bei_fehler(neun_tests, fehler)
        assert sum(rot) == 1
        kandidaten = SCH.kandidaten_schuld(neun_tests, rot)
        assert len(kandidaten) == 6 and fehler in kandidaten


@pytest.mark.parametrize("anzahl", [1, 2])
@pytest.mark.parametrize("v,k", [(2, 6), (3, 5), (4, 4)])
def test_kandidaten_sind_genau_die_paare_mit_demselben_ergebnis(v, k, anzahl):
    """Orakel ohne die Formel der Demo: Kandidat ist, was als fehlerhaftes Paar dieselben Testergebnisse erzeugen würde. Dieser Test hätte die frühere
    Fassung (Vereinigung statt Durchschnitt der gescheiterten Tests) widerlegt."""
    for seed in range(3):
        plan = list(IP.ipog(k, v, SplitMix64(seed)))
        if anzahl == 2:
            plan += IP.ipog(k, v, SplitMix64(seed + 100))
        alle = list(F.alle_paare([v] * k))
        ergebnisse = {f: tuple(SCH.ergebnisse_bei_fehler(plan, f)) for f in alle}
        zahlen = SCH.kandidatenzahlen_je_fehler(plan, k, v)
        nummern = AE.PaarNummern(k, v)
        for nr in range(nummern.zahl):
            i, a, j, b = nummern.zerlegen(nr)
            fehler = ((i, a), (j, b))
            gleich = {f for f in alle if ergebnisse[f] == ergebnisse[fehler]}
            assert SCH.kandidaten_schuld(plan, list(ergebnisse[fehler])) == gleich
            assert zahlen[nr] == len(gleich)


def test_ohne_gescheiterten_test_wird_kein_paar_genannt():
    assert SCH.kandidaten_schuld([(0, 0), (0, 1)], [False, False]) == set()


def test_doppelter_plan_kann_eindeutig_machen():
    """Zwei Parameter mit zwei Werten: Der vollständige Plan mit 4 Tests nennt jedes Paar eindeutig, denn jeder Test enthält nur ein Paar."""
    plan = list(product(range(2), repeat=2))
    assert SCH.kandidatenzahlen_je_fehler(plan, 2, 2) == [1, 1, 1, 1]
    assert SCH.anteil_eindeutig([1, 1, 6, 2]) == 50.0


def test_kandidatenzahlen_gegen_kandidaten_schuld():
    for seed in range(5):
        plan = IP.ipog(5, 3, SplitMix64(seed))
        nummern = AE.PaarNummern(5, 3)
        zahlen = SCH.kandidatenzahlen_je_fehler(plan, 5, 3)
        for nr in range(nummern.zahl):
            i, a, j, b = nummern.zerlegen(nr)
            fehler = ((i, a), (j, b))
            assert zahlen[nr] == len(SCH.kandidaten_schuld(plan, SCH.ergebnisse_bei_fehler(plan, fehler)))


@pytest.mark.parametrize("v,k", [(2, 3), (3, 4), (4, 5), (5, 6), (10, 4), (10, 2)])
def test_konstruktion_jedes_paar_genau_einmal(v, k):
    feld = KO.feld_v2(v, k)
    assert len(feld) == v * v and len(paare_unabhaengig(feld)) == k * (k - 1) // 2 * v * v == v * v * (k * (k - 1) // 2)


def test_die_zwei_quadrate_sind_lateinisch_und_orthogonal():
    for q in (KO.QUADRAT_A, KO.QUADRAT_B):
        assert all(len(set(z)) == 10 for z in q) and all(len({z[s] for z in q}) == 10 for s in range(10))
    assert len({(KO.QUADRAT_A[z][s], KO.QUADRAT_B[z][s]) for z in range(10) for s in range(10)}) == 100


def test_konstruktion_gibt_ausserhalb_der_bereiche_nichts():
    assert KO.feld_v2(2, 4) is None and KO.feld_v2(3, 5) is None and KO.feld_v2(10, 5) is None and KO.feld_v2(4, 6) is None


def test_binaerformel_und_tabelle():
    assert [binaer_minimum(k) for k in (2, 3, 4, 5, 10, 11, 15, 16, 20, 35, 36)] == [4, 4, 5, 6, 6, 7, 7, 8, 8, 8, 9]
    assert bekannt_minimum(2, 15).beleg == SELBST and bekannt_minimum(2, 16).beleg == "Formel"
    assert bekannt_minimum(3, 5).text() == "11" and bekannt_minimum(4, 10).text() == "21 bis 24" and bekannt_minimum(4, 10).offen
    with pytest.raises(ValueError):
        bekannt_minimum(3, 25)
    with pytest.raises(ValueError):
        bekannt_minimum(7, 4)
