# Nächste ScummC-Abnahmen: alternative Audiospuren und Zeichensätze

Dieser Vertrag trennt den belegten Studio-Workflow von noch offenen Optionen.
Er betrifft den eingefrorenen [ScummC-Quellstand](https://github.com/AlbanBedel/scummc/tree/2f61ce0f7b5051e920876dc4b71935dc99f38fff)
und SCUMM v6. Die nachfolgenden Testfälle sind **offen**, nicht bereits abgenommen.

## Geräteton: `soun`

**Vorhanden:** MIDI als Raummusik und VOC als digitalisierter Effekt oder Stimme.
**Nächster vollständiger Studioweg:** für dieselbe Sound-ID mehrere Gerätevarianten
importieren, im Projekt speichern und beim Laden mit eindeutigen Formaten anzeigen.
Keine Konvertierung einer ungeprüften Eingabe in ein anderes Geräteformat vortäuschen.

| Eingaben in ScummC | Struktur | Laufzeit-Nachweis |
| --- | --- | --- |
| `-midi` | `SOUN → MIDI`, exklusiv | Eine ausgewählte Partitur in Station 7 starten und stoppen, mit MIDI-Ausgabe; bei PC-Speaker wird diese Ressource nicht erwartet. |
| `-gmd`, `-rol`, `-adl` | `SOUN → SOU → GMD / ROL / ADL` | Unterschiedlich erkennbare Varianten auswählen; jeweils General MIDI, MT-32 und AdLib mit dokumentierten Treibern getrennt prüfen. |
| `-spk` | `SOUN → SOU → SPK` | Ein eigenes Erkennungsmotiv mit PC-Speaker abspielen; anderes Profil darf den SPK-Block nicht stillschweigend als General MIDI wiedergeben. |
| `-voc` mit Gerätevarianten | zusätzlicher `SBL` im selben `SOU` | Nachweis, welche Variante bei zwei Treibern abgespielt wird. Bereits angenommene Einzel-VOC- und Dialogstimmen bleiben unverändert. |

Der native Konverter wählt bei gesetztem `-midi` den separaten Layoutzweig;
deshalb in der Studio-Vorschau eine Kombination aus `-midi` und anderen
Formaten klar ablehnen. In `SOU` lädt ScummVM einen passenden Teilblock nach
Gerät und Priorität. Ein Mehrgeräte-Sound ist kein Mischer. Bevor ein Studio-Weg
als abgenommen gilt: Quell- und gespeicherte Byte-Hashes, genaue native Chunkfolge,
gewählter Audiotreiber und tatsächliches Signal im exportierten Spiel belegen.
Die vorhandenen Station-7-Wege und beide Enden bleiben Regression.

[ScummC-Implementierung](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/soun.c#L116-L220)
· [ScummVM: Teilblöcke und Gerätauswahl](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/sound.cpp#L1625-L1740)

## Eigene Schrift: `char`

**Vorhanden:** Die automatische Text-/Sprachschrift aus gerasterten Glyphen.
**Nächster vollständiger Studioweg:** eine eigenständige Schrift oder ein
Bitmap-Zeichenblatt importieren, Schriftzeichen samt Zuordnung sehen, für
Untertitel oder GUI zuweisen, speichern und ohne externe Nachbearbeitung exportieren.

- In Leuchtturm das vorhandene Untertitelprojekt verwenden. Eine sichtbar
  abweichende Testglyphe mit Umlaut prüfen, dazu Dialogton, Zeichenabstand und
  unveränderte Standarddarstellung ohne die neue Schrift.
- BMP-Eingabe mit Startindex sowie CHAR-Eingabe und CHAR-Ausgabe unterscheiden;
  Bitmap-Ausgabe als eigener Rundlauf. Für Freetype-Dateien die wirksame
  Größe/Auflösung dokumentieren und zu große Glyphen vor dem Export melden.
- NUT nur als mögliche Quelle der Konvertierung prüfen. Das Ziel bleibt eine
  v6-CHAR-Ressource; ein NUT- oder v7-Laufzeitexport ist nicht erforderlich.

[ScummC: Eingabe-, Ausgabe- und Darstellungsoptionen](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/tools/char.xml)
