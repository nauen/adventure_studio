# Professor: Änderungen vor der Übernahme verstehen

**Vorbereitung zur Abnahme 4-KI und 4-PLAY, keine Abnahme.** Kleine
Probe am bestehenden Professor-Spiel. Die Assistentin beantwortet die
Frage zum Labor nur, wenn der Spieler das vorhandene Notizbuch besitzt.
Das Projekt behält Figuren, Kostüme, Bilder und bisherige Lösungswege.

1. Im normalen Reiter „KI-Story-Regie“ den Wunsch eingeben. Die
   Vorschau nennt die Figur, den Gegenstand, die neue Auswahl im Dialog
   und die genaue Dialogzeile. Ein Download aus dieser Vorschau muss
   weiterhin exakt den unveränderten kombinierten Stand enthalten.
2. Eine Dialogzeile berichtigen oder den Vorschlag ablehnen können.
   Erst nach neuer Vorschau bewusst übernehmen. Beim Übernehmen erneut
   den aktuellen gemeinsamen Stand prüfen, nicht nur den Story-Löser.
3. Negativprobe: „Entferne das Foto.“ Der Story-Löser findet noch einen
   anderen Weg, aber das aus dem Studio stammende Use-Rätsel der Zeugin
   wird beschädigt. Keine übernehmbare Vorschau erzeugen. Einen vorher
   noch offenen Vorschlag nicht als den gerade geprüften anzeigen.
4. Übernommenes Projekt speichern, neu öffnen und regulär exportieren.
   Stock ScummVM zeigt dieselbe Auswahl nur mit Notizbuch. Die
   bisherige Foto- und Archivroute samt Enden bleiben spielbar.

Im Browser ersetzt eine deterministische Antwort nur den externen
Anbieter. Die reguläre Oberfläche, Speicherdatei und der native Export
werden nicht ausgetauscht. Keine Schlüssel oder externen Inhalte für
die Abnahme.

## Verifizierter Teilablauf auf dem Vorbereitungszweig

[Normaler Chrome-Ablauf](https://github.com/nauen/adventure_studio/actions/runs/47675681609/artifacts/15998192621):
Vorschau nennt Assistentin, Notizbuch, Antwort und genauen Text; der Autor
verwirft einen Vorschlag, holt ihn neu ein und korrigiert die Dialogzeile.
Der Download der Vorschau ist weiter exakt das alte Projekt. Erst nach
Prüfung und Übernahme ist die korrigierte Zeile im frisch geöffneten
Projekt und im normalen Spiel-Export enthalten. Die Entfernung des Fotos
bleibt nicht übernehmbar, weil sie eine vorhandene native Rätselbindung
beschädigt.

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47675902880/artifacts/15999580102)
prüft genau diesen Download (ZIP-SHA-256
`51605de7b3a138661e67c523bd7f3d66357965091017ab63a4f8635e3679a44c`).
Die neue Antwort ist ohne Notizbuch nicht auswählbar, mit Notizbuch
sichtbar (240 Pixel) und zeigt eine eigene Frage und Antwort. Das
Notizbuch bleibt im Inventar. Beide bisher geprüften Ausgänge
(durchgehend und mit Speicherstand) enden erfolgreich.

Dieser Nachweis betrifft die Dialogbearbeitung in der Vorschau mit
festem Anbietertest, nicht die gesamte KI-Produktphase. Weitere
Ressourcenarten, Produktionsanbindung des Anbieters und Integration
nach den vorherigen Pflichtabnahmen bleiben separat.

### Erneuter Chrome-Nachweis nach Integration der Phase-2-Platzierung (#711)

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47710635308/artifacts/16013146263)
prüft auf dem Vorbereitungszweig erneut Verwerfen, Übernehmen, Öffnen und Exportieren.
Gespeicherte Projektdatei und Spiel-ZIP sind bytegleich zum oben geprüften Export;
beide Spieldateien stimmen direkt mit den Dateien des ScummVM-Artefakts überein.
Dieser Lauf ist keine zusätzliche Pflichtabnahme und bleibt außerhalb von main.

