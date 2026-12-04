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
