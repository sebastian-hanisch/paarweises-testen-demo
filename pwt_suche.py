"""Suche bei **fester Testzahl**: ein Feld mit N Tests Eintrag für Eintrag reparieren, bis kein Wertepaar mehr fehlt.

Kosten = Zahl der fehlenden Wertepaare. Ein **Schritt** schlägt vor, einen einzigen Eintrag (Test, Parameter) auf einen anderen Wert zu setzen; er zählt,
ob die Änderung angenommen wird oder nicht. Zwei Annahmeregeln, sonst alles gleich (dieselben Zufallszahlen):

- **ohne Abkühlen** (reiner Abstieg mit Seitwärtsschritten, Voreinstellung): nur Änderungen, die die Zahl der fehlenden Paare nicht erhöhen. Die
  Entscheidung ist ein Vergleich ganzer Zahlen, deshalb auf jeder Plattform gleich.
- **mit Abkühlen** (Simulated Annealing): eine Verschlechterung um d wird mit Wahrscheinlichkeit exp(−d/T) angenommen; T fällt je Lauf geometrisch von
  0,15 auf 0,02. Hier hängt die Entscheidung an `exp` und der Gleitkomma-Multiplikation.

Ein **Lauf** hat höchstens 50 000 Schritte und beginnt mit einem zufälligen Feld mit einem Test weniger als dem bisher besten Plan. Gelingt er, ist der
neue Plan um einen Test kleiner; gelingt er nicht, beginnt der nächste Lauf mit derselben Testzahl neu. Startwert für die Testzahl ist der Plan nach IPOG.
Die Zufallszahlen eines Laufs werden immer für die volle Lauflänge gezogen, auch wenn das Schrittbudget vorher endet: Ein größeres Budget setzt deshalb
genau die Suche des kleineren fort.

Zufall: SplitMix64, blockweise mit numpy berechnet (dieselben Folgen wie `pwt_rng.SplitMix64`, im Test verglichen).
"""

from dataclasses import dataclass
from itertools import combinations
from math import exp

import numpy as np

LAUF = 50_000          # Schritte je Lauf
T_START = 0.15         # Starttemperatur beim Abkühlen
T_ENDE = 0.02          # Temperatur am Ende eines vollen Laufs

_GOLD = 0x9E3779B97F4A7C15
_MASKE = (1 << 64) - 1


class Strom:
    """SplitMix64 blockweise: die i-te Ausgabe hängt nur vom Startwert und vom Zähler ab."""

    def __init__(self, seed: int):
        self.zustand = seed & _MASKE

    def u64(self, n: int) -> np.ndarray:
        schritte = np.arange(1, n + 1, dtype=np.uint64)
        z = np.uint64(self.zustand) + schritte * np.uint64(_GOLD)
        self.zustand = (self.zustand + n * _GOLD) & _MASKE
        z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
        z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        return z ^ (z >> np.uint64(31))

    def unter(self, grenze: int, n: int) -> list:
        """n Ganzzahlen in 0..grenze−1 (wie SplitMix64.below)."""
        return (self.u64(n) % np.uint64(grenze)).astype(np.int64).tolist()

    def zufall(self, n: int) -> list:
        """n Zahlen in [0, 1) mit 53 Bit (wie SplitMix64.random)."""
        return ((self.u64(n) >> np.uint64(11)).astype(np.float64) / float(1 << 53)).tolist()


# --- Einheiten -------------------------------------------------------------------------------------------------------------------------------

def zaehler_aufbauen(feld, k: int, v: int) -> list:
    """zaehler[i][j][a·v + b] = Zahl der Tests mit Wert a bei Parameter i und Wert b bei Parameter j (für i != j, beide Richtungen)."""
    zaehler = [[[0] * (v * v) if i != j else None for j in range(k)] for i in range(k)]
    for test in feld:
        for i in range(k):
            for j in range(k):
                if i != j:
                    zaehler[i][j][test[i] * v + test[j]] += 1
    return zaehler


def fehlende_zahl(zaehler: list, k: int) -> int:
    """Zahl der fehlenden Wertepaare laut Zähler."""
    return sum(zaehler[i][j].count(0) for i, j in combinations(range(k), 2))


def temper_delta(zaehler: list, test: list, i: int, neu: int, v: int, andere: list) -> int:
    """Um wie viel ändert sich die Zahl der fehlenden Paare, wenn der Eintrag `test[i]` auf `neu` gesetzt wird? `andere` = alle Parameter außer i."""
    alt = test[i]
    if neu == alt:
        return 0
    zeile = zaehler[i]
    a, b = alt * v, neu * v
    delta = 0
    for j in andere:
        c, w = zeile[j], test[j]
        if c[a + w] == 1:      # das alte Paar verschwindet ganz
            delta += 1
        if c[b + w] == 0:      # das neue Paar fehlte bisher
            delta -= 1
    return delta


