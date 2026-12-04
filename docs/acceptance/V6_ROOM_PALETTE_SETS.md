# V6-Autorenweg: zwischen benannten Raumpaletten wechseln

Ein Raum kann aus demselben indizierten Hintergrund beispielsweise
einen Tag- und einen Nachtzustand anzeigen. Palettenplätze werden
gezielt überschrieben; nicht geänderte Plätze, Pixelindizes und
vom vorhandenen Export ausgerichtete Inventarfarben bleiben erhalten.
Der native Interaktionsschritt wählt einen Satz im aktuellen Raum;
Index 0 ist die ursprüngliche Palette.

[Der gepinnte ScummC-Reader und -Writer](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/write.c)
kennen eine PALS-Liste mit einem OFFS-Eintrag pro APAL, obwohl der
Raumcompiler nur einen aus dem BMP erzeugt. Die Offsets zeigen vom
OFFS-Nutzdatenbeginn direkt auf RGB-Daten. Der [Stock-Interpreter](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/palette.cpp)
wählt daraus den nullbasierten Index. In v6 werden fast weiße obere
Einträge beim Farbsetzen nicht in jedem Fall übernommen; deshalb
die tatsächlich sichtbare Farbe separat messen.

**Abnahme:** In der vorhandenen Leuchtturm-Werkstatt
zwei benannte Sätze anlegen, im Editor Vorschau und unterschiedliche
Palettenplätze prüfen, per Pull wechseln und wieder die Grundpalette
wählen. Die neue Palette muss am selben Hintergrundpixel sichtbar
sein; eine separat gemessene Kontrollfarbe bleibt identisch. Gespeichertes Projekt erneut öffnen, die verlinkten
Palettensätze in der exakten Browser-Datei nachmessen, denselben
Export in Stock ScummVM spielen und beide alten Endläufe erreichen.

Raumeditor, Projekt-Persistenz, Raumobjekt-Export und Interaktionsschritt sind implementiert.
Ein APAL aus dem [exakten Leuchtturm-Export](https://github.com/nauen/adventure_studio/actions/runs/47249980051/artifacts/15800050630)
mit zwei zusätzlichen Farben wurde lokal durch den unveränderten
ScummC-Reader und -Writer gelesen und bytegleich geschrieben
(SHA-256 ca332038f479f0b74cd6347ebbcea9444ee941af738505d5715f8b2f3712660f).
[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47255545475/artifacts/15805190452) belegt Vorschau, Speicherung, Wiederöffnung und
drei bytegenau verlinkte Palettentabellen. [Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47255545475/artifacts/15804426727)
zeigt im exakt gleichen Spiel Nacht, Morgen und Ausgangsfarbe an
demselben Hintergrundpixel; der separate Kontrollpixel bleibt gleich.
Escape verkürzt den Ablauf und steht wieder auf der Ausgangsfarbe.
Beide ursprünglichen Endläufe endeten mit Exitcode 0.

Wechsel bei aktivem Farbzyklus und absichtlich gemeinsam umgefärbte
Vordergrundobjekte sind gesonderte Abnahmefälle.
