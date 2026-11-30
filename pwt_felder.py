"""Gemeinsamer Baustein für überdeckende Felder (covering arrays) der Stärke 2: Wertepaare zählen.

Ein **Test** belegt jeden Parameter mit einem Wert (Tupel oder Liste von Zahlen ab 0); ein **Feld** ist eine Folge von Tests. `werte` nennt je Parameter
die Zahl seiner Werte, die Wertebereiche dürfen verschieden groß sein. Ein **Wertepaar** ist ((p, a), (q, b)) mit p < q: Parameter p hat Wert a und
Parameter q Wert b. Der Baustein zählt nur; er sucht keine Tests und enthält bewusst kein gieriges Verfahren. Schnellere Sonderfassungen für gleich
große Wertebereiche stehen in den Verfahrensmodulen.

Quelle dieses Moduls ist die Demo `paarweises-testen-demo`; andere Demos enthalten eine wörtliche Kopie mit Kopier-Test.
"""

from itertools import combinations
from math import prod
from operator import itemgetter


def alle_paare(werte) -> frozenset:
    """Alle Wertepaare, die es bei diesen Wertebereichen gibt."""
    return frozenset(((p, a), (q, b)) for p, q in combinations(range(len(werte)), 2) for a in range(werte[p]) for b in range(werte[q]))


def paare_eines_tests(test) -> frozenset:
    """Die Wertepaare, die ein einzelner Test enthält: bei k Parametern genau k·(k−1)/2."""
    return frozenset(((p, test[p]), (q, test[q])) for p, q in combinations(range(len(test)), 2))


def gedeckte_paare(feld) -> set:
    """Alle Wertepaare, die in mindestens einem Test des Feldes vorkommen."""
    gedeckt = set()
    for test in feld:
        gedeckt |= paare_eines_tests(test)
    return gedeckt


def fehlende_paare(feld, ziel) -> set:
    """Die Wertepaare aus `ziel` (die zu deckenden), die in keinem Test des Feldes vorkommen."""
    return set(ziel) - gedeckte_paare(feld)


def t_anteil(feld, werte, t: int) -> float:
    """Anteil der abgedeckten Wertekombinationen von je t Parametern (alle Auswahlen von t Parametern, jede Wertekombination zählt einmal)."""
    k = len(werte)
    if not 1 <= t <= k:
        raise ValueError("t muss zwischen 1 und der Zahl der Parameter liegen")
    gedeckt = 0
    gesamt = 0
    for spalten in combinations(range(k), t):
        holen = itemgetter(*spalten)
        gedeckt += len({holen(test) for test in feld})
        gesamt += prod(werte[i] for i in spalten)
    return gedeckt / gesamt
