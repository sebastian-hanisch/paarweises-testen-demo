"""Testplan Parameter für Parameter, **nach IPOG** (eigene schlichte Fassung für Paare und gleich viele Werte je Parameter).

Die Idee (Lei und Tai, IPO; IPOG verallgemeinert sie auf höhere Stärken): Man beginnt mit allen Wertepaaren der ersten zwei Parameter und nimmt die
übrigen Parameter einzeln hinzu. **Waagrechte Erweiterung:** Jeder vorhandene Test bekommt für den neuen Parameter den Wert, der die meisten noch
offenen Paare deckt. **Senkrechte Erweiterung:** Für die dann noch offenen Paare werden freie Felder vorhandener Tests belegt oder neue Tests angehängt.
Gleichstände löst diese Fassung zufällig (die Fassung der Literatur ist deterministisch). Sie ist **nicht** das Programm ACTS.

Zufall nur über den übergebenen Generator (SplitMix64).
"""

from itertools import product

from pwt_rng import SplitMix64


def ipog_start(v: int) -> list:
    """Alle v·v Wertepaare der ersten zwei Parameter als erste Tests."""
    return [[a, b] for a, b in product(range(v), repeat=2)]


def offene_paare_neu(i: int, v: int) -> set:
    """Offene Paare, die der neue Parameter i mit allen früheren bildet: (j, Wert von j, Wert von i)."""
    return {(j, a, b) for j in range(i) for a in range(v) for b in range(v)}


def _entferne(test: list, i: int, offen: set) -> None:
    """Alle Paare, die dieser Test zwischen Parameter i und den früheren deckt, aus der offenen Menge streichen."""
    b = test[i]
    if b is None:
        return
    for j in range(i):
        a = test[j]
        if a is not None:
            offen.discard((j, a, b))


def ipog_waagrecht(tests: list, i: int, v: int, offen: set, rng: SplitMix64) -> None:
    """Jeder Test bekommt für Parameter i den Wert mit den meisten offenen Paaren (Gleichstand zufällig). Ändert `tests` und `offen`."""
    for test in tests:
        beste, wahl = -1, []
        for b in range(v):
            gewinn = 0
            for j in range(i):
                a = test[j]
                if a is not None and (j, a, b) in offen:
                    gewinn += 1
            if gewinn > beste:
                beste, wahl = gewinn, [b]
            elif gewinn == beste:
                wahl.append(b)
        test.append(wahl[rng.below(len(wahl))])
        _entferne(test, i, offen)


def ipog_senkrecht(tests: list, i: int, offen: set) -> None:
    """Für jedes noch offene Paar (in fester Reihenfolge) ein passendes freies Feld belegen, sonst einen neuen Test anhängen. Ändert `tests` und `offen`."""
    for paar in sorted(offen):
        if paar not in offen:
            continue
        j, a, b = paar
        for test in tests:
            if test[j] in (None, a) and test[i] in (None, b):
                break
        else:
            test = [None] * (i + 1)
            tests.append(test)
        test[j] = a
        test[i] = b
        _entferne(test, i, offen)


def ipog_fuellen(tests: list, v: int, rng: SplitMix64) -> list:
    """Freie Felder mit zufälligen Werten füllen; liefert die fertigen Tests als Tupel."""
    return [tuple(rng.below(v) if a is None else a for a in test) for test in tests]


def ipog(k: int, v: int, rng: SplitMix64) -> list:
    """Ein Lauf nach IPOG für k >= 2 Parameter mit je v Werten. Liefert eine Liste von Tests, die jedes Wertepaar enthält."""
    if k < 2 or v < 1:
        raise ValueError("nach IPOG braucht k >= 2 und v >= 1")
    tests = ipog_start(v)
    for i in range(2, k):
        offen = offene_paare_neu(i, v)
        ipog_waagrecht(tests, i, v, offen, rng)
        ipog_senkrecht(tests, i, offen)
    return ipog_fuellen(tests, v, rng)
