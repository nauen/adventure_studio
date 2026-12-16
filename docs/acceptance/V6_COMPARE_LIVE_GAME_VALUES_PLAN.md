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

## Bestanden im normalen Studio und in ScummVM

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47799358143/artifacts/16051475527) erstellt die komplementären Varianten mit der
normalen Eingabe und einem zur Laufzeit gewählten Archivfach, speichert
sie und öffnet beide mobil erneut. Das neue und das ältere Formular
mit festem Vergleichswert exportieren ihre jeweiligen Projekte
gegenüber den vorherigen Laufzeitproben bytegleich.

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47798839755/artifacts/16050986484) spielt genau diesen neuen Export. Bei
Eingabe/Code 11/11 und 23/23 erscheint der passende Hinweis; bei
11/23 erscheint der andere. Auswahl 0 löst keinen der beiden Hinweise
aus, auch nicht bei Ungleichheit. Nach Neustart und Laden passt 23/23
weiterhin. Beide bisherigen Enden blieben erreichbar.
Spiel-ZIP: `0a342c40429e02520552ec92baedf03bc38093d849375012bbc54b974f627adc`.

Mehrere Zeilen und umgekehrt angeordnete Operanden sind im
Modell und Editor-Callback gezielt geprüft, nicht alle nativ
durchgespielt. Kein allgemeiner Ausdruckseditor oder vollständiger
ScummC-Abschluss.
