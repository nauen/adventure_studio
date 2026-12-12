# Laufende Objektinteraktion nach einer Warteaktion verzweigen

**In Prüfung, nicht integriert.** In Station 7 soll dieselbe
Bedienaktion eine Druckprüfung starten, warten und dann zwischen
„bereit“ und „noch nicht bereit“ unterscheiden. Ein anderer Auslöser
kann den Druckwert während des Wartens ändern. Beide Zweige kehren zur
gemeinsamen Folgeaktion zurück.

Die vorhandene Bedingung für eine Interaktionsvariante wird vor ihrem
ersten Schritt gelesen. Sie beantwortet nicht die Frage nach der
tatsächlichen Lage **nach** dem Warten. Der Hintergrundablauf kann
bereits Wenn/Sonst. Starten plus befristetes Warten auf einen separaten
Ablauf ist aber nicht dieselbe garantierte Reihenfolge wie eine
Entscheidung im laufenden Objektablauf.

- Bestehende Vergleiche, Zweigbedienung und Schritte wiederverwenden.
  Den Live-Zweig an der gewählten Stelle im normalen Ablaufeditor
  sichtbar bearbeiten; keine zweite Programmiersprache.
- Vor der Implementierung Übergänge, Kollision mit dem bestehenden
  Varianteneditor und Escape in überspringbaren Interaktionen klären.
  Ein gesetzter Spielwert darf bei Escape nicht zweimal angewandt
  werden; eine bereits gewählte Verzweigung darf nicht mit einem
  später geänderten Wert neu gewählt werden. Bestehende
  Eskalations-/Endzustandsregeln und alte Projektdateien erhalten.
  Kein vorübergehendes Verbot bisher kombinierbarer Schritte als Ersatz
  für den Nachweis.
- Die Modellprobe schlägt auf dem geprüften Stand gezielt an der
  Validierung des vorhandenen Zweigformats fehl. Sie misst Reihenfolge
  und JSON-Rundlauf, ist aber keine Studio-Abnahme.
- Browser: im normalen Editor dieselbe Interaktion mit gemeinsamer
  Fortsetzung erstellen; speichern, am Handy öffnen und bytegleich
  exportieren. ScummVM: einmal den Druck ändern, einmal nicht.
  Jeweils genau die passende sichtbare Rückmeldung und anschließend
  denselben Folgeschritt prüfen; ein getrenntes Szenario prüft Escape
  und den richtigen Schlusszustand. Normale Station-7-Referenzläufe
  und Kontrollspielstand bewahren.

## Prüfumfang des Standes

„Wertentscheidungen im Ablauf“ erlaubt unmittelbare Wertaktionen und
weitere Wertentscheidungen in beiden Armen. Die Zweige bleiben
Teil derselben Objektinteraktion. Zeitverbrauchende Inszenierung
bleibt ein gewöhnlicher Ablaufschritt oder Hintergrundablauf; eine
Wertentscheidung führt zwischen Prüfpunkt und Speicherung keinen
impliziten Wartepunkt ein. Die vorhandenen Eintrittsvarianten und die
Entscheidungen in Hintergrundabläufen bleiben unabhängig.

Für überspringbare Abläufe gilt derselbe native Commit-Zähler wie bei
bereits geordneten Wertaktionen. Escape vor der Entscheidung nutzt den
dann vorhandenen Spielwert, ohne die Wartezeit abzuspielen. Escape nach
der Entscheidung darf weder den Vergleich erneut lesen noch eine relative
Änderung erneut anwenden. Beide Fälle werden mit wechselndem Druck und
dem gespeicherten Folgezustand in unverändertem ScummVM geprüft.
