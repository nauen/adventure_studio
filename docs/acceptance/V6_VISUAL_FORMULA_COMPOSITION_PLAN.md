# Wiederverwendbare Berechnung aus mehreren Eingaben zusammenstellen

**2-V6, Teilnachweis.** Der normale Definitionseditor kann mehrere Eingaben,
Konstanten und gruppierte Rechenarten zu einer gespeicherten Formel verbinden.
Die Eingaben werden wie bisher beim Aufruf belegt. Keine JSON- oder
Skriptnacharbeit.

- Im vorhandenen Bereich für Spielwerte bleiben vorhandene kurze Formeln
  schnell bearbeitbar. Die Eingaben nach Namen anlegen und als Operanden
  auswählen; außer der nativen Grenze von 16 Eingaben keine feste Zweiergrenze.
  Namen/Reihenfolge genutzter Eingaben weiterhin mit dem Aufrufvertrag prüfen.
- Ausdrücke im selben Werkzeug schrittweise aus Zahlen, Eingaben und
  Rechenarten zusammensetzen. Die vollständige Vorschau und klar erkennbare
  Teilrechnungen sollen Klammerung sichtbar machen. Kein Freitext-Compiler und
  keine zweite Projektstruktur. Bereits gespeicherte Ausdrücke beim Öffnen nicht
  vereinfachen oder verwerfen.
- Bei einer Division durch eine Eingabe ein ausdrücklich gewähltes
  Ersatzergebnis angeben. Der existierende Compilerpfad muss weiterhin
  zuerst auf null prüfen; ein fester Nullteiler bleibt ungültig.
- Bestehenden normalen Aufruf, das Projektformat und das native
  Rückgabeverhalten unverändert wiederverwenden. Der Aufruf wartet nicht
  und liefert das Ergebnis sofort in den gewählten Spielwert.

## Abgrenzung und Nachweis

`tests/test_v6_multi_input_calculation.py` schützt den Modell- und
Aufrufvertrag. Der getrennte Browsertest
`tests/check_v6_named_calculation_editor.py` prüft den Definitionszugang.
Das Modell-Fixture ist keine UI-Abnahme.

Für die Abnahme „Kalibrierung pro Einheit“ in der normalen Oberfläche
anlegen: `(Gesamtwert / Anzahl) + 1`, Ersatzergebnis `17`. Dieselbe Formel
zweimal verwenden: `80 / 2 + 1` muss `41`, `8 / 0` muss `17` liefern.
Desktop und Handy (430 px) frisch öffnen, dieselben Operanden und das
Ersatzergebnis prüfen, bytegleich exportieren und genau dieses Paket in
unverändertem ScummVM prüfen. Der existierende Station-7-Zeuge liest dieselben
beiden Ergebniswerte beim Statuspult und prüft beide Enden sowie den
Kontrollspielstand. Eine gespeicherte Ein-Eingaben-Formel bleibt editierbar;
ein dynamischer Teiler ohne Ersatzergebnis darf nicht still gespeichert werden.

Keine Produktdatei des parallel geprüften Laufzonenpakets ändern. Dieses
Paket betrifft den eigenständigen Formel-Editor und seine Tests, nicht
Ablauf-Startbedingungen, Laufboxen oder Zonenkontrollen.

## Nachweis im normalen Studio

„Kalibrierung pro Einheit“ wurde im Chrome-Studio aus den Eingaben
„Gesamtwert“ und „Anzahl“ aufgebaut. Ohne ausdrücklich ausgewählten
Ersatzwert blieb die Division ungespeichert und der Entwurf erhalten.
Mit Ersatzwert 17 blieb die Formel beim frischen Öffnen am Desktop
und bei 430 px vollständig erhalten. Zwei normale Aufrufe verwenden
(80, 2) und (8, 0). [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49194858602/artifacts/16710830240)
bestätigte 41 und 17, beide Station-7-Enden und den Kontrollspielstand.

[Erneuter Desktop-/Handy-Export auf aktuellem Stand](https://github.com/nauen/adventure_studio/actions/runs/49196990483/artifacts/16710652273) ist
bytegleich mit dem eben genannten Spielnachweis (SHA-256
`fc258af9bcca2325acd7a31211425228b7bbbcc44170108e565b82da1ff66a87`).
Mehr als zwei Eingaben in einem konkreten Browser-/Spieltest und Aufrufe
aus weiteren Ablaufarten sind separat nachzuweisen. Wartende Abläufe
bleiben von sofortigen Rechenergebnissen getrennt.
