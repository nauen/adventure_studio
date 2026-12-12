# Laufende Wartungsprüfung aus einem Zwischenstand fortsetzen

**Im regulären Studio und in ScummVM geprüft (Teilnachweis für 2-V6).** Autorinnen und Autoren können
im normalen Studio einer spielweiten Routine temporäre Rechenwerte
geben und das Spiel einen Zwischenstand sichern lassen. Die Kombination
soll eine im Hintergrund wartende Instanz mit ihren eigenen Werten
fortsetzen, nicht jede Routine am Anfang neu starten. Der vorhandene
Ablauf- und Zwischenstandseditor genügt für den Test.

Im [ScummVM-Quellstand][local] stehen die lokalen Werte im nativen
Spielstand pro Skriptinstanz. Diese Quelle ist eine Erwartung, kein
Nachweis für den tatsächlichen Studio-Export. Keine Studio-eigene
Speicherlogik hinzufügen, solange die Kombination nativ funktioniert.

## Nachweis im regulären Studio

[Browser und unverändertes ScummVM][beleg], Actions 49027241806,
Job 150802558552 am Stand `ab57ad1`. Im normalen Editor der Station 7
den fehlenden Übernahmeschritt ergänzt. Desktop und frisch geöffnete
430-px-Sitzung speichern dasselbe Projekt und exportieren bytegleich
(SHA-256 `a5edfa73e337b225492f9942a21daae15d197ebaad8a41c73c60d7308852ba37`).

In Station 7 war die eigentliche Wartungsprüfung bereits gestartet und
wartete, als der Spiel-Zwischenstand 9 gesichert wurde. Der gemessene Wert
war 0, am Ende 42. Nach Laden war er wieder 0 und erreichte ohne erneuten
Start wieder 42. Beide Prüfungen verlangten weiterhin genau einen Start.
Der neue Zwischenstand blieb bytegleich, ebenso der Referenzspielstand;
beide bisherigen Station-7-Enden waren erreichbar.

Das belegt genau diese spielweite Instanz und ihren eigenen gespeicherten
Wert. Parallele Instanzen, andere Ladewege und sämtliche lokalen
Skripttypen sind damit nicht automatisch abgedeckt.

[beleg]: https://github.com/nauen/adventure_studio/actions/runs/49027241806/artifacts/16640066707
[local]: https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/saveload.cpp#L1374-L1391
