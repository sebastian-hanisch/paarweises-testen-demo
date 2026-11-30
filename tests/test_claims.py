"""Jede Zahl der README: Tabellenzeilen gegen die eingefrorenen Messreihen, Aussagen mit Zählung, wiederholbare Teile exakt nachgerechnet."""

import math
from pathlib import Path
from statistics import mean, median

import pytest

import pwt_constants as C
import pwt_evaluation as E
import pwt_texte as TX
import readme_zeilen as RZ
from pwt_bekannt import bekannt_minimum
from pwt_felder import alle_paare, fehlende_paare
from pwt_konstruktion import feld_v2
from pwt_schuld import ergebnisse_bei_fehler, kandidaten_schuld

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
TAB = E.lade_tabellen()


def test_die_messreihe_hat_die_beschriebene_form():
    assert C.MESS_SEEDS == tuple(range(10)) and C.STIMM_SEEDS == tuple(range(100, 105)) and not set(C.MESS_SEEDS) & set(C.STIMM_SEEDS)
    assert len(TAB["laeufe"]) == 15 * 10 and len(C.FAELLE) == 15 and len(C.FAELLE_NEUSTART) == 9 and len(C.FAELLE_SCHULD) == 7


@pytest.mark.parametrize("name", ["vergleich", "laenger", "dreier", "schuld"])
def test_jede_tabellenzeile_der_readme(name):
    for zeile in RZ.alle_zeilen(TAB)[name]:
        assert zeile in README, zeile


def test_zwanzig_parameter_drei_werte():
    assert bekannt_minimum(3, 20).unten == 15 and bekannt_minimum(3, 20).beleg == "Literatur"
    n = TAB["neustarts"]["3,20"]
    assert median(n["ipog"]["werte"]) == 22 and median(n["aetg"]["werte"]) == 21
    assert TX.werte_bei(TAB, 3, 20, "abstieg", 200_000) == [18] * 10 and median(TX.werte_bei(TAB, 3, 20, "abkuehlen", 200_000)) == 18
    assert TX.gierig_text(TAB, 3, 20) == "21 bis 22"
    assert n["aetg"]["kandidaten"] == 30 and "21 (AETG-artig) bzw. 22 (nach IPOG)" in README


def test_zwanzig_parameter_exakt_nachgerechnet():
    """Suche ohne Abkühlen und die gierigen Neustarts sind wiederholbar (ganze Zahlen, SplitMix64)."""
    n = TAB["neustarts"]["3,20"]
    for seed in C.MESS_SEEDS:
        assert E.lauf_suche(3, 20, seed, 200_000, False).testzahl == 18
    assert [E.bestes_aus(3, 20, s, "ipog", n["ipog"]["R"]) for s in range(3)] == n["ipog"]["werte"][:3]
    assert [E.bestes_aus(3, 20, s, "aetg", n["aetg"]["R"], 30) for s in range(10)] == n["aetg"]["werte"]


def test_suche_gegen_gierig_ueber_alle_neun_faelle():
    einfach, doppelt = TX.suche_gegen_gierig(TAB), TX.suche_gegen_gierig(TAB, True)
    assert len(einfach["besser"]) == 8 and einfach["gleich"] == [(10, 4)] and not einfach["schlechter"]
    assert len(doppelt["besser"]) == 7 and doppelt["gleich"] == [(3, 10)] and doppelt["schlechter"] == [(10, 4)]
    n = TAB["neustarts"]["10,4"]
    assert median(TX.werte_bei(TAB, 10, 4, "abstieg", 200_000)) == 113 and median(n["ipog"]["werte"]) == 113 and median(n["ipog"]["werte_doppelt"]) == 112
    assert "8 von 9 Fällen" in README and "7-mal unter" in README
    assert "8 Fällen unter dem besseren" in TX.messreihe_fazit(TAB)


