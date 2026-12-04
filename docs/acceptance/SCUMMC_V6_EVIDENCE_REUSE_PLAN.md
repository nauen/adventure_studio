# ScummC-v6-Nachweise wiederverwenden

**Arbeitsplan, keine Abnahme.** „Nicht geprüft“ im Abgleich heißt weder
„fehlt“ noch „funktioniert“. Ein Schnelldurchlauf über die SCC-Textbausteine
in Studio liefert priorisierte Fundstellen: Beim Stand 3713133 sind von
325 v6-Builtin-Namen bereits 31 im Abgleich beschrieben; für 49 weitere
hat ein Quelltextabgleich einen möglichen Aufruf gefunden. Solche Treffer
können reine interne Hilfsoperationen oder nicht erreichbare Pfade sein.
Das Skript schreibt keine Statuswerte.

| Autorenaufgabe | Beispiele zum Überprüfen | Entscheidender Nachweis |
| --- | --- | --- |
| Szene bauen und wechseln | Kamerasprung, Actor-Bewegung und Pose | Bestehende Raum-Cues und Cutscenes von einer reinen Compilerhilfe trennen; Position und Endzustand beobachten |
| Begegnung gestalten | Figurenanwesenheit, Sprechfarbe, Sprechtext-Position, Sprechframes | Studio-Auswahl und gespeicherten Wert, danach sichtbare Änderungen im exportierten Spiel zeigen |
| Rätsel und Ende gestalten | Objektposition, Objektklasse, Inventarsuche, natives Ende | Zeigen, ob ein Autor das Verhalten bestimmt oder ob es nur ein interner Baustein in Standardlogik ist |
| Audio bearbeiten | Soundstatus, Stoppen, Nebeneffekte bei erneuter Auslösung | Zeitfenster, tatsächliches Audio und alte Spielwege absichern |
| Oberfläche anpassen | Verbnamen, Farben, Position und Sichtbarkeit | Zwischen internem Sprachumschalter und frei einstellbarer Oberfläche unterscheiden |

Zuerst vorhandene Browser-/ScummVM-Artefakte je Aufgabenfamilie
wiederverwenden, wenn sie den heutigen regulären Studio-Einstieg und das
resultierende Verhalten wirklich zeigen. Danach den kleinsten fehlenden
Autorenschritt oder passenden Nachweis nachziehen. Keine neue Schaltfläche
für jeden Opcode, keine Hochstufung allein aufgrund eines Code-Treffers.