### Noch offen: ein vorhandenes Raumbild nachvollziehbar zuweisen

Der nächste Ressourcenfall ist ein bereits im Studio verfügbares alternatives
Bürobild. Der Vorschlag darf nur auf eine tatsächlich vorhandene Datei bzw.
ihren geprüften Inhalt verweisen, keine Bilddatei erfinden, nachladen oder
ersetzen. In der Vorschau sind altes und neues Bürobild samt Ziel erkennbar.
Bei unbekannter Datei oder abweichendem Hash keine Übernahme erlauben; nach
Ablehnen bleiben sämtliche Räume gleich. Nach gezielter Übernahme müssen im
neu geöffneten Projekt und im identischen nativen Export die veränderten
Büropixel sichtbar sein, während Flächen, Rätsel und beide Enden erhalten bleiben.

Vorbereiteter Negativtest: Ein gültig aussehender Hash allein ermöglicht dem
Story-Löser zwar weiterhin einen Weg, ist aber keine belegte exportierbare
Ressource. Die kombinierte Prüfung lehnt eine solche Änderung ausdrücklich ab.
Die positive Zuordnung einer realen Ressource und die Browser-/Spielabnahme
sind noch offen.

Die getrennte Büro-PNG-Probe nutzt den regulären Import an einem Entwurf:
Nur ein 32 × 32 Pixel großes Bildfeld ändert sich. Geometrie, Laufbereiche,
Hotspots, Z-Masken und Figuren bleiben unverändert. Selbst mit dem SHA-256
dieser real geprüften PNG weist die aktuelle KI-Prüfung die Referenz ab:
Der Import speichert fertige Raumpixel, aber keine Zuordnung von Asset-ID
zu nachgewiesenen Quelldaten. Für die spätere Abnahme müssen genau dieser
positive Pfad und ein absichtlich falscher Hash unterscheidbar sein.

Der reguläre Quell-Export der Bildprobe liefert dieselben Skripte,
Zielbedingungen und sonstigen Nicht-Bilddateien. Ein ergänzter
Palettenplatz ändert auch die Bytes einiger indizierter Sprite-BMPs.
Nach Auflösen der Palette bleiben dort RGB-Pixel und transparente
Flächen gleich; sichtbar ändert sich nur das markierte Feld im Büro.
Die spätere Abnahme soll daher Bilder, Transparenz und Spielpfade
vergleichen und nicht fälschlich das gesamte veränderte ZIP auf
Bytegleichheit mit der alten Version prüfen.

Der vorbereitete Anbieteranschluss verwirft die alte Vorschau, wenn
der neuere Auftrag keinen Anbieter erreicht oder einen HTTP-Fehler
erhält. Der Formularnachweis verwendet einen lokalen SDK-Ersatz:
eine gültige Antwort, anschließend Verbindungsfehler und HTTP 429.
Das Formular gibt jeweils keine übernehmbare Vorschau zurück und
zeigt keine internen Fehlerdetails. An den Ersatz gehen nur der
Story-Entwurf und der ausdrücklich eingegebene Wunsch, keine
nativen Figuren-, Bild- oder Tondaten. Kein externer API-Aufruf.

### Ressourcen-Zuordnung: kleinster nächster Vertrag

Für den ersten Ressourcennachweis genau einen lokalen PNG-Kandidaten für
das betreffende Büro verwenden, keine Asset-Bibliothek und kein
Nachladen aus Datei- oder Internetadressen der Modellantwort. Der Autor
stellt ihn bereit; die Vorlage nutzt den vorhandenen PNG-Import auf einem
separaten Entwurf. Die Anbieteranfrage braucht nur den Zielraum und den
lokal geprüften, undurchsichtigen Ressourcenbezeichner, keine PNG-Bytes.
In der Vorschau dieselben Raum-PNGs wie im normalen Editor nebeneinander
zeigen. Auswahl und Ablehnung ändern die Projektdatei nicht.

