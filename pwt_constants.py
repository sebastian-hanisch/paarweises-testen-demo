"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Beispielszenarien."""

V_WERTE = (2, 3, 4, 5, 10)
DEFAULT_V = 3
K_BEREICH = {2: (3, 20), 3: (3, 20), 4: (3, 10), 5: (3, 10), 10: (4, 4)}
DEFAULT_K = 4
SEED_MAX, DEFAULT_SEED = 999, 0

BUDGETS = (50_000, 200_000, 500_000, 2_000_000)
DEFAULT_BUDGET = 200_000
LIVE_BUDGET = 200_000        # größere Budgets erst auf Knopfdruck
R_MIN, R_MAX, DEFAULT_R = 10, 300, 20
AETG_KANDIDATEN = 10
# Größter Fall am Regler: v = 2 oder 3, k = 20 (200 000 Suchschritte mit je 19 geprüften Parameterpaaren; Schleife in Python, Zufallszahlen mit numpy).

# Messfälle (v, k): alle Fälle der Messreihe, die neun Fälle mit Neustart-Vergleich, die Fälle der Schuldfrage
FAELLE = ((2, 6), (2, 10), (2, 15), (2, 20), (3, 4), (3, 6), (3, 7), (3, 10), (3, 13), (3, 20), (4, 5), (4, 10), (5, 6), (5, 10), (10, 4))
FAELLE_NEUSTART = ((2, 10), (2, 20), (3, 7), (3, 10), (3, 13), (3, 20), (4, 10), (5, 10), (10, 4))
FAELLE_SCHULD = ((2, 10), (3, 4), (3, 10), (3, 20), (4, 10), (5, 6), (10, 4))
MARKEN = (50_000, 100_000, 200_000, 500_000, 1_000_000, 2_000_000)
MESS_SEEDS = tuple(range(10))
STIMM_SEEDS = tuple(range(100, 105))       # getrennte Zufalls-Seeds zum Wählen der Kandidatenzahl bei AETG-artig
AETG_KANDIDATEN_WAHL = (5, 10, 30)

FALLE_FALL = (10, 4)

COLOR_LP = "#999999"
COLOR_IPOG = "#4c78a8"
COLOR_SUCHE = "#2F6B65"
COLOR_BEKANNT = "#B04A5A"
COLOR_ZUFALL = "#e45756"
VERFAHREN_ABSTIEG = "ohne Abkühlen"
VERFAHREN_ABKUEHLEN = "mit Abkühlen"

PRESETS = {
    "Neun Tests, genau passend": {"v": 3, "k": 4, "seed": 0},
    "Vier Schalter, fünf Tests": {"v": 2, "k": 4, "seed": 0},
    "20 Parameter: 15 wären möglich": {"v": 3, "k": 20, "seed": 0},
    "5 Werte, 6 Parameter: erreichbar 25": {"v": 5, "k": 6, "seed": 0},
    "Offen: 21 bis 24": {"v": 4, "k": 10, "seed": 0},
    "Eulers Quadrate: 100 gibt es": {"v": 10, "k": 4, "seed": 0},
}
PRESET_HELP = {
    "Neun Tests, genau passend": "4 Parameter mit 3 Werten: Hier gibt es 9 Tests, so viele wie die LP-Schranke verlangt.",
    "Vier Schalter, fünf Tests": "4 Ja/Nein-Parameter: Die LP-Schranke sagt 4, nötig sind 5.",
    "20 Parameter: 15 wären möglich": "20 Parameter mit 3 Werten: Laut Literatur sind 15 Tests das Kleinste, die LP-Schranke bleibt bei 9.",
    "5 Werte, 6 Parameter: erreichbar 25": "6 Parameter mit 5 Werten: Ein Feld mit 25 Tests existiert (die Demo baut es); mit 200 000 Schritten findet die Suche es meist nicht.",
    "Offen: 21 bis 24": "10 Parameter mit 4 Werten: Die kleinste Testzahl ist nicht bekannt, nur eine Spanne.",
    "Eulers Quadrate: 100 gibt es": "4 Parameter mit 10 Werten: Zwei orthogonale lateinische Quadrate liefern 100 Tests; die Suche findet sie nicht.",
}
