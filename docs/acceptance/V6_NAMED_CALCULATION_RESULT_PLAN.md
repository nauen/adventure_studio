# Eine wiederverwendbare Berechnung aufrufen und ihr Ergebnis nutzen

**2-V6, Vorbereitung. Pinned ScummC und unverändertes ScummVM sind
geprüft; der reguläre Autorenweg ist noch nicht umgesetzt.**

In einem Rätsel wird dieselbe Berechnung mit unterschiedlichen Eingaben
gebraucht, zum Beispiel für das Kalibrieren mehrerer Stationsfelder.
Der Autor benennt sie einmal; der aufrufende Schritt wählt die Eingaben
und den vorhandenen Spielwert, in dem das Ergebnis ankommt. Kein
globaler Hilfswert als Parameterübergabe und kein Expertenmodus.

## Nachgewiesene Grenze

[ScummC startet eigene Aufrufe mit startScript0](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L1693-L1734)
und [liest VAR_RETURN beim Aufruf als Ausdruck unmittelbar danach](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_code.c#L407-L412).
Ein Aufruf mit Wartepause liefert zu diesem Zeitpunkt nicht das spätere
Ergebnis. Der [Stock-ScummVM-Kontrolllauf](https://github.com/nauen/adventure_studio/actions/runs/49158454242/artifacts/16694488623)
zeigt zwei unmittelbare Ergebnisse, 41 und 17. Der wartende Aufruf liest
zunächst noch 17. Erst nach Ablauf der Pause ist der native Ergebnisslot
99; der bereits im Aufrufer gespeicherte Wert bleibt 17.

In einer kleinen [Kontrollausgabe ohne explizite Referenz auf den Slot](https://github.com/nauen/adventure_studio/actions/runs/49158184339/artifacts/16695200459)
weist das verlinkte Paket nur 140 Variablen aus, ScummVM lehnt den
impliziten Zugriff auf Adresse 254 ab. Im bestandenen Paket dimensioniert
die explizite symbolische Verwendung die Tabelle auf 255. Den bereits
vorhandenen Produktweg in `scumm_room_membership.py` als Vorbild nutzen;
keine Änderung am Compiler, keine Indexpolsterung und kein unsichtbares
Warten. Die Quelldiagnose ist nicht der Produktnachweis.

## Kleinste vollständige Lösung

- Im vorhandenen Bereich für Spielwerte eine benannte, sofortige
  Berechnung erstellen und sie im vorhandenen Rechenschritt auswählen.
  Bestehende Namen und numerische Operanden wiederverwenden. Der Aufrufer
  liefert die Werte pro Aufruf; dieselbe Berechnung kann an mehreren
  Stellen unterschiedliche Ergebnisse produzieren.
- Den Rückgabewert sofort in das ausgewählte Ziel kopieren. Nur
  Berechnungsschritte anbieten, die in diesem Aufruf vollständig
  ausgeführt werden, und jeden zulässigen Weg mit einem Ergebnis
  abschließen. Mehrschrittige wartende Abläufe heißen weiterhin
  Hintergrundabläufe und melden ihr Ergebnis bewusst später über
  vorhandene Spielwerte bzw. reguläre Übergabe. Sie werden nicht als
  direkte Berechnung angeboten. Abhängigkeiten oder verschachtelte
  Aufrufe erst dann freigeben, wenn für alle Pfade dieselbe Garantie gilt.
- Nur tatsächlich benutzten nativen Ergebnisslot symbolisch reservieren.
  Die vorhandenen 16 lokalen Script-Slots sind die native Grenze für
  Eingaben und lokale Werte. Keine kleinere Formulargrenze. Bestehende
  Projekte ohne Berechnung sollen dieselben Exportdateien erzeugen.
- Speichern/Wiederöffnen, Umbenennen und Entfernen mit verständlichem
  Hinweis bei echten Verweisen. Keine zweite allgemeine Skriptoberfläche.

## Abnahme vor Integration

Dieselbe benannte Berechnung mit zwei verschiedenen Eingaben im normalen
Station-7-Editor aufrufen und die Ergebnisse unmittelbar in zwei
vorhandene Spielwerte schreiben. Zwei sichtbare Bedingungen werten die
Werte getrennt aus; ein weiterer Aufruf zeigt, dass er nicht irrtümlich
den letzten Wert übernimmt. Nicht berechenbare Eingaben und Verweise
werden nachvollziehbar behandelt. Dieselbe Projektdatei bei 430 px
wieder öffnen, Exportbytes vergleichen, unverändert in ScummVM starten
und Kontrollspielstand sowie beide bisherigen Enden erhalten. Die
Quelldiagnose hier ersetzt keine Abnahme im regulären Studio.

## Zwischenstand der Implementierung

Der [Lauf mit vom Studio-Modul erzeugtem nativen Ausdruck](https://github.com/nauen/adventure_studio/actions/runs/49164878491/artifacts/16697418371)
prüft im unveränderten ScummVM erneut die Werte 41 und 17. Er benutzt ein
kleines Quellenprojekt, nicht den regulären Autoreneditor. Die normale
Projektdatei speichert benannte Formeln und Interaktionsaufrufe getrennt;
der Compiler exportiert nur in Interaktionen verwendete Formeln.
Der sichtbare Editor und sein vollständiger Nachweis bleiben offen.

Der sichtbare erste Autorenweg bietet für die Stations-Kalibrierung eine
benannte Eingabe, die gewählte Rechenart mit einer festen Zahl und einen
optionalen Korrekturwert. Eine Aktion übernimmt eine Zahl oder einen
vorhandenen Spielwert und speichert das Ergebnis. Mehrteilige Formeln
und mehrere Eingaben sind auf Modell-/Compilerebene vorhanden, aber
noch kein freigegebener Autorenweg. Beim Öffnen einer komplexeren
Definition darf der Editor sie nicht vereinfachen oder überschreiben.
