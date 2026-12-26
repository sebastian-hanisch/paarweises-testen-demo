# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
"""Paarweises Testen - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Lauffähig mit: streamlit run app.py
"""

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import streamlit as st

import pwt_constants as C
import pwt_evaluation as E
import pwt_texte as TX
from pwt_bekannt import bekannt_minimum
from pwt_charts import build_dreier, build_raster, build_treppe, build_verlauf
from pwt_felder import alle_paare, fehlende_paare, paare_eines_tests, t_anteil
from pwt_konstruktion import feld_v2
from pwt_layout import dunkles_design, kopf_css
from pwt_pdf import plan_csv, plan_pdf
from pwt_presets import (
    bei_k_wechsel,
    bei_v_wechsel,
    begrenze_k,
    bounds,
    init_session_state_defaults,
    k_grenzen,
    k_widget_schluessel,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from pwt_rng import SplitMix64, ableiten
from pwt_schuld import ergebnisse_bei_fehler, kandidaten_schuld, kandidatenzahlen_je_fehler

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Paarweises Testen – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False, max_entries=64)
def _ipog(v, k, seed):
    return E.lauf_ipog(v, k, seed)


@st.cache_data(show_spinner=False, max_entries=64)
def _aetg(v, k, seed):
    return E.lauf_aetg(v, k, seed)


@st.cache_data(show_spinner=False, max_entries=64)
def _suche(v, k, seed, budget, abkuehlen):
    return E.lauf_suche(v, k, seed, budget, abkuehlen, start=_ipog(v, k, seed))


@st.cache_data(show_spinner=False, max_entries=64)
def _neustarts(v, k, seed, anzahl):
    return E.bestes_aus(v, k, seed, "ipog", anzahl)


@st.cache_data(show_spinner=False, max_entries=64)
def _t_anteil(plan, v, k, t):
    return t_anteil(plan, [v] * k, t)


@st.cache_data(show_spinner=False)
def _beispielspur():
    return TX.beispielspur()


@st.cache_data(show_spinner=False)
def _v2_kandidaten(v, k):
    """Für das konstruierte Feld mit v² Tests: Kandidatenzahlen über alle möglichen Fehlerpaare."""
    z = kandidatenzahlen_je_fehler(feld_v2(v, k), k, v)
    return min(z), max(z), len(z)


@st.cache_data(show_spinner=False)
def _pdf(plan, k, v, verfahren, hinweis):
    return plan_pdf(plan, k, v, verfahren, hinweis)


TAB = E.lade_tabellen()

# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in pwt_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧪 Paarweises Testen")
st.markdown(
    """
Ein System hat **k Parameter** mit je **v Werten**; ein **paarweiser Testplan** soll jedes Wertepaar je zweier Parameter in mindestens einem Test
enthalten (ein **überdeckendes Feld**, englisch **covering array**). Als Mengenüberdeckung gelesen: Die Wertepaare sind die Elemente, jeder
mögliche Test ist eine Menge, und gesucht sind möglichst wenige Mengen. Die **LP-Schranke** sagt dabei immer nur **v²**.

Weiter unten: fünf Experimente (Abschnitte 🔬 1 bis 5), **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/paarweises-testen-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Ein System hat mehrere Einstellungen mit jeweils einigen Werten. Alle Kombinationen zu testen, wird schnell zu viel. Ein **paarweiser Testplan** verlangt weniger: Für je zwei Einstellungen soll **jedes Wertepaar** in mindestens einem Test vorkommen. Weil ein Test viele Paare auf einmal enthält, können dafür wenige Tests reichen. Die Demo baut solche Pläne und vergleicht sie mit der kleinsten bekannten Testzahl. Ein solcher Plan sagt nicht zu, dass jede Kombination aus drei Einstellungen vorkommt, und er nennt nach einem Fehlschlag nicht unbedingt, welches Paar schuld war. Abgedeckt heißt nicht fehlerfrei.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/paarweises-testen-erklaert.html)
        """
    )
# erklaerseite:einfach:end
st.info(TX.kernbotschaft(TAB))

