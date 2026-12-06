## D01: Eine Meldung am Statusfeld, ohne dass jemand spricht

- **Autorenablauf**: In Station 7 eine normale Statusfeld-Interaktion um eine
  eingeblendete Statusmeldung ergänzen. Ein Autor kann eine verständliche
  Bildschirmposition wählen und die eingebaute Standardeinstellung nutzen,
  ohne eine Figur, eine Aufnahme oder ein Dialogobjekt anzulegen. Das
  Projekt speichern, in frischer Sitzung öffnen, beide Werte ändern/zurücklesen
  und über den normalen Export spielen. Kein Szenen-/Videowechsel.
- **Positiver Zeuge**: Eine versetzte Meldung ändert einen vorher festgelegten
  Bildbereich deutlich, nicht Position oder Sprechpose der Figuren. Die
  nächste Meldung nutzt bewusst die unveränderte Standardposition. Das
  normale Figuren-Gespräch bleibt danach in seiner bisherigen Position und
  Figurenzuordnung. Nachrichtenschritt, Fortschritt und alleiniger Textfall
  getrennt bestätigen; beide ursprünglichen Enden bleiben Regression.
- **Faustregel für den kleinen Test**: Drei feste Regionen: neue Textposition,
  Standardtextregion und ein NPC-Ausschnitt außerhalb beider. Vorher/
  währenddessen/anschließend im identischen Export vergleichen; Cursor in
  einen vierten Bereich parken. Mindestens einen echten Treffer verlangen,
  nicht nur fehlende Pixel. Keine feste Schriftfamilie oder Farbpalette als
  Produktbedingung. Die Testdatei schaltet den Sprecher nicht mit einem
  Seitenkanal um.
- **Quellbefund**: `print` aktiviert in ScummVM 2.8 den Sprecher-Sentinel
  `0xFF`, somit keine Mundanimation und Farbe aus dem Textzustand.
  `printBegin` lädt Textvorgaben; `printEnd` speichert sie. Eine Einstellung
  für genau diese Zeile darf die Vorgaben daher nicht versehentlich durch
  `printEnd` überschreiben. Die tatsächliche Vorgaben-/Folgewirkung mit
  zwei Meldungen nachprüfen. `cursorPrint`, `sysPrint` und `dbgPrint`
  bleiben separate Ausgaben und keine Ersatzbelege.
