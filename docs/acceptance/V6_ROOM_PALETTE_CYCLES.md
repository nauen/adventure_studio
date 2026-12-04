# V6-Autorenweg: Wasser und Licht mit Farbzyklen animieren

Im regulären visuellen Raumeditor einen Raum und einen zusammenhängenden
Palettenbereich wählen, den Farbwechsel bei einem vorgeschlagenen Tick
ansehen und den Zyklus speichern. Ein gespeicherter Zyklus kann bearbeitet
oder entfernt werden. Die Vorschau zeigt feste Bildpixel, deren RGB-Werte
wechseln, nicht eine neue Grafik oder ein gerendertes Video.

Der native Export verwendet den bestehenden CYCL-Vertrag: ScummC schreibt
die aus dem Tempo berechnete Frequenz; der v6-Interpreter leitet daraus
sein ganzzahliges Intervall ab. Die Vorschau rechnet dieselbe Rundung.
[Originaler ScummC-Writer](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_roobj.c)
· [Stock ScummVM: initCycl und cyclePalette](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/palette.cpp).

Die erste echte Spielprobe erkannte einen ungültigen CYCL-Index 112
und stoppte noch beim Raumstart. Der gepinnte Compiler bestimmt den
Index beim Schreiben aus einem bereits verworfenen Symbol. Deshalb
kompiliert der Studio-Export den restlichen Raum mit leerem CYCL und
schreibt die nativen, raumbezogenen Slots 1–16 deterministisch vor dem
Linken. Die ursprüngliche Studio-Quelle bleibt lesbar; die Korrektur
ist ein automatischer Schritt, keine manuelle Exportreparatur.
[Falscher Index im exakten Spiel](https://github.com/nauen/adventure_studio/actions/runs/47244327958/artifacts/15794180672).
[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47247720526/artifacts/15793868966) belegt Vorschau, Speicherung, Wiederöffnung und vollständige Rückkehr zum Ausgangsprojekt nach Entfernen. Im [exakten Stock-ScummVM-Export](https://github.com/nauen/adventure_studio/actions/runs/47248845837/artifacts/15798770630) durchliefen drei feste Wasserpixel je drei verschiedene Farben desselben Palettenbereichs; der Himmel blieb auf Pixelebene gleich. Beide bisherigen Endläufe erreichten Exitcode 0. Die Datei-Hashes stimmen mit dem Browserexport überein.

Dieses Paket schützt weiterhin Index 0 und die von Hotspot-Grafiken
verwendeten Plätze. Absichtlich mitanimierte Objektpaletten, überlappende
Zyklen und mit Scripts nachträglich veränderte Tempi sind separate native
Prüffälle, keine Behauptung über eine Engine-Sperre.

**Abnahme im bestehenden Leuchtturm:** Im Hafen die Plätze 18–21 bei
8 Ticks als Wasserzyklus auswählen. Vorschau ohne Speichern, Fehler bei
geschütztem Platz, Speichern, Wiederöffnung, exakter Export und Entfernen
mit identischem ursprünglichem Projekt. Das in Chrome bezogene Spiel
muss an einem festen Wasserpixel mehrere Farben des gespeicherten
Bereichs und am festen Himmelspixel unveränderte Farbe zeigen. Beide
vorhandenen Spielenden müssen im exakten Export erreichbar bleiben.
