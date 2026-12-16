# Laufende Abläufe an der tatsächlichen Figurenbewegung ausrichten

Eine Abzweigung in einer Interaktion oder einem Hintergrundablauf kann nach
einem Wartepunkt die momentan laufende Bewegung oder die X-/Y-Position
einer im Projekt benannten Figur abfragen. Die Position gehört zum eigenen
Raum der Figur, nicht zum Bildschirm. Bewegung wird als 1 oder 0 gelesen;
es ist weder ein Zielpunkt noch eine vorab gespeicherte Spielvariable.
Ein geplanter Schritt soll erst nach dem tatsächlichen Lauf beginnen können,
ohne dafür eine globale Hilfsvariable regelmäßig nachzuführen.

## Ausstehender Studio- und Spielnachweis

- In Station 7 im vorhandenen Service-Raum dieselbe benannte Figur in einem
  laufenden Wenn/Sonst-Schritt auswählen. Während des realen Laufens soll der
  eine Zweig sichtbar werden, nach dem Anhalten der andere. In derselben
  gespeicherten Folge die X- oder Y-Position gegen einen sichtbaren Zielwert
  prüfen und den gemeinsamen Folgeschritt behalten.
- In der gewöhnlichen Ablaufbearbeitung speichern und bei 1440 und 430 Pixeln
  öffnen. Sichtbare Namen statt IDs auswählen; keine Projektdatei bearbeiten.
  Die normalen Exportdateien sind bytegleich.
- Unverändertes ScummVM misst die tatsächlich bewegte und die stehende
  Figur, die richtige Koordinate und den Folgeschritt. In einer
  überspringbaren Interaktion muss eine noch nicht ausgeführte Entscheidung
  nach einem davor liegenden Positionswechsel ausgewertet werden.
  Beide Stationsenden und der Kontrollspielstand bleiben erhalten.

Die Spieldateien einer alten Szene ohne neue Zustandsquelle müssen sich
nicht ändern. Die Option zur Testdiagnose bleibt vom normalen Export getrennt.
