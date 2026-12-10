# V6-Abnahmevorbereitung: Eine native Objektmaske wiederverwenden

**Originalquelle, Studio und neuer Linker-Export geprüft.** Anders als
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

## Bestehenden Originalblock erfolgreich wieder verwendet

Die unveränderte ScummC-Quelldatei ist OBIM/IM02/ZP01 aus dem
[abgenommenen R07-Testspiel](https://github.com/nauen/adventure_studio/actions/runs/44218026305/artifacts/14388748875).
Der 40-Byte-Block hat SHA-256
`d8eb93af1f893a4ccba0997ea744695912d80f9ae1b5319991bd55e4b2bb4970`.
Das aus der gepinnten Revision gebaute Originalwerkzeug und das
Studio-PNG geben an allen 3.072 Stellen desselben 64×48-Bildes
dasselbe Pixel aus. Der Desktop prüft nur und speichert zunächst
das unveränderte Projekt. Nach der ausdrücklichen Übernahme auf
das offene Bild ist die neu gespeicherte Projektdatei am Desktop
und bei 430 px bytegleich zur Projektdatei des ursprünglichen
Stock-ScummVM-Tests (SHA-256
`ec2880ee58bf75618b1cae0e54ec9142497d038fb23b834346257ad23fc0459e`).
Damit sind die Konvertierung und der Projekt-Rundlauf belegt.
Der [neue reguläre Export am Desktop und bei 430 px](https://github.com/nauen/adventure_studio/actions/runs/48625749837/artifacts/16443338604)
ist in beiden Browsern bytegleich
(SHA-256 `3907f11174b8efedb62c8e982e85dda56360c44bc813d953e7a571ae30bdb5e2`).
Im aktuellen Archiv ist der Linker-Block OBIM/IM02/ZP01 bytegleich zur
ursprünglichen nativen Maske. Dieser Lauf belegt die Rückübernahme und
den Export, nicht einen neuen Leuchtturm-Spielnachweis. Die vorhandene
ScummVM-Verdeckungsprüfung mit dem ursprünglichen Spiel bleibt getrennt.