with st.expander("So funktioniert das paarweise Testen", expanded=True):
    st.markdown(
        """
1. **Zählen statt alles testen:** Alle v^k Tests wären zu viele. Verlangt wird nur, dass jedes **Wertepaar** zweier Parameter irgendwo vorkommt; das sind
   k·(k−1)/2 · v² Paare, und ein Test enthält k·(k−1)/2 davon.
2. **Untere Schranke:** Die v² Wertepaare der ersten zwei Parameter brauchen v² verschiedene Tests. Das LP der Mengenüberdeckung sagt auch nie mehr.
3. **Obere Seite:** Verfahren bauen Pläne. Die Demo vergleicht gierige Verfahren (mit Neustarts) mit einer **Suche bei fester Testzahl**, die Eintrag
   für Eintrag repariert, und stellt beiden die **kleinste bekannte Testzahl** gegenüber.
        """
    )
    st.markdown("**Die Verfahren: wer macht was?** Alle sind eigene schlichte Fassungen, keines ist das Originalprogramm (etwa ACTS oder PICT).")
    st.table(_beispielspur())

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Testproblem**")
    v = st.selectbox("Werte je Parameter v", C.V_WERTE, key="v_select", on_change=bei_v_wechsel,
                     help="Alle Parameter haben gleich viele Werte; gemischte Wertebereiche gibt es hier nicht.")
    k_key = k_widget_schluessel(v)
    k_lo, k_hi = k_grenzen(v)
    k = begrenze_k(v, st.session_state["k_wert"])
    if k_key is None:
        st.caption(f"Bei {v} Werten ist die Parameterzahl fest: k = {k}.")
    else:
        st.session_state[k_key] = k
        st.slider("Parameterzahl k", k_lo, k_hi, key=k_key, on_change=bei_k_wechsel, args=(k_key,),
                  help=f"Bei {v} Werten bietet die Demo {k_lo} bis {k_hi} Parameter an.")
    seed = int(st.number_input("Zufalls-Seed", *bounds("seed_input"), key="seed_input", step=1,
                               help="Steuert alle Zufallsentscheidungen der Verfahren (Gleichstände, Startfelder, Schritte)."))
    st.button("🎲 Neuen Zufalls-Seed wählen", width="stretch", on_click=randomize_seed)

st.session_state["k_wert"] = k
sync_query_params({"v_select": v, "k_wert": k, "seed_input": seed})

bek = bekannt_minimum(v, k)
lp = v * v
plan_ip = _ipog(v, k, seed)
erg_std = _suche(v, k, seed, C.DEFAULT_BUDGET, False)
konstruktion = feld_v2(v, k)

# --- Testplan ------------------------------------------------------------------------------------------------------------------------------

st.markdown(f"## 🎯 Testplan: {k} Parameter mit je {v} Werten")
m1, m2, m3, m4 = st.columns(4)
m1.metric("LP-Schranke v²", str(lp))
m2.metric("Kleinste Testzahl" if bek.sicher else ("Bekannte Spanne" if bek.offen else "Kleinste bekannte Testzahl"), bek.text(), help=f"Beleg: {bek.beleg}")
m3.metric("Nach IPOG, ein Lauf", str(len(plan_ip)))
m4.metric("Suche, 200 000 Schritte", str(erg_std.testzahl), help="Ohne Abkühlen, Start beim Plan nach IPOG.")
st.caption(f"Beleg zur kleinsten Testzahl: {bek.beleg}. Möglich wären {E.zahl(v ** k)} verschiedene Tests; zu decken sind "
           f"{E.zahl(len(alle_paare([v] * k)))} Wertepaare.")

plaene = {"Suche (200 000 Schritte, ohne Abkühlen)": list(erg_std.plan), "nach IPOG (ein Lauf)": list(plan_ip)}
if konstruktion is not None:
    plaene["Konstruktion mit v² Tests"] = konstruktion
# je Auswahlmöglichkeit ein eigener Schlüssel: ändern sich die Optionen, bleibt kein alter Wert hängen
wahl = st.radio("Angezeigter Plan", list(plaene), horizontal=True, key=f"plan_wahl_{konstruktion is not None}")
beschreibung = {
    "Suche (200 000 Schritte, ohne Abkühlen)": "Suche bei fester Testzahl ab dem Plan nach IPOG; angenommen werden nur Änderungen, die nicht mehr Paare offen lassen.",
    "nach IPOG (ein Lauf)": "Parameter für Parameter aufgebaut, Gleichstände zufällig.",
    "Konstruktion mit v² Tests": "Orthogonales Feld: jedes Wertepaar steht in genau einem Test.",
}[wahl]
st.caption(beschreibung)
plan = plaene[wahl]
fehlt = fehlende_paare(plan, alle_paare([v] * k))
if fehlt:
    st.error(f"Prüfung fehlgeschlagen: {len(fehlt)} Wertepaare fehlen in diesem Plan.")
else:
    st.caption(f"Geprüft: Alle {E.zahl(len(alle_paare([v] * k)))} Wertepaare kommen in den {len(plan)} Tests vor.")
st.plotly_chart(build_raster(plan, k, v), width="stretch", key="raster_haupt")
st.caption("Paar-Raster: Zeile und Spalte sind je ein Parameterwert; jede Zelle zählt die Tests, in denen beide zusammen vorkommen. "
           "Rot = fehlt, hell = genau einmal, dunkler = öfter; die Blöcke auf der Diagonale (derselbe Parameter) bleiben leer.")
with st.expander(f"Testplan als Tabelle ({len(plan)} Tests)"):
    st.dataframe([{"Test": n + 1, **{f"P{i + 1}": x for i, x in enumerate(t)}} for n, t in enumerate(plan)], hide_index=True, width="stretch")

