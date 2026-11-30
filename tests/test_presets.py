"""Beispielszenarien: gültige Werte, die erwartete Verdikt-Zeile je Szenario, Permalink, alle Reglerecken."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import pwt_constants as C
import pwt_evaluation as E
import pwt_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")

ERWARTET = {   # (Art, Wortlaut aus dem Verdikt der Schranke, Wortlaut aus dem Verdikt der Suche bei 200 000 Schritten)
    "Neun Tests, genau passend": ("success", "9 Tests reichen", "Schon der Start nach IPOG hat das Optimum"),
    "Vier Schalter, fünf Tests": ("info", "erklärt 4 von 5", "Mit diesem Budget das Optimum erreicht"),
    "20 Parameter: 15 wären möglich": ("info", "erklärt 9 von 15", "**18 Tests**"),
    "5 Werte, 6 Parameter: erreichbar 25": ("success", "25 Tests reichen", "**31 Tests**"),
    "Offen: 21 bis 24": ("warning", "21 bis 24", "Die Suche liegt"),
    "Eulers Quadrate: 100 gibt es": ("success", "100 Tests reichen", "gierigen Neustarts vorn"),
}


def test_jedes_preset_hat_hilfe_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP) == set(ERWARTET)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert preset["v"] in C.V_WERTE and P.begrenze_k(preset["v"], preset["k"]) == preset["k"] and 0 <= preset["seed"] <= C.SEED_MAX


def test_standard_preset_ist_die_voreinstellung():
    erstes = C.PRESETS[next(iter(C.PRESETS))]
    assert (erstes["v"], erstes["k"], erstes["seed"]) == (C.DEFAULT_V, C.DEFAULT_K, C.DEFAULT_SEED)


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_erwartete_verdikte_je_szenario(name):
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception, [str(e) for e in at.exception]
    art, schranke, suche = ERWARTET[name]
    alle = {"success": [x.value for x in at.success], "info": [x.value for x in at.info], "warning": [x.value for x in at.warning]}
    assert any(schranke in t for t in alle[art]), (schranke, alle[art])
    assert any(suche in t for texte in alle.values() for t in texte), suche
    assert not at.error


def test_preset_hilfetexte_stimmen_mit_den_werten():
    for name, preset in C.PRESETS.items():
        hilfe = C.PRESET_HELP[name]
        assert f"{preset['k']} " in hilfe and f"{preset['v']} " in hilfe or "Ja/Nein" in hilfe


def test_5_6_hilfetext_die_suche_findet_25_bei_200000_meist_nicht():
    assert all(E.lauf_suche(5, 6, s, 200_000, False).testzahl > 25 for s in range(3))


def test_permalink_uebernimmt_und_begrenzt_werte():
    at = AppTest.from_file(APP, default_timeout=300)
    at.query_params["v"] = "4"
    at.query_params["k"] = "17"
    at.query_params["seed"] = "99999"
    at.run()
    assert not at.exception
    assert at.session_state["v_select"] == 4 and at.session_state["k_wert"] == 10 and at.session_state["seed_input"] == C.SEED_MAX
    assert at.sidebar.slider(key="k_klein").value == 10


def test_permalink_ueberspringt_unsinn():
    at = AppTest.from_file(APP, default_timeout=300)
    at.query_params["v"] = "7"
    at.query_params["k"] = "viele"
    at.run()
    assert not at.exception
    assert at.session_state["v_select"] == C.DEFAULT_V and at.session_state["k_wert"] == C.DEFAULT_K


@pytest.mark.parametrize("v", C.V_WERTE)
@pytest.mark.parametrize("ende", ["min", "max"])
def test_eckfaelle_der_regler(v, ende):
    lo, hi = C.K_BEREICH[v]
    at = AppTest.from_file(APP, default_timeout=600)
    at.query_params["v"] = str(v)
    at.query_params["k"] = str(lo if ende == "min" else hi)
    at.query_params["seed"] = "0" if ende == "min" else str(C.SEED_MAX)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert not at.error
    at.slider(key="r_e2").set_value(C.R_MIN if ende == "min" else C.R_MAX).run()
    at.radio(key="fehler_art").set_value("selbst wählen").run()
    at.radio(key="anzahl_e4").set_value(2).run()
    at.radio(key="plan_e3").set_value("Suchergebnis aus Abschnitt 2").run()
    at.toggle(key="abkuehlen_e2").set_value(True).run()
    assert not at.exception, [str(e) for e in at.exception]
    if hi >= 4 and (ende == "max" or lo >= 4):
        at.radio(key="t_e3_mit_vier").set_value(4).run()
        assert not at.exception


def test_grosses_budget_erst_auf_knopfdruck():
    at = AppTest.from_file(APP, default_timeout=600)
    at.run()
    at.select_slider(key="budget_e2").set_value(500_000).run()
    assert any("erst auf Knopfdruck" in x.value for x in at.info)
    at.button(key="lauf_e2").click().run()
    assert not at.exception and any("Budget 500 000 Schritte" in x.value for x in at.success)
    at.select_slider(key="budget_e5").set_value(500_000).run()
    at.button(key="lauf_e5").click().run()
    assert not at.exception and any("obwohl es 100 gibt" in x.value for x in at.warning)


def test_pdf_und_csv_erst_auf_klick():
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    assert not at.get("download_button")
    at.button(key="pdf_knopf").click().run()
    assert len(at.get("download_button")) == 1 and not at.exception
    at.button(key="csv_knopf").click().run()
    assert len(at.get("download_button")) == 2


def test_pdf_und_csv_inhalt():
    from pwt_pdf import plan_csv, plan_pdf

    plan = E.lauf_ipog(3, 20, 0)
    daten = plan_pdf(plan, 20, 3, "nach IPOG", "Hinweis mit Umlauten: ä ö ü ß")
    assert daten.startswith(b"%PDF") and len(daten) > 1000
    csv = plan_csv(plan, 20).splitlines()
    assert csv[0].startswith("Test;P1;P2") and len(csv) == len(plan) + 1
