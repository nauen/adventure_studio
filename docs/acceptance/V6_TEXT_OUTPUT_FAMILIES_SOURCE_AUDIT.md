# Textausgabe im klassischen v6: Autorenfähigkeiten statt Opcode-Menü

Quellabgleich, keine zusätzliche Produktabnahme. Die Makros
[PRINT, PRINT2 und PRINT3](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L27-L122)
erzeugen gleichnamige Optionen für verschiedene Kanäle. Nicht jede Option
hat auf jedem Kanal eine sichtbare Wirkung. Ein einzelner normaler
Autorenpfad kann mehrere Schreibweisen abdecken.

| Normale Autorenaufgabe | Native Semantik | Sinnvolle Abnahme |
| --- | --- | --- |
| Figur spricht oder denkt | `actorPrint` und `egoPrint` teilen Slot 0; die beiden Begin-Formen wählen eine konkrete Figur bzw. den aktuellen Ego. At beendet die Überkopfposition; Overhead setzt diese und aktiviert die Mundbewegung wieder, Mumble hemmt die Mundbewegung. | Vorhandene Figur und aktueller Ego im selben normalen Werkzeug. Eine passende Position und eine sichtbare Gegenprobe mit/ohne Sprechbewegung, kein Button pro Opcode. |
| Raummeldung ohne Sprecher | Slot 0 mit Sprecher 255. Der normale Editor kennt Start, Text, Position und Rückkehr. Linksbündigkeit/Zentrierung und Begrenzung nicht blind als Bildtext gleichsetzen; relevante Slot-0-Wirkung getrennt prüfen. | Ein sichtbarer Nachrichtentest statt einzelner isolierter Werte für jedes Makro. |
| Bildtext einprägen oder nur überlagern | Slot 1 (`cursorPrint`) zeichnet unmittelbar. Klassisches v6 setzt `_blitAlso` nur wenn `no_talk_anim` falsch ist. Hier kann Mumble die Einprägung verhindern; Overhead setzt das Flag zurück, bedeutet aber keine Position über einer Figur. | Dasselbe Bildfeld temporär bzw. bleibend beschriften und ein echtes Neuzeichnen der Umgebung beobachten. Das ist eine inhaltliche Fähigkeit, nicht nur Typografie. |
| Testmarke und Bestätigung | Slot 2 konvertiert in Debug-/Audioausgabe, zeichnet keine Buchstaben mit Koordinaten. Slot 3 zeigt in v6 einen Banner/GUI-Dialog mit eigenem Layout; direkte At-/Center-/Clipped-Defaults sind keine Dialogbedienung. Die alte `_string[3].color` wird nur im älteren Bannerpfad bis v4 als Farbe übergeben. | Vorhandenen Protokoll- und Bestätigungsablauf als kanonischen Editorweg beibehalten; nicht konsumierte Darstellungsparameter als Zielverhalten belegen, nicht als Editoroptionen nachbauen. |
| Textvorgabe für spätere Meldungen | `...End` führt `saveDefault` für den gewählten Slot aus, `...Begin` lädt sie. Das ist nicht einfach „sichtbare Meldung schließen“. | Wenn die Vorgaben tatsächlich im gewählten Renderer verwendet werden, nur einmal den Unterschied zum nächsten Aufruf belegen. |

[ScummVM 2.9.0: Zuordnung der vier Kanäle](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2808-L2832),
[Parser für die gemeinsamen Optionen](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L3681-L3722),
[native Nutzung von Slot 2/3](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/string.cpp#L108-L172)
und [Bildtext-Einprägung](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/string.cpp#L1337-L1357).
`clearCharsetMask` leert eine Maskenressource und ist nicht automatisch
„Text aus der Szene entfernen“. Es bleibt ein eigener noch nicht
beobachteter Autorenvorgang. Dieser Abgleich ändert keine Zähler.
