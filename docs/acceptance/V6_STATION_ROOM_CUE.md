# Station 7: Ein Warnsignal läuft neben der Bedienung weiter

Im vorhandenen Station-7-Projekt im normalen Editor unter **Native Interaktionsabläufe → Hintergrundabläufe** einen Ablauf namens „Warnsignal“ anlegen. „Ablauf“ spielt den Stationston, wartet drei Sekunden, stoppt den Ton, schaltet das Licht am Alarmfeld aus und verändert zur sichtbaren Abnahme die Deckenfarbe. „Beim Stoppen“ beendet den Ton und löscht das Alarmlicht, nicht die Abschlussfarbe. Beim Drücken des Alarmfelds ersetzt der Start des benannten Ablaufs nur den separaten Ton-Schritt; die bisherigen Rätselbedingungen und Figurenbewegungen bleiben. Beim Drücken des Statusfelds kommt der Stopp hinzu, ohne das Statusfeld zu ersetzen.

| Pfad | Beobachtbares Ergebnis |
| --- | --- |
| Speichern, Studio neu öffnen, exportieren | Name, Dauer, Aktionen und beide Verknüpfungen bleiben in derselben Projektdatei erhalten. Der Browser-Export bleibt unverändert. |
| Normal zu Ende laufen lassen | Alarmlicht und Sirene sind gleichzeitig nachweisbar. Der Ton und das Licht gehen aus; nur der natürliche Abschluss setzt die eigene Deckenfarbe. |
| Währenddessen quittieren | Das Statusfeld schaltet sichtbar, Licht und Ton enden vor Ablauf, die Abschlussfarbe erscheint auch nach der ursprünglichen Frist nicht. |
| Währenddessen Raum wechseln | Kontrollraum ist tatsächlich zu sehen. Nach der Rückkehr bleibt der Ton aus und kein verzögerter Abschluss erscheint. |
| Referenzspiel | Beide unveränderten Endpfade und der bestehende Kontrollspielstand bleiben mit denselben exportierten Spieldateien spielbar. |

