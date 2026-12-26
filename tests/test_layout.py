"""Layout (DEMO-PLAYBOOK §2): fester Kopf, Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben.

Die Parameterzahl hat je nach Grenzbereich einen eigenen Widget-Schlüssel (`k_gross`, `k_klein`); beide stehen für die Einstellung `k_wert`."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import pwt_constants as C
import pwt_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox", "radio", "toggle", "checkbox", "text_input")


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _typen(at) -> dict:
    return {b.label: b.proto.type for b in at.sidebar.button if b.label in C.PRESETS}


def _regler(at, key):
    for art in REGLER_ARTEN:
        try:
            return getattr(at.sidebar, art)(key=key)
        except KeyError:
            continue
    raise AssertionError(f"Regler {key} steht nicht in der Seitenleiste")


def test_presets_stehen_in_der_seitenleiste_und_nicht_im_hauptbereich():
    at = _app()
    assert [b.label for b in at.sidebar.button][: len(C.PRESETS)] == list(C.PRESETS)
    assert not [b for b in at.main.button if b.label in C.PRESETS]


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))
    assert at.title[0].value


def test_beim_start_ist_genau_das_standard_preset_hervorgehoben():
    typen = _typen(_app())
    assert [name for name, typ in typen.items() if typ == "primary"] == [next(iter(C.PRESETS))]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_angeklicktes_preset_ist_hervorgehoben_und_bleibt_es_im_naechsten_lauf(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]
    at.run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]
    assert at.session_state["v_select"] == C.PRESETS[name]["v"] and at.session_state["k_wert"] == C.PRESETS[name]["k"]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jeder_regler_der_seitenleiste_steht_in_setting_specs(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    schluessel = {w.key for art in REGLER_ARTEN for w in getattr(at.sidebar, art) if w.key}
    fehlt = {s for s in schluessel if P.WIDGET_ZU_EINSTELLUNG.get(s) not in P.SETTING_SPECS}
    assert not fehlt, f"Regler {sorted(fehlt)} fehlen in SETTING_SPECS: ihre Änderung hebt das aktive Preset nicht auf"


@pytest.mark.parametrize("widget,wert", [("v_select", 5), ("k_gross", 7), ("seed_input", 7)])
def test_jede_aenderung_eines_reglers_hebt_die_hervorhebung_auf(widget, wert):
    at = _app()
    _regler(at, widget).set_value(wert).run()
    assert not at.exception
    assert "primary" not in _typen(at).values()
    name = next(iter(C.PRESETS))
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert _typen(at)[name] == "primary"


def test_k_bleibt_beim_wechsel_der_werte_erhalten_oder_wird_begrenzt():
    at = _app()
    at.sidebar.slider(key="k_gross").set_value(15).run()
    at.sidebar.selectbox(key="v_select").set_value(2).run()
    assert at.session_state["k_wert"] == 15 and at.sidebar.slider(key="k_gross").value == 15
    at.sidebar.selectbox(key="v_select").set_value(4).run()
    assert at.session_state["k_wert"] == 10 and at.sidebar.slider(key="k_klein").value == 10
    at.sidebar.selectbox(key="v_select").set_value(10).run()
    assert at.session_state["k_wert"] == 4 and not [s for s in at.sidebar.slider]
    at.sidebar.selectbox(key="v_select").set_value(3).run()
    assert at.sidebar.slider(key="k_gross").value == 4 and not at.exception


def test_so_funktioniert_steht_nach_der_einleitung_und_vor_dem_testplan():
    at = _app()
    titel = [e.label for e in at.expander]
    assert titel[:2] == ["💬 In einfachen Worten", "So funktioniert das paarweise Testen"]
    assert "📐 Mathematische Formulierung" == titel[-1]
    assert "⚠️ Annahmen, Grenzen und bekannte Probleme" in titel
