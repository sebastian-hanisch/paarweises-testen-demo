"""„Welche Wertekombination war schuld?“

Annahmen: **genau ein** fehlerhaftes Wertepaar; ein Test scheitert **sicher und genau dann**, wenn er es enthält; keine Nachtests. **Kandidaten** sind die
Wertepaare, die in **jedem** gescheiterten und in keinem bestandenen Test vorkommen: Wäre eines von ihnen das fehlerhafte, entstünde genau dasselbe
Ergebnis. Aus „genau ein Paar“ und „scheitert genau dann“ folgt, dass das fehlerhafte Paar in jedem gescheiterten Test steht.
"""

from pwt_aetg import PaarNummern
from pwt_felder import paare_eines_tests


def ergebnisse_bei_fehler(plan, fehler) -> list:
    """Je Test: True, wenn er scheitert (er enthält das fehlerhafte Wertepaar ((p, a), (q, b)))."""
    (p, a), (q, b) = fehler
    return [test[p] == a and test[q] == b for test in plan]


def kandidaten_schuld(plan, gescheitert) -> set:
    """Wertepaare, die in jedem gescheiterten und in keinem bestandenen Test vorkommen. Ohne gescheiterten Test: leere Menge (dann enthält der Plan das
    fehlerhafte Paar nicht, und aus seinen Tests ist keines zu benennen)."""
    verdaechtig, entlastet = None, set()
    for test, rot in zip(plan, gescheitert):
        if not rot:
            entlastet.update(paare_eines_tests(test))
        elif verdaechtig is None:
            verdaechtig = set(paare_eines_tests(test))
        else:
            verdaechtig &= paare_eines_tests(test)
    return set() if verdaechtig is None else verdaechtig - entlastet


def kandidatenzahlen_je_fehler(plan, k: int, v: int) -> list:
    """Für jedes mögliche fehlerhafte Paar: Zahl der Kandidaten (Bitmasken, dieselbe Definition wie `kandidaten_schuld`).

    Nur sinnvoll für Pläne, die jedes Wertepaar enthalten (sonst bliebe ein Fehler unentdeckt)."""
    nummern = PaarNummern(k, v)
    masken = []
    for test in plan:
        maske = 0
        for n in nummern.im_test(test):
            maske |= 1 << n
        masken.append(maske)
    zahlen = []
    for fehler in range(nummern.zahl):
        rot, gruen, gescheitert = -1, 0, False      # -1: alle Bits gesetzt; jeder gescheiterte Test schneidet sein Paar-Muster hinein
        for maske in masken:
            if maske >> fehler & 1:
                rot &= maske
                gescheitert = True
            else:
                gruen |= maske
        if not gescheitert:
            raise ValueError("der Plan enthält das Wertepaar nicht")
        zahlen.append((rot & ~gruen).bit_count())
    return zahlen


def anteil_eindeutig(zahlen: list) -> float:
    """Anteil der möglichen Fehlerpaare, bei denen genau ein Kandidat übrig bleibt (in Prozent)."""
    return 100.0 * sum(z == 1 for z in zahlen) / len(zahlen)
