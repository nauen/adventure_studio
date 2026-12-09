# Bestehende Linksausrichtung in zwei Textkanälen verifiziert

Kein neues Produktmerkmal und kein neuer Testlauf. Die sichtbaren Fälle
wurden bereits in Station 7 geprüft. Der erneute Abgleich verknüpft die
unveränderten Artefakte zusätzlich mit den beiden Compiler-Einträgen.

- **`printLeft`:** Normale Raummeldung mit eigener Bildschirmposition
  (120, 76). Das Ergebnis ist im selben Export der vom Benutzer
  eingegebene Text „RELAY READY“ am gesetzten Ort, gefolgt von einer
  eigenen Meldung am Standardort. Die Prüfschritte
  [Studio](https://github.com/nauen/adventure_studio/actions/runs/47672908116/artifacts/15997558061)
  und [ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47669708791/artifacts/15996298781)
  stimmen bei Speicherdatei, ZIP und nativen Spieldateien überein. Das
  geprüfte `tentacle.001` enthält `B4 FE 00 78 00 4C B4 41 B4 47 B4 4B`
  gefolgt von genau diesem Text. Bleibt „Teilbelegt“: automatische linke
  Ausrichtung der positionierten Meldung, kein frei gesetzter Standard.
- **`cursorPrintLeft`:** Normaler Bildtext mit eigener Bildschirmposition
  (120, 54). Der bereits sichtbare „RASTER LABEL“ blieb gezeichnet, während
  im anderen Kanal die Raummeldung lief. Die Prüfschritte
  [Studio](https://github.com/nauen/adventure_studio/actions/runs/47675880159/artifacts/15998039680)
  und [ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47676295313/artifacts/15998359288)
  berichten dieselben Hashes. Im geprüften `tentacle.001` steht
  `B5 FE 00 78 00 36 B5 41 B5 47 B5 4B` direkt vor diesem Text. Bleibt
  „Teilbelegt“: einfache Linksausrichtung bei gesetzter Position; die
  getrennt angebotene explizite Auswahl ohne Position ist hier nicht belegt.

Original-Archive gegen den GitHub-Digest geprüft, kompiliertes ZIP und
beide Mitglieder mit den Browser- und nativen Berichten abgeglichen.
Beide Station-7-Enden und der Kontrollspielstand waren in beiden
nativen Berichten erfolgreich. ScummC definiert
[Suboperation `0x47` als Left](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L40-L50)
und die [Kanäle B4 / B5](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L776-L779).
Kein Nachweis für gespeicherte Textstandards, Farbe oder andere Kanäle.