Der lokal gebundene SHA-256 und Zielraum gehören zur Vorschau, nicht
bloß zum sichtbaren Dateinamen oder zum vom Anbieter vorgeschlagenen Hash.
Erneuter Upload desselben Namens, aktuelle Änderung am Zielraum oder
abweichende Zielraumzuordnung müssen die alte Übernahme sperren und eine
neue Vorschau verlangen. Erst das genehmigte Ergebnis atomar mit dem
übrigen Story-Vorschlag in den bestehenden Studio-Speicher geben. Kein
vorübergehend gespeicherter Dateipfad im Projekt; Wiederöffnen und Export
verwenden die vorhandenen kompakten, eingebetteten Raumpixel.

Der vorhandene Professor-Fixturetest belegt nun ausdrücklich zwei
gültig importierbare, aber unterschiedliche Büro-PNGs mit demselben Namen
und unverändertem Ausgangsprojekt. Er liefert die vorbereitete
Verwechslungsprobe, nicht bereits die implementierte Bindung im KI-Editor.

Die Probe enthält auch eine Änderung am Inventarraster während der
Vorschau. Das erneute Anwenden desselben geprüften PNG auf den aktuellen
Entwurf behält das Raster bei und liefert exakt dieselben Räume wie das
vorab geprüfte Bild. Eine bloße Übernahme des alten Gesamtentwurfs würde
das neue Raster verlieren. Nur unabhängige Änderungen dürfen so erhalten
bleiben; eine zwischenzeitliche Änderung am Zielraum verlangt weiterhin
eine neue Vorschau. Die Probe belegt den vorhandenen Import, nicht die
Übernahmefunktion der KI-Oberfläche.

### Vorbereitet: Bildbindung und Dialog als eine Änderung validieren

Der getrennte Test verarbeitet die beiden echten Büro-PNGs durch den
normalen Import. Die Annahme liefert zusammen den aufgelösten
Story-Entwurf und nur die genehmigte native Raumbearbeitung. Identischer
Name mit anderen Bytes, falsches Ziel, falscher Hash oder ein seit
der Vorschau veränderter Zielraum sperren die Annahme. Der alte
Projektstand bleibt bis zur Annahme unverändert; eine unabhängige
Rasteränderung bleibt nach Speichern und Wiederöffnen erhalten.
Der normale kombinierte Export verarbeitet das eingebettete Bild und
die neue Dialogoption ohne einen externen PNG-Pfad.

Der Dienst ist auf diesem Vorbereitungszweig getestet. Upload, sichtbare
Vorschau und Übernahme sind noch nicht an die reguläre Oberfläche
angeschlossen, und der geänderte Export ist noch nicht in ScummVM
durchgespielt. Daher bleiben 4-KI und 4-PLAY offen.

Die vorbereitete Vorschau fragt den Anbieter nur mit Raum-ID, lokaler
Ressourcen-ID und Inhalts-Hash an. Ein lokaler Testanbieter bestätigt,
dass weder Dateipfade noch PNG-Daten übertragen werden. Fehlt im Vorschlag
die ausdrückliche Bindung, entsteht keine übernehmbare Vorschau.

Die Vorher-/Nachher-Bilder entstehen aus denselben eingebetteten
Indizes und Paletten wie die normale Raumansicht. Die Probe erkennt
genau das geänderte 32 × 32-Feld. Ein inzwischen ersetztes Bild oder
ein geänderter Zielraum sperren auch diese Vorschau. Die Bilder sind
noch nicht in die KI-Oberfläche eingebunden.

### Vorbereitet: normaler Upload und atomare Übernahme

Im regulären KI-Tab kann der Autor ein eigenes PNG und den Zielraum
auswählen. Die sichtbare Gegenüberstellung verwendet das lokale,
tatsächlich exportierbare Raumbild. Der Änderungsvorschlag kann wie
bisher inhaltlich bearbeitet werden. Erneuter Upload desselben Namens
mit anderen Bytes macht die alte Vorschau ungültig und verhindert die
Übernahme. Eine unabhängige Änderung am Inventarraster bleibt erhalten.
Die Originaldatei wird nicht an den Anbieter gesendet.

Gezielte echte Gradio-Callbacks mit lokalem Testanbieter, keine
Browser- oder ScummVM-Abnahme für diesen kombinierten Vorschlag.
