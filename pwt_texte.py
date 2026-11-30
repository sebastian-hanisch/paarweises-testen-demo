"""Texte der App, deren Zahlen aus den eingefrorenen Messreihen oder aus dem Kern gebildet werden (keine Befundzahl steht fest im Code)."""

from statistics import mean, median

import pwt_constants as C
import pwt_evaluation as E
from pwt_felder import paare_eines_tests
from pwt_suche import testzahl_nach


def laeufe(tab: dict, v: int, k: int) -> list:
    return [e for e in tab["laeufe"] if e["v"] == v and e["k"] == k]


def werte_bei(tab: dict, v: int, k: int, regel: str, schritte: int) -> list:
    """Testzahlen der Suche (`abstieg` oder `abkuehlen`) nach so vielen Schritten, je Zufalls-Seed."""
    return [testzahl_nach(e[regel]["verlauf"], schritte) for e in laeufe(tab, v, k)]


def med(werte) -> str:
    m = median(werte)
    return str(int(m)) if m == int(m) else E.komma(m, 1)


def med_spanne(werte) -> str:
    lo, hi = min(werte), max(werte)
    return f"{med(werte)} ({lo})" if lo == hi else f"{med(werte)} ({lo} bis {hi})"


def gierig_mediane(tab: dict, v: int, k: int) -> tuple:
    """(kleinerer, größerer) der Mediane „bestes aus R Neustarts“ der beiden gierigen Verfahren."""
    n = tab["neustarts"][E.fall_schluessel(v, k)]
    a, b = median(n["ipog"]["werte"]), median(n["aetg"]["werte"])
    return min(a, b), max(a, b)


def gierig_text(tab: dict, v: int, k: int) -> str:
    lo, hi = gierig_mediane(tab, v, k)
    return med([lo]) if lo == hi else f"{med([lo])} bis {med([hi])}"


def falle_minimum(tab: dict) -> tuple:
    """(kleinste Testzahl aller Messläufe bei (10, 4), Zahl der Läufe): beide Annahmeregeln, bis zum größten Budget."""
    v, k = C.FALLE_FALL
    werte = [e[regel]["bei"][str(C.MARKEN[-1])] for e in laeufe(tab, v, k) for regel in ("abstieg", "abkuehlen")]
    return min(werte), len(werte)


def kernbotschaft(tab: dict) -> str:
    return (
        "**Beim paarweisen Testen ohne Verbote bleibt die Schranke aus dem LP bei v², egal wie viele Parameter es gibt. Bei 20 Parametern mit 3 Werten "
        f"sind laut Literatur 15 Tests das Kleinste, nicht 9: Die eigenen gierigen Verfahren kamen mit Neustarts bei etwa gleicher Rechenzeit auf "
        f"{gierig_text(tab, 3, 20)} Tests (Median aus {len(C.MESS_SEEDS)}; die Zeiteichung begünstigt die Suche, mit doppelt so vielen Neustarts blieben "
        "diese Mediane gleich), eine Suche, die bei fester Testzahl Eintrag für Eintrag repariert, mit "
        f"200 000 Schritten auf {med(werte_bei(tab, 3, 20, 'abstieg', 200_000))}. Ob die Suche dabei abkühlt oder nie verschlechtert, änderte daran fast nichts.**"
    )


def fallensatz(tab: dict) -> str:
    kleinste, zahl = falle_minimum(tab)
    return (f"Bei 10 Werten und 4 Parametern liefern zwei orthogonale lateinische Quadrate 100 Tests; die Suche blieb in den {zahl} Messläufen "
            f"(bis {E.zahl(C.MARKEN[-1])} Schritte) bei mindestens {kleinste}.")


def schuld_bereich(tab: dict, anzahl: int) -> tuple:
    """Kleinstes und größtes Fallmittel „eindeutig“ (in %) über die gemessenen Fälle, für ein oder zwei Pläne."""
    mittel = [mean(f[str(anzahl)]["eindeutig_prozent"]) for f in tab["schuld"].values()]
    return min(mittel), max(mittel)


def abdeckung_zaehlung(tab: dict) -> dict:
    """Über alle Messläufe: Punkte (Feld minus Formel) für Dreier und Vierer, für Pläne nach IPOG und Suchergebnisse (ohne Abkühlen, größtes Budget)."""
    ergebnis = {}
    for t in (3, 4):
        punkte = []
        for e in tab["laeufe"]:
            for art in ("ipog_abdeckung", "suche_abdeckung"):
                a = e[art]
                if f"t{t}" in a:
                    punkte.append(100 * (a[f"t{t}"] - E.zufall_erwartung(e["v"], t, a["n"])))
        ergebnis[t] = {"zahl": len(punkte), "ueber_null": sum(p > 0 for p in punkte), "min": min(punkte), "max": max(punkte)}
    return ergebnis


def neustart_zeilen(tab: dict, v: int, k: int) -> list:
    """Tabelle der Messreihe für einen der neun Fälle mit Neustart-Vergleich (200 000 Schritte, je 10 Zufalls-Seeds)."""
    n = tab["neustarts"][E.fall_schluessel(v, k)]
    ls = laeufe(tab, v, k)
    zeilen = [
        {"Verfahren": "nach IPOG, ein Lauf", "Tests: Median (Spanne)": med_spanne([e["ipog"] for e in ls])},
        {"Verfahren": f"nach IPOG, bestes aus {n['ipog']['R']} Neustarts", "Tests: Median (Spanne)": med_spanne(n["ipog"]["werte"])},
        {"Verfahren": f"AETG-artig ({n['aetg']['kandidaten']} Kandidaten), bestes aus {n['aetg']['R']} Neustarts", "Tests: Median (Spanne)": med_spanne(n["aetg"]["werte"])},
        {"Verfahren": f"nach IPOG, doppelt so viele Neustarts ({2 * n['ipog']['R']})", "Tests: Median (Spanne)": med_spanne(n["ipog"]["werte_doppelt"])},
        {"Verfahren": f"AETG-artig, doppelt so viele Neustarts ({2 * n['aetg']['R']})", "Tests: Median (Spanne)": med_spanne(n["aetg"]["werte_doppelt"])},
        {"Verfahren": "Suche ohne Abkühlen, 200 000 Schritte", "Tests: Median (Spanne)": med_spanne(werte_bei(tab, v, k, "abstieg", 200_000))},
        {"Verfahren": "Suche mit Abkühlen, 200 000 Schritte", "Tests: Median (Spanne)": med_spanne(werte_bei(tab, v, k, "abkuehlen", 200_000))},
    ]
    return zeilen


