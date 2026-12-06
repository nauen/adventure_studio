# Station 7: Ein Warnsignal läuft neben der Bedienung weiter

Im vorhandenen Station-7-Projekt im normalen Editor unter **Native Interaktionsabläufe → Hintergrundabläufe** einen Ablauf namens „Warnsignal“ anlegen. „Ablauf“ spielt den Stationston, wartet drei Sekunden, stoppt den Ton, schaltet das Licht am Alarmfeld aus und verändert zur sichtbaren Abnahme die Deckenfarbe. „Beim Stoppen“ beendet den Ton und löscht das Alarmlicht, nicht die Abschlussfarbe. Beim Drücken des Alarmfelds ersetzt der Start des benannten Ablaufs nur den separaten Ton-Schritt; die bisherigen Rätselbedingungen und Figurenbewegungen bleiben. Beim Drücken des Statusfelds kommt der Stopp hinzu, ohne das Statusfeld zu ersetzen.

| Pfad | Beobachtbares Ergebnis |
| --- | --- |
| Speichern, Studio neu öffnen, exportieren | Name, Dauer, Aktionen und beide Verknüpfungen bleiben in derselben Projektdatei erhalten. Der Browser-Export bleibt unverändert. |
| Normal zu Ende laufen lassen | Alarmlicht und Sirene sind gleichzeitig nachweisbar. Der Ton und das Licht gehen aus; nur der natürliche Abschluss setzt die eigene Deckenfarbe. |
| Währenddessen quittieren | Das Statusfeld schaltet sichtbar, Licht und Ton enden vor Ablauf, die Abschlussfarbe erscheint auch nach der ursprünglichen Frist nicht. |
| Währenddessen Raum wechseln | Kontrollraum ist tatsächlich zu sehen. Nach der Rückkehr bleibt der Ton aus und kein verzögerter Abschluss erscheint. |
| Referenzspiel | Beide unveränderten Endpfade und der bestehende Kontrollspielstand bleiben mit denselben exportierten Spieldateien spielbar. |

Der [Chrome-Speicherstand](https://github.com/nauen/adventure_studio/actions/runs/47599876544/artifacts/15966577415) enthält die fünf Ablauf- und zwei Stopp-Schritte sowie die beiden exakten Verknüpfungen. Story, bestehende Zustandsbedingungen und alle übrigen Interaktionen sind unverändert. SHA-256 der gespeicherten Projektdatei: `ac17a16f43af3e1ea47b27da32cb8f26fd256b0a2027863744bd12a454639a69`. Die erste Browser-Aktion endete nach dem Speichern am Job-Zeitlimit. Erneutes Öffnen, Export und Spielabnahme verwenden unverändert genau diese Datei und werden getrennt geprüft.

Ein [separater nativer Test](https://github.com/nauen/adventure_studio/actions/runs/47575965706) lädt die in ScummVM gespeicherte aktive Routine in zwei frischen Prozessen aus derselben Datei: einmal läuft sie zu Ende, einmal lässt sie sich abbrechen. Die sichtbare Routinezustandsfolge wird wiederaufgenommen; eine bereits laufende PCM-Sirene startet beim Laden nicht erneut. Dieser Test verwendete einen früheren regulären Studio-Export aus einer gezielten Fixture, nicht den Export des Browsers.

Ein [zweiter gezielter ScummVM-Test](https://github.com/nauen/adventure_studio/actions/runs/47581592506/artifacts/15958308411) prüfte Wiederholungen. **Ziehen** am Alarmfeld startet die Routine in der Test-Fixture. Die getrennte Eingabe am Statusfeld bestätigte sichtbar einen zweiten Startversuch während des Warnsignals. Der erste Lauf endete trotzdem nach 3,09 s und ohne nachlaufenden Ton. Nach Abschluss startete dieselbe Routine erneut und endete nach 3,13 s, wieder ohne nachlaufenden Ton. Die ursprünglichen Bedingungen von **Drücken** bleiben unverändert.

Ein [dritter gezielter ScummVM-Test](https://github.com/nauen/adventure_studio/actions/runs/47589548166/artifacts/15961324914) prüfte die beiden Autor:innen-Bedingungen. Dieselbe Aktion am selben Statusfeld schaltete es ein, solange das Signal tatsächlich hörbar lief. Nach dem natürlichen Abschluss blieb das Statusfeld zunächst an. Erst die erneute Aktion schaltete genau dieses Feld aus. Der Lauf spielte bytegleich dasselbe verlinkte Testspiel wie die vorherige Messung, nicht den noch separat zu prüfenden Browser-Export.

Der benannte lokale Aufruf verwendet [ScummCs `startScript0`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L1699-L1732), nicht die getrennte, flagbasierte Funktion `startScript`. `stopScript` betrifft hier nur die identifizierte lokale Routine; `isScriptRunning` prüft ihre tatsächliche Laufzeit, nicht einen nachgebauten Zustand in einer Story-Variablen.

Der Ausschnitt belegt keine beliebigen globalen oder rekursiven Scripts, keine Wiederaufnahme beliebiger Audiokanäle und keinen Filmszenen-Override. Die vollständige ScummC-v6-Pflichtabnahme bleibt offen.
