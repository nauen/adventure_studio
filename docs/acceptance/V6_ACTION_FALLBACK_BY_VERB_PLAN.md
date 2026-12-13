# Spielweite Rückmeldungen passend zur gewählten Aktion

**Vorbereitung für 2-V6, noch nicht im Editor abgenommen.** Ein Spiel
kann bereits eine Antwort für alle unbelegten Aktionen festlegen. Es
kann aber nicht eine wiederverwendbare Antwort fürs Öffnen und eine
andere fürs Anschauen definieren, ohne die Reaktionen Gegenstand für
Gegenstand zu pflegen. Die passende Antwort ist Teil der gewöhnlichen
Spieloberfläche, kein neues Spielmenü.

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

## Abnahme vor dem Merge

Im normalen Station-7-Editor einen Ablauf für Öffnen und einen für
Ziehen anlegen, die verschiedene Spielwerte ändern. Die Beobachtung
durch eine separate normale Spielaktion ausgeben lassen. Mit und ohne
allgemeine Rückmeldung prüfen: unbelegtes Öffnen und Ziehen wählen
nur ihre eigene Folge; ein drittes unbelegtes Verb erhält die allgemeine
oder, wenn sie fehlt, die eingebaute Antwort. Eine ausdrücklich belegte
Aktion und eine objektweite Antwort dürfen keine spielweite Folge
auslösen. Eine öffnungsfähige Tür öffnet und schließt noch ganz normal.
Ergänzend das eigene Spielverb in Save/Load und Spiel prüfen. Desktop
und Handy sollen denselben Projektstand speichern und bytegleich
exportieren; Stock ScummVM prüft genau das generierte Paket. Beide
Station-7-Enden und der Kontrollspielstand bleiben erhalten.

Die bestehenden Belege für [allgemeine Rückmeldung](V6_GAMEWIDE_ACTION_FEEDBACK_PLAN.md)
und [Objektantwort](V6_OBJECT_FALLBACK_ACTION.md) sind getrennt und nicht
bereits der Nachweis für die Verbauswahl.
