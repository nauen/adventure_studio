# Professor: einen eingegebenen Zahlencode mit dem aktuellen Code vergleichen

## Autorenaufgabe

Ein Archivschloss reagiert auf die Übereinstimmung zweier laufender
Spielwerte. Das Spiel hat den Code beispielsweise aus dem gewählten
Archivfach übernommen. Eine Eingabe wird in einem eigenen Spielwert
gehalten. Der Autor wählt unter den vorhandenen Interaktionsbedingungen
links und rechts einen Spielwert, statt für jede mögliche Zahl eine
eigene Variante anzulegen. Normale Vergleiche mit festen Zahlen bleiben
im selben Bereich. Keine freien Ausdrücke oder neuer Expertenbereich.

## Abnahme vor Integration

- Im vorhandenen Professor-Projekt dieselbe Objektinteraktion in zwei
  Varianten bearbeiten: „Eingabe stimmt mit Archivcode überein“ und
  „Eingabe stimmt nicht überein“. Das UI erklärt, welche Spielwerte
  verglichen werden. Speichern und mobil wieder öffnen; beide Seiten
  und der Operator bleiben erhalten.
- Der Browser-Export läuft in unverändertem ScummVM: Eingabe 11 und
  Code 11 öffnet, Eingabe 11 und Code 23 bleibt zu, Eingabe 23 und
  Code 23 öffnet wieder. Der geänderte Code allein löst keine
  Objektaktion aus. Beide bisherigen Enden bleiben spielbar.
- Wird auf eine gewählte Listenposition zugegriffen, sind ungültige
  Positionen weder gleich noch ungleich; kein nativer Arrayzugriff.
  Eine ausdrücklich konfigurierte Standardvariante bleibt erreichbar.
  Ein vor dem Zugriff ausgeführter Grenzcheck verzweigt tatsächlich;
  `&&` allein wertet in ScummC beide Operanden aus.
- Die beiden gegensätzlichen Vergleiche desselben Wertepaares dürfen
  nebeneinander stehen. Ein nachweislich oder möglicherweise
  überlappender dritter Guard darf nicht unbemerkt den anderen
  ablösen. Nur die tatsächlich benötigten Konstellationen beweisen;
  keinen allgemeinen Auswertungs- oder Beweis-Interpreter einführen.
- Altprojekte speichern feste rechte Zahlen weiterhin unverändert.
  Neue Vergleiche speichern die Referenz, nicht den zufälligen
  aktuellen Wert oder ihre sichtbare Bezeichnung.

Vorgesehen, noch nicht umgesetzt oder abgenommen.
