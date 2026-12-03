# Fester Maßstab oder Perspektiv-Slot pro Walkbox

[ScummC boxedit](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/boxedit.c#L1795-L1836) unterscheidet einen festen Wert (1–255) und einen Slot (im Dateiformat Index 0–3 mit Bit 0x8000). Studio stellt Slot 1–4 dar; 255 bedeutet Originalgröße. Eine gültige gespeicherte Perspektivkurve bleibt beim Wechsel zu einem festen Wert unverändert. Die Auswahl betrifft nur die ausgewählte Box, nicht Geometrie, Masken, Routen oder andere Räume. [Stock ScummVM](https://github.com/scummvm/scummvm/blob/f7e4d1fe80cb7b9e2374f511d3bac626cb806d30/engines/scumm/boxes.cpp) weist Slots ohne unterschiedliche Anker zurück; Studio zeigt nur verwendbare Slots, auch bei importierten SCAL-Bytes.

## Abnahme vor Integration

Vorhandenen Leuchtturm mit importiertem Perspektiv-Slot in Chrome öffnen. Festen Wert an der Werkstattbox setzen, speichern, wieder öffnen, im Browser exportieren. Dann wieder denselben wirksamen Slot zuordnen und als zweites Spiel exportieren. Nur das Skalierwort der einen Box darf wechseln; beide SCAL-Blöcke und Routen bleiben identisch. Im unveränderten ScummVM denselben Ego-Kostümwinkel und dieselben Y95-/Y135-Positionen vergleichen: der feste Maßstab bleibt über die Tiefe konstant, der Slot ändert die dargestellte Figurengröße. Laufgrenze, Sicherungsrätsel und Ende bleiben wirksam. Kein Produktabschluss aus reinen Modelltests.

## Vorbereitungsstand

Die bisherigen Tests reproduzieren das Fehlen des Schaltens pro Box und prüfen anschließend dass nur die gewählte Box geändert wird, importiertes SCAL bytegleich bleibt und eine veraltete Raumauswahl nichts überschreibt. Die Autorenabhängigkeit zu #567 ist ausgeschlossen: keine Änderung an dessen eingefrorenem Stand.

## Abnahme

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47195371800/artifacts/15769747295) öffnete den gemeinsamen Leuchtturm, stellte in der Werkstatt einen festen Wert von 132 ein, speicherte und öffnete ihn erneut. Danach stellte derselbe Editor die ursprüngliche Perspektivkurve in Slot 1 wieder her. [ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47196304851/artifacts/15771891036) spielte genau die beiden Chrome-Exporte. Die verlinkten SCAL- und BOXM-Ressourcen blieben bytegleich. Die Figur zeigte in beiden Tiefen je 208 dunkle Pixel beim Festwert, beim Perspektiv-Slot 164 und 468. Beide Exportvarianten bestanden die unveränderten Endläufe ohne und mit Laden. Das ist keine Abnahme von unvollständigen Extrakten, Namensbearbeitung oder Undo.