Der [Chrome-Speicherstand](https://github.com/nauen/adventure_studio/actions/runs/47599876544/artifacts/15966577415) enthält die fünf Ablauf- und zwei Stopp-Schritte sowie die beiden exakten Verknüpfungen. Story, bestehende Zustandsbedingungen und alle übrigen Interaktionen sind unverändert. SHA-256 der gespeicherten Projektdatei: `ac17a16f43af3e1ea47b27da32cb8f26fd256b0a2027863744bd12a454639a69`. Die erste Browser-Aktion endete nach dem Speichern am Job-Zeitlimit. [Ein frischer Chrome-Lauf](https://github.com/nauen/adventure_studio/actions/runs/47604754437/artifacts/15969120502) öffnete dieselbe Datei, prüfte die Wartezeit und die Stopp-Verknüpfung und lud das native ZIP direkt aus dem Editor. ZIP SHA-256: `dd73d6f2ca2bebd09cae1cac5696e9c06842616d3fc19ad65e0067f9dc09139d`.

[Die native Gegenprobe](https://github.com/nauen/adventure_studio/actions/runs/47604754437/artifacts/15969300425) spielte exakt die beiden verlinkten Dateien aus dem Browser-ZIP; die Byte-Hashes stimmen mit dem Browserbericht überein. Der natürliche Abschluss schaltet das Licht aus und setzt die Deckenfarbe nach 3,05 s; danach endet auch die Sirene. Beim Stoppen liegt zwischen Mausklick und der sichtbaren Quittung am Statusfeld ein Figurenlauf (0,45 s); die Audioaufnahme zeigt das Ende der Sirene 0,09 s nach der Quittung. Die erste Prüfroutine wertete fälschlich den Mausklick als sofortige Ausführung. Das korrigierte, separate Gate begrenzt sowohl Klick bis Quittung als auch Licht und Ton ab der tatsächlichen Quittung. [Alle drei gezielten Spielpfade mit demselben Browser-ZIP](https://github.com/nauen/adventure_studio/actions/runs/47607317819/artifacts/15969389962) sind inzwischen belegt: natürlicher Abschluss, Quittung und Wechsel in den Kontrollraum nach 1,54 s mit sichtbarer Rückkehr nach 2,55 s. [Die vollständige Spielregression in unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47609809598/artifacts/15970987076) hat dasselbe unveränderte ZIP gespielt. Normaler Abschluss, Stopp über das Statusfeld und Raumwechsel sind grün. Beide ursprünglichen Endpfade erreichten denselben sichtbaren Zielzustand wie zuvor; der gespeicherte Kontrollspielstand blieb bytegleich.

Ein [separater nativer Test](https://github.com/nauen/adventure_studio/actions/runs/47575965706) lädt die in ScummVM gespeicherte aktive Routine in zwei frischen Prozessen aus derselben Datei: einmal läuft sie zu Ende, einmal lässt sie sich abbrechen. Die sichtbare Routinezustandsfolge wird wiederaufgenommen; eine bereits laufende PCM-Sirene startet beim Laden nicht erneut. Dieser Test verwendete einen früheren regulären Studio-Export aus einer gezielten Fixture, nicht den Export des Browsers.

Ein [zweiter gezielter ScummVM-Test](https://github.com/nauen/adventure_studio/actions/runs/47581592506/artifacts/15958308411) prüfte Wiederholungen. **Ziehen** am Alarmfeld startet die Routine in der Test-Fixture. Die getrennte Eingabe am Statusfeld bestätigte sichtbar einen zweiten Startversuch während des Warnsignals. Der erste Lauf endete trotzdem nach 3,09 s und ohne nachlaufenden Ton. Nach Abschluss startete dieselbe Routine erneut und endete nach 3,13 s, wieder ohne nachlaufenden Ton. Die ursprünglichen Bedingungen von **Drücken** bleiben unverändert.

Ein [dritter gezielter ScummVM-Test](https://github.com/nauen/adventure_studio/actions/runs/47589548166/artifacts/15961324914) prüfte die beiden Autor:innen-Bedingungen. Dieselbe Aktion am selben Statusfeld schaltete es ein, solange das Signal tatsächlich hörbar lief. Nach dem natürlichen Abschluss blieb das Statusfeld zunächst an. Erst die erneute Aktion schaltete genau dieses Feld aus. Der Lauf spielte bytegleich dasselbe verlinkte Testspiel wie die vorherige Messung, nicht den im ersten Absatz verlinkten Browser-Export für den Normal- und Statusfeld-Weg.

Der benannte lokale Aufruf verwendet [ScummCs `startScript0`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L1699-L1732), nicht die getrennte, flagbasierte Funktion `startScript`. `stopScript` betrifft hier nur die identifizierte lokale Routine; `isScriptRunning` prüft ihre tatsächliche Laufzeit, nicht einen nachgebauten Zustand in einer Story-Variablen.

Der Ausschnitt belegt keine beliebigen globalen oder rekursiven Scripts, keine Wiederaufnahme beliebiger Audiokanäle und keinen Filmszenen-Override. Die vollständige ScummC-v6-Pflichtabnahme bleibt offen.

## Nachweis: Beim Betreten eines Raums starten

Ein Warnlicht oder ein kurzer Ton beim Eintreten war zuvor nur über einen
gesonderten Klick oder jeden einzelnen Zugangsweg authorierbar. Der
vorhandene lokale Hintergrundablauf kann bereits parallel laufen und
sein eigenes Ende oder den Abbruch beim Verlassen behandeln. Der
[Generator](../../src/adventure_studio/scumm_bootstrap.py) erzeugt dafür
schon die Aufräumaktion im nativen Raum-Exit. Der Räumeintritt war dagegen
keine wählbare Auslösung für einen benannten Ablauf.

Im normalen Raum-/Ablaufeditor für einen neuen Ablauf des Technikgangs
einstellen, ob er **wie bisher durch eine Interaktion** oder **beim
Betreten des gewählten Raums** startet. Als Probe in Station 7 ein
eigenes leises Signal mit eindeutiger Lichtfarbe ohne neue Alarm-,
Reparatur- oder Inventarlogik verwenden. Wiederverwendbare Schritte und
der separate Stopp bleiben Teil desselben Ablaufs. Kein dupliziertes
Skript pro Tür, keine neue Runtime und keine manuelle Exportbearbeitung.

1. Speichern und neu öffnen. Der reguläre Editor zeigt Auslösung, Raum
   und unveränderte Schritte. Die neue Auslösung fehlt in Altdateien
   und ändert keinen bestehenden Interaktionsablauf.
2. Von der Kontrolle aus hineingehen, ohne ein Objekt zu benutzen.
   In unverändertem ScummVM werden Audio und Licht aktiv; ein anderer
   verbundener Eintritt vom Reaktor löst denselben Ablauf genau einmal
   aus. Ein bloßer Blick auf die Tür startet ihn nicht.
3. Vor dem natürlichen Ende herausgehen: Ton und Licht gehen aus,
   kein später Abschluss bleibt aktiv. Bei erneutem Eintritt
   beginnt der vorgesehene Ablauf frisch. Die Variante „nur beim
   ersten Betreten“ erst dann anbieten und zählen, wenn sie einen
   nativen Spielstand korrekt überlebt.
4. Normale Bedienung während des Ablaufs, beide ursprünglichen Enden
   und der Kontrollspielstand bleiben erhalten. Den Browser-Export
   und die im Spiel verwendeten Ressourcendateien per SHA-256 koppeln.
   Laden eines bereits gespeicherten Zustands nicht mit einer
   regulären Türpassage gleichsetzen; nur gemessenes Verhalten zählen.

[ScummVM verlässt den alten Raum über EXCD, bevor es dessen lokale Skripte und Ressourcen beendet](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/room.cpp#L75-L82).
[ENCD läuft nach dem Einblenden der gleich wieder verwendbaren Figuren, aber vor der letzten v6-Ego-Positionskorrektur](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/room.cpp#L195-L228);
die erste Abnahme vermeidet daher explizite Ego-Positionsmessungen.
[ScummC übersetzt den direkten Aufruf einer lokalen Routine zu startScript0](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L1699-L1725).
Die Wartezeit gehört in die lokale Routine und nicht in den Einstieg.
Die [gezielte RED-Probe](../../tests/test_native_room_entry_cue.py)
reproduzierte die frühere Feldablehnung beim Speichern; sie definiert
auch den unveränderten Exit und die Abwesenheit des Aufrufs in anderen
Räumen. Erst nach echter Spielprobe zählt das als Autorennachweis.

Die Funktion speichert „Beim Betreten“ im normalen Formular beim Namen
des Ablaufs. Altdateien behalten „Durch eine Interaktion“ und ihre
bisherige Darstellung. Der Generator plant den benannten Ablauf nach
dem bestehenden Room-Setup einmal ein; Wartezeiten bleiben außerhalb
des Einstiegsskripts und der bisherige Exit-Abbruch unverändert.
Speichern, Wiederöffnen und Browser-Export werden separat vom
Laufzeitpfad mit den zwei bestehenden Türen geprüft.

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47765248113/artifacts/16035034325) führt den Autor über den normalen Raumablauf:
eigenen Ton importieren, „Beim Betreten“ wählen, Licht, Ton und
Aufräumaktionen speichern, erneut öffnen und verlinken. Der Export
enthält den gespeicherten neuen Ablauf und Ton. Story, alte
Interaktionen einschließlich Alarm und übrige Räume bleiben unverändert.

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47766481907/artifacts/16036283465) spielt dieselben verlinkten Dateien.
Ansehen allein bleibt in der Kontrolle. Betreten startet Licht und Ton
über den Übergang von der Kontrolle und über den Rückweg vom Reaktor.
Der erste Besuch wird nach 1,13 s abgebrochen; spätestens
0,11 s nach dem sichtbaren Raumwechsel ist der Ton aus, ohne
nachlaufenden Abschluss. Die späteren Besuche enden regulär nach
3,21 bzw. 3,19 s. Beide bisherigen Endläufe und der
unveränderte native Kontrollspielstand bestanden.

## Eine Meldung nur beim ersten Betreten zeigen

Im normalen Raumeditor einen Hintergrundablauf **Beim Betreten** anlegen.
Als Startbedingung einen Spielwert „Service besucht“ gleich 0 wählen.
Im Ablauf zuerst den Spielwert um 1 erhöhen, dann die Begrüßung zeigen.
Dafür ist kein eigener Auslöser nötig.

[Browser-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/48921202105/artifacts/16593866128):
am Desktop angelegt und gespeichert, bei 430 px wieder geöffnet; beide
Exporte sind bytegleich. [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48921817237/artifacts/16593387852)
verwendet exakt diese Dateien: Die Meldung erscheint beim ersten Betreten
und nach Laden eines **vorher** erstellten Spielstands mit anschließendem
Betreten. Sie bleibt beim Wiederbetreten und nach Laden eines **danach**
erstellten Spielstands mit anschließendem Wiederbetreten aus. Beide
Station-7-Enden und der Kontrollspielstand bleiben erhalten.

Das Laden selbst ist damit nicht als eigener Auslöser belegt.
