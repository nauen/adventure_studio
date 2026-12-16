# Station 7: Ein Objekt verrät beim Ansehen einen Hinweis

Im **normalen Interaktionseditor** ist „LookAt“ als Auslöser einer
Aktion wählbar. Auf dem Statusfeld legt die Autorin eine Raummeldung an
und koppelt sie an eine Spielvariable. Ohne passende Variante bleibt
die bisherige Objektbeschreibung erhalten. Auf Wunsch kann eine
unbedingte Aktion die bisherige Beschreibung ersetzen.

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47680713895/artifacts/16000668730) prüft Anlegen, Speichern,
Wiederöffnen und den normalen Spiel-Export.
[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47681255475/artifacts/16001610620) verwendet exakt dieselben
Spieldateien: Erst erscheint „Quittiert den Alarm am lokalen Kontrollpult.“;
nach dem Ziehen am selben Statusfeld erscheint beim Ansehen „CODE 739“.
Beide bisherigen Spielenden und der Kontrollspielstand bleiben erhalten.

Das belegt die normale Objekt-Verb-Auslösung und genau diesen
Studio-Autorenablauf. Eigenständige Objekt-Skriptaufrufe mit frei
wählbaren Parametern sind dadurch nicht vollständig abgedeckt.
