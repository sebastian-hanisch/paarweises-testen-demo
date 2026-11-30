"""Läufe, Kennzahlen und Verdikte. App und Mess-Werkzeug rechnen mit denselben Funktionen; die Verdikte sind reine Funktionen der gerechneten Werte."""

import json
from functools import lru_cache
from pathlib import Path

import pwt_constants as C
from pwt_aetg import aetg
from pwt_bekannt import Bekannt, bekannt_minimum
from pwt_ipog import ipog
from pwt_rng import SplitMix64, ableiten
from pwt_suche import Strom, SuchErgebnis, schrittbudget_suche

TABELLEN_PFAD = Path(__file__).resolve().parent / "pwt_tabellen.json"

KENN_IPOG, KENN_AETG, KENN_SUCHE, KENN_ZWEITPLAN, KENN_FEHLER = 1, 2, 3, 4, 5


# --- Läufe -----------------------------------------------------------------------------------------------------------------------------------

def lauf_ipog(v: int, k: int, seed: int, nummer: int = 0) -> list:
    """Der Neustart `nummer` (0 = der einzelne Lauf) nach IPOG zum Zufalls-Seed."""
    return ipog(k, v, SplitMix64(ableiten(seed, KENN_IPOG, v, k, nummer)))


def lauf_aetg(v: int, k: int, seed: int, nummer: int = 0, kandidaten: int = C.AETG_KANDIDATEN) -> list:
    return aetg(k, v, SplitMix64(ableiten(seed, KENN_AETG, v, k, nummer)), kandidaten)


def lauf_suche(v: int, k: int, seed: int, budget: int, abkuehlen: bool = False, start=None) -> SuchErgebnis:
    """Suche bei fester Testzahl ab dem Plan nach IPOG (Lauf 0), mit demselben Zufallsstrom für beide Annahmeregeln."""
    if start is None:
        start = lauf_ipog(v, k, seed)
    return schrittbudget_suche(start, k, v, budget, Strom(ableiten(seed, KENN_SUCHE, v, k)), abkuehlen, bekannt_minimum(v, k).unten)


def neustarts(v: int, k: int, seed: int, art: str, anzahl: int, kandidaten: int = C.AETG_KANDIDATEN) -> list:
    """Testzahlen von `anzahl` unabhängigen Läufen eines gierigen Verfahrens ('ipog' oder 'aetg')."""
    if art == "ipog":
        return [len(lauf_ipog(v, k, seed, i)) for i in range(anzahl)]
    if art == "aetg":
        return [len(lauf_aetg(v, k, seed, i, kandidaten)) for i in range(anzahl)]
    raise ValueError(art)


def bestes_aus(v: int, k: int, seed: int, art: str, anzahl: int, kandidaten: int = C.AETG_KANDIDATEN) -> int:
    return min(neustarts(v, k, seed, art, anzahl, kandidaten))


def schuld_plaene(v: int, k: int, seed: int, anzahl: int) -> list:
    """Ein oder zwei Pläne nach IPOG hintereinander. Der erste ist der Plan nach IPOG zum Zufalls-Seed, der zweite hat einen anderen Startwert."""
    plan = list(lauf_ipog(v, k, seed))
    if anzahl == 2:
        plan += ipog(k, v, SplitMix64(ableiten(seed, KENN_ZWEITPLAN, v, k)))
    return plan


def zufaelliger_fehler(v: int, k: int, seed: int) -> tuple:
    """Ein zufällig gewähltes Wertepaar ((p, a), (q, b)) als fehlerhaftes Paar."""
    rng = SplitMix64(ableiten(seed, KENN_FEHLER, v, k))
    p = rng.below(k)
    q = (p + 1 + rng.below(k - 1)) % k
    if p > q:
        p, q = q, p
    return ((p, rng.below(v)), (q, rng.below(v)))


# --- Formeln ---------------------------------------------------------------------------------------------------------------------------------

def zufall_erwartung(v: int, t: int, n: int) -> float:
    """Erwarteter Anteil der t-Kombinationen, die n gleichverteilte, unabhängige Zufallstests decken: 1 − (1 − v^−t)^n."""
    return 1.0 - (1.0 - v ** -t) ** n


def anteil_v2_feld(v: int, t: int) -> float:
    """Anteil der t-Kombinationen (t >= 2), die ein Feld mit genau v² Tests deckt: v^(2−t), denn keine zwei Tests teilen eine t-Kombination."""
    return v ** (2 - t)


# --- Anzeigehilfen ---------------------------------------------------------------------------------------------------------------------------

def zahl(x: int) -> str:
    """Ganze Zahl mit Leerzeichen als Tausendertrennung."""
    return f"{x:,}".replace(",", " ")


def komma(x: float, stellen: int = 1) -> str:
    return f"{x:.{stellen}f}".replace(".", ",")


def tests_wort(n: int) -> str:
    return f"{n} Test" if n == 1 else f"{n} Tests"


