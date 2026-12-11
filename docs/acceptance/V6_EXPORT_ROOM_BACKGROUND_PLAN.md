# Raumhintergrund aus einem gebauten Spiel weiterverwenden

**Vorbereitung; Browser- und Wiederimport-Nachweis offen.** Der vorhandene
Inspektor entnimmt einen unveränderten Raumblock. Ein Autor kann diesen
Block aber nicht direkt als normales Raumbild einsetzen. Für einen
gewählten Raum soll dasselbe Werkzeug zusätzlich die tatsächlich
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

**Abnahme.** Das vorhandene, zuvor nativ gespielte ZIP im normalen
Spielpaket-Inspektor bei 1440 und 430 Pixeln öffnen. Schleuse und einen
weiteren Raum wählen, jeweils als PNG herunterladen. Gleiche Indizes,
Farben und Abmessungen gegen die gespeicherte Quelle prüfen. Den
Schleusen-Hintergrund über den normalen indizierten Hintergrundimport
erneut zuweisen und Projekt speichern/neu öffnen. Keine geänderte
Raumgeometrie, Farbzuordnung oder andere Ressourcen. Einen Filterwechsel
prüfen: Ein alter Download darf nicht als Bild des neuen Raums erscheinen.
Vorhandene native Laufzeitevidenz für das unveränderte Quellpaket
wiederverwenden; einen neuen Lauf nur bei geänderten Exportbytes.
