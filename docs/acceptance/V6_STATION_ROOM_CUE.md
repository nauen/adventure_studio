# Station 7: Ein Warnsignal läuft neben der Bedienung weiter

Im vorhandenen Station-7-Projekt im normalen Editor unter **Native Interaktionsabläufe → Hintergrundabläufe** einen Ablauf namens „Warnsignal“ anlegen. „Ablauf“ spielt den Stationston, wartet drei Sekunden, stoppt den Ton, schaltet das Licht am Alarmfeld aus und verändert zur sichtbaren Abnahme die Deckenfarbe. „Beim Stoppen“ beendet den Ton und löscht das Alarmlicht, nicht die Abschlussfarbe. Beim Drücken des Alarmfelds ersetzt der Start des benannten Ablaufs nur den separaten Ton-Schritt; die bisherigen Rätselbedingungen und Figurenbewegungen bleiben. Beim Drücken des Statusfelds kommt der Stopp hinzu, ohne das Statusfeld zu ersetzen.

| Pfad | Beobachtbares Ergebnis |
| --- | --- |
| Speichern, Studio neu öffnen, exportieren | Name, Dauer, Aktionen und beide Verknüpfungen bleiben in derselben Projektdatei erhalten. Der Browser-Export bleibt unverändert. |
| Normal zu Ende laufen lassen | Alarmlicht und Sirene sind gleichzeitig nachweisbar. Der Ton und das Licht gehen aus; nur der natürliche Abschluss setzt die eigene Deckenfarbe. |
| Währenddessen quittieren | Das Statusfeld schaltet sichtbar, Licht und Ton enden vor Ablauf, die Abschlussfarbe erscheint auch nach der ursprünglichen Frist nicht. |
| Währenddessen Raum wechseln | Kontrollraum ist tatsächlich zu sehen. Nach der Rückkehr bleibt der Ton aus und kein verzögerter Abschluss erscheint. |
| Referenzspiel | Beide unveränderten Endpfade und der bestehende Kontrollspielstand bleiben mit denselben exportierten Spieldateien spielbar. |

Ein [separater nativer Test](https://github.com/nauen/adventure_studio/actions/runs/47575965706) lädt die in ScummVM gespeicherte aktive Routine in zwei frischen Prozessen aus derselben Datei: einmal läuft sie zu Ende, einmal lässt sie sich abbrechen. Die sichtbare Routinezustandsfolge wird wiederaufgenommen; eine bereits laufende PCM-Sirene startet beim Laden nicht erneut. Dieser Test verwendete einen früheren regulären Studio-Export aus einer gezielten Fixture, nicht den Export des Browsers.

Der wiederholte Start ist eine eigene Prüfung. In der Test-Fixture startet zusätzlich **Ziehen** am Alarmfeld dieselbe Routine, ohne die einmalige Bedingung von **Drücken** zu ändern. Während des laufenden Signals einen zweiten Start auslösen und sicherstellen, dass der Abschluss weiterhin zum ersten Termin eintritt. Nach Abschluss ein drittes Mal starten und auf Rückkehr zur Ausgangsfarbe, erneut hörbaren Ton und eine neue Abschlussfarbe achten. Erst native Beobachtungen zählen für diesen Pfad.

Der Ausschnitt belegt keine beliebigen globalen oder rekursiven Scripts, keine Wiederaufnahme beliebiger Audiokanäle und keinen Filmszenen-Override. Die vollständige ScummC-v6-Pflichtabnahme bleibt offen.