hinweis = "Werte je Parameter sind mit 0 beginnend nummeriert. Abgedeckt heißt nicht fehlerfrei."
plan_tuple = tuple(map(tuple, plan))
ausgabe_schluessel = (v, k, seed, wahl)
c_pdf, c_csv = st.columns(2)
if c_pdf.button("📄 PDF erstellen", key="pdf_knopf"):
    st.session_state["pdf_fuer"] = ausgabe_schluessel
if st.session_state.get("pdf_fuer") == ausgabe_schluessel:
    c_pdf.download_button("PDF herunterladen", data=_pdf(plan_tuple, k, v, wahl, hinweis), file_name=f"testplan_v{v}_k{k}.pdf", mime="application/pdf",
                          key="pdf_download")
if c_csv.button("🧾 CSV erstellen", key="csv_knopf"):
    st.session_state["csv_fuer"] = ausgabe_schluessel
if st.session_state.get("csv_fuer") == ausgabe_schluessel:
    c_csv.download_button("CSV herunterladen", data=plan_csv(plan_tuple, k), file_name=f"testplan_v{v}_k{k}.csv", mime="text/csv", key="csv_download")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Wie nah ist man am Optimum, und woher weiß man das?")
art, text = E.verdict_kernfrage(v, k, len(plan_ip), erg_std.testzahl, C.DEFAULT_BUDGET)
getattr(st, art)(text)

st.markdown("---")

# --- 1: Schranke ---------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 1. Warum die Schranke stehen bleibt")
st.markdown(
    f"Hier gibt es **{E.zahl(len(alle_paare([v] * k)))} Wertepaare** und **{E.zahl(v ** k)} mögliche Tests**; jeder Test deckt "
    f"**{k * (k - 1) // 2}** Paare. Mehr Parameter bringen mehr Paare, aber auch mehr Paare je Test. Die LP-Schranke bleibt bei **v² = {lp}**, "
    "während die kleinste Testzahl mit der Parameterzahl stufenweise wächst."
)
st.plotly_chart(build_treppe(v, k), width="stretch", key="treppe_chart")
art, text = E.verdict_schranke(v, k)
getattr(st, art)(text)
with st.expander("Beweis zum Nachprüfen: Das LP ist genau v²"):
    st.markdown(
        f"""
**Untere Seite (Duallösung).** Man gibt jedem der {lp} Wertepaare der **ersten zwei Parameter** das Gewicht 1, allen anderen 0. Jeder Test enthält
genau eines davon (seine Werte bei P1 und P2). Kein Test sammelt also mehr als Gewicht 1 ein, und die Summe {lp} ist eine untere Schranke.

**Obere Seite (Bruchlösung).** Alle {E.zahl(v ** k)} Tests bekommen das Gewicht {lp}/{E.zahl(v ** k)}. Jedes Wertepaar steht in {E.zahl(v ** (k - 2))}
Tests und erhält zusammen Gewicht 1. Die Kosten sind {lp}. Also ist der LP-Wert genau {lp}, für jede Parameterzahl.
        """
    )
    st.button("🎲 Anderen Test prüfen", key="beweis_knopf", on_click=lambda: st.session_state.update(beweis_nr=st.session_state.get("beweis_nr", 0) + 1))
    rng = SplitMix64(ableiten(seed, 9, v, k, st.session_state.get("beweis_nr", 0)))
    probe = tuple(rng.below(v) for _ in range(k))
    treffer = [p for p in paare_eines_tests(probe) if p[0][0] == 0 and p[1][0] == 1]
    st.markdown(f"Zufälliger Test: `{' '.join(map(str, probe))}`. Von den {lp} Paaren der ersten zwei Parameter enthält er genau **{len(treffer)}**: "
                f"{E.paar_text(treffer[0])}.")

st.markdown("---")

# --- 2: Gegen die kleinste bekannte Zahl -------------------------------------------------------------------------------------------------------

st.subheader("🔬 2. Gegen die kleinste bekannte Zahl")
st.caption("Alle Verfahren sind eigene schlichte Fassungen. Ein Schritt der Suche ändert einen einzelnen Eintrag (angenommen oder nicht); die Zahl "
           "der Schritte ist das Budget, nicht die Zeit.")
c1, c2, c3 = st.columns(3)
budget = c1.select_slider("Schrittbudget der Suche", options=C.BUDGETS, value=C.DEFAULT_BUDGET, format_func=E.zahl, key="budget_e2")
r = c2.slider("Gierige Neustarts R (nach IPOG)", C.R_MIN, C.R_MAX, C.DEFAULT_R, key="r_e2",
              help="Der kleinste Plan aus R Läufen nach IPOG. Der Vergleich hier ist nicht bei gleicher Rechenzeit; dafür gibt es für neun Fälle die "
                   "Messreihe unten mit eigenen R.")
abkuehlen = c3.toggle("Verschlechterungen annehmen (Simulated Annealing, T₀ = 0,15)", value=False, key="abkuehlen_e2")
st.caption("Das Verfahren selbst erklärt die [Demo zu Simulated Annealing](https://github.com/sebastian-hanisch/simulated-annealing-demo); "
           "hier ist es nur die zweite Annahmeregel.")

