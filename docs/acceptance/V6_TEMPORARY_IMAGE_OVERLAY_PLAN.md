# Temporäres Bild über dem Spiel anzeigen

**Eigenständiger Autorenweg:** Eine transparente Grafik im laufenden
Spielbild an einer Bildschirmposition für eine kurze Szene anzeigen, etwa
ein Instrumenten-Overlay. Ein Klick außerhalb des Bilds bleibt ein
gewöhnlicher Spielklick; das Bild wird kein anklickbares Raumobjekt.
Die Grafik erscheint über einer davor laufenden Figur, wandert bei einer
Kamerabewegung nicht mit und hinterlässt nach Ende, Escape oder Raumwechsel
keine Bildreste. Das ist weder ein festes Raumobjekt noch ein Farb-Rechteck.

## Nachgewiesener Quellvertrag, noch keine Studio-Abnahme

- [Gepinntes ScummC: enqueueObject, Kernel 119](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L1020-L1023).
  Die [klassische v6-Laufzeit](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/object.cpp#L1749-L1839)
  verlangt ein vorhandenes natives Objektbild mit `BOMP`; ein gewöhnliches
  `SMAP` allein führt zum Laufzeitfehler. Der [gepinnte Bildschreiber](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/write.c#L466-L490)
  schreibt für ein Objektbild SMAP und Masken, aber kein BOMP.
- Das Bild wird [je v6-Frame nach der Ausgabe wieder entfernt](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/gfx.cpp#L551-L579).
  Für eine sichtbare Zeitspanne regelmäßig neu zeichnen, am Ablaufende
  aufhören. Im ersten Pfad Originalgröße und normale Darstellung ohne
  spezialisierten Schattenmodus. Kein einmaliger Aufruf mit anschließendem
  gewöhnlichem Warten: Das ergäbe nur ein Einzelbild.
- Die passende v6-BOMP-Kontrollgrafik hat einen asymmetrischen Umriss und
  ein transparentes Loch. [Zeilenblöcke](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/bomp.cpp#L45-L79)
  haben eigene Little-Endian-Längen; Transparenz ist beim
  [Compositing](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/bomp.cpp#L325-L336)
  Paletteintrag 255. Opaque Pixel mit Farbe an Index 255 deshalb anhand
  derselben Raum-Palette geeignet abbilden oder eine konkrete fehlende
  Palettenzuordnung erklären, nicht stillschweigend unsichtbar machen.
- Die [v6-`roobj`-Zwischenform](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_roobj.c#L1476-L1517)
  hat vor dem eigentlich verlinkten Raum ein Versionsbyte; darunter
  enthält `obim` den Objekt-RID im `imhd`. Der [Linker](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_ld.c#L670-L695)
  patcht an diesem Block nur den Header/Objekt-RID und bewahrt die Bilddaten.
  Die kleinste Probe ergänzt deshalb `BOMP` neben `SMAP` **vor** dem Linken;
  der bestehende Linker berechnet beide Ressourcenverzeichnisse. Eine
  [isolierte Prüfvorbereitung](../../tests/test_v6_bomp_overlay_roobj_probe.py)
  und drei lokale Tests prüfen das Paketformat, unveränderte Nachbarblöcke
  und den tatsächlichen ScummC-v6-Link. Im kompilierten Kontrollspiel fehlt
  BOMP; im Prüflink bleiben die 322 BOMP-Bytes exakt erhalten, alle übrigen
  Spielressourcen sind gleich und beide Indexdateien lassen sich prüfen.
  Die Probe verwendet Objekt-ID 40, weil der native Renderer nur
  [Objekt-IDs ab 30](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/object.cpp#L1792-L1806)
  verarbeitet. Beim Produktlink eine freie ID in diesem nativen Bereich
  sicherstellen; die ID gehört nicht in die Bedienoberfläche.
  Der [erste native Lauf](https://github.com/nauen/adventure_studio/actions/runs/48362243186)
  stoppte vor dem Startskript: Die isolierte Probe enthielt keinen
  obligatorischen GUI-Zeichensatz an Slot 1. Das ist kein Overlay-Befund.
  Die wiederholte Probe übernimmt den ungeänderten GUI-Zeichensatz aus der
  gepinnten ScummC-Vorlage; Encoder, Graft und native Aktion bleiben gleich.
  Im [zweiten Lauf](https://github.com/nauen/adventure_studio/actions/runs/48365419663/artifacts/16313778519)
  zeichnet unverändertes ScummVM 2.8 exakt 416 deckende Pixel, lässt 608
  transparente Pixel unverändert und stellt den Hintergrund pixelgenau
  wieder her. Das ist der isolierte Renderer-Nachweis, kein Studio-Beleg.
- Der nächste [Exportadapter](../../src/adventure_studio/scumm_screen_overlay.py)
  wählt nach ScummC-Symbolnamen, reserviert die benötigte Objekt-ID ab 30
  außerhalb der regulären automatischen Zuweisung und nutzt native
  `VAR_TIMER`-Ticks statt einer festen Zahl von Frames. Die gezielte
  [Wiederholung](https://github.com/nauen/adventure_studio/actions/runs/48366617179/artifacts/16314538778)
  bestätigt die automatisch zugewiesene ID 30, die unveränderte ID der
  regulären Requisite und 3,1 Sekunden Anzeige für drei native Spielsekunden.
  Transparenz und Hintergrund stimmen weiterhin exakt.
  Kein Rohdateneditor und kein geänderter Interpreter.

## Erster kleiner Laufzeitnachweis

Vorher, währenddessen und danach im identischen Export dieselben
Bildbereiche messen: Grafikfarbe und transparentes Loch, bestehende
Figurenbewegung und Klick, normalen Abschluss und Escape. Dann denselben
Frame-Test nach Kamera- beziehungsweise Raumwechsel. Erst wenn die native
Probe den Weg trägt, die normale Interaktionsaktion an vorhandene
Bildauswahl und Szenendauer anschließen; Desktop/430 px speichern und
wieder öffnen, denselben unveränderten ScummVM-Export abspielen.

## Nachweis im regulären Studio

[Browser- und Laufzeitbeleg](https://github.com/nauen/adventure_studio/actions/runs/48369006885/artifacts/16317491118): Im normalen Leuchtturm-Projekt wurde „Bild vorübergehend einblenden“ mit einem transparenten PNG, einer Bildschirmposition und fünf Sekunden Dauer gespeichert. Derselbe Export ist nach dem Wiederöffnen bei 430 px bytegleich. Unverändertes ScummVM zeigt die Bildform samt Loch und stellt den Hintergrund nach Ablauf und Escape pixelgenau wieder her. Beide Leuchtturm-Enden wurden mit diesem Export geprüft.

## Transparente Grafik aus einem Spielpaket wiederverwenden

Unter **Ressourcen im Spielpaket** einen Objektbildzustand wählen. Sind
Raumgrafik und transparente Einblendung beide vorhanden, werden sie
im selben Bildzustandsfeld getrennt angeboten. Die Einblendung als
indiziertes PNG mit der zugehörigen Raumpalette, eigenen Abmessungen
und transparentem Palettenplatz 255 herunterladen. Das gewöhnliche
Objektbild bleibt unverändert.

[Regulärer Studio-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/48873927372/artifacts/16569935972):
Beim Leuchtturm das undurchsichtige Raumbild und die transparente
Einblendung desselben Zustands getrennt heruntergeladen. Die Einblendung
im bestehenden Szenenschritt wiederverwendet, gespeichert und bei
430 px neu geöffnet. Beide Sitzungen lieferten dasselbe PNG mit 152
transparenten und 104 deckenden Pixeln. Der gesamte exportierte Spiel-ZIP
war bytegleich mit dem Original
(`d05f53066485ee820929d35fef0145a6ca64a1387733e97fe8d15686c03c3b32`).
Deshalb gilt [derselbe Stock-ScummVM-Spielnachweis](https://github.com/nauen/adventure_studio/actions/runs/48369006885/artifacts/16317491118)
auch für die wiederverwendete Grafik. Andere transparente Objektformate
oder abweichende Palettenbänke sind nicht mitabgenommen.
