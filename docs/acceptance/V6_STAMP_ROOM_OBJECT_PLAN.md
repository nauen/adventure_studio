# Ein vorhandenes Raumobjekt sofort an seiner Bildposition zeichnen

Für ein Rätsel kann ein leerer Platz in derselben Interaktion mit dem
gewählten Bildzustand eines vorhandenen Objekts sichtbar belegt werden.
Normales „Objekt versetzen“ und „Objektzustand setzen“ sind schon nutzbar.
Der noch offene native Fall zeichnet sofort: Er übergibt Ort und
Bildzustand gemeinsam und erzeugt kein zweites Objekt.

- [ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L909-L911)
  exportiert `stampObject` als 0xCD.
  [ScummVM v6](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L3268-L3301)
  verwendet Acht-Pixel-Koordinaten, lässt die Position bei X=-1
  unverändert und interpretiert Zustand 0 als erstes Bild. Der
  Sonderfall zum Zeichnen einer Figur gilt erst ab v7.
- Im üblichen Interaktionseditor ein sichtbares Raumobjekt und seinen
  gültigen Bildzustand wählen. Wahlweise am aktuellen Ort zeichnen
  oder auf dem sichtbaren Raster versetzen. Kein eigener Objektbestand,
  keine zweite Zeichenfläche, kein Expertenmodus.
- Die vorhandene Objektpositionsverwaltung für Save/Load, Klickfläche
  und Zustand beibehalten. Im Referenzspiel beweisen: Bild an neuer
  Position statt einer Kopie, alter Ort nicht mehr aktiv, Zustand und
  Klickfläche nach Speichern/Laden erhalten. Ein zweiter Test wechselt
  das Bild am selben Ort. Der Browser speichert, öffnet bei 430 px und
  exportiert bytegleich; das genaue Paket läuft in unverändertem ScummVM.