freigegeben = budget <= C.LIVE_BUDGET
if not freigegeben:
    schluessel = (v, k, seed, budget)
    if st.button(f"▶ Suche mit {E.zahl(budget)} Schritten rechnen (beide Annahmeregeln, je nach Fall einige Sekunden)", key="lauf_e2"):
        st.session_state["e2_lang"] = schluessel
    freigegeben = st.session_state.get("e2_lang") == schluessel

erg_e2 = None
if freigegeben:
    if budget > C.LIVE_BUDGET:
        with st.spinner(f"Suche mit {E.zahl(budget)} Schritten läuft (bis etwa 10 s)..."):
            beide = {a: _suche(v, k, seed, budget, a) for a in (False, True)}
    else:
        beide = {a: _suche(v, k, seed, budget, a) for a in (False, True)}
    erg_e2 = beide[abkuehlen]
    bestes_r = _neustarts(v, k, seed, r)
    a1, a2, a3, a4 = st.columns(4)
    a1.metric("Nach IPOG, ein Lauf", str(len(plan_ip)))
    a2.metric("AETG-artig, ein Lauf", str(len(_aetg(v, k, seed))))
    a3.metric(f"Nach IPOG, bestes aus {r}", str(bestes_r))
    a4.metric("Suche bei fester Testzahl", str(erg_e2.testzahl))
    namen = {False: "Suche ohne Abkühlen", True: "Suche mit Abkühlen"}
    farben = {abkuehlen: C.COLOR_SUCHE, (not abkuehlen): "#c9a227"}
    verlaeufe = [(namen[a], beide[a].verlauf, farben[a], "solid" if a == abkuehlen else "dot") for a in (False, True)]
    st.plotly_chart(build_verlauf(verlaeufe, budget, v, k, (bestes_r, f"nach IPOG, bestes aus {r}: {bestes_r}")), width="stretch", key="verlauf_chart")
    art, text = E.verdict_suche(v, k, erg_e2.testzahl, erg_e2.gefunden_nach, budget, len(plan_ip), bestes_r, r, abkuehlen)
    getattr(st, art)(text)
    st.markdown(E.verdict_schalter(beide[False].testzahl, beide[True].testzahl, TAB["paarvergleich"]))
else:
    st.info("Dieses Budget rechnet erst auf Knopfdruck.")

if (v, k) in C.FAELLE_NEUSTART:
    st.markdown(f"**Messreihe für diesen Fall** (vorgerechnet, je {len(C.MESS_SEEDS)} Zufalls-Seeds): gierige Neustarts bei **etwa gleicher "
                "Rechenzeit** wie 200 000 Suchschritte, gemessen auf einem Rechner in einem Prozess. Die Suche zieht ihre Zufallszahlen blockweise mit "
                "numpy, die gierigen Verfahren rechnen in reinem Python; das begünstigt die Suche. Deshalb stehen auch die Zeilen mit doppelt so vielen "
                "Neustarts dabei.")
    st.table(TX.neustart_zeilen(TAB, v, k))
    st.caption("Die Neustartzahlen R wurden einmal aus den gemessenen Zeiten festgelegt. Die Kandidatenzahl von AETG-artig wurde je Fall auf getrennten "
               "Zufalls-Seeds gewählt; Lauflänge und Starttemperatur der Suche wurden hier nicht neu abgestimmt. " + TX.messreihe_fazit(TAB))
else:
    st.caption("Für diesen Fall gibt es keine vorgerechnete Messreihe „bei etwa gleicher Rechenzeit“; der Vergleich oben nennt die Neustartzahl R.")

st.markdown("---")

# --- 3 und 4: Was findet ein Testplan? ----------------------------------------------------------------------------------------------------------

st.markdown("## 🔎 Was findet ein Testplan über Paare hinaus?")
st.markdown(
    "**Fehlermodell dieses Abschnitts:** Der Fehler hängt an **einer** gleichverteilt gewählten Kombination von t Werten; ein Test, der sie enthält, "
    "scheitert sicher. Dann heißt **finden dasselbe wie abdecken**, und N unabhängige gleichverteilte Zufallstests decken im Erwartungswert genau "
    "1 − (1 − v^−t)^N dieser Kombinationen. Das ist eine Formel, keine Messung."
)

st.subheader("🔬 3. Dreier und Vierer")
d1, d2 = st.columns(2)
if k >= 4:
    t = d1.radio("Kombinationen aus t Parametern", (3, 4), horizontal=True, key="t_e3_mit_vier")
else:
    t = d1.radio("Kombinationen aus t Parametern", (3,), horizontal=True, key="t_e3_drei")
    d1.caption("Vierer brauchen mindestens 4 Parameter.")
