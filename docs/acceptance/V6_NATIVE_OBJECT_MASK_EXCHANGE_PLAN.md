# V6-Abnahmevorbereitung: Eine native Objektmaske wiederverwenden

**Mit Modellfixture im normalen Studio geprüft; nativer Spielnachweis noch offen.** Anders als
eine Raummaske gehört der ZP0n-Block zu einem bestimmten Objektbild (zum
Beispiel zur geöffneten Tür). Quelle ist ein im unveränderten Linker-Export
enthaltener Bildblock, nicht per Hand erzeugtes Ersatz-SCUMM. Größe aus dem
Objektbild ermitteln. Erst die vorhandene Werkzeugkette belegen: mit
„Native Z-Ebene als Bild öffnen“ prüfen und verlustfreies PNG herunterladen,
dann unter „Objektbild-Z-Masken“ nur den ausgewählten Bildzustand ersetzen.
Keine Bildbearbeitung außerhalb des Studios und kein neues Steuerelement
allein für die Herkunft der Maske.

- Leuchtturm-Maske aus einem tatsächlichen OBIM/IM02 auswählen, dessen
  geschlossener Zustand andere Maskenpixel hat. Die Originaldaten,
  Objektbildgröße und kanonischen 0/1-Pixel getrennt aufzeichnen. Ist dort
  keine geeignete Maske vorhanden, ein vorhandenes Türbild im normalen
  Editor zuerst mit einer asymmetrischen Maske versehen und exportieren.
- Mit denselben Abmessungen im gepinnten `zpnn2bmp` und in der
  Studio-Vorschau prüfen. Falsche Größe oder beschädigte Quelle darf
  weder Raum noch Objekt ändern. PNG-Pixel müssen dem Original
  entsprechen; das unterschiedliche BMP-Containerformat zählt nicht.
- Auf Desktop korrekt dem offenen Bild zuweisen und speichern; bei
  430 px frisch öffnen und erneut speichern. Beide normalen Exporte
  vergleichen. Geschlossenes Bild, weitere Maskenebenen, Raummaske und
  angrenzende Objekte dürfen sich nicht ändern.
- In unverändertem ScummVM eine Figur entlang der verdeckenden Kante
  führen: nur im offenen Zielbild verdecken dessen weißen Pixel die
  Figur; benachbarte klare Pixel bleiben sichtbar. Beide bisherigen
  Spielenden mit dem regulären Export erreichen. Eine nachgewiesene
  Beschränkung auf vom Spiel lesbare Ebenen nicht mit der Standalone-
  Konvertierung weiterer ZP0n-Dateien vermischen.

Der Modelltest belegt die verlustfreie Übergabe des dekodierten PNG.
Im regulären Chromium-Studio ändert die Vorschau das Projekt nicht;
das daraus heruntergeladene PNG lässt sich gezielt auf das offene
Türbild anwenden. Das definierte geschlossene Bild, seine andere
Maske und die Raummaske bleiben gleich. Speichern und frisches
Wiederöffnen bei 430 px geben bytegleiche Projektdateien. Der
Browserlauf mit kleiner Modellfixture ersetzt nicht den Vergleich
gegen einen Originalblock und das unveränderte Spiel.