def paar_text(paar) -> str:
    (p, a), (q, b) = paar
    return f"P{p + 1} = {a} und P{q + 1} = {b}"


@lru_cache(maxsize=1)
def lade_tabellen() -> dict:
    return json.loads(TABELLEN_PFAD.read_text(encoding="utf-8"))


def fall_schluessel(v: int, k: int) -> str:
    return f"{v},{k}"


# --- Verdikte --------------------------------------------------------------------------------------------------------------------------------

def minimum_satz(b: Bekannt) -> str:
    """Satzteil über die kleinste Testzahl mit dem Wort, das der Beleg erlaubt."""
    if b.offen:
        return f"kleinste Testzahl offen: bekannt ist nur die Spanne {b.text()} ({b.beleg})"
    if b.sicher:
        return f"kleinste Testzahl {b.unten} ({b.beleg})"
    return f"kleinste bekannte Testzahl {b.unten} ({b.beleg})"


def verdict_schranke(v: int, k: int) -> tuple[str, str]:
    """E1: Wie viel der kleinsten Testzahl erklärt die LP-Schranke v²?"""
    b = bekannt_minimum(v, k)
    lp = v * v
    if not b.offen and b.unten == lp:
        return "success", f"LP-Schranke v² = {lp}, und {lp} Tests reichen: Hier trifft die Schranke (ein orthogonales Feld)."
    if b.offen:
        return "warning", (f"Die kleinste Testzahl ist hier nicht bekannt ({b.text()}, {b.beleg}). Die LP-Schranke v² = {lp} liegt "
                           f"{b.unten - lp} bis {b.oben - lp} Tests unter dieser Spanne.")
    wort = "die kleinste Testzahl" if b.sicher else "die kleinste bekannte Testzahl"
    return "info", f"LP-Schranke v² = {lp}, {wort} ist {b.unten} ({b.beleg}): Die Schranke erklärt {lp} von {b.unten}."


def verdict_suche(v: int, k: int, n_suche: int, gefunden_nach: int, budget: int, n_start: int, n_gierig: int, r: int, abkuehlen: bool) -> tuple[str, str]:
    """E2: Suche bei fester Testzahl gegen den besten aus r Neustarts nach IPOG und gegen die kleinste (bekannte) Testzahl."""
    b = bekannt_minimum(v, k)
    regel = C.VERFAHREN_ABKUEHLEN if abkuehlen else C.VERFAHREN_ABSTIEG
    nach = f"nach {zahl(gefunden_nach)} Schritten" if gefunden_nach else "schon beim Start"
    kopf = (f"Suche {regel}, Budget {zahl(budget)} Schritte: **{n_suche} Tests** ({nach}); gierig nach IPOG, bestes aus {r} Neustarts: **{n_gierig}** "
            f"(nicht bei gleicher Rechenzeit); {minimum_satz(b)}.")
    if not b.offen and n_suche == b.unten:
        ziel = "das Optimum" if b.sicher else "die laut Literatur kleinste Testzahl"
        if n_start == b.unten:
            return "success", f"{kopf} Schon der Start nach IPOG hat {ziel}; die Suche kann nichts mehr verbessern."
        return "success", f"{kopf} Mit diesem Budget {ziel} erreicht."
    if n_suche == n_start:
        return "warning", f"{kopf} Mit diesem Budget keine Verbesserung gegenüber dem Start nach IPOG; mehr Schritte oder ein anderer Zufalls-Seed."
    if n_gierig < n_suche:
        return "warning", f"{kopf} Hier liegen die gierigen Neustarts vorn: Mit diesem Budget bringt die Suche nichts gegenüber ihnen."
    if n_gierig == n_suche:
        return "info", f"{kopf} Hier bringt die Suche mit diesem Budget nichts gegenüber gierigen Neustarts."
    rest = f"Die Suche liegt {tests_wort(n_gierig - n_suche)} unter dem gierigen Wert"
    if b.offen:
        return "info", f"{kopf} {rest}."
    return "info", f"{kopf} {rest} und {tests_wort(n_suche - b.unten)} über der kleinsten Testzahl."


def verdict_schalter(n_ohne: int, n_mit: int, paare: dict) -> str:
    """Zusatz beim Schalter: dieser Lauf mit und ohne Abkühlen, dazu die Zählung der Messreihe (Paarläufe mit gleichem Startwert, 200 000 Schritte)."""
    return (f"Mit Abkühlen {n_mit}, ohne {n_ohne} Tests (dieser Lauf). In der Messreihe ({zahl(paare['schritte'])} Schritte, {paare['paare']} Paarläufe "
            f"mit gleichem Startwert) hatten beide {paare['gleich']}-mal gleich viele Tests, {paare['abkuehlen_kleiner']}-mal lag das Abkühlen vorn, "
            f"{paare['abstieg_kleiner']}-mal der reine Abstieg.")


