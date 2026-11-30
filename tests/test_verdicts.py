"""Verdikte sind reine Funktionen: Schwellen und jede Zahl im Text an handgesetzten Werten."""

import pwt_evaluation as E


def test_schranke_trifft_erklaert_oder_offen():
    art, text = E.verdict_schranke(3, 4)
    assert art == "success" and "v² = 9" in text and "trifft" in text
    art, text = E.verdict_schranke(3, 20)
    assert art == "info" and "kleinste bekannte Testzahl ist 15 (Literatur)" in text and "erklärt 9 von 15" in text
    art, text = E.verdict_schranke(3, 5)
    assert art == "info" and "die kleinste Testzahl ist 11 (selbst bewiesen)" in text and "bekannte" not in text
    art, text = E.verdict_schranke(4, 10)
    assert art == "warning" and "21 bis 24" in text and "5 bis 8 Tests unter" in text


def _suche(**kw):
    werte = dict(v=3, k=20, n_suche=18, gefunden_nach=23_000, budget=200_000, n_start=25, n_gierig=22, r=20, abkuehlen=False)
    werte.update(kw)
    return E.verdict_suche(**werte)


def test_suche_unter_dem_gierigen_wert():
    art, text = _suche()
    assert art == "info" and "**18 Tests**" in text and "**22**" in text and "bestes aus 20 Neustarts" in text
    assert "4 Tests unter dem gierigen Wert" in text and "3 Tests über der kleinsten Testzahl" in text and "ohne Abkühlen" in text
    assert "nicht bei gleicher Rechenzeit" in text


def test_suche_gleichauf_und_gierig_vorn():
    art, text = _suche(n_gierig=18)
    assert art == "info" and "bringt die Suche mit diesem Budget nichts" in text
    art, text = _suche(n_gierig=17)
    assert art == "warning" and "gierigen Neustarts vorn" in text


def test_suche_ohne_verbesserung_gegen_den_start():
    art, text = _suche(n_suche=25, gefunden_nach=0, abkuehlen=True)
    assert art == "warning" and "keine Verbesserung gegenüber dem Start nach IPOG" in text and "mit Abkühlen" in text and "schon beim Start" in text


def test_suche_erreicht_optimum_nur_bei_sicherem_beleg():
    art, text = _suche(v=2, k=4, n_suche=5, n_start=6, n_gierig=6)
    assert art == "success" and "das Optimum erreicht" in text
    art, text = _suche(v=3, k=7, n_suche=12, n_start=17, n_gierig=14)
    assert art == "success" and "laut Literatur kleinste Testzahl erreicht" in text and "Optimum" not in text
    art, text = _suche(v=3, k=4, n_suche=9, n_start=9, n_gierig=9, gefunden_nach=0)
    assert art == "success" and "Schon der Start" in text


def test_suche_offener_fall_nennt_nie_optimal():
    for n in (21, 24, 25):
        art, text = _suche(v=4, k=10, n_suche=n, n_start=31, n_gierig=28)
        assert "offen" in text and "optimal" not in text.lower() and "Optimum" not in text


def test_schalter_satz_nennt_beide_zahlen_und_die_paarzaehlung():
    text = E.verdict_schalter(18, 19, {"schritte": 200_000, "paare": 90, "gleich": 70, "abkuehlen_kleiner": 12, "abstieg_kleiner": 8})
    assert "Mit Abkühlen 19, ohne 18" in text and "90 Paarläufe" in text and "70-mal" in text and "12-mal" in text and "8-mal" in text


def test_dreier_schwelle_bei_einem_punkt():
    art, text = E.verdict_dreier(3, 0.60, 0.55, 20)
    assert art == "success" and "60,0 %" in text and "55,0 %" in text and "5,0 Punkte mehr" in text and "abgedeckt heißt nicht fehlerfrei" in text
    art, text = E.verdict_dreier(3, 0.5590, 0.5500, 20)
    assert art == "info" and "fast nichts" in text and "0,90 Punkte mehr" in text
    art, text = E.verdict_dreier(4, 0.50, 0.55, 20)
    assert art == "warning" and "Vierer" in text and "5,0 Punkte weniger" in text
    art, text = E.verdict_dreier(3, 0.5601, 0.55, 20)
    assert art == "success"


def test_schuld_eindeutig_oder_nicht():
    art, text = E.verdict_schuld(1, False, (0.1, 1.7))
    assert art == "success" and "Eindeutig" in text and "einem Plan" in text and "0,1 bis 1,7 %" in text and "nach IPOG" in text
    art, text = E.verdict_schuld(6, True, (34.8, 81.6))
    assert art == "warning" and "**6 Wertepaare**" in text and "34,8 bis 81,6 %" in text and "Nachtests" in text
    assert E.verdict_schuld(0, False, (0, 1))[0] == "info"


def test_falle_ueber_100_oder_erreicht():
    art, text = E.verdict_falle(113, 200_000, "ohne Abkühlen")
    assert art == "warning" and "113" in text and "100 gibt" in text and "am Verfahren" in text
    art, text = E.verdict_falle(100, 200_000, "ohne Abkühlen")
    assert art == "success" and "Diesmal 100 erreicht" in text


def test_kernfrage_faelle():
    assert E.verdict_kernfrage(3, 4, 9, 9, 200_000)[0] == "success"
    art, text = E.verdict_kernfrage(2, 4, 6, 5, 200_000)
    assert art == "info" and "ein anderer Beweis" in text
    art, text = E.verdict_kernfrage(3, 7, 17, 12, 200_000)
    assert art == "info" and "die Literatur" in text
    art, text = E.verdict_kernfrage(10, 4, 118, 113, 200_000)
    assert art == "warning" and "scharf" in text and "13 Tests" in text
    art, text = E.verdict_kernfrage(3, 20, 25, 18, 200_000)
    assert art == "warning" and "6 Tests unter" in text and "3 Tests darüber" in text


def test_kernfrage_offener_fall_nennt_die_grenzen_des_abstands():
    art, text = E.verdict_kernfrage(4, 10, 31, 26, 200_000)          # Spanne 21 bis 24
    assert art == "warning" and "mindestens 2 Tests und höchstens 5 Tests über der kleinsten Testzahl" in text and "nur der genaue Abstand" in text
    assert "nicht sagen" not in text and "Literatur" in text
    text = E.verdict_kernfrage(5, 10, 47, 39, 200_000)[1]            # Spanne 30 bis 36
    assert "mindestens 3 Tests und höchstens 9 Tests über" in text
    text = E.verdict_kernfrage(4, 10, 31, 25, 200_000)[1]            # eins über der oberen Spannengrenze: Einzahl
    assert "mindestens 1 Test und höchstens 4 Tests über" in text


def test_kernfrage_offener_fall_untere_grenze_des_abstands_ist_null():
    for n, hoechstens in ((24, "0 bis 3 Tests"), (22, "0 bis 1 Test ")):      # innerhalb der Spanne 21 bis 24, samt oberer Grenze
        art, text = E.verdict_kernfrage(4, 10, 31, n, 200_000)
        assert art == "warning" and f"Die Suche liegt {hoechstens}" in text and "mindestens" not in text.split("Die Suche liegt")[1], (n, text)


def test_kernfrage_offener_fall_suche_an_der_unteren_spannengrenze():
    art, text = E.verdict_kernfrage(4, 10, 31, 21, 200_000)
    assert art == "info" and "21 ist die untere Grenze der bekannten Spanne" in text and "Abstand der Suche also 0" in text
    assert "Stimmt diese Grenze (Beleg: Literatur)" in text and "genaue Abstand" not in text