def suche_gegen_gierig(tab: dict, doppelt: bool = False) -> dict:
    """Über die neun Fälle mit Neustart-Vergleich: Median der Suche (ohne Abkühlen, 200 000 Schritte) gegen den besseren der beiden gierigen Mediane."""
    z = {"besser": [], "gleich": [], "schlechter": []}
    for v, k in C.FAELLE_NEUSTART:
        n = tab["neustarts"][E.fall_schluessel(v, k)]
        feld = "werte_doppelt" if doppelt else "werte"
        g = min(median(n["ipog"][feld]), median(n["aetg"][feld]))
        s = median(werte_bei(tab, v, k, "abstieg", 200_000))
        z["besser" if s < g else ("gleich" if s == g else "schlechter")].append((v, k))
    return z


def faelle_text(faelle) -> str:
    return ", ".join(f"({v},{k})" for v, k in faelle) if faelle else "keinem"


def messreihe_fazit(tab: dict) -> str:
    einfach, doppelt = suche_gegen_gierig(tab), suche_gegen_gierig(tab, True)
    return (f"Bei der eingefrorenen Zeiteichung (Suche mit numpy-Zufallszahlen) lag die Suche über die {len(C.FAELLE_NEUSTART)} Fälle der Messreihe "
            f"im Median in {len(einfach['besser'])} Fällen unter dem besseren der beiden gierigen Mediane und in {len(einfach['gleich'])} gleichauf "
            f"(bei {faelle_text(einfach['gleich'])}). Mit doppelt so vielen Neustarts: "
            f"{len(doppelt['besser'])}-mal unter, {len(doppelt['gleich'])}-mal gleichauf (bei {faelle_text(doppelt['gleich'])}), "
            f"{len(doppelt['schlechter'])}-mal darüber (bei {faelle_text(doppelt['schlechter'])}). Angaben als (Werte, Parameter).")


def beispielspur() -> list:
    """Beschreibung und Beispielspur je Verfahren am selben kleinen Fall (4 Ja/Nein-Parameter, Zufalls-Seed 0), aus dem echten Kern erzeugt."""
    v, k, seed = 2, 4, 0
    ip = E.lauf_ipog(v, k, seed)
    ae = E.lauf_aetg(v, k, seed)
    su = E.lauf_suche(v, k, seed, 50_000, False, start=ip)
    ab = E.lauf_suche(v, k, seed, 50_000, True, start=ip)

    def test_text(t):
        return "".join(str(x) for x in t)

    def verlauf_text(erg):
        return " → ".join(f"{n} Tests (Schritt {E.zahl(s)})" for s, n in erg.verlauf)

    return [
        {"Verfahren": "nach IPOG", "Idee": "Parameter für Parameter: vorhandene Tests verlängern, dann fehlende Paare ergänzen. Ein Lauf = ein Plan.",
         "Beispiel (4 Ja/Nein-Parameter, Zufalls-Seed 0)": f"{len(ip)} Tests: {', '.join(map(test_text, ip))}"},
        {"Verfahren": "AETG-artig", "Idee": f"Test für Test: {C.AETG_KANDIDATEN} Kandidaten, je Parameter gierig belegt; der beste wird übernommen.",
         "Beispiel (4 Ja/Nein-Parameter, Zufalls-Seed 0)": f"{len(ae)} Tests; der erste Test {test_text(ae[0])} deckt {len(paare_eines_tests(ae[0]))} neue Paare"},
        {"Verfahren": "gierige Neustarts", "Idee": "Eines der beiden Verfahren mehrmals mit anderem Zufall; der kleinste Plan gewinnt.",
         "Beispiel (4 Ja/Nein-Parameter, Zufalls-Seed 0)": f"nach IPOG, bestes aus 20 Neustarts: {E.bestes_aus(v, k, seed, 'ipog', 20)} Tests"},
        {"Verfahren": "Suche bei fester Testzahl, ohne Abkühlen", "Idee": "Ein Test weniger: zufälliges Feld, dann Eintrag für Eintrag ändern, solange nicht mehr Paare fehlen.",
         "Beispiel (4 Ja/Nein-Parameter, Zufalls-Seed 0)": verlauf_text(su)},
        {"Verfahren": "Suche mit Abkühlen (Simulated Annealing)", "Idee": "Wie oben, aber Verschlechterungen mit sinkender Wahrscheinlichkeit annehmen.",
         "Beispiel (4 Ja/Nein-Parameter, Zufalls-Seed 0)": verlauf_text(ab)},
        {"Verfahren": "Konstruktion", "Idee": "Für manche Größen gibt es ein Feld mit genau v² Tests (orthogonales Feld); die Demo baut es ohne Suche.",
         "Beispiel (4 Ja/Nein-Parameter, Zufalls-Seed 0)": "bei 4 Ja/Nein-Parametern gibt es keins (nötig sind 5 Tests)"},
    ]
