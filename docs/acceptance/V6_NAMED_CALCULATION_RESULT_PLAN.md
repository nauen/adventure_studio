# Eine wiederverwendbare Berechnung aufrufen und ihr Ergebnis nutzen

**2-V6, Teilnachweis:** Dieser erste Nachweis verwendet eine Eingabe.
Der [Nachweis für mehrere Eingaben und gruppierte Rechenarten](V6_VISUAL_FORMULA_COMPOSITION_PLAN.md#nachweis-im-normalen-studio)
ergänzt ihn.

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
  Eingaben und lokale Werte. Das bleibt das Ziel auch für den Definitionseditor. Bestehende
  Projekte ohne Berechnung sollen dieselben Exportdateien erzeugen.
- Speichern/Wiederöffnen, Umbenennen und Entfernen mit verständlichem
  Hinweis bei echten Verweisen. Keine zweite allgemeine Skriptoberfläche.

## Nachweis im regulären Studio

Im Station-7-Editor wurde die Berechnung „Wartungswert“ angelegt:
Messwert mal zwei, danach eins addieren. Zwei gewöhnliche Aktionen am
Statusfeld verwenden dieselbe Formel mit 20 und 8; eine nachfolgende
Bedingung prüft die beiden getrennten Ergebniswerte 41 und 17.
[GitHub Actions](https://github.com/nauen/adventure_studio/actions/runs/49171821471/artifacts/16700832789) öffnete das gespeicherte Projekt in Chrome am
Desktop und bei 430 px erneut, verglich die bytegleichen Exporte
(SHA-256 `01e0ab87e446ca30e84231aebbeaaa563aa6d17fd7832b1c030469963f1f1356`)
und spielte genau dieses Paket in unverändertem ScummVM. Beide alten
Station-7-Enden und der Kontrollspielstand blieben erhalten.

Die normale Aktion kann alle deklarierten Eingaben als feste Zahlen
oder vorhandene Spielwerte belegen. Im Definitionseditor ist die hier
geprüfte Ein-Eingaben-Formel vollständig bearbeitbar; bereits gespeicherte
komplexere Definitionen werden nicht vereinfacht oder überschrieben.
Für mehrere Eingaben im Definitionseditor siehe den neueren Nachweis.
Weitere Aufrufkontexte bleiben separat zu prüfen.
