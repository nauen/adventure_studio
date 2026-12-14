# Wiederverwendbare Berechnung aus mehreren Eingaben zusammenstellen

**2-V6, Vorbereitung, keine Produktabnahme.** Das Studio kann bereits eine
benannte Berechnung anwenden und die Eingaben beim Aufruf belegen. Sein normaler
Definitionseditor lässt derzeit aber nur eine Eingabe zu. Eine vom nativen
Modell unterstützte Formel wie „Gesamtwert geteilt durch Anzahl plus eins“ kann
man dort weder anlegen noch bearbeiten. Dafür soll keine JSON- oder
Skriptnacharbeit nötig sein.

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
