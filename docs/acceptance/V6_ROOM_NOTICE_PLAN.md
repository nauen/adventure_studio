# Station 7: Eine Raummeldung, ohne dass jemand spricht

**Autorenablauf abgenommen.** Im normalen Interaktionseditor
„Raummeldung anzeigen“ auswählen und den Meldungstext eingeben.
Ohne Koordinaten erscheint er an der Standardposition. Für eine eigene
Position den Abstand von links und von oben angeben. Im Unterschied zur
gesprochenen Zeile braucht die Meldung weder eine Figur noch eine Aufnahme.

- [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47672908116/artifacts/15997558061): Am Statusfeld einen Entwurf anlegen und seinen
  Text ändern, eine zweite Meldung ohne eigene Position hinzufügen,
  speichern, beides in einer frischen Sitzung wieder öffnen und über den
  normalen Studio-Export ausgeben.
- [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47669708791/artifacts/15996298781): Derselbe Export zeigt den Text am
  gesetzten Ort (120, 76; 2204 sichtbare Pixel)
  und danach am Standardort (1512 sichtbare Pixel).
  Die erste Meldung verschwindet selbst, und beide NPC-Ausschnitte bleiben
  pixelgleich. Beide bisherigen Enden und der Kontrollspielstand bleiben
  erhalten. Projektdatei und Spiel-ZIP aus Chrome sind bytegleich mit
  den zuvor durch den Modelltest erzeugten und nativ geprüften Dateien.
- Export-SHA-256: `16f0a1d3a9b59aaf0141fb6b07785195d0b0bc3227e2e942931b381334c2c3c4`.
  Der Test verknüpft Speicherdatei, ZIP und beide nativen Spieldateien.

## Native Wirkung und offene Varianten

Das Studio erzeugt `printBegin`, bei eigener Position `printAt`
und Linksausrichtung, dann `print` und `waitForMessage`. Zum Schluss
lädt es den Standard für die nächste Meldung erneut.
[`printEnd` würde Vorgaben speichern](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L3471-L3509)
und wird für diese vorübergehende Einstellung nicht verwendet.
Der [SCUMM-v6-Textpuffer](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/actor.cpp#L3030-L3040)
begrenzt die kodierte Meldung auf 511 Byte plus Abschlusszeichen.
Kein Sprecher oder VOC; keine Übertragung auf die anderen Ausgabekanäle.
Farb-/Ausrichtungsvarianten, Übersetzung, dauerhaft geänderte Vorgaben
und zusätzliche Laufzeitkontexte sind separat zu prüfen.