quelle = d2.radio("Plan", ("nach IPOG", "Suchergebnis aus Abschnitt 2"), horizontal=True, key="plan_e3")
if quelle == "Suchergebnis aus Abschnitt 2" and erg_e2 is None:
    st.info("Das Suchergebnis aus Abschnitt 2 ist noch nicht gerechnet (Knopf dort).")
else:
    plan_e3 = tuple(plan_ip) if quelle == "nach IPOG" else erg_e2.plan
    anteil = _t_anteil(plan_e3, v, k, t)
    erwartet = E.zufall_erwartung(v, t, len(plan_e3))
    e1, e2, e3 = st.columns(3)
    e1.metric("Tests im Plan", str(len(plan_e3)))
    e2.metric("Plan deckt", f"{E.komma(100 * anteil)} %")
    e3.metric("Zufall, gleich viele Tests", f"{E.komma(100 * erwartet)} %")
    st.plotly_chart(build_dreier(v, t, len(plan_e3), anteil, f"Plan ({quelle})"), width="stretch", key="dreier_chart")
    art, text = E.verdict_dreier(t, anteil, erwartet, len(plan_e3))
    getattr(st, art)(text)
    if len(plan_e3) == v * v:
        st.caption(f"Ein Feld mit genau v² Tests deckt bewiesen genau den Anteil v^(2−t) = {E.komma(100 * E.anteil_v2_feld(v, t))} %: "
                   "Keine zwei Tests teilen eine solche Kombination.")
zz = TX.abdeckung_zaehlung(TAB)
st.caption(f"Messreihe (vorgerechnet, {len(TAB['laeufe'])} Zufalls-Seed-Läufe in {len(C.FAELLE)} Fällen, je ein Plan nach IPOG und ein Suchergebnis ohne "
           f"Abkühlen mit {E.zahl(C.MARKEN[-1])} Schritten): Bei Dreiern lagen {zz[3]['ueber_null']} von {zz[3]['zahl']} Feldern über der Formel "
           f"({E.komma(zz[3]['min'], 2)} bis {E.komma(zz[3]['max'], 2)} Punkte), bei Vierern {zz[4]['ueber_null']} von {zz[4]['zahl']} "
           f"({E.komma(zz[4]['min'], 2)} bis {E.komma(zz[4]['max'], 2)} Punkte). In jedem dieser Fälle sind die Suchfelder im Mittel kleiner als die Felder "
           "nach IPOG und decken im Mittel weniger Dreier; das vergleicht verschiedene Testzahlen und sagt nichts über die Bauart. Im Einzelfall kann auch "
           "das kleinere Feld mehr decken.")

st.subheader("🔬 4. Welche Kombination war schuld?")
st.markdown("Annahmen: **genau ein** fehlerhaftes Wertepaar; ein Test scheitert sicher und genau dann, wenn er es enthält; keine Nachtests. "
            "**Kandidaten** sind Paare, die in **jedem** gescheiterten und in keinem bestandenen Test vorkommen. Die Pläne hier sind **nach IPOG**.")
f1, f2 = st.columns(2)
anzahl = f1.radio("Pläne", (1, 2), horizontal=True, key="anzahl_e4",
                  format_func=lambda a: "ein Plan" if a == 1 else "zwei hintereinander (zweiter mit anderem Zufall)")
art_fehler = f2.radio("Fehlerhaftes Paar", ("zufällig", "selbst wählen"), horizontal=True, key="fehler_art")
if art_fehler == "zufällig":
    f2.button("🎲 Anderes zufälliges Paar", key="fehler_knopf",
              on_click=lambda: st.session_state.update(fehler_nr=st.session_state.get("fehler_nr", 0) + 1))
    fehler = E.zufaelliger_fehler(v, k, seed + 1000 * st.session_state.get("fehler_nr", 0))
else:
    g1, g2, g3, g4 = st.columns(4)
    p = g1.selectbox("Erster Parameter", range(k - 1), format_func=lambda i: f"P{i + 1}", key=f"fehler_p_{k}")
    q = g2.selectbox("Zweiter Parameter", range(p + 1, k), format_func=lambda i: f"P{i + 1}", key=f"fehler_q_{k}_{p}")
    a = g3.selectbox("Wert des ersten", range(v), key=f"fehler_a_{v}")
    b = g4.selectbox("Wert des zweiten", range(v), key=f"fehler_b_{v}")
    fehler = ((p, a), (q, b))
plan_e4 = E.schuld_plaene(v, k, seed, anzahl)
rot = ergebnisse_bei_fehler(plan_e4, fehler)
kandidaten = sorted(kandidaten_schuld(plan_e4, rot))
st.markdown(f"Fehlerhaft ist (versteckt vor dem Auswerten): **{E.paar_text(fehler)}**. Von {len(plan_e4)} Tests "
            f"{'scheitert' if sum(rot) == 1 else 'scheitern'} **{sum(rot)}**: "
            f"{'Test' if sum(rot) == 1 else 'die Tests'} {', '.join(str(n + 1) for n, x in enumerate(rot) if x)}.")