def temper_anwenden(zaehler: list, test: list, i: int, neu: int, v: int, andere: list) -> None:
    """Den Eintrag ändern und die Zähler in beiden Richtungen nachführen."""
    alt = test[i]
    zeile = zaehler[i]
    a, b = alt * v, neu * v
    for j in andere:
        w = test[j]
        c = zeile[j]
        c[a + w] -= 1
        c[b + w] += 1
        d = zaehler[j][i]
        u = w * v
        d[u + alt] -= 1
        d[u + neu] += 1
    test[i] = neu


def temper_annahme(delta: int, temperatur: float, u: float, abkuehlen: bool) -> bool:
    """Verbesserungen und Seitwärtsschritte immer; Verschlechterungen nur beim Abkühlen, mit Wahrscheinlichkeit exp(−delta/temperatur) (u gleichverteilt)."""
    if delta <= 0:
        return True
    return abkuehlen and u < exp(-delta / temperatur)


def temper_lauf(n: int, k: int, v: int, strom: Strom, schritte: int, abkuehlen: bool, lauflaenge: int = LAUF, protokoll: list | None = None) -> tuple:
    """Ein Lauf bei fester Testzahl n mit höchstens `schritte` Schritten. Liefert (Feld ohne fehlende Paare oder None, verbrauchte Schritte).

    `protokoll` (nur für Tests): eine Liste, in die nach jedem angenommenen Schritt die Zahl der fehlenden Paare geschrieben wird."""
    if schritte > lauflaenge:
        raise ValueError("mehr Schritte als die Lauflänge sind in einem Lauf nicht möglich")
    werte = strom.unter(v, n * k)
    feld = [werte[r * k:(r + 1) * k] for r in range(n)]
    zaehler = zaehler_aufbauen(feld, k, v)
    kosten = fehlende_zahl(zaehler, k)
    # immer für die volle Lauflänge ziehen, damit ein größeres Budget dieselbe Suche fortsetzt
    zeilen = strom.unter(n, lauflaenge)
    spalten = strom.unter(k, lauflaenge)
    spruenge = strom.unter(max(v - 1, 1), lauflaenge)
    muenzen = strom.zufall(lauflaenge)
    if protokoll is not None:
        protokoll.append(kosten)
    if kosten == 0:
        return [tuple(t) for t in feld], 0
    if v < 2:
        return None, schritte
    andere = [[j for j in range(k) if j != i] for i in range(k)]
    kuehlung = (T_ENDE / T_START) ** (1.0 / lauflaenge)
    temperatur = T_START
    for s in range(schritte):
        i = spalten[s]
        test = feld[zeilen[s]]
        neu = (test[i] + 1 + spruenge[s]) % v
        delta = temper_delta(zaehler, test, i, neu, v, andere[i])
        if delta <= 0 or temper_annahme(delta, temperatur, muenzen[s], abkuehlen):
            temper_anwenden(zaehler, test, i, neu, v, andere[i])
            kosten += delta
            if protokoll is not None:
                protokoll.append(kosten)
            if kosten == 0:
                return [tuple(t) for t in feld], s + 1
        temperatur *= kuehlung
    return None, schritte


@dataclass(frozen=True)
class SuchErgebnis:
    plan: tuple           # kleinstes gefundenes Feld (Tupel von Tests)
    verlauf: tuple        # ((Schritte bis dahin, Testzahl), ...), beginnt mit (0, Testzahl des Starts)
    schritte: int         # verbrauchte Schritte
    am_ziel: bool         # die Zielzahl wurde erreicht; die Suche hat dort aufgehört

    @property
    def testzahl(self) -> int:
        return len(self.plan)

    @property
    def gefunden_nach(self) -> int:
        """Schritte, nach denen die beste Testzahl erreicht war (0: der Start wurde nicht verbessert)."""
        return self.verlauf[-1][0]


def testzahl_nach(verlauf, schritte: int) -> int:
    """Die Testzahl, die nach so vielen Schritten erreicht war."""
    return [n for s, n in verlauf if s <= schritte][-1]


def schrittbudget_suche(start, k: int, v: int, budget: int, strom: Strom, abkuehlen: bool, ziel: int, lauflaenge: int = LAUF) -> SuchErgebnis:
    """Ab dem Plan `start` wiederholt „ein Test weniger“ versuchen, bis das Schrittbudget verbraucht oder die Testzahl `ziel` erreicht ist.

    `ziel` ist eine untere Schranke für die Testzahl: darunter kann es keinen Plan geben, also hört die Suche dort auf."""
    plan = [tuple(t) for t in start]
    verlauf = [(0, len(plan))]
    benutzt = 0
    while benutzt < budget and len(plan) > ziel:
        neu, schritte = temper_lauf(len(plan) - 1, k, v, strom, min(lauflaenge, budget - benutzt), abkuehlen, lauflaenge)
        benutzt += schritte
        if neu is not None:
            plan = neu
            verlauf.append((benutzt, len(plan)))
    return SuchErgebnis(tuple(plan), tuple(verlauf), benutzt, len(plan) <= ziel)
