# Benannte Objektgrafik während eines Rätsels als Zeiger verwenden

**Vorbereitung.** Eine Modusaktion der Statuskonsole soll das Werkzeug aus
dem Kontrollraum als Zeiger wählen, obwohl die Spielfigur im Technikgang
bleibt und das Bild dort nicht gezeichnet ist. Im normalen Interaktionseditor
ein vorhandenes Objektbild am Namen mit Raumzusatz auswählen. Klickpunkt
und Transparenz gehören zur Bildwahl; am Ende stellt die vorhandene Aktion
„Projektzeiger wiederherstellen“ den bisherigen Zeiger wieder her. Keine
Änderung der Sichtbarkeit, der Eingabesperre oder des Standardzeigers beim
Projektstart.

[ScummVM 2.9.0: Bildwahl und natives Format](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/cursor.cpp#L590-L639):
Der v6-Befehl liest den verlinkten ersten Objektzustand (IM01), nicht den
aktuellen sichtbaren Zustand. Er lädt den Raum für das Bild, versetzt die
Figur aber nicht. Die Länge des verlinkten IM01, die durch das Objekt
festgelegte Geometrie, die aktive Bildfläche beim SMAP-Pfad und ein eventuell
vierfacher EGA-Pufferbedarf sind tatsächliche Grenzen. Für eine Quelle
ohne erstes Bild keinen Zeiger anbieten. Nicht bei einer willkürlichen
Größe abschneiden oder beliebige Transparenzfarbe als zweiten Zeiger
speichern. Vor einer Erweiterung auf neue Größen den echten Export prüfen.

**Abnahme im Studio:** Am Desktop eine ursprungsraumfremde Grafik mit
sichtbarem Bild und versetztem Klickpunkt auswählen, speichern, am Handy
erneut laden und bytegleich exportieren. Im unveränderten ScummVM am
ursprünglichen Raum festhalten und tatsächlich gezeichnete Zeigerpixel und
Klickpunkt beobachten. Zeigen, dass die Bildquelle nicht vorher auf die
Spielfläche gezeichnet werden muss. Nach Rücksetzen denselben Projektzeiger
wie zuvor sehen. Bei Escape eine ausstehende beabsichtigte Zeigeränderung
in geschriebener Reihenfolge abschließen, ohne einen bereits erreichten
späteren Zustand zu überschreiben; Kontrolle über Zeiger und Eingabe separat
erhalten. Bestehende Referenzenden und Kontrollspielstand bewahren.
