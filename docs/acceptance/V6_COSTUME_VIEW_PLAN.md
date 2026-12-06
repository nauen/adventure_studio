# Vorhandenes SCUMM-v6-Kostüm mit der richtigen Raumpalette ansehen

**Teilweise im normalen Studio belegt.** [Chrome Desktop und Mobil](https://github.com/nauen/adventure_studio/actions/runs/47689660190/artifacts/16004068591) hat dieselbe klassische COST- und PALS-Ressource angezeigt. Alle RGBA-Pixel entsprechen der unabhängig gespeicherten Quelle. Eine indizierte BMP-Palette ist separat im Modelltest mit demselben Farbergebnis belegt.

Autoren sollen ein vorhandenes klassisches `.cost` im normalen Figuren- und
Kostümbereich öffnen, die passende Raumpalette verwenden und ein Bild
mit seinem tatsächlichen Ankerpunkt prüfen können. Das ändert weder ein
vorhandenes Projekt noch die Ressource. Praktischer Referenzfall:
Techniker und Wartungsroboter aus Station 7 sehen bei der richtigen Palette
verschieden aus, bei derselben Auflösung und gleichem Bildursprung.

- Quelle: [ScummC costview](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/tools/costview.xml)
  nutzt beim Öffnen eine externe PALS- oder indizierte BMP-Palette.
  [COST v6](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_cost.c#L343-L457)
  enthält Slot-Zuordnungen und Bildzeiger, aber keine RGB-Farben.
- Der kleine Test enthält ein echtes 704-Byte-COST aus [einem regulären
  Station-7-Export](https://github.com/nauen/adventure_studio/actions/runs/47684689848/artifacts/16002329283).
  Bildebene 0, Bild 0, 24 × 32, Anker (−12, −31), 32 Slots von 16 bis 47.
  Der Encoder hat vier lokale Farbindizes umnummeriert; der visuelle Beleg
  muss deshalb gegen dieselben Farben aus PALS und nicht gegen bloße
  Studio-Quellindizes geführt werden.
- Akzeptanz: Bestehende Datei und Palette im normalen Editor laden,
  passendes Bild auswählen, Anker und transparenten Hintergrund sichtbar
  prüfen. Die resultierenden deckenden Pixel gegen Raumpalette und
  exportiertes Vergleichsspiel prüfen. Ungültige Zeiger und abgeschnittene
  Ressourcen verständlich ablehnen, das offene Projekt unverändert lassen.
- Eigenständige Restfälle: Wiedergabe mehrerer gleichzeitig animierter
  Ebenen, gespiegelte Ansichten und alle Animationskommandos; Alternative
  Formate mit Weiterleitungen und weitere ScummC-Viewerfunktionen. AKOS
  ist kein Ersatz für den klassischen v6-COST-Nachweis.
