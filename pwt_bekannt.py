"""Bekannte kleinste Testzahlen für paarweises Testen mit k Parametern zu je v Werten, mit Beleg je Eintrag.

`bekannt_minimum(v, k)` liefert (unten, oben, Beleg): Ist unten == oben, ist die kleinste Testzahl bekannt; sonst nur diese Spanne.

Belege:
- „v² (orthogonales Feld)“: v² Tests sind immer nötig (die v² Wertepaare der ersten zwei Parameter brauchen verschiedene Tests) und reichen hier, weil es
  ein orthogonales Feld gibt (die Demo baut es selbst, `pwt_konstruktion`).
- „selbst bewiesen“: im Test dieser Demo durch vollständige Suche nachgeprüft (v = 2 bis 15 Parameter; 3 Werte mit 5 Parametern).
- „Formel“: für zwei Werte ist die kleinste Testzahl das kleinste N mit k <= C(N−1, ⌈N/2⌉) (Katona sowie Kleitman und Spencer, zitiert nach Kokkala u. a.).
- „Literatur“: Werte und Spannen nach Kokkala, Meagher, Naserasr, Nurmela, Östergård, Stevens (https://arxiv.org/abs/1901.03594, Tabelle 2 und Text).
  Dort beruhen die Aussagen „weniger Tests sind unmöglich“ auf Rechnersuche; diese Demo prüft sie nicht nach.
"""

from dataclasses import dataclass
from math import comb

V2_BELEG = "v² (orthogonales Feld)"
SELBST = "selbst bewiesen"
FORMEL = "Formel"
LITERATUR = "Literatur"

# größte Parameterzahl, für die es für v Werte ein Feld mit genau v² Tests gibt (und die Demo es baut)
V2_BIS = {2: 3, 3: 4, 4: 5, 5: 6, 10: 4}

# Literaturwerte (unten, oben) je (v, k)
_LITERATUR = {
    (3, 6): (12, 12), (3, 7): (12, 12), (3, 8): (13, 13), (3, 9): (13, 13), (3, 10): (14, 14),
    **{(3, k): (15, 15) for k in range(11, 21)},
    (4, 6): (19, 19), (4, 7): (21, 21), (4, 8): (21, 22), (4, 9): (21, 22), (4, 10): (21, 24),
    (5, 7): (29, 29), (5, 8): (30, 33), (5, 9): (30, 35), (5, 10): (30, 36),
}


@dataclass(frozen=True)
class Bekannt:
    unten: int
    oben: int
    beleg: str

    @property
    def offen(self) -> bool:
        return self.unten < self.oben

    @property
    def sicher(self) -> bool:
        """Ohne Literatur belegt (orthogonales Feld, Formel oder eigene vollständige Suche)."""
        return self.beleg in (V2_BELEG, SELBST, FORMEL)

    def text(self) -> str:
        return f"{self.unten} bis {self.oben}" if self.offen else str(self.unten)


def binaer_minimum(k: int) -> int:
    """Zwei Werte, Paare: kleinstes N mit k <= C(N−1, ⌈N/2⌉)."""
    if k < 2:
        raise ValueError("Paare brauchen mindestens zwei Parameter")
    n = 4
    while comb(n - 1, (n + 1) // 2) < k:
        n += 1
    return n


def bekannt_minimum(v: int, k: int) -> Bekannt:
    """Kleinste bekannte Testzahl (oder Spanne) mit Beleg; für Werte außerhalb des Reglerbereichs ValueError."""
    if k < 2 or v not in V2_BIS:
        raise ValueError(f"keine Angabe für v = {v}, k = {k}")
    if k <= V2_BIS[v]:
        return Bekannt(v * v, v * v, V2_BELEG)
    if v == 2:
        n = binaer_minimum(k)
        return Bekannt(n, n, SELBST if k <= 15 else FORMEL)
    if (v, k) == (3, 5):
        return Bekannt(11, 11, SELBST)
    if (v, k) in _LITERATUR:
        unten, oben = _LITERATUR[(v, k)]
        return Bekannt(unten, oben, LITERATUR)
    raise ValueError(f"keine Angabe für v = {v}, k = {k}")
