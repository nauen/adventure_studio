# Station 7: Sichtbar machen, welche Musik noch vorgemerkt ist

**Abnahmevorbereitung.** Der normale Interaktionseditor bietet „Musikvormerkung
als Spielwert speichern“ an. Der Autor wählt Anzahl, Stückkennung der
ersten Vormerkung oder Nummer der ersten Marke. Die Werte werden so
gespeichert, wie der v6-Interpreter sie liefert, nicht auf Wahr/Falsch gekürzt.

[ScummC-Interface](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L741-L742)
und [native Datenablage](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/imuse/imuse.cpp#L1192-L1206)
unterscheiden Anzahl der Triggerblöcke (0), Stückkennung (1)
und Markennummer (2). Arrayfeld 1 und 2 folgen dem
[Schreibpfad](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/imuse/imuse.cpp#L1224-L1245),
nicht den missverständlichen Kommentarlabels des Lesepfads. Stückkennung
und Markennummer sind unterschiedliche Werte. Leer bedeutet 0, −1 bzw. 255.

## Abnahme am vorhandenen Spiel

Im regulären Studio drei Zielwerte speichern und die Datei bei 430 px
frisch öffnen. In unverändertem ScummVM zeigt der Kontrollraum nacheinander
leere Queue, zwei sichtbare Vormerkungen mit verschiedenen Markern, dann
eine verbleibende Vormerkung mit anderem Stück und Marker sowie wieder
alle leeren Werte nach Verwerfen. Mit zwei konkurrierenden Stückkennungen
und verschieden belegten Marker-IDs belegen; die Abfrageparameter 1 und 2
sind nicht als Literale in den sichtbaren Spielwerttest zu kopieren.
Beide bisherigen Spielenden und den Kontrollspielstand am exakt
heruntergeladenen ZIP erneut prüfen. Die native Abfrage nach dem
Status eines einzelnen Stücks ist davon unabhängig.

### Kontrollwerte aus demselben verlinkten Spiel

Das Ressourcenverzeichnis des normalen Studio-ZIP liefert die
tatsächlichen IDs. Der vorbereitete Testhelfer sucht jede geplante
MIDI-Quelle mitsamt generierter Marke in ihrem SOUN-Block und nimmt
die ID aus dem verlinkten Verzeichnis, nicht aus der Reihenfolge
der Eingabedateien. Er wurde am bereits abgenommenen
Marker-Export aus Station 7 mit drei voneinander verschiedenen
IDs ausprobiert. Darauf basieren die markierten sichtbaren
Vergleiche der nächsten Testversion. Noch keine native Queue-Abfrage.
