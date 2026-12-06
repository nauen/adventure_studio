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

### Isolierter Stock-Nachweis (noch kein Studio-Autorenablauf)

[Der native Test](https://github.com/nauen/adventure_studio/actions/runs/47664438433/artifacts/15994541436)
spielt das [bereits kompilierte Spiel](https://github.com/nauen/adventure_studio/actions/runs/47664090912/artifacts/15993915930)
ohne Änderung der beiden Spieldateien erneut. Dieselbe Meldung zeichnet
2.204 sichtbare Pixel am ausdrücklich gesetzten Ort (120, 76) und 1.512
am Standardort. Die erste Meldung verschwindet selbst, beide
NPC-Ausschnitte bleiben pixelgleich, beide bisherigen Enden und der
Kontrollspielstand bleiben erhalten. ZIP-SHA-256:
`feac8da6be61904a46093325699f7ea9d71e10d3c5659473bd18cb29c1f1ac76`.

Der Diagnose-Scriptpatch gehört nicht zum Studio-Export. Reguläre
Bedienung, Speichern, Wiederöffnen und Ausgeben derselben Projektdatei
sind der nächste Nachweis. Diese Probe belegt weder dauerhaft gespeicherte
Textvorgaben noch andere Ausgabekanäle.

### Gespeichertes Modell und regulärer Export (Browser noch offen)

[Modell-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/47669708791/artifacts/15996298781):
Die normale Projektdatei enthält beide Meldungen vor und nach dem Öffnen;
der reguläre Export wurde ohne Quellpatch gebaut. Im unveränderten
ScummVM erscheinen beide Meldungen in unterschiedlichen Positionen
(2.204 bzw. 1.512 Pixel) bei identischen NPC-Bildern. Beide bisherigen
Enden und der Kontrollspielstand bleiben erhalten. ZIP-SHA-256:
`16f0a1d3a9b59aaf0141fb6b07785195d0b0bc3227e2e942931b381334c2c3c4`.
Das Anlegen und Wiederöffnen direkt im normalen Browser-Editor bleibt offen.
