# Station 7: Ein Signal reagiert auf die tatsächliche Figurenposition

Nachgewiesener Teilablauf für 2-V6; die vollständige Abdeckung bleibt offen. Eine Figur kann
bereits im Studio versetzt oder losgeschickt werden. Eine Interaktion
soll die Grenze eines Bereichs sofort erkennen, ohne einen Timer, eine
Hilfsvariable oder eine Änderung des Wegenetzes zu benötigen. Anders als
„Actor auf Laufbox“ prüft die Bedingung, wo die Figur tatsächlich steht.

- Der festgeschriebene ScummC-Compiler exportiert
  [getObjectX und getObjectY (0x8D/0x8E)](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L275-L280).
  [Stock ScummVM v2.8](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/object.cpp#L1625-L1655)
  liest für eine Figur `getRealPos()` in Raumkoordinaten.
  Objektabfrage und Figur sind nicht identisch: Ein fehlendes Objekt kann
  -1 liefern. Dieser erste Pfad prüft nur benannte Figuren im aktuellen Raum.
  Keine Vermischung von Bildschirm-, Raum- und Sprite-Mittelpunktkoordinaten.
- Im regulären Editor Figur, horizontale oder vertikale Lage und
  die Trennlinie aus dem Raumkoordinatensystem auswählen. Handlungssprache
  „links von / ab“, „oberhalb / ab“ oder dieselben bestehenden
  Vergleiche mit klarer Achsenbezeichnung. Eine komplementäre Paarung
  muss sich exakt treffen, ohne gemeinsam auszulösen. Abwesende Figur
  erfüllt keine der beiden Bedingungen.
- Als Prüfinteraktion den freien Verbplatz „Close“ am Statuspanel im
  Technikgang verwenden. Das bisherige Push (Alarmquittierung), Pull
  (Verkleidung) und Open (Bewegungsbedingung) bleiben unverändert. Links
  und rechts der festen Trennlinie X=220 unterscheiden sich die beiden
  Anzeigen an einem vorhandenen Hintergrund-Palettenplatz; vor dem Alarm
  und am ursprünglichen Ziel den sichtbaren Wartungsroboter nachweisen.
- Für Y eine vorhandene Figur gezielt über die Schwelle führen oder
  mit der normalen Studioaktion versetzen. Die geometrische Abnahme
  erfordert eine echte Änderung unten/oben, nicht bloß eine geänderte
  Laufboxzuordnung. X und Y sind erst zusammen belegt, wenn beide
  Pfade tatsächlich über UI → Speichern → erneutes Öffnen → Export
  → unverändertes ScummVM geprüft sind.
- Ein Test des Grenzfalls genau X=220 bzw. Y=116 verlangt genau eine
  gewählte Variante; echte Raumkoordinaten aus einer gezielten
  ScummVM-Aufnahme oder einer unabhängig geprüften Autorenposition
  bestimmen. Beide alten Endläufe separat wiederholen.
- Rückmeldung/Marker gehören ausschließlich in das Referenzprojekt;
  kein projekt- oder spielbezogener Produktionscode.

## Abnahme

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47477582098/job/145540612488)
legt beide Vergleichspaare im regulären Editor an, speichert, öffnet sie
neu und verlinkt das gespeicherte Projekt. [Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47477582098/job/145545854578)
prüft dieselben Spieldateien anhand ihrer SHA-256-Werte. Die Figur ist
bei (287,75 / 135), an der im Editor gesetzten Grenze (220 / 116) und bei
(99,75 / 96) sichtbar. Beide Achsen prüfen die inklusive Grenze separat.
Die bisherigen Endläufe bestanden in einer unabhängigen Spielinstanz.
