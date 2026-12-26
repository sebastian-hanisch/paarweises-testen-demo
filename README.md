# Paarweises Testen – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-paarweises-testen-demo.streamlit.app/)**

Teil der Reihe „Alles abgedeckt, und dann?“ in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“.
Die Reihe fragt: Wenig auswählen, sodass alles abgedeckt ist. Wie nah ist man am Optimum, woher weiß man das, und was ist die Auswahl wert?

Hier sind es **Testpläne**: Ein System hat k Parameter mit je v Werten, und jedes Wertepaar je zweier Parameter soll in mindestens einem Test
vorkommen (**paarweises Testen**; ein solcher Plan ist ein **überdeckendes Feld**, englisch **covering array**). Die Menge aller möglichen Tests ist zu
groß zum Hinschreiben (3²⁰ ≈ 3,5 Milliarden bei 20 Parametern mit 3 Werten). Die Brücke zur
[LP-Schranke der Mengenüberdeckung](https://github.com/sebastian-hanisch/mengenueberdeckung-schranke-demo): Hier ist der Wert des LP **bewiesen v²,
egal wie viele Parameter**, während die kleinste Testzahl mit der Parameterzahl stufenweise wächst. Weiter geht es mit
[Verboten](https://github.com/sebastian-hanisch/testen-mit-verboten-demo) und mit der Frage, was ein Plan über die Fehlerursache sagt
([Abdecken ist nicht Unterscheiden](https://github.com/sebastian-hanisch/testauswahl-fehlersuche-demo)).

## Kernfrage

**Wie nah kommt man an die kleinste Testzahl, und woher weiß man, wo sie liegt?**

Bei 20 Parametern mit 3 Werten sind laut Literatur 15 Testfälle das Kleinste, die LP-Schranke sagt 9. Mit Neustarts bei etwa gleicher Rechenzeit kamen die
eigenen gierigen Verfahren im Median (10 Zufalls-Seeds) auf 21 (AETG-artig) bzw. 22 (nach IPOG) Tests, eine Suche bei fester Testzahl mit 200 000
Schritten auf 18 (alle 10 Läufe). Die Zeiteichung begünstigt die Suche (siehe Methodik); mit doppelt so vielen Neustarts blieben die gierigen Mediane
bei 21 bzw. 22. Ob die Suche abkühlt oder nie verschlechtert, änderte an diesem Median nichts. **Der Vorsprung der Suche vor den gierigen Verfahren gilt
nicht für alle Fälle:** Bei 10 Werten und 4 Parametern liegen Suche und der bessere gierige Wert im Median gleichauf (113), mit doppelt so vielen
Neustarts liegt „nach IPOG“ mit 112 vorn.

## Befunde und Korrekturen gegenüber früheren Rechnungen

Frühere Probeläufe zu dieser Demo rechneten mit einem anderen Zufallsgenerator und einer anderen Implementierung. Die Neumessung mit dem Code der
Demo (SplitMix64) verschiebt einige Zahlen:

- **Gierige Verfahren bei (3 Werte, 20 Parameter):** 21 bis 22 statt früher 22 bis 23. Die Neustarts sind hier schneller (mehr Neustarts in derselben
  Zeit), und die Kandidatenzahl von AETG-artig wurde je Fall auf getrennten Zufalls-Seeds (100 bis 104) gewählt (hier 30 statt 10).
- **Der Vorsprung der Suche gilt nicht in allen neun Fällen.** Früher lag die Suche auch gegen doppelt so viele Neustarts überall vorn. Neu: bei der
  eingefrorenen Zeiteichung (Suche mit numpy-Zufallszahlen) im Median in 8 von 9 Fällen unter beiden gierigen Werten, bei (10,4) gleichauf; mit doppelt
  so vielen Neustarts 7-mal unter, bei (3,10) gleichauf (15), bei (10,4) gierig vorn (112 gegen 113).
- **Abkühlen gegen reinen Abstieg** (200 000 Schritte, 90 Paarläufe mit gleichem Startwert und gleichen Zufallszahlen): 75-mal gleich viele Tests,
  6-mal lag das Abkühlen vorn, 9-mal der Abstieg. In allen neun Fällen sind die Mediane gleich. Bei längerem Budget zeigen sich Unterschiede, am
  deutlichsten bei (2,10): Dort erreicht das Abkühlen das Optimum 6 früher (nach 500 000 Schritten in 5 statt 1 von 10 Läufen). Nach 500 000 Schritten
  unterscheidet sich auch der Median bei (10,4): 110,5 mit gegen 111 ohne Abkühlen.
- **(5 Werte, 6 Parameter):** Mit 200 000 Schritten erreicht keine Variante das Optimum 25 (Median 30,5 ohne, 31 mit Abkühlen), mit 2 000 000 Schritten
  beide in 9 von 10 Läufen.
- **Nach IPOG bei 3 Ja/Nein-Parametern:** Diese Fassung liefert auf allen Wegen durch die Gleichstände 4 Testfälle.
- **Rechenfehler in der Schuldfrage, behoben:** Eine frühere Fassung nahm als Kandidaten jedes Paar aus **irgendeinem** gescheiterten Test, das in
  keinem bestandenen vorkam. Unter den eigenen Annahmen (genau ein fehlerhaftes Paar, ein Test scheitert genau dann, wenn er es enthält) muss das
  fehlerhafte Paar aber in **jedem** gescheiterten Test stehen. Die Kandidatenmengen waren dadurch oft zu groß: Statt 0,1 bis 1,7 % (ein Plan) und
  34,8 bis 81,6 % (zwei Pläne) sind es 10,0 bis 45,1 % und 55,0 bis 98,8 % eindeutige Fälle. Die Aussage zum Feld mit genau v² Tests war davon nicht
  betroffen (dort scheitert genau ein Test). Ein Test vergleicht die Kandidaten jetzt mit allen Paaren, die dasselbe Ergebnis erzeugen würden.

## Modell

- k Parameter mit je v Werten (2, 3, 4, 5 oder 10); ein **Test** belegt jeden Parameter. Gleich viele Werte je Parameter. Die App bietet an: bei 2 und 3 Werten 3 bis 20 Parameter, bei 4 und 5 Werten 3 bis 10, bei 10 Werten fest 4.
- Zu decken sind alle k·(k−1)/2 · v² **Wertepaare**; ein Test enthält k·(k−1)/2 davon.
- **LP-Schranke:** Der LP-Wert der Mengenüberdeckung ist genau v² (Beweis in der App und unten); mehr Parameter ändern daran nichts.
- **Kleinste bekannte Testzahlen** mit Beleg je Eintrag (`pwt_bekannt.py`): „v² (orthogonales Feld)“ (die Demo baut das Feld), „selbst bewiesen“
  (2 Werte bis 15 Parameter und 3 Werte mit 5 Parametern, im Test durch vollständige Suche), „Formel“ (2 Werte: kleinstes N mit
  k ≤ C(N−1, ⌈N/2⌉)), „Literatur“ (Kokkala u. a., nicht nachgeprüft). Offene Fälle werden als Spanne gezeigt.

## Methodik

Alle Verfahren sind **eigene schlichte Fassungen**, keines ist ein Originalprogramm.

| Verfahren | Idee |
|---|---|
| nach IPOG | Parameter für Parameter: vorhandene Tests waagrecht verlängern, fehlende Paare senkrecht ergänzen; Gleichstände zufällig (die Fassung der Literatur ist deterministisch) |
| AETG-artig | Test für Test: mehrere Kandidaten, jeder mit einem zufälligen offenen Paar begonnen und dann Parameter für Parameter in Zufallsfolge gierig belegt; der Kandidat mit den meisten neuen Paaren wird übernommen. Garantiert nichts, was nur für das exakt gierige Verfahren gilt |
| gierige Neustarts | das kleinste Feld aus R Läufen eines der beiden Verfahren |
| Suche bei fester Testzahl | Start beim Plan nach IPOG; „ein Test weniger“: zufälliges Feld, je Schritt ein Eintrag; angenommen wird, was nicht mehr Paare offen lässt (**ohne Abkühlen**, Voreinstellung) oder zusätzlich eine Verschlechterung d mit Wahrscheinlichkeit exp(−d/T) (**mit Abkühlen**, [Simulated Annealing](https://github.com/sebastian-hanisch/simulated-annealing-demo), T von 0,15 auf 0,02 je Lauf). Läufe zu 50 000 Schritten |
| Konstruktion | Felder mit genau v² Tests: Körperarithmetik (v = 2, 3, 4, 5) bzw. zwei [orthogonale lateinische Quadrate](https://github.com/sebastian-hanisch/orthogonale-quadrate-demo) der Ordnung 10 |

Gezählt werden **Tests**; das Budget der Suche zählt **Schritte** (ein vorgeschlagener Eintrag, angenommen oder nicht), nie Sekunden. Ein größeres
Budget setzt dieselbe Suche fort. Beim reinen Abstieg ist jede Entscheidung ein Vergleich ganzer Zahlen; beim Abkühlen hängt sie an `exp` der Plattform.

„**Etwa gleiche Rechenzeit**“: Die Neustartzahl R je Verfahren und Fall ist die Zeit von 200 000 Suchschritten geteilt durch die Zeit eines Laufs, auf
dem Messrechner, ein Prozess; einmal festgelegt und danach nur als Zahl benutzt (`pwt_tabellen.json`). Beide Seiten sind Python-Programme, aber nicht
auf gleiche Art: **Die Suche zieht ihre Zufallszahlen blockweise mit numpy, die gierigen Verfahren rechnen in reinem Python, auch ihr Zufallsgenerator.
Das begünstigt die Suche.** Um wie viel, ist hier nicht festgehalten. Deshalb wird auch gegen doppelt so viele Neustarts berichtet (Spalte
„2·R: IPOG / AETG“ unten). Die Lauflänge und die Starttemperatur der Suche stammen aus früheren Probeläufen auf anderen Fällen und wurden hier nicht neu
abgestimmt; der reine Abstieg ist nicht eigens abgestimmt.

## Befunde (gemessen, keine Behauptungen)

Je 10 Zufalls-Seeds (0 bis 9), Median, soweit nicht anders gesagt; Fall (Werte, Parameter). Eingefroren in `pwt_tabellen.json`, erzeugt von
`tools/pwt_make_tables.py`; `tests/test_claims.py` vergleicht jede Tabellenzeile mit den Daten und rechnet einen Teil der wiederholbaren Läufe nach.

### Gegen gierige Neustarts bei etwa gleicher Rechenzeit (200 000 Schritte)

| Fall | kleinste (bekannte) | IPOG, ein Lauf | IPOG, bestes aus R | AETG-artig, bestes aus R | 2·R: IPOG / AETG | Suche ohne Abkühlen (Spanne) | Suche mit Abkühlen (Spanne) |
|---|---|---|---|---|---|---|---|
| (2,10) | 6 | 9 | 8 (R = 1384) | 8 (R = 104, 10 Kand.) | 8 / 8 | 7 (7) | 7 (6 bis 7) |
| (2,20) | 8 | 12 | 10 (R = 613) | 10 (R = 39, 10 Kand.) | 10 / 10 | 8 (8) | 8 (8) |
| (3,7) | 12 | 16,5 | 14 (R = 1106) | 14 (R = 73, 10 Kand.) | 14 / 14 | 13 (12 bis 13) | 13 (12 bis 13) |
| (3,10) | 14 | 18,5 | 15,5 (R = 615) | 16,5 (R = 41, 10 Kand.) | 15 / 16 | 15 (15) | 15 (15) |
| (3,13) | 15 | 21,5 | 18,5 (R = 459) | 18 (R = 30, 10 Kand.) | 18 / 18 | 16 (16) | 16 (16) |
| (3,20) | 15 | 25 | 22 (R = 262) | 21 (R = 6, 30 Kand.) | 22 / 21 | 18 (18) | 18 (18) |
| (4,10) | 21 bis 24 | 32 | 29 (R = 329) | 28 (R = 8, 30 Kand.) | 29 / 28 | 25 (25 bis 26) | 25 (25 bis 26) |
| (5,10) | 30 bis 36 | 47,5 | 45 (R = 190) | 43 (R = 5, 30 Kand.) | 45 / 43 | 40 (39 bis 40) | 40 (39 bis 41) |
| (10,4) | 100 | 118 | 113 (R = 138) | 113,5 (R = 4, 30 Kand.) | 112 / 113,5 | 113 (112 bis 115) | 113 (112 bis 114) |

### Mehr Schritte (alle 15 Fälle; Median, dahinter Läufe mit dem kleinsten bekannten Wert)

| Fall | kleinste (bekannte) | 200 000, ohne | 200 000, mit | 2 000 000, ohne | 2 000 000, mit |
|---|---|---|---|---|---|
| (2,6) | 6 | 6, 10/10 | 6, 10/10 | 6, 10/10 | 6, 10/10 |
| (2,10) | 6 | 7, 0/10 | 7, 2/10 | 6, 6/10 | 6, 10/10 |
| (2,15) | 7 | 7, 10/10 | 7, 10/10 | 7, 10/10 | 7, 10/10 |
| (2,20) | 8 | 8, 10/10 | 8, 10/10 | 8, 10/10 | 8, 10/10 |
| (3,4) | 9 | 9, 10/10 | 9, 10/10 | 9, 10/10 | 9, 10/10 |
| (3,6) | 12 | 12, 10/10 | 12, 10/10 | 12, 10/10 | 12, 10/10 |
| (3,7) | 12 | 13, 1/10 | 13, 1/10 | 12, 9/10 | 12, 9/10 |
| (3,10) | 14 | 15, 0/10 | 15, 0/10 | 15, 0/10 | 15, 0/10 |
| (3,13) | 15 | 16, 0/10 | 16, 0/10 | 16, 3/10 | 16, 3/10 |
| (3,20) | 15 | 18, 0/10 | 18, 0/10 | 18, 0/10 | 18, 0/10 |
| (4,5) | 16 | 16, 10/10 | 16, 10/10 | 16, 10/10 | 16, 10/10 |
| (4,10) | 21 bis 24 | 25 | 25 | 25 | 25 |
| (5,6) | 25 | 30,5, 0/10 | 31, 0/10 | 25, 9/10 | 25, 9/10 |
| (5,10) | 30 bis 36 | 40 | 40 | 39 | 39 |
| (10,4) | 100 | 113, 0/10 | 113, 0/10 | 109, 0/10 | 109, 0/10 |

**Die Falle (10,4):** Zwei orthogonale lateinische Quadrate liefern 100 Testfälle. Die Suche blieb in den 20 Messläufen (10 Zufalls-Seeds, beide
Annahmeregeln, je bis 2 000 000 Schritte) bei mindestens 108 Testfällen. Eine Lücke zwischen gefundenem Plan und Schranke sagt allein nicht, ob Verfahren
oder Schranke schwach sind; ohne die Konstruktion ließe sich das hier nicht unterscheiden. Gemessen sind nur diese Suchverfahren.

### Was findet ein Plan über Paare hinaus?

Modell: Der Fehler hängt an **einer** gleichverteilt gewählten Kombination von t Werten; dann ist finden dasselbe wie abdecken, und N gleichverteilte
Zufallstests decken im Erwartungswert 1 − (1 − v^−t)^N (eine Formel, keine Messung). Gemessen ist, wie weit die gebauten Felder darüber liegen:
je 10 Pläne nach IPOG und 10 Suchergebnisse (ohne Abkühlen, 2 000 000 Schritte) in 15 Fällen, also 300 Felder. **Bei Dreiern lag jedes der 300 Felder
über der Formel** (um 0,53 bis 14,99 Punkte), **bei Vierern ebenfalls** (um 0,01 bis 7,59 Punkte).

In der Tabelle stehen die Testzahlen als Spannen; **Anteile und Punkte sind Mittelwerte** über die 10 Pläne.

| Fall | IPOG: Tests | IPOG: Dreier, Mittel (Punkte über Formel) | Suche: Tests | Suche: Dreier, Mittel (Punkte über Formel) |
|---|---|---|---|---|
| (2,6) | 7 bis 8 | 76,8 % (+13,1) | 6 | 69,1 % (+14,0) |
| (2,10) | 9 bis 10 | 81,0 % (+9,9) | 6 bis 7 | 70,4 % (+13,0) |
| (2,15) | 10 bis 13 | 83,3 % (+7,2) | 7 | 72,0 % (+11,2) |
| (2,20) | 11 bis 13 | 85,6 % (+6,1) | 8 | 76,7 % (+11,0) |
| (3,4) | 9 bis 12 | 36,8 % (+5,2) | 9 | 33,3 % (+4,5) |
| (3,6) | 14 bis 17 | 50,6 % (+7,6) | 12 | 44,1 % (+7,7) |
| (3,7) | 15 bis 19 | 53,9 % (+7,4) | 12 bis 13 | 44,4 % (+7,7) |
| (3,10) | 18 bis 20 | 57,3 % (+6,7) | 15 | 50,6 % (+7,4) |
| (3,13) | 20 bis 24 | 61,8 % (+6,2) | 15 bis 16 | 51,8 % (+7,1) |
| (3,20) | 24 bis 27 | 66,4 % (+5,2) | 18 | 56,0 % (+6,7) |
| (4,5) | 16 bis 24 | 31,3 % (+3,7) | 16 | 25,0 % (+2,7) |
| (4,10) | 31 bis 35 | 44,2 % (+4,5) | 25 | 37,3 % (+4,8) |
| (5,6) | 31 bis 39 | 27,9 % (+2,7) | 25 bis 27 | 20,1 % (+1,8) |
| (5,10) | 45 bis 49 | 34,8 % (+3,2) | 38 bis 39 | 30,0 % (+3,2) |
| (10,4) | 116 bis 119 | 11,7 % (+0,6) | 108 bis 110 | 10,9 % (+0,6) |

In jeder Zeile sind die Suchfelder im Mittel kleiner als die Felder nach IPOG und decken im Mittel weniger Dreier ab. Das vergleicht **verschiedene
Testzahlen** und sagt nichts über die Bauart; im Einzelfall kann auch das kleinere Feld mehr decken. Ein Feld mit genau v² Tests deckt bewiesen genau den
Anteil v^(2−t) (bei (10,4) 10 % der Dreier).

### Welche Kombination war schuld?

Annahmen: genau ein fehlerhaftes Wertepaar; ein Test scheitert sicher und genau dann, wenn er es enthält; keine Nachtests. Kandidaten sind die Paare, die
in **jedem** gescheiterten und in keinem bestandenen Test vorkommen: Nur sie erzeugen als fehlerhaftes Paar genau dieses Ergebnis. Pläne nach IPOG, je 10 Zufalls-Seeds, jedes mögliche Paar einmal als Fehler; „zwei
Pläne“ = zwei solche Pläne mit verschiedenem Zufall hintereinander (etwa doppelte Testzahl). Je Spalte das Mittel über die 10 Seeds, die Kandidaten als
Median der Mediane.

| Fall | ein Plan: Tests | eindeutig | Kandidaten | zwei Pläne: Tests | eindeutig | Kandidaten |
|---|---|---|---|---|---|---|
| (2,10) | 9 bis 10 | 29,2 % | 2,5 | 18 bis 20 | 95,8 % | 1 |
| (3,4) | 9 bis 12 | 10,0 % | 6 | 18 bis 24 | 55,0 % | 1,5 |
| (3,10) | 18 bis 20 | 33,5 % | 2,5 | 35 bis 40 | 94,1 % | 1 |
| (3,20) | 24 bis 27 | 45,1 % | 2 | 48 bis 52 | 98,8 % | 1 |
| (4,10) | 31 bis 35 | 42,3 % | 2 | 63 bis 67 | 96,1 % | 1 |
| (5,6) | 31 bis 39 | 30,1 % | 5 | 67 bis 75 | 85,6 % | 1 |
| (10,4) | 116 bis 119 | 17,4 % | 5 | 231 bis 238 | 89,5 % | 1 |

Ein Plan nennt das fehlerhafte Paar in den sieben Fällen im Fallmittel bei 10,0 bis 45,1 % der möglichen Fehlerpaare eindeutig, zwei Pläne bei
55,0 bis 98,8 %. Das gilt nur unter den Annahmen oben; welche Tests bei einem Fehlerpaar scheitern, hängt am Plan. **Bewiesen:** In einem Feld mit genau v² Tests und k ≥ 3 ist **nie** eindeutig: Jedes Paar steht genau einmal darin, also scheitert
genau ein Test, und seine k(k−1)/2 Paare stehen sonst nirgends. Beim 9-Test-Feld für (3,4) sind es immer 6 Kandidaten.

### Zum Weiterlesen (Literatur, hier nicht gemessen)

- **Zufallstests ohne Nebenbedingungen:** Sind alle Parameterwerte unabhängig und gleichverteilt und hängt ein Fehler an einer Kombination der Stärke t,
  lösen N Zufallstests ihn mit mehr als 63 % Wahrscheinlichkeit aus, wenn N mindestens so groß ist wie ein vollständiger Testplan **derselben Stärke t**
  (Arcuri und Briand, IEEE Transactions on Software Engineering 38(5), 2012, Satz 2; Autorenfassung im Volltext gelesen). Für Dreier bei der Größe eines
  Paarplans gilt das nicht (Formel: 6 Zufallstests bei Ja/Nein-Werten decken 55 % der Dreier, 100 Testfälle bei 10 Werten 9,5 %). Mit Nebenbedingungen kann
  Zufall beliebig schlechter sein (dieselbe Arbeit).
- **Studien zu bekannten Fehlern** (etwa vom NIST): In mehreren Auswertungen bereits bekannter Fehler genügten oft ein oder zwei Bedingungen; die Anteile
  schwankten stark nach System. Das sind keine Erkennungsraten paarweiser Testpläne; Zahlen dazu werden hier nicht wiedergegeben.
- **Konfigurierbare C-Programme:** In einem Vergleich von 10 Auswahlverfahren an 135 bekannten Konfigurationsfehlern in 24 Systemen lag unter
  vereinfachenden Annahmen nach dem Effizienzmaß der Arbeit die Regel „alles an und alles aus“ vorn und die paarweise Auswahl auf Platz zwei; die
  t-weisen Verfahren fanden mehr Fehler. Die Rangfolge hing an den Annahmen (Medeiros u. a., ICSE 2016; teilweise gelesen). Die Grundmenge sind
  bekannte Fehler.
- **Locating und Detecting Arrays** garantieren das Eingrenzen ohne Nachtests, aber nur bei vorab begrenzter Zahl und Stärke der Fehler und sicherem
  Scheitern (Definitionen nach Colbourn und McClary, Vorabfassung). Bei 3 Parametern mit 3 Werten wird für höchstens einen Fehler ein kleinstes
  solches Feld mit 15 statt 9 Testfällen angegeben (Konishi u. a., https://arxiv.org/abs/1904.07480; teilweise gelesen).
- **Reihenfolgen:** Soll jede Reihenfolge je zweier Ereignisse vorkommen und enthält jeder Test jedes Ereignis genau einmal, reichen ohne
  Vorrangregeln 2 Testfälle (eine Reihenfolge und ihre Umkehrung); mit Vorrangregeln können mehr nötig sein (Chee, Colbourn, Horsley, Zhou, SIAM
  Journal on Discrete Mathematics 27, 2013; teilweise gelesen).
- **Kleinste Testzahlen:** Kokkala, Meagher, Naserasr, Nurmela, Östergård, Stevens, https://arxiv.org/abs/1901.03594 (Kurzfassung, Einleitung,
  Abschnitt 4 mit Tabelle 2 gelesen). Formel für zwei Werte nach Katona sowie Kleitman und Spencer, zitiert nach derselben Arbeit.

## Ehrliche Grenzen

- **Eigene schlichte Verfahren.** Gegen ACTS, PICT, die Tabusuchen und andere Verfahren der Literatur ist nicht verglichen. Aus diesen Messungen folgt
  nichts darüber, welche Verfahren allgemein gut sind.
- **Gleiche Rechenzeit** beruht auf Zeiten eines Rechners. Die Suche zieht ihre Zufallszahlen blockweise mit numpy, die gierigen Verfahren rechnen in
  reinem Python; das begünstigt die Suche. Mit anderer Implementierung verschiebt sich die Zahl der Neustarts. Bei (3,10) schrumpft der Vorsprung
  der Suche mit doppelt so vielen Neustarts auf null; bei (10,4) ist er schon bei gleicher Rechenzeit null, und mit doppelt so vielen Neustarts liegt
  ein gieriges Verfahren vorn.
- **Nicht abgestimmt:** Lauflänge und Starttemperatur der Suche (aus früheren Probeläufen auf anderen Fällen), der reine Abstieg und IPOG. Nur die
  Kandidatenzahl von AETG-artig wurde (auf getrennten Zufalls-Seeds) gewählt.
- **Kleine Größen:** höchstens 20 Parameter, gleich viele Werte, nur Paare. Gemischte Wertebereiche und höhere Stärken sind nicht gemessen.
- Werte mit dem Beleg „Literatur“ sind hier nicht nachgeprüft.
- **Kombinationen abzudecken ist kein Beleg für Fehlerfreiheit:** Das gilt nur unter dem jeweils genannten Fehlermodell; nicht modellierte Werte,
  Reihenfolgen, Zeitverhalten und ein Testorakel, das den Fehler nicht bemerkt, bleiben außen vor.

## Bewusst nicht umgesetzt

Verbote (siehe [Verbote: die Schranke steigt](https://github.com/sebastian-hanisch/testen-mit-verboten-demo)), gemischte Wertebereiche, Stärke 3 als
Ziel, Locating und Detecting Arrays, Reihenfolgetests, ein exaktes Verfahren in der App (die bekannten Zahlen stehen als Tabelle), weitere Suchverfahren
(Tabusuche).

## Verifikation

- **Kern in Einheiten** mit Mini-Instanzen von Hand: Paare zählen, die zwei Schritte nach IPOG, ein Kandidat nach AETG-Art, Delta und Annahmeregel der
  Suche, die ganze Suche gegen eine Nachrechnung mit Neuzählen, Schuld-Kandidaten, Konstruktionen.
- **Orakel** (`tests/test_oracle_felder.py`): Paarzählung gegen `itertools`; die Formel für 2 Werte (N = 4 bis 7) gegen eine vollständige Spaltensuche;
  die Unmöglichkeit von 10 Testfällen bei (3,5) durch vollständige Suche; LP über alle Tests mit HiGHS = v²; Zufallsformel gegen vollständige Aufzählung;
  kleine Fälle zusätzlich mit CP-SAT (nur in `requirements-dev.txt`).
- **Eigenschaften:** Umbenennen und Umsortieren ändert keine Abdeckung; eine Zeile mehr senkt keine; gleicher Zufalls-Seed, gleicher Plan (auch in
  einem zweiten Prozess); kein erzeugter Plan unter dem kleinsten bekannten Wert; ohne Abkühlen steigt die Zahl fehlender Paare nie.
- **Messreihen:** `python tools/pwt_make_tables.py --check` rechnet alle Einzelläufe nach IPOG und AETG-artig, je Fall mit Neustart-Vergleich eine
  IPOG-Neustartreihe, die Schuldfrage und eine Stichprobe der Suche ohne Abkühlen exakt nach (keine AETG-Neustartreihe und nicht die Wahl der
  Kandidatenzahl). Läufe mit Abkühlen werden nicht exakt verglichen (Plattform).

## Tests

`pytest tests/` (195 Tests, wenige Minuten): Einheiten, Orakel, Eigenschaften, Randfälle, Verdikte, Behauptungen dieser README, AppTest-Rauchtest
jedes Reglers und jedes Beispielszenarios, Layout, Footer, Laufzeit-Importe, Neuladen der Hilfsmodule.

## Dateistruktur

| Datei | Inhalt |
|---|---|
| `app.py` | Streamlit-App |
| `pwt_felder.py` | gemeinsamer Baustein: Wertepaare zählen, Anteil abgedeckter t-Kombinationen (auch gemischte Wertebereiche) |
| `pwt_ipog.py`, `pwt_aetg.py` | die zwei gierigen Verfahren |
| `pwt_suche.py` | Suche bei fester Testzahl, ohne und mit Abkühlen |
| `pwt_konstruktion.py` | Felder mit genau v² Tests |
| `pwt_bekannt.py` | kleinste bekannte Testzahlen mit Beleg |
| `pwt_schuld.py` | Kandidaten für das fehlerhafte Paar |
| `pwt_evaluation.py` | Läufe, Formeln, Verdikte |
| `pwt_texte.py` | App-Texte mit Zahlen aus den Messreihen |
| `pwt_charts.py`, `pwt_pdf.py`, `pwt_presets.py`, `pwt_constants.py`, `pwt_layout.py` | Abbildungen, PDF/CSV, Beispielszenarien, Konstanten, fester Kopf |
| `pwt_rng.py` | SplitMix64 |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update neu |
| `pwt_tabellen.json`, `tools/pwt_make_tables.py` | eingefrorene Messreihen und ihr Erzeuger (`--check`) |
| `tests/` | Tests; `readme_zeilen.py` baut die README-Tabellen aus den Daten |

## Lokal ausführen

Python 3.14 (CI: 3.12). <!-- lint-ok: dezimalpunkt -->

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