art, text = E.verdict_schuld(len(kandidaten), anzahl == 2, TX.schuld_bereich(TAB, anzahl))
getattr(st, art)(text)
with st.expander(f"Kandidaten ansehen ({len(kandidaten)})"):
    st.dataframe([{"Wertepaar": E.paar_text(x), "ist das fehlerhafte": "ja" if x == fehler else ""} for x in kandidaten], hide_index=True, width="stretch")
if (v, k) in C.FAELLE_SCHULD:
    f = TAB["schuld"][E.fall_schluessel(v, k)][str(anzahl)]
    st.caption(f"Messreihe für diesen Fall (vorgerechnet, {len(f['tests'])} Zufalls-Seeds, jedes mögliche Paar einmal als Fehler): "
               f"{min(f['tests'])} bis {max(f['tests'])} Tests, eindeutig bei im Mittel {E.komma(sum(f['eindeutig_prozent']) / len(f['eindeutig_prozent']))} % "
               "der Fehlerpaare.")
if konstruktion is not None and k >= 3:
    lo, hi, m = _v2_kandidaten(v, k)
    st.caption(f"Bewiesen: In einem Feld mit genau v² Tests und k ≥ 3 ist **nie** eindeutig. Jedes Paar steht genau einmal darin, also scheitert ein Test, "
               f"und seine {k * (k - 1) // 2} Paare stehen sonst nirgends. Am konstruierten Feld geprüft: bei allen {E.zahl(m)} möglichen Fehlerpaaren "
               f"{f'genau {lo}' if lo == hi else f'{lo} bis {hi}'} Kandidaten.")

with st.expander("📚 Zum Weiterlesen: was die Literatur sagt (hier nicht gemessen)"):
    st.markdown(
        """
* **Zufallstests ohne Nebenbedingungen:** Sind alle Parameterwerte unabhängig und gleichverteilt und hängt ein Fehler an einer Kombination der
  Stärke t, dann lösen N Zufallstests ihn mit mehr als 63 % Wahrscheinlichkeit aus, **wenn N mindestens so groß ist wie ein vollständiger Testplan
  derselben Stärke t** (Arcuri und Briand, IEEE Transactions on Software Engineering 38(5), 2012, Satz 2; Autorenfassung im Volltext gelesen). Für
  Dreier bei der Größe eines Paarplans gilt das nicht: 6 Zufallstests decken bei Ja/Nein-Werten im Erwartungswert 55 % der Dreier, 100 Tests bei
  10 Werten 9,5 %. Mit Nebenbedingungen kann Zufall beliebig schlechter sein (dieselbe Arbeit).
* **Studien zu bekannten Fehlern** (etwa vom NIST): In mehreren Auswertungen bereits bekannter Fehler genügten oft ein oder zwei Bedingungen zum
  Auslösen; die Anteile schwankten stark nach System. Das sind keine Erkennungsraten paarweiser Testpläne.
* **Konfigurierbare C-Programme:** In einem Vergleich von 10 Auswahlverfahren an 135 bekannten Konfigurationsfehlern in 24 Systemen lag unter
  vereinfachenden Annahmen nach dem Effizienzmaß der Arbeit die Regel „alles an und alles aus“ vorn und die paarweise Auswahl auf Platz zwei; die
  t-weisen Verfahren fanden mehr Fehler. Die Rangfolge hing an den Annahmen (Medeiros u. a., ICSE 2016; teilweise gelesen). Auch hier ist die
  Grundmenge die der bekannten Fehler.
* **Welche Kombination war schuld, ohne Nachtests?** Das garantieren erst **Locating** und **Detecting Arrays**, und nur bei vorab begrenzter Zahl und
  Stärke der Fehler und sicherem Scheitern (Definitionen nach Colbourn und McClary, Vorabfassung). Bei 3 Parametern mit 3 Werten wird für höchstens
  einen Fehler ein kleinstes solches Feld mit 15 statt 9 Tests angegeben (Konishi u. a., https://arxiv.org/abs/1904.07480; teilweise gelesen). Hier nicht gebaut.
* **Reihenfolgen** sind ein anderes Problem: Soll jede Reihenfolge je zweier Ereignisse vorkommen und enthält **jeder Test jedes Ereignis genau
  einmal**, reichen **ohne Vorrangregeln** 2 Tests (eine Reihenfolge und ihre Umkehrung); mit Vorrangregeln können mehr nötig sein (Chee, Colbourn,
  Horsley, Zhou, SIAM Journal on Discrete Mathematics 27, 2013; teilweise gelesen).
        """
    )

st.markdown("---")