def test_abkuehlen_gegen_abstieg():
    p = TAB["paarvergleich"]
    assert p == {"schritte": 200_000, "paare": 90, "gleich": 75, "abkuehlen_kleiner": 6, "abstieg_kleiner": 9}
    assert "75-mal gleich viele Tests" in README and "6-mal lag das Abkühlen vorn, 9-mal der Abstieg" in README
    for v, k in C.FAELLE_NEUSTART:       # in allen neun Fällen gleiche Mediane
        assert median(TX.werte_bei(TAB, v, k, "abstieg", 200_000)) == median(TX.werte_bei(TAB, v, k, "abkuehlen", 200_000)), (v, k)
    # Ausnahme (2,10): nach 500 000 Schritten erreicht das Abkühlen das Optimum öfter
    assert sum(x == 6 for x in TX.werte_bei(TAB, 2, 10, "abkuehlen", 500_000)) == 5
    assert sum(x == 6 for x in TX.werte_bei(TAB, 2, 10, "abstieg", 500_000)) == 1
    assert "in 5 statt 1 von 10 Läufen" in README
    assert median(TX.werte_bei(TAB, 10, 4, "abkuehlen", 500_000)) == 110.5 and median(TX.werte_bei(TAB, 10, 4, "abstieg", 500_000)) == 111
    assert "110,5 mit gegen 111 ohne" in README


def test_zeiteichung_nennt_den_vorteil_der_suche_und_die_doppelten_neustarts():
    """Die Suche zieht mit numpy, die gierigen Verfahren in reinem Python; so steht es in README und App-Texten."""
    wurzel = Path(__file__).resolve().parent.parent
    assert "import numpy" in (wurzel / "pwt_suche.py").read_text(encoding="utf-8")
    for name in ("pwt_ipog.py", "pwt_aetg.py", "pwt_rng.py"):
        assert "numpy" not in (wurzel / name).read_text(encoding="utf-8"), name
    app = (wurzel / "app.py").read_text(encoding="utf-8")
    assert "beide in reinem Python" not in README + app and "Das begünstigt die Suche" in README and "das begünstigt die Suche" in app
    assert "begünstigt die Suche" in TX.kernbotschaft(TAB) and "numpy" in TX.messreihe_fazit(TAB)
    n = TAB["neustarts"]["3,20"]
    assert median(n["ipog"]["werte_doppelt"]) == 22 and median(n["aetg"]["werte_doppelt"]) == 21
    assert "bei 21 bzw. 22" in README


def test_fuenf_werte_sechs_parameter():
    assert bekannt_minimum(5, 6).unten == 25
    for regel, erwartet in (("abstieg", 30.5), ("abkuehlen", 31)):
        w = TX.werte_bei(TAB, 5, 6, regel, 200_000)
        assert median(w) == erwartet and 25 not in w
        assert sum(x == 25 for x in TX.werte_bei(TAB, 5, 6, regel, 2_000_000)) == 9


def test_die_falle():
    assert TX.falle_minimum(TAB) == (108, 20)
    assert len(feld_v2(10, 4)) == 100 and not fehlende_paare(feld_v2(10, 4), alle_paare([10] * 4))
    assert "20 Messläufen" in README and "mindestens 108" in README and "mindestens 108" in TX.fallensatz(TAB)


def test_dreier_und_vierer_ueber_der_formel():
    z = TX.abdeckung_zaehlung(TAB)
    for t in (3, 4):
        assert z[t]["zahl"] == 300 == z[t]["ueber_null"]
    assert f"{E.komma(z[3]['min'], 2)} bis {E.komma(z[3]['max'], 2)}" in README and (E.komma(z[3]["min"], 2), E.komma(z[3]["max"], 2)) == ("0,53", "14,99")
    assert (E.komma(z[4]["min"], 2), E.komma(z[4]["max"], 2)) == ("0,01", "7,59") and "0,01 bis 7,59" in README


def test_kleinere_suchfelder_decken_im_mittel_weniger_dreier_aber_nicht_in_jedem_einzelfall():
    einzelfaelle = 0
    for v, k in C.FAELLE:
        ls = TX.laeufe(TAB, v, k)
        for feld in ("n", "t3"):
            assert mean(e["suche_abdeckung"][feld] for e in ls) < mean(e["ipog_abdeckung"][feld] for e in ls), (v, k, feld)
        felder = [e[art] for e in ls for art in ("ipog_abdeckung", "suche_abdeckung")]
        einzelfaelle += sum(x["n"] < y["n"] and x["t3"] > y["t3"] for x in felder for y in felder)
    assert einzelfaelle > 0
    assert "im Einzelfall kann auch das kleinere Feld mehr decken" in README and "Anteile und Punkte sind Mittelwerte" in README


