# Gehaltene Spieltaste als Rätselwert abfragen

Ein Puzzle kann unterscheiden, ob eine benannte Taste **gerade gehalten**
wird. Das ist keine neue globale Tastenzuordnung: Die vorhandene
Tastenzuordnung führt eine Spielaktion aus, diese Abfrage liefert einen
Spielwert (0 losgelassen, 1 gehalten). Den Schritt unter Interaktionen
bei den Spielwerten anbieten. Statt einer Opcode-Zahl die sichtbare
Bezeichnung der Taste wählen. Nur Eingaben im fokussierten Spiel
werden beobachtet.

[ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L878-L885)
und [klassischer ScummVM-Code](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L3338-L3353):
Die native Abfrage hat eine Mapping-Tabelle für Navigationstasten.
Links/Rechts und das jeweilige Ziffernalias sind im gewöhnlichen
Spiel nicht unterscheidbar. Code 0x147 prüft im gepinnten Interpreter
Einfügen statt der mit „Home“ beschrifteten Taste. Beide Grenzen
ehrlich beschriften. Das Autorennamensmenü erzeugt geprüfte Codes
innerhalb der [nativen Eingabetabelle](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/scumm.h#L906-L918);
nicht darstellbare Codes werden vor dem Export abgelehnt.

**Kleine Abnahme:** In Station 7 denselben Statusknopf mit und ohne
eine nicht belegte Taste gedrückt zu halten ausprobieren. Die
sichtbare Raumantwort wechselt von 0 auf 1 und nach Loslassen
wieder auf 0, ohne eine Spielaktion neu an die Taste zu binden.
Das Projekt über das normale Studio speichern und bei 430 px wieder
öffnen; denselben Export bytegleich in unverändertem ScummVM prüfen.
Beide ursprünglichen Enden behalten. Noch nicht geprüfte Steuerungs-
und Plattformvarianten separat führen.

Für den gemeinsamen Halte-/Loslass-Zeugen wird Groß-A gewählt. Der
Mausklick startet zuerst eine kurze gewöhnliche Warteaktion; die
Taste wird während der Abfrage gehalten. Das trennt die eigentliche
Tastenmessung von der Eingabereihenfolge im Menü. Die
[v2.8.0-Eingabebehandlung](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/input.cpp#L194-L217)
löscht beim Loslassen zusätzlich die Großschreibvariante. Das Verhalten
für kleine Buchstaben und Navigationsaliasse ist gesondert nachzuweisen.

## Nachweis im regulären Studio

Derselbe Mausklick am Statuspanel von Station 7 startet eine kurze
Warteaktion und liest dann Groß-A einmal losgelassen, einmal gehalten
und nach dem Loslassen nochmals.
Die Anzeige unterscheidet den mittleren Zustand und kehrt danach
zum ursprünglichen Text zurück. A ist nicht als Spielaktion belegt.

Der [Laufnachweis](https://github.com/nauen/adventure_studio/actions/runs/48473551478/artifacts/16367795973) enthält das gespeicherte Projekt, die bytegleichen
Desktop-/Handy-Exporte und die Wiedergabe in unverändertem ScummVM.
Beide bisherigen Enden und der Kontrollspielstand bleiben erhalten.