# --- 5: Die Falle ------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 5. Die Falle: 100 gibt es, die Suche findet es nicht")
st.markdown("Fest eingestellt: **4 Parameter mit 10 Werten**; der Zufalls-Seed kommt aus der Seitenleiste. " + TX.fallensatz(TAB))
h1, h2, h3 = st.columns(3)
budget5 = h1.select_slider("Schrittbudget", options=C.BUDGETS, value=C.DEFAULT_BUDGET, format_func=E.zahl, key="budget_e5")
abk5 = h2.toggle("mit Abkühlen", value=False, key="abkuehlen_e5")
zeige_konstruktion = h3.toggle("Konstruktion zeigen (zwei orthogonale lateinische Quadrate)", value=False, key="konstruktion_e5")
fv, fk = C.FALLE_FALL
bereit = budget5 <= C.LIVE_BUDGET
if not bereit:
    schluessel = (seed, budget5, abk5)
    if st.button(f"▶ Suche mit {E.zahl(budget5)} Schritten rechnen (einige Sekunden)", key="lauf_e5"):
        st.session_state["e5_lang"] = schluessel
    bereit = st.session_state.get("e5_lang") == schluessel
if bereit:
    if budget5 > C.LIVE_BUDGET:
        with st.spinner(f"Suche mit {E.zahl(budget5)} Schritten läuft (bis etwa 5 s)..."):
            erg5 = _suche(fv, fk, seed, budget5, abk5)
    else:
        erg5 = _suche(fv, fk, seed, budget5, abk5)
    j1, j2 = st.columns(2)
    j1.metric("Suche", f"{erg5.testzahl} Tests")
    j2.metric("Konstruktion", "100 Tests")
    zeige = feld_v2(fv, fk) if zeige_konstruktion else list(erg5.plan)
    st.plotly_chart(build_raster(zeige, fk, fv, 480), width="stretch", key="raster_falle")
    st.caption(("Konstruiertes Feld: jedes der 600 Wertepaare genau einmal." if zeige_konstruktion else
                f"Suchergebnis mit {erg5.testzahl} Tests: dunklere Zellen kommen öfter vor; ein Plan mit 100 Tests hätte überall genau einmal."))
    art, text = E.verdict_falle(erg5.testzahl, budget5, C.VERFAHREN_ABKUEHLEN if abk5 else C.VERFAHREN_ABSTIEG)
    getattr(st, art)(text)
else:
    st.info("Dieses Budget rechnet erst auf Knopfdruck.")
