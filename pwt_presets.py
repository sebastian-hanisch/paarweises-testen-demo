"""Permalink (Begrenzen), Presets (Schnellstart) und Zufalls-Seed-Button.

Die Parameterzahl k hat je nach Zahl der Werte v andere Grenzen. Ein Regler, dessen Grenzen sich unter demselben Schlüssel ändern, springt in
Streamlit auf den Mindestwert zurück; deshalb gibt es je Grenzbereich einen eigenen Regler-Schlüssel. Maßgeblich ist der Wert `k_wert` im
Session State (kein Widget-Schlüssel); er wird vor jedem Zeichnen in den sichtbaren Regler geschrieben und bei jeder Änderung zurückgeholt."""

import random
from dataclasses import dataclass

import streamlit as st

import pwt_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None


SETTING_SPECS = {
    "v_select": SettingSpec("v", int, C.DEFAULT_V),
    "k_wert": SettingSpec("k", int, C.DEFAULT_K, 3, 20),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
}
PRESET_KEYS = {"v": "v_select", "k": "k_wert", "seed": "seed_input"}
# Widget-Schlüssel -> Einstellung in SETTING_SPECS
WIDGET_ZU_EINSTELLUNG = {"v_select": "v_select", "k_gross": "k_wert", "k_klein": "k_wert", "seed_input": "seed_input"}


def k_grenzen(v: int) -> tuple[int, int]:
    return C.K_BEREICH[v]


def k_widget_schluessel(v: int) -> str | None:
    """Schlüssel des k-Reglers für diese Zahl der Werte; None, wenn k fest ist (v = 10: k = 4)."""
    lo, hi = C.K_BEREICH[v]
    if lo == hi:
        return None
    return "k_gross" if hi == 20 else "k_klein"


def begrenze_k(v: int, k: int) -> int:
    lo, hi = C.K_BEREICH[v]
    return max(lo, min(hi, k))


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Grenzen begrenzt; ungültige Angaben werden übergangen."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError):
                continue
            if state_key == "v_select" and value not in C.V_WERTE:
                continue
            if spec.lo is not None:
                value = max(spec.lo, value)
            if spec.hi is not None:
                value = min(spec.hi, value)
            st.session_state[state_key] = value
    if "k_wert" in st.session_state:
        st.session_state["k_wert"] = begrenze_k(st.session_state.get("v_select", C.DEFAULT_V), st.session_state["k_wert"])
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def bei_v_wechsel():
    st.session_state["k_wert"] = begrenze_k(st.session_state["v_select"], st.session_state["k_wert"])


def bei_k_wechsel(widget_key: str):
    st.session_state["k_wert"] = st.session_state[widget_key]


def apply_preset(name):
    for key, state_key in PRESET_KEYS.items():
        if key in C.PRESETS[name]:
            st.session_state[state_key] = C.PRESETS[name][key]


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
               for state_key, spec in SETTING_SPECS.items()):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
                  type="primary" if aktiv == name else "secondary")


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
