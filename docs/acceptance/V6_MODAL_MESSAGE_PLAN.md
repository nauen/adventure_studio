# Station 7: Eine Meldung vor dem nächsten Schritt bestätigen

**Vorbereitung für 2-V6, keine Abnahme.** Das Statusfeld zeigt ein
Bestätigungsfenster. Erst nachdem der Spieler es geschlossen hat,
erscheint die nächste gewöhnliche Raummeldung. Die Position und Form
des Fensters bestimmt die Spieloberfläche, nicht der Autor.

- Im regulären Editor „Bestätigung anzeigen“ hinzufügen, den Text
  bearbeiten, als nächsten Schritt eine Raummeldung setzen, speichern,
  wieder öffnen und denselben Export im unveränderten ScummVM spielen.
- Im Stock-Spiel lesbaren Text nachweisen, nicht nur einen veränderten
  Umriss. Ohne Bestätigung bleibt die Fortsetzung aus; nach Enter wird
  sie sichtbar. Die beiden bisherigen Enden und der Kontrollspielstand
  bleiben.
- [Nativer Vorversuch](https://github.com/nauen/adventure_studio/actions/runs/47674408080/artifacts/15997854783)
  bestätigt die modale Unterbrechung und die Fortsetzung nach Enter.
  Ohne Initialisierung der v6-Fensterfarben ist die Fläche aber schwarz
  und keine Schrift zu sehen. Deshalb benötigt der Produktnachweis
  ausdrücklich kontrastreiche Textpixel im stehenden Fenster.
- Die klassische Spieloberfläche verwendet die Palettenvariablen
  [aus dem Originalprofil](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/gfx_gui.cpp#L1366-L1368).
  Ein angezeigtes Prozentzeichen bleibt ein Literal; die ursprüngliche
  Bannerformatierung bekommt keine vom Autor kontrollierten Platzhalter.
  Andere Spieloberflächen, die eingebaute Sprache und weitere
  Textformatierungen sind getrennt zu prüfen.