st.caption("Allgemeiner: Eine Lücke zwischen gefundenem Plan und Schranke sagt allein nicht, ob Verfahren oder Schranke schwach sind. Gemessen sind nur "
           "die Verfahren dieser Demo; andere Verfahren aus der Literatur wurden nicht geprüft. Zu Ordnung 10 siehe die Demo "
           "[Orthogonale lateinische Quadrate](https://github.com/sebastian-hanisch/orthogonale-quadrate-demo).")

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| Alle Wertekombinationen sind erlaubt | Mit Verboten kann die untere Schranke über v² steigen, und fertige Tests darf man nicht einfach streichen | [Verbote: die Schranke steigt](https://github.com/sebastian-hanisch/testen-mit-verboten-demo) |
| Abgedeckt genügt | Aus „jedes Paar kommt vor“ folgt nicht, welches Paar einen Fehler ausgelöst hat (Abschnitt 4) | [Abdecken ist nicht Unterscheiden](https://github.com/sebastian-hanisch/testauswahl-fehlersuche-demo) |
| Fehler hängen an den modellierten Werten | Reihenfolgen, Zeitverhalten und nicht modellierte Werte bleiben ungetestet; das Testorakel muss den Fehler bemerken | – |
| Wiederholbares Verhalten | Scheitert ein Test nur manchmal, sagt ein bestandener Test wenig | – |
| Gleich viele Werte je Parameter | Bei gemischten Wertebereichen ist die untere Schranke das Produkt der zwei größten statt v²; das Verhalten der Verfahren dort ist hier nicht gemessen | – |
| Die LP-Schranke genügt als Beleg | Sie bleibt bei v²; höhere Werte kommen aus anderen Argumenten oder vollständiger Suche | [Die LP-Schranke und ihre Grenzen](https://github.com/sebastian-hanisch/mengenueberdeckung-schranke-demo) |
"""
)

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(
        """
**Annahmen.** k Parameter mit je v Werten, keine Verbote; ein Testplan ist ein überdeckendes Feld der Stärke 2. Für Abschnitt 3 gilt das
Gleichverteilungsmodell, für Abschnitt 4 genau ein fehlerhaftes Wertepaar mit sicherem Scheitern.

**Grenzen.** Alle Verfahren sind eigene schlichte Fassungen: nach IPOG, AETG-artig, Suche bei fester Testzahl. Gegen ACTS, PICT, die Tabusuchen oder
andere Verfahren der Literatur ist nicht verglichen. Die Lauflänge (50 000 Schritte) und die Starttemperatur 0,15 stammen aus früheren Probeläufen
auf anderen Fällen und wurden hier nicht neu abgestimmt; der reine Abstieg ist nicht eigens abgestimmt. Parameterzahlen nur bis 20 (v = 2, 3) bzw.
10 (v = 4, 5); gemischte Wertebereiche und höhere Stärken fehlen.

**Bekannte Probleme und Unsicherheiten.** Werte mit dem Beleg „Literatur“ sind nicht nachgeprüft (sie beruhen dort auf Rechnersuche). „Etwa gleiche
Rechenzeit“ beruht auf Zeiten eines Rechners. Die Suche zieht ihre Zufallszahlen blockweise mit numpy, die gierigen Verfahren rechnen in reinem Python;
das begünstigt die Suche. Um wie viel, ist hier nicht festgehalten; als Vergleich dienen die Werte mit doppelt so vielen Neustarts. Mit anderer
Implementierung verschiebt sich das Verhältnis. Läufe mit Abkühlen hängen an `exp` der Plattform und können sich zwischen Rechnern unterscheiden, Läufe
ohne Abkühlen nicht.
        """
    )

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/paarweises-testen-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind die Zahl der Parameter und die Zahl der Werte je Parameter. Gesucht ist ein Testplan mit möglichst wenigen Zeilen, in dem für je zwei Parameter jedes Wertepaar vorkommt.

| Symbol | Bedeutung |
|---|---|
| $k$ | Zahl der Parameter |
| $v$ | Zahl der Werte je Parameter |
| $N$ | Zahl der Tests |
| $s$ | ein möglicher Test (eine Belegung aller Parameter) |
| $x_s$ | 1, wenn der Test $s$ im Plan steht, sonst 0 |
| $e$ | ein Wertepaar zweier Parameter |
| $t$ | Zahl der Parameter in einer betrachteten Kombination |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/paarweises-testen-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Gegeben** sind $k \ge 2$ Parameter mit je $v \ge 2$ Werten. **Gesucht** ist ein Feld $A$ mit $N$ Zeilen (Tests) und $k$ Spalten, Einträge
in $\{0, \dots, v-1\}$, mit möglichst kleinem $N$, so dass für jedes Spaltenpaar jedes der $v^2$ Wertepaare in mindestens einer Zeile steht (ein
**covering array** $\mathrm{CA}(N; 2, k, v)$). Die kleinste Zahl heißt $\mathrm{CAN}(2, k, v)$.

| Symbol | Bedeutung |
|---|---|
| $x_s$ | 1, wenn der Test $s \in \{0, \dots, v-1\}^k$ im Plan steht, sonst 0 |
| $e = (p, a, q, b)$ | Wertepaar: Parameter $p$ hat Wert $a$, Parameter $q > p$ Wert $b$ |

**Als Mengenüberdeckung:**

$$
\min \sum_{s} x_s \quad \text{mit} \quad \sum_{s \,\ni\, e} x_s \ge 1 \text{ für jedes } e, \qquad x_s \in \{0, 1\}
$$

**LP-Relaxation** ($x_s \ge 0$) und ihr Dual: Gewichte $y_e \ge 0$ mit $\sum_{e \in s} y_e \le 1$ je Test, maximiere $\sum_e y_e$.

$$
\mathrm{LP} = v^2
$$

Beweis: $x_s = v^{2-k}$ ist zulässig mit Wert $v^2$, denn jedes $e$ liegt in $v^{k-2}$ Tests. Dual ist $y_e = 1$ für die $v^2$ Paare der Parameter 1
und 2 (sonst 0) zulässig mit Wert $v^2$, denn jeder Test enthält genau eines davon.

**Zwei Werte:** $\mathrm{CAN}(2, k, 2)$ ist das kleinste $N$ mit

$$
k \le \binom{N-1}{\lceil N/2 \rceil}
$$

**Zufallstests:** Eine feste Kombination aus $t$ Werten trifft ein gleichverteilter Test mit Wahrscheinlichkeit $v^{-t}$, also decken $N$ unabhängige
Tests im Erwartungswert den Anteil

$$
1 - \left(1 - v^{-t}\right)^N
$$

**Ein Feld mit genau $v^2$ Tests** deckt für $t \ge 2$ genau den Anteil $v^{2-t}$: Zwei verschiedene Tests teilen in höchstens einer Spalte
denselben Wert (sonst stünde ein Paar zweimal da), also keine $t$-Kombination.

**Suche bei fester Testzahl:** Kosten $f(A)$ = Zahl der fehlenden Paare; ein Schritt ändert einen Eintrag. Angenommen wird bei $\Delta f \le 0$
immer, beim Abkühlen sonst mit Wahrscheinlichkeit $e^{-\Delta f / T}$; $T$ fällt je Lauf geometrisch von 0,15 auf 0,02.

**Literatur** (Stand 2026-11-29): Kokkala, Meagher, Naserasr, Nurmela, Östergård, Stevens, „On the structure of small strength-2 covering arrays“,
https://arxiv.org/abs/1901.03594 (Kurzfassung, Einleitung, Abschnitt 4 mit Tabelle 2 gelesen). Formel für zwei Werte nach Katona sowie
Kleitman und Spencer, zitiert nach derselben Arbeit.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
