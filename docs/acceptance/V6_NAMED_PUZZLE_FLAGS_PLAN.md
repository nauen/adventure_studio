# Benannte Ja/Nein-Spielzustände

**Belegter Teil von 2-V6; die vollständige Pflichtabnahme bleibt offen.**
Für Rätselzustände wie „Siegel geprüft“ und „Generator bereit“ soll der
Autor im bestehenden Editor einen benannten Ja/Nein-Zustand setzen und
als Bedingung verwenden. Zahlenwerte bleiben unverändert. Kein
Expertenmodus, keine Adressfelder und keine neue Skriptsprache.

Im aktuellen Modell gibt es numerische Spielvariablen mit Vergleichswert.
Damit lassen sich ähnliche Rätsel bauen, aber es gibt keine getrennte
binäre Variable mit eigener nativer Speicherung. Zuerst eine benannte
native Fähigkeit vollständig verfügbar machen, nicht auf jedes
Sprachkonstrukt eine eigene Bedienoberfläche setzen.

## Kleinste vollständige Lösung

- Im bestehenden Interaktions- und Hintergrundablauf-Editor eine
  benannte Spielmarke setzen oder zurücksetzen. Bestehende
  Marken in Bedingungen verständlich als „gesetzt / nicht gesetzt“
  anbieten, auch innerhalb vorhandener UND-/ODER-Gruppen.
- Standard ist „nicht gesetzt“. Auswahl, Speichern und Wiederöffnen
  unterscheiden Marke und Zahl; vorhandene Zahlen werden niemals
  still umgewandelt. Gleichlautende oder kollidierende Symbole dürfen
  keine fremden Werte überschreiben. Ein alter Export ohne Marke
  bleibt unverändert.
- Derselbe Projektzustand muss bei einem Raumwechsel und im nativen
  Speicherstand erhalten bleiben. Eine neue Partie startet mit
  ungesetzten Marken. Keine arithmetischen Operationen oder
  Formatierung für eine reine Ja/Nein-Marke anbieten.

## Native Vertragspunkte

- Der [gepinnten ScummC-Grammatik](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L360-L376)
  zufolge ist `bit Name;` eine getrennte Ressource, im
  [Road-Bootstrap](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/examples/road/common.scc#L23-L33)
  bereits für Eingabe und Zeiger benutzt. Eigene Symbole vom Linker
  zuweisen lassen, nicht bekannte Engine-Adressen überschreiben.
- [Der Linker liest die höchste Bitadresse und rundet den Platzbedarf auf Bytes](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_ld.c#L1208-L1226).
  [Stock ScummVM liest und schreibt einzelne Bits](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script.cpp#L805-L817)
  und [schreibt den Bitpuffer in den Spielstand](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/saveload.cpp#L1978-L1982).
  Den nutzbaren Bereich aus dem tatsächlich gelinkten Paket prüfen,
  nicht aus dem theoretischen Adressfeld übernehmen.

## Gezielte Abnahme

In einer Station-7-Kopie eine Marke regulär anlegen und eine zweite Marke
sowie einen existierenden Zahlenwert als unabhängige Kontrolle behalten.
Eine Interaktion darf am Anfang nicht freigeben, nach Setzen auch nach
Raumwechsel freigeben und nach Rücksetzen wieder sperren. Speichern im
gesetzten Zustand und nach Rücksetzen laden; ursprüngliche Freigabe und
beide Kontrollen müssen wieder stimmen. Dieselbe Projektdatei normal am
Desktop und bei 430 px speichern und bytegleich exportieren. Im verlinkten
Paket Bit- statt Wortzugriff und korrekte Bitpuffergröße feststellen; den
Spieltest in unverändertem ScummVM ohne handgeänderte Dateien ausführen.
Beide vorhandenen Enden und der Kontrollspielstand bleiben erhalten.

## Nachweis im regulären Studio

[GitHub Actions 49100120414](https://github.com/nauen/adventure_studio/actions/runs/49100120414/job/151036074080)
hat in Chrome „Siegel geprüft“ und „Backup“ über den normalen
Interaktionseditor angelegt, gesetzt und zurückgesetzt. Eine Regel
kombiniert „Backup gesetzt“ UND „Siegel geprüft nicht gesetzt“.
Die gespeicherten Desktop- und Handy-Projekte sind bytegleich;
der erneut erstellte Export bei 430 px stimmt exakt mit dem Desktop-Export
überein (SHA-256 `6c580beb04be3609fccb2ffc1bcf6aa162048ced20769caf7828d841d9c5fd35`).

Im unveränderten ScummVM zeigt das reguläre Station-7-Spiel zunächst
Open → Close → Pull → LookAt. Der native Zwischenstand wird tatsächlich
gespeichert und geladen; nach Rückkehr in den Raum bleibt die kombinierte
Bedingung erfüllt. Beide bisherigen Enden und der Kontrollspielstand
bleiben erhalten. Das [Testartefakt](https://github.com/nauen/adventure_studio/actions/runs/49100120414/artifacts/16670846752)
enthält beide Exporte, Projektdateien und den Laufzeitnachweis.
Der [getrennte Linkernachweis](https://github.com/nauen/adventure_studio/actions/runs/49094258928/artifacts/16667184014)
belegt den nativen Bit- statt Wortzugriff und die unabhängige Zahl.
Getrennt offen bleiben die Abfrage direkt in einem Hintergrundablauf,
feste native Adressen und die vollständige Pflichtabnahme 2-V6.