def verdict_dreier(t: int, anteil_plan: float, anteil_zufall: float, n: int) -> tuple[str, str]:
    """E3: Anteil der t-Kombinationen des Plans gegen die Formel für n Zufallstests."""
    namen = {3: "Dreier", 4: "Vierer"}[t]
    punkte = 100 * (anteil_plan - anteil_zufall)
    kopf = (f"Der Plan deckt **{komma(100 * anteil_plan)} %** der {namen}, {n} gleichverteilte Zufallstests im Erwartungswert "
            f"**{komma(100 * anteil_zufall)} %**")
    zusatz = " Das gilt unter dem Gleichverteilungsmodell; abgedeckt heißt nicht fehlerfrei."
    if abs(punkte) < 1:
        return "info", f"{kopf}: {komma(abs(punkte), 2)} Punkte {'mehr' if punkte >= 0 else 'weniger'}. Hier bringt der Aufbau bei den {namen}n fast nichts über Zufall.{zusatz}"
    if punkte < 0:
        return "warning", f"{kopf}: {komma(-punkte)} Punkte weniger.{zusatz}"
    return "success", f"{kopf}: {komma(punkte)} Punkte mehr.{zusatz}"


def verdict_schuld(anzahl_kandidaten: int, zwei_plaene: bool, bereich: tuple[float, float]) -> tuple[str, str]:
    """E4: Wie viele Wertepaare erklären das Ergebnis? `bereich` = kleinstes und größtes Fallmittel der Messreihe (in % der möglichen Fehlerpaare)."""
    plaene = "zwei hintereinandergehängten Plänen" if zwei_plaene else "einem Plan"
    messung = f"In der Messreihe (Pläne nach IPOG) war das mit {plaene} bei {komma(bereich[0])} bis {komma(bereich[1])} % der möglichen Fehlerpaare so (Fallmittel)."
    if anzahl_kandidaten == 0:
        return "info", "Kein Test ist gescheitert: Der Plan enthält das fehlerhafte Paar nicht."
    if anzahl_kandidaten == 1:
        return "success", f"Eindeutig: Nur dieses eine Wertepaar erklärt das Ergebnis. {messung}"
    return "warning", f"**{anzahl_kandidaten} Wertepaare** erklären das Ergebnis gleich gut. Ohne Nachtests bleibt offen, welches. {messung}"


def verdict_falle(n_suche: int, budget: int, regel: str) -> tuple[str, str]:
    """E5: (10, 4): Die Suche gegen das konstruierte Feld mit 100 Tests."""
    if n_suche > 100:
        return "warning", (f"Die Suche {regel} bleibt mit {zahl(budget)} Schritten bei {n_suche} Tests, obwohl es 100 gibt. Die Lücke liegt hier am Verfahren, "
                           "nicht an der Schranke. Ohne die Konstruktion könnte man das nicht unterscheiden.")
    return "success", f"Diesmal 100 erreicht (Suche {regel}, {zahl(budget)} Schritte); in den Messläufen kam das nie vor."


def verdict_kernfrage(v: int, k: int, n_ipog: int, n_suche: int, budget: int) -> tuple[str, str]:
    """Kernfrage: wie nah, woher weiß man das?"""
    b = bekannt_minimum(v, k)
    lp = v * v
    kopf = f"{k} Parameter mit {v} Werten: LP-Schranke {lp}, {minimum_satz(b)}. Ein Lauf nach IPOG: {n_ipog} Tests; Suche mit {zahl(budget)} Schritten: {n_suche}."
    if n_suche == lp:
        return "success", f"{kopf} Die LP-Schranke allein belegt, dass {n_suche} Tests die kleinste Zahl sind."
    if not b.offen and n_suche == b.unten:
        wort = "Dass weniger nicht geht, sagt hier nicht das LP" + (", sondern ein anderer Beweis." if b.sicher else ", sondern die Literatur.")
        return "info", f"{kopf} {wort}"
    if b.offen:
        if n_suche == b.unten:
            return "info", (f"{kopf} {n_suche} ist die untere Grenze der bekannten Spanne: Stimmt diese Grenze (Beleg: {b.beleg}), ist {n_suche} die kleinste "
                            "Testzahl, der Abstand der Suche also 0. Dass weniger nicht geht, sagt hier nicht das LP.")
        von, bis = max(0, n_suche - b.oben), n_suche - b.unten
        grenzen = f"0 bis {tests_wort(bis)}" if von == 0 else f"mindestens {tests_wort(von)} und höchstens {tests_wort(bis)}"
        return "warning", (f"{kopf} Die Suche liegt {grenzen} über der kleinsten Testzahl; offen ist mit der bekannten Spanne nur der genaue Abstand "
                           f"(Beleg der Spanne: {b.beleg}).")
    if b.unten == lp:
        return "warning", f"{kopf} Die Schranke ist hier scharf; die Lücke von {tests_wort(n_suche - lp)} liegt an der Suche."
    wort = "kleinsten" if b.sicher else "kleinsten bekannten"
    return "warning", f"{kopf} Das LP liegt {tests_wort(b.unten - lp)} unter der {wort} Testzahl; die Suche liegt {tests_wort(n_suche - b.unten)} darüber."
