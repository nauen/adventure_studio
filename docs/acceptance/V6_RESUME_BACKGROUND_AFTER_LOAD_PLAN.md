# Laufende Wartungsprüfung aus einem Zwischenstand fortsetzen

**Prüfung offen, Teilnachweis für 2-V6.** Autorinnen und Autoren können
im normalen Studio einer spielweiten Routine temporäre Rechenwerte
geben und das Spiel einen Zwischenstand sichern lassen. Die Kombination
soll eine im Hintergrund wartende Instanz mit ihren eigenen Werten
fortsetzen, nicht jede Routine am Anfang neu starten. Der vorhandene
Ablauf- und Zwischenstandseditor genügt für den Test.

Im [ScummVM-Quellstand][local] stehen die lokalen Werte im nativen
Spielstand pro Skriptinstanz. Diese Quelle ist eine Erwartung, kein
Nachweis für den tatsächlichen Studio-Export. Keine Studio-eigene
Speicherlogik hinzufügen, solange die Kombination nativ funktioniert.

## Abnahme vor der Integration

1. Im normalen Hintergrundablauf von Station 7 das lokale
   Messergebnis nach dem Wartepunkt in einen Spielwert übernehmen.
   Die Originaldatei enthält noch keinen Übernahmeschritt. In einer
   frischen Sitzung bei 430 px wieder öffnen und bytegleich exportieren.
2. In unverändertem ScummVM die Wartungsprüfung starten, genau einen
   Start und noch kein Ergebnis beobachten und während des Wartens einen
   spielgesteuerten Zwischenstand sichern. Erst nach Ende erscheint 42.
3. Diesen Zwischenstand laden. Der Spielwert ist wieder 0. Ohne einen
   neuen Aufruf wird erneut 42 erreicht. Die Prüfinteraktion verlangt
   jeweils genau einen Start. Ein Neustart des Skripts oder ein Verlust
   seines lokalen Werts lässt den Test scheitern.
4. Den Spielstand nicht überschreiben. Beide bisherigen Enden und
   den Referenz-Kontrollspielstand mit demselben Paket prüfen.

[local]: https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/saveload.cpp#L1374-L1391
