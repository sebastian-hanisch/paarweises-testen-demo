"""Felder mit genau v² Tests (orthogonale Felder): jedes Wertepaar je zweier Parameter steht in genau einem Test.

- v = 2, 3, 5 (Primzahl): Tests (a, b, a + b, a + 2b, …) modulo v, bis zu v + 1 Parameter.
- v = 4: dieselbe Bauart im Körper mit vier Elementen (Addition: bitweises XOR, Multiplikation: Tabelle), bis zu 5 Parameter.
- v = 10: zwei **orthogonale lateinische Quadrate** der Ordnung 10; ein Test ist (Zeile, Spalte, Eintrag in A, Eintrag in B), also bis zu 4 Parameter.
  Die zwei Quadrate stehen als Daten hier; der Test prüft jede ihrer Eigenschaften nach. Zu Ordnung 10 gibt es die Demo
  https://github.com/sebastian-hanisch/orthogonale-quadrate-demo.
"""

from itertools import product

_GF4_MAL = ((0, 0, 0, 0), (0, 1, 2, 3), (0, 2, 3, 1), (0, 3, 1, 2))

QUADRAT_A = ("0918273654", "4192837065", "7529384106", "5763948210", "8670495321", "6807159432", "9081726543", "1234560789", "2345601897", "3456012978")
QUADRAT_B = ("0475869123", "9157680234", "1926708345", "8293071456", "2839417560", "7384952601", "3748596012", "6012345789", "5601234978", "4560123897")


def feld_v2_koerper(p: int, k: int) -> list:
    """v = p Primzahl, k <= p + 1: Tests (a, b, a + b, a + 2b, …) modulo p."""
    if k > p + 1:
        raise ValueError("dieser Bau liefert höchstens p + 1 Parameter")
    feld = [(a, b) + tuple((a + m * b) % p for m in range(1, p)) for a, b in product(range(p), repeat=2)]
    return [t[:k] for t in feld]


def feld_v2_gf4(k: int) -> list:
    """v = 4, k <= 5: dieselbe Bauart im Körper mit vier Elementen."""
    if k > 5:
        raise ValueError("dieser Bau liefert höchstens 5 Parameter")
    feld = [(a, b) + tuple(a ^ _GF4_MAL[m][b] for m in (1, 2, 3)) for a, b in product(range(4), repeat=2)]
    return [t[:k] for t in feld]


def feld_100_mols(k: int = 4) -> list:
    """v = 10, k <= 4: 100 Tests aus zwei orthogonalen lateinischen Quadraten der Ordnung 10."""
    if k > 4:
        raise ValueError("zwei Quadrate liefern höchstens 4 Parameter")
    feld = [(z, s, int(QUADRAT_A[z][s]), int(QUADRAT_B[z][s])) for z in range(10) for s in range(10)]
    return [t[:k] for t in feld]


def feld_v2(v: int, k: int) -> list | None:
    """Ein Feld mit genau v² Tests, falls diese Demo eines baut, sonst None."""
    if k < 2:
        return None
    if v in (2, 3, 5) and k <= v + 1:
        return feld_v2_koerper(v, k)
    if v == 4 and k <= 5:
        return feld_v2_gf4(k)
    if v == 10 and k <= 4:
        return feld_100_mols(k)
    return None
