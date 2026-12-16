# Raumhintergrund aus einem gebauten Spiel weiterverwenden

Der vorhandene
Inspektor entnimmt einen unveränderten Raumblock. Ein Autor kann diesen
Block aber nicht direkt als normales Raumbild einsetzen. Für einen
gewählten Raum liefert dasselbe Werkzeug zusätzlich die tatsächlich
gespeicherten Bildindizes mit seiner ersten Palette als PNG liefern.
Der Originalblock und die Filter-Downloads bleiben unverändert.

Der gepinnte [ScummC-Raumexport](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_roobj.c#L867-L880)
schreibt einen undurchsichtigen SMAP-Bildblock. Der
[Schreiber](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/code.c#L298-L360)
wählt pro Acht-Pixel-Streifen einen von vier Codecs.
[PALS](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/write.c#L386-L419)
enthält den Offset zur ersten Farbtabelle. Die Implementierung prüft
Blockgrenzen und dekodiert ausschließlich diese vier gepinnten
undurchsichtigen Familien; unbekannte Formate werden nicht als Bild
ausgegeben. Masken, Objektgrafiken, alternative Paletten und Fremdformate
sind nicht Gegenstand dieses Teilpakets.

Die lokale Probe liest das [echte Station-7-Archiv](https://github.com/nauen/adventure_studio/actions/runs/48743695413/artifacts/16499898734)
direkt und vergleicht alle vier Autorenräume mit dessen unverändert
gespeicherter Projektdatei: Kontrollraum, Service, Reaktor und die
640 Pixel breite Schleuse. Jedes Bild liefert exakt die gespeicherten
Indizes und alle ursprünglichen Farbeinträge. Das ist noch kein
Browser- oder Wiederimport-Nachweis.

**Prüfplan.** Das vorhandene, zuvor nativ gespielte ZIP im normalen
Spielpaket-Inspektor bei 1440 und 430 Pixeln öffnen. Schleuse und einen
weiteren Raum wählen, jeweils als PNG herunterladen. Gleiche Indizes,
Farben und Abmessungen gegen die gespeicherte Quelle prüfen. Den
Schleusen-Hintergrund über den normalen indizierten Hintergrundimport
erneut zuweisen und Projekt speichern/neu öffnen. Keine geänderte
Raumgeometrie, Farbzuordnung oder andere Ressourcen. Einen Filterwechsel
prüfen: Ein alter Download darf nicht als Bild des neuen Raums erscheinen.
Vorhandene native Laufzeitevidenz für das unveränderte Quellpaket
wiederverwenden; einen neuen Lauf nur bei geänderten Exportbytes.


## Nachweis im regulären Studio

[Browser-Nachweis und Dateien](https://github.com/nauen/adventure_studio/actions/runs/48748058488/artifacts/16501642259):
Bei 1440 und 430 Pixeln liest der normale Studio-Inspektor dasselbe
gebaute Station-7-Paket. Er lädt die Schleuse und den Serviceraum als
indizierte PNGs herunter. Je Raum sind die beiden PNGs bytegleich und
behalten alle Bildindizes, Originalfarben und Abmessungen. Die
Raumauswahl setzt den vorigen Download zurück.

Die Schleuse wurde im regulären Raumeditor wieder zugewiesen, gespeichert
und bei 430 Pixeln erneut geöffnet und exportiert. Außer dem Herkunftsmerkmal
und den explizit gespeicherten bisherigen Palettenplätzen blieb das
Projekt gleich. Die beiden nativen Spieldateien sind bytegleich mit
[dem zuvor in unverändertem ScummVM gespielten Original](https://github.com/nauen/adventure_studio/actions/runs/48743695413/artifacts/16499898734).
Daher gelten dessen beide Spielenden und Kontrollspielstand unverändert;
der neue Projektcontainer ist nicht mit dem alten Container gleichzusetzen.

## Hintergrund und Tiefenmasken gemeinsam wiederverwenden

Im Spielpaket-Inspektor einen Raum wählen und **Hintergrund und Tiefenmasken als ZIP herunterladen**. Die ZIP-Datei enthält das unveränderte indizierte Hintergrund-PNG mit erster verlinkter Palette und je eine Schwarz-Weiß-PNG pro vorhandener Tiefenmaske. Die PNGs lassen sich im normalen Raumeditor für Hintergrund und Verdeckung verwenden. Das Paket enthält keine Spiellogik, Objekte oder Laufbereiche. Einzelne PNG- und Originalblock-Downloads bleiben erhalten.

[Nachweis für Desktop und Handy](https://github.com/nauen/adventure_studio/actions/runs/49370240630/artifacts/16798078903): In Station 7 enthält das Paket des Serviceraums Hintergrund und eine Maske mit 7.616 verdeckenden Pixeln; die Schleuse hat nur einen Hintergrund. Wechseln des Raums entfernt den vorherigen Download. Nach Übernahme beider PNGs, Speichern und Wiederöffnen waren die Desktop- und Handy-Spielexporte bytegleich. Die verlinkten Spieldateien sind bytegleich mit [dem bereits in unverändertem ScummVM gespielten Paket](https://github.com/nauen/adventure_studio/actions/runs/49345194723/artifacts/16786053960); beide Enden und der Kontrollspielstand bleiben erhalten.
