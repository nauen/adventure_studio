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
