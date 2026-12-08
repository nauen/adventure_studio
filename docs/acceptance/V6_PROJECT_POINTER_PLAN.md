# Eigenen Mauszeiger für ein klassisches Spiel authorieren

In **Projektübersicht → Mauszeiger im Spiel** ein PNG wählen, den
Klickpunkt im Vorschaubild setzen (oder per Tastatur als X und Y
eingeben) und übernehmen. Beim Öffnen und Exportieren wird dieselbe
Grafik wiederverwendet. „Standardzeiger wiederherstellen“ entfernt die
eigene Grafik, ohne andere Projektteile zu ändern. Keine zusätzliche UI
für Bytecode-Kennzahlen.

Im nativen Profil wird das PNG auf die Palette des Startzimmers
abgebildet; die Farben folgen im Spiel der jeweiligen Raumpalette.
Transparenz ist binär, weshalb halbtransparente Pixel an der Mitte
zwischen durchsichtig und deckend umgerechnet werden. Native
8-Pixel-Streifen werden transparent aufgefüllt, ohne die Klickstelle zu
verschieben. Die klassische Bildfläche dieser Vorlage beträgt 320×144.
Zusätzlich werden Rohgröße und tatsächlich codierte Bilddaten gegen
ScummVMs 16.384-Byte-Zeigerspeicher geprüft, keine 16×16-Demogrenze.

## Prüfplan

- **Native Grundlage:** [ScummVM mit ScummC-Ressource und drei realen Klicks](https://github.com/nauen/adventure_studio/actions/runs/48000826774/artifacts/16141016640).
  Das neue Bild zeigte 212 statt 300 Zeigerpixel; ein anderer Klickpunkt
  verschob die Grafik um 14×6 Bildschirmpixel bei gleicher Fläche. Ein
  zusätzlicher transparenter Farbindex verringerte die Fläche auf 112 Pixel.
  Dies war ein unabhängiger nativer Probelauf, kein Studio-Nachweis.
- **Autorenabnahme:** Import, Klick im Vorschaubild, Übernehmen,
  Speichern und mobile Wiederöffnung. Beide Varianten erzeugen
  bytegleiche ZIPs. Exakt dieses Spiel zeigt den Zeiger mit durchsichtigem
  Hintergrund; beide Station-7-Endläufe und der Kontrollspielstand bleiben erhalten.
- **Offen als getrennte Autorenfälle:** Wechsel der Zeigergrafik während
  des Spiels, beliebige Mausprofil-Wechsel und andere Grafikmodi. Die
  klassische Vorlage und ihr Export sind nicht gleich der vollen
  SCUMM-v6-Abdeckung.