def test_abdeckung_der_ipog_plaene_exakt_nachgerechnet():
    from pwt_felder import t_anteil

    for e in TAB["laeufe"]:
        if e["seed"] < 2:
            v, k = e["v"], e["k"]
            plan = E.lauf_ipog(v, k, e["seed"])
            assert len(plan) == e["ipog_abdeckung"]["n"] and t_anteil(plan, [v] * k, 3) == pytest.approx(e["ipog_abdeckung"]["t3"], rel=1e-12)


def test_literatursatz_zur_formel():
    assert math.isclose(E.zufall_erwartung(2, 3, 6), 0.5512, abs_tol=1e-3) and "55 % der Dreier" in README
    assert math.isclose(E.zufall_erwartung(10, 3, 100), 0.0952, abs_tol=1e-4) and "9,5 %" in README


def test_schuldfrage():
    ein, zwei = TX.schuld_bereich(TAB, 1), TX.schuld_bereich(TAB, 2)
    assert (E.komma(ein[0]), E.komma(ein[1])) == ("10,0", "45,1") and (E.komma(zwei[0]), E.komma(zwei[1])) == ("55,0", "98,8")
    assert "10,0 bis 45,1 %" in README and "55,0 bis 98,8 %" in README
    assert "in **jedem** gescheiterten und in keinem bestandenen Test" in README and "Rechenfehler in der Schuldfrage, behoben" in README


@pytest.mark.parametrize("v,k", [(3, 4), (4, 5), (10, 4)])
def test_in_v2_feldern_ist_nie_eindeutig(v, k):
    feld = feld_v2(v, k)
    for fehler in alle_paare([v] * k):
        rot = ergebnisse_bei_fehler(feld, fehler)
        assert sum(rot) == 1 and len(kandidaten_schuld(feld, rot)) == k * (k - 1) // 2


def test_aetg_wahl_stammt_aus_getrennten_seeds():
    for schluessel, wahl in TAB["aetg_wahl"].items():
        mittel = wahl["je_kandidaten"]
        beste = mittel[str(wahl["kandidaten"])]
        assert all((beste["median"], beste["mittel"]) <= (m["median"], m["mittel"]) for m in mittel.values()), schluessel


def test_neustartzahlen_stammen_aus_den_zeiten():
    for v, k in C.FAELLE_NEUSTART:
        s = E.fall_schluessel(v, k)
        z, n = TAB["zeiten"][s], TAB["neustarts"][s]
        # die Zeiten stehen gerundet in der Datei, deshalb 1 % Spielraum
        assert n["ipog"]["R"] == z["R_ipog"] and n["ipog"]["R"] == pytest.approx(z["suche_s"] / z["ipog_s"], rel=0.01)
        assert n["aetg"]["R"] == z["aetg"][str(n["aetg"]["kandidaten"])]["R"]
        assert len(n["ipog"]["werte"]) == 10 and all(b <= a for a, b in zip(n["ipog"]["werte"], n["ipog"]["werte_doppelt"]))


def test_kernbotschaft_in_der_app_nennt_die_gemessenen_zahlen():
    text = TX.kernbotschaft(TAB)
    assert "15 Tests das Kleinste, nicht 9" in text and "21 bis 22 Tests" in text and "auf 18." in text and "fast nichts" in text
    assert median(TX.werte_bei(TAB, 3, 20, "abstieg", 200_000)) == median(TX.werte_bei(TAB, 3, 20, "abkuehlen", 200_000))


def test_mittelwert_zeile_zwei_plaene_ist_ein_mittel():
    f = TAB["schuld"]["10,4"]["2"]
    assert E.komma(mean(f["eindeutig_prozent"])) == "89,5"
