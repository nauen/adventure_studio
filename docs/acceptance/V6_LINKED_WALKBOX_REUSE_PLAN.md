# Laufbereiche aus einem v6-Spielpaket weiterbearbeiten

**Vorbereitung, keine Studio-Abnahme.** Im vorhandenen Spielpaket-Inspektor
einen Raum wählen und seine Laufbereiche als eine Datei herunterladen.
Diese Datei im vorhandenen Laufbereichswerkzeug eines anderen Projekts
prüfen und ausdrücklich übernehmen. Kein neues Importmodell, kein
Nachbearbeiten von drei Dateien außerhalb des Studios. Geometrie, Routen,
Perspektive und reservierte Box 0 müssen zusammen aus demselben Raum kommen.

## Erstes reales Formatrisiko

Im [bereits gesicherten Station-7-Export](https://github.com/nauen/adventure_studio/actions/runs/48892711733/artifacts/16577828382)
enthält Raum 3 genau je einen BOXD-, BOXM- und SCAL-Block. Der vorhandene
Datei-Assembler kombiniert die drei Originalblöcke; vorhandenes Lesen und
Schreiben liefern dieselben 106 Bytes, SHA-256
`99a41396bfb1004931a0bf514399c0f65edd9d5aeea07daf8790bf1d8fcd1138`.
Der unveränderte Zielpfad des Laufbereichswerkzeugs nimmt das Bündel im
Modell für „Service“ an und gibt dieselben 106 Bytes wieder aus. Keine
Originaldatei wurde dabei geändert; Browser und Laufzeit sind noch offen.
Reproduzierbar mit `PYTHONPATH=src python scripts/probe_linked_walkbox_reuse.py recorded-baseline.zip`.

Die vier anderen Räume enthalten den [ungefüllten ScummC-Standardblock](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_roobj.c#L1566-L1574)
mit **20 Null-Nutzbytes**, nicht die 32 Nutzbytes der vollständigen
v6-Perspektivtabelle. Der aktuelle Austausch-Parser lehnt die Kombination
ab. Das Projektmodell enthält nur in „Service“ eigens angelegte
Laufbereiche; die Ersatzgeometrie der übrigen Räume ist die winzige
ScummC-Standardbox statt einer Autorenentscheidung. Dieses Ergebnis
schließt weder den Raum noch alle verkürzten Dateien
aus dem Ziel aus. In [ScummVM v2.9.0](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/room.cpp#L584-L611)
liest der klassische Pfad feste Acht-Byte-Sätze; deshalb nicht
beliebige kürzere Blöcke zulassen oder nicht vorhandene Perspektive
stillschweigend erfinden. Prüfen, ob der eindeutige Null-Standard in
Räumen ohne Perspektivreferenzen explizit als „keine Perspektive“
importiert und im erwarteten Ausgabeprofil erhalten werden kann; wenn
dieser Sonderfall nicht verlustfrei ist, ihn als solchen kennzeichnen
und die Original-Ressourcenentnahme weiter anbieten. Falsche oder
doppelte Begleitblöcke nie ignorieren.

## Kleine Abnahme

- Zwei echte Räume mit eindeutig verschiedenen Geometrien prüfen.
  Im Export-Inspektor pro ausgewähltem und geprüftem Raum nur dessen
  Blöcke verwenden; bei Raumwechsel alte Downloads verwerfen. Ein
  unvollständiges oder widersprüchliches Set darf keine .box-Datei
  aus Nachbarräumen oder leeren Ersatzdaten erzeugen.
- Am Desktop und bei 430 px dasselbe unveränderte Spielpaket öffnen,
  gleiches Original-Bündel herunterladen und mit dem bestehenden
  Laufbereichsimport übernehmen. Die Datei enthält dieselben
  BOXD-/BOXM-/SCAL-Blöcke statt neu berechneter Routen. Kanonischer
  Import schützt vorhandene Tür- und Rätselbindungen.
- Zielprojekt speichern/wieder öffnen, eine konkrete Laufgrenze oder
  Perspektive bearbeiten und mit seinem tatsächlichen v6-Export in
  unverändertem ScummVM prüfen. Für den ungefüllten Compiler-Standard
  Formaterhalt und unverändertes Bewegungsverhalten gesondert vergleichen.

Nur Export-Inspektor und Laufbereichsaustausch berühren. Kein neuer
Eingabe-, Hotspot- oder Interaktions-Dispatcher.
