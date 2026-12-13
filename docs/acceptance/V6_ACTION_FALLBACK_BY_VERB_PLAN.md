# Spielweite Rückmeldungen passend zur gewählten Aktion

**Im regulären Studio und in unverändertem ScummVM nachgewiesen; keine vollständige Phase.**
Ein Spiel kann eine eigene Antwort fürs Öffnen, eine andere für ein
selbst angelegtes Spielverb und eine gemeinsame Antwort für andere
unbelegte Aktionen festlegen. Die Reaktion muss nicht für jeden
Gegenstand einzeln gepflegt werden.

## Regulärer Autorenweg

Den vorhandenen Auslöser „Wenn eine Spielaktion keine eigene Reaktion
hat“ behalten. Direkt daneben optional ein Spielverb wählen.
„Alle unbelegten Verben“ bewahrt das bisherige Verhalten. Die Auswahl
zeigt die vorhandenen klassischen und eigenen Spielverben, mit ihren
Namen, nicht die nativen Nummern. Normales Laufen und Aufheben werden
nicht angeboten: Sie haben absichtlich eigene native Pfade. Öffnen und
Schließen eines tatsächlich öffnungsfähigen Objekts behalten ebenfalls
ihren eingebauten Pfad, falls kein eigener Objekt-Ablauf greift.

Eine ausdrückliche Aktion oder die vorhandene Antwort eines konkreten
Objekts hat Vorrang. Bei einem Verbtreffer laufen nur die passenden
spielweiten Folgen in Projekt-Reihenfolge; ansonsten die allgemeinen
spielweiten Folgen. Ist keine passende Folge vorhanden, bleibt die
eingebaute Antwort. Alte Projekte und Exporte ohne Auswahl bleiben
unverändert. Kein gesonderter Arbeitsbereich, keine Eingabe von
Compiler-Bezeichnern. Objektgenaue Antworten bleiben im Objekteditor.

## Nachweis im regulären Studio

[Browser und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49078201504/artifacts/16661203417): Für
„Öffnen“, „Untersuchen“ (eigenes Spielverb) und „Alle unbelegten Verben“
wurden drei spielweite Abläufe in der normalen Oberfläche gespeichert
und bei 430 px wieder geöffnet. Projektdatei und Export stimmen
bytegenau zwischen Desktop und Handy überein. Das geprüfte Spielpaket
hat den SHA-256 `1622a2ed221372b5357f13b1e25287a9736c65c0ac7c3169779963d83899abe8`.

Am unbelegten Ziel läuft bei „Öffnen“ nur die Öffnen-Antwort, bei
„Untersuchen“ nur die eigene Antwort, bei „Ziehen“ nur die allgemeine
Antwort. Eine ausdrücklich belegte Aktion und die Objektantwort
haben Vorrang. Ein öffnungsfähiges Objekt schließt und öffnet weiterhin
ohne spielweite Antwort. Beide Station-7-Enden und der Kontrollspielstand
bleiben erhalten. Das eingebaute Verhalten ohne allgemeinen Ablauf
ist im Quelltest, nicht separat in diesem Spieltest belegt.

Die älteren Nachweise für [allgemeine Rückmeldung](V6_GAMEWIDE_ACTION_FEEDBACK_PLAN.md)
und [Objektantwort](V6_OBJECT_FALLBACK_ACTION.md) bleiben separat.
