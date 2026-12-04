# V6-Autorenpfad: Native Z-Maske wieder als Bild bearbeiten

[ScummC zpnn2bmp](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/tools/zpnn2bmp.xml)
nimmt einen einzelnen ZP0n-Block und dessen bekannte Breite und Höhe.
Bits werden spaltenweise komprimiert; 0 ist schwarz und lässt die Figur
sichtbar, 1 ist weiß und verdeckt sie. Der Export soll als tatsächlich
lesbares 1-Bit-BMP und als direkt im Studio importierbare PNG verfügbar sein.
Das ursprüngliche Werkzeug liefert die gleichen Bildpixel in einem
8-Bit-BMP mit zwei Palettenplätzen. Nicht Identität der zwei verschiedenen
BMP-Verpackungen, sondern jede Bildposition und beide Palettenfarben
vergleichen.

## Bereits aus dem Referenzspiel geprüft

Aus dem
[abgenommenen Leuchtturm-Export](https://github.com/nauen/adventure_studio/actions/runs/47120175207/artifacts/15731214635)
stammt das unverschlüsselte `ZP01` der Maschinenkammer (einziger solcher
Block der XOR-dekodierten `tentacle.001`, Offset 6048, Länge 264).
SHA-256 des Blocks: `d962ba0110999336409c17dc3d06711f8500125b4614452a1ebeb1fb6787043c`.
Der Decoder liefert 320×200 und 7.616 verdeckende Pixel. Alle 64.000
entpackten 0/1-Werte stimmen bytegenau mit `MachineRoom` in der nativen
`game/project.json` überein. Lokale Tests prüfen zusätzlich
Null-/geteilte Offsets, wiederholte und wörtliche Streifen, beschädigte
Länge, Fehlverweise, Ausgabe und begrenzte Entpackung.

## Abnahmekriterien

- Native Einzelmaske öffnen, Breite/Höhe angeben oder aus dem ausgewählten
  Raumbild übernehmen, Ergebnis anzeigen. Ein optimierter gemeinsamer
  Streifen bleibt legal; beschädigte Daten nicht still überlesen.
- Den unveränderten Block parallel mit dem festgelegten Original
  `zpnn2bmp` dekodieren. Original-Ausgabe als indizierte 8-Bit-Datei
  lesen, nicht mit Bilddecodern, die eine solche Zwei-Farben-Tabelle als
  1-Bit interpretieren. Die Vorschau sowie beide Downloads im Browser
  pixelgenau vergleichen.
- Den verlustfreien PNG-Download mit dem normalen Maskeneditor wieder
  einlesen, vorschauen, speichern und frisch öffnen. Die Maschine,
  Maskenzuordnung, Abspielpfade, beide Enden und die native Verdeckung
  müssen im gleichen Projekt erhalten bleiben. Die Standalone-Konvertierung
  liest auch ZP05–ZP09; das ist keine Zusage, dass stock ScummVM v6 diese
  Ebenen im Spiel zeichnet. Keine automatische Maske ohne Bestätigung
  ins Projekt schreiben.

[Originalwerkzeug und Studio-Ausgaben](https://github.com/nauen/adventure_studio/actions/runs/47272825542/artifacts/15811813695)
stimmen für diese Maske an jeder der 64.000 Bildpositionen überein.
Der native Block, das 8-Bit-Original, das Studio-kompatible 1-Bit-BMP,
die verlustfreie Studio-PNG und der Vergleichsbericht liegen zusammen.


## Im bestehenden Studio-Projekt und ScummVM abgenommen

Der [tatsächliche Browser- und Spielnachweis](https://github.com/nauen/adventure_studio/actions/runs/47273600690/artifacts/15811923751) öffnet
das bisherige Leuchtturm-Projekt und setzt dessen Maske vorübergehend
auf transparent. Ein falsches Maß (319 Pixel Breite) wird vor der
Übernahme abgelehnt. Die korrekte Vorschau und beide Bilddateien zeigen
wieder genau 7.616 verdeckende Pixel. Bloßes Prüfen lässt die noch
transparente Raumebene unverändert. Erst „Geprüfte Z-Ebene auf den Raum
anwenden“ stellt die Originalmaske wieder her. Speichern und frisches
Öffnen ergeben dieselben Projektdaten wie zuvor.

Das aus dem regulären Studio exportierte Spiel enthält den identischen
nativen ZP01-Block. Beide Spiel-Dateien stimmen in Browser und
ScummVM-Prüfung bytegenau überein; die beiden vorhandenen Endläufe
enden mit Status 0. Andere ZP0n-Quellen und die Übernahme in eine
Objektmaske bleiben eigene Nachweise.
