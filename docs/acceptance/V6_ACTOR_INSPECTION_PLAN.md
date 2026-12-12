# Figurenposition im Testspiel prüfen

**Vorbereitung: Messwerte im vorhandenen Testspiel-Vertrag ergänzt.
Normaler Studio-/Spielnachweis noch offen.** Einen vorhandenen
Interaktionsablauf auswählen, dann unter „Testspiel prüfen“ die Figur
mit X/Y oder „in Bewegung“ als Messwert wählen. Mehrere zusammengehörige
Werte bleiben ein einzelner Testpunkt mit einem Vorher-/Nachher-Protokoll.
Keine zusätzliche Spielvariable, keine zusätzliche Spielaktion und keine
Messmarken im normalen Export.

Die Koordinaten beziehen sich auf den Raum der Figur, nicht auf den
Bildschirmausschnitt. [Im klassischen Interpreter](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/object.cpp#L1625-L1655)
lesen die vorhandenen X-/Y-Abfragen die echte Position des Actors.
[Die Bewegungsabfrage](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L1777-L1780)
liefert einen internen Bewegungswert; im Studio wird nur „ja“ oder „nein“
angezeigt, kein interner Zahlenwert oder unbewiesener Animationszustand.

## Gezielter Nachweis

- In Station 7 die bestehende Technikerin im Dienstgang an eine andere
  X- und Y-Position setzen, ohne den Roboter zu versetzen. In der normalen
  Studio-Oberfläche für dieselbe Interaktion beide Positionswerte
  einstellen. Am Desktop und am Handy dieselbe gespeicherte Spielkopie
  öffnen und normal bytegleich exportieren.
- Stock ScummVM am markierten Objekt vor/nach der Interaktion messen.
  Der Bericht muss die beiden vorherigen und neuen Koordinaten der
  Technikerin sowie einen unveränderten Kontrollwert des Roboters zeigen.
  Ein anderes schon vorhandenes Verb löst keinen Messpunkt aus.
  In den normalen Exportdateien stehen keine Diagnosemarken.
- Für den Bewegungswert separat am gleichen Testspielwerkzeug einen
  normalen Lauf starten. Ein wartender und ein nicht wartender Ablauf
  unterscheiden sich bei der Messung „in Bewegung“; kein Zeitwert aus
  der Browser-Vorschau als Ersatz für den nativen Bericht. Beide bisherigen
  Spielenden des unveränderten normalen Exports bleiben erhalten.
