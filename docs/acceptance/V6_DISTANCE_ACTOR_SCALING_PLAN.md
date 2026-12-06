# Station 7: Zwei Figuren bei unveränderten Weltkoordinaten

**Nur Abnahmevorbereitung.** Der Pfad ergänzt den separaten Nachweis
Technikerin–Relais. Die bisherige Station 7 öffnen. Im normalen Editor
für das Statusfeld zwei Ausgänge mit `<= 300` und `> 300` für
„Abstand: Technikerin → Figur: Roboter“ bearbeiten. Den Roboter über zwei
andere Interaktionen auf 127 und zurück auf 255 stellen, ohne Figuren zu
versetzen. Markerfarben unterscheidbar und von der normalen Prüfung
des bestehenden Statusfelds getrennt halten.

Im tatsächlichen Export dieselbe Statusfeld-Interaktion nach jedem
Schritt auslösen. Bei Technikerin (32,85) und Roboter (288,135) muss die
Folge **nah, fern, nah** erscheinen; der native Vergleich liefert
**256, 341, 256**. Jeweils die tatsächliche Änderung der Sprite-Größe
prüfen, die Koordinaten unverändert halten und nach dem Zurücksetzen die
Ausgangsgröße wieder bestätigen. Den veränderten Export aus dem normal
gespeicherten und erneut geöffneten Projekt spielen. Beide früheren
Station-Endläufe sowie den alten Speicherstand prüfen.

Separater Negativfall: Eine Figur ist nicht im aktuellen Raum. Keine
der beiden Bedingungen darf passen. Vor dem nativen Aufruf muss auch
die Summe der Maßstäbe mindestens zwei sein, damit der ganzzahlige
Divisor nicht null wird. Quell-/Testbeleg für die Schutzprüfung ist kein
Pixel- oder Spielnachweis; dieser Plan behauptet keine Produktabnahme.
