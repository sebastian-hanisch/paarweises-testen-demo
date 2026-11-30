"""Gemeinsame Hilfen: Mini-Instanzen, an denen jede Einheit von Hand geprüft wird."""

import sys
from itertools import combinations
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def paare_unabhaengig(feld, t=2):
    """Abgedeckte (Parameterauswahl, Werte)-Kombinationen, direkt über itertools (unabhängig vom Baustein)."""
    return {(f, tuple(test[i] for i in f)) for test in feld for f in combinations(range(len(test)), t)}


def vollstaendig(feld, k, v):
    return len(paare_unabhaengig(feld)) == k * (k - 1) // 2 * v * v


class FesterZufall:
    """Ersatz für SplitMix64: below(n) liefert die vorgegebene Folge (danach 0); shuffle lässt die Reihenfolge stehen."""

    def __init__(self, folge=()):
        self.folge = list(folge)
        self.grenzen = []

    def below(self, n):
        self.grenzen.append(n)
        return self.folge.pop(0) if self.folge else 0

    def shuffle(self, liste):
        pass


@pytest.fixture
def neun_tests():
    """Das Feld mit 9 Tests für 4 Parameter mit 3 Werten: (a, b, a+b, a+2b) mod 3."""
    return [(a, b, (a + b) % 3, (a + 2 * b) % 3) for a in range(3) for b in range(3)]
