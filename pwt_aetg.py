"""Testplan Test für Test, **AETG-artig** (eigene Fassung für Paare und gleich viele Werte je Parameter).

Für jeden neuen Test werden mehrere Kandidaten gebaut: Jeder beginnt mit einem zufälligen noch offenen Wertepaar; die übrigen Parameter kommen in
zufälliger Reihenfolge hinzu und bekommen jeweils den Wert, der mit den schon belegten die meisten offenen Paare deckt (Gleichstand zufällig). Der
Kandidat mit den meisten neuen Paaren wird übernommen. Vereinfacht in Anlehnung an das AETG-System (Cohen, Dalal, Fredman, Patton), das nach der
Beschreibung bei Lei u. a. (2007) Test für Test ergänzt und jeden Test gierig auf möglichst viele offene Kombinationen baut; die AETG-Arbeit selbst ist
nicht gelesen. Das ist **nicht** das exakt gierige Verfahren (das unter allen v^k Tests den besten wählt) und garantiert nichts, was nur für dieses gilt.

Intern hat jedes Wertepaar eine Nummer: Parameterpaar (i < j) mal v² plus a·v + b.
"""

from itertools import combinations

from pwt_rng import SplitMix64


class PaarNummern:
    """Nummern aller Wertepaare bei k Parametern mit je v Werten."""

    def __init__(self, k: int, v: int):
        self.k, self.v = k, v
        self.paare = list(combinations(range(k), 2))
        self.basis = [[-1] * k for _ in range(k)]
        for n, (i, j) in enumerate(self.paare):
            self.basis[i][j] = n * v * v
        self.zahl = len(self.paare) * v * v

    def nummer(self, i: int, a: int, j: int, b: int) -> int:
        if i > j:
            i, a, j, b = j, b, i, a
        return self.basis[i][j] + a * self.v + b

    def zerlegen(self, nr: int) -> tuple:
        n, rest = divmod(nr, self.v * self.v)
        i, j = self.paare[n]
        a, b = divmod(rest, self.v)
        return i, a, j, b

    def im_test(self, test) -> list:
        v = self.v
        return [n * v * v + test[i] * v + test[j] for n, (i, j) in enumerate(self.paare)]


def aetg_kandidat(nummern: PaarNummern, offen: bytearray, offene_liste: list, rng: SplitMix64) -> tuple[list, int]:
    """Ein Kandidatentest und die Zahl der offenen Paare, die er deckt."""
    k, v = nummern.k, nummern.v
    i, a, j, b = nummern.zerlegen(offene_liste[rng.below(len(offene_liste))])
    test = [-1] * k
    test[i], test[j] = a, b
    reihenfolge = list(range(k))
    rng.shuffle(reihenfolge)
    belegt = [i, j]
    basis = nummern.basis
    for f in reihenfolge:
        if test[f] >= 0:
            continue
        beste, wahl = -1, []
        for wert in range(v):
            gewinn = 0
            for g in belegt:
                if g < f:
                    gewinn += offen[basis[g][f] + test[g] * v + wert]
                else:
                    gewinn += offen[basis[f][g] + wert * v + test[g]]
            if gewinn > beste:
                beste, wahl = gewinn, [wert]
            elif gewinn == beste:
                wahl.append(wert)
        test[f] = wahl[rng.below(len(wahl))]
        belegt.append(f)
    return test, sum(offen[n] for n in nummern.im_test(test))


def aetg_waehle(kandidaten: list) -> tuple[list, int]:
    """Von (Test, Gewinn)-Paaren das erste mit dem größten Gewinn."""
    bester = kandidaten[0]
    for kandidat in kandidaten[1:]:
        if kandidat[1] > bester[1]:
            bester = kandidat
    return bester


def aetg(k: int, v: int, rng: SplitMix64, kandidaten: int = 10) -> list:
    """Ein Lauf AETG-artig. Liefert eine Liste von Tests (Tupel), die jedes Wertepaar enthält."""
    if k < 2 or v < 1 or kandidaten < 1:
        raise ValueError("AETG-artig braucht k >= 2, v >= 1 und mindestens einen Kandidaten")
    nummern = PaarNummern(k, v)
    offen = bytearray([1]) * nummern.zahl
    offene_liste = list(range(nummern.zahl))
    stelle = list(range(nummern.zahl))   # Position jeder Nummer in der Liste, zum Streichen in O(1)
    plan = []
    while offene_liste:
        test, _ = aetg_waehle([aetg_kandidat(nummern, offen, offene_liste, rng) for _ in range(kandidaten)])
        plan.append(tuple(test))
        for n in nummern.im_test(test):
            if offen[n]:
                offen[n] = 0
                p = stelle[n]
                letzte = offene_liste.pop()
                if letzte != n:
                    offene_liste[p] = letzte
                    stelle[letzte] = p
    return plan
