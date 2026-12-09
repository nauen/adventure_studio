# Gedanken über einer Figur anzeigen

Im bestehenden Interaktionseditor „Gedanken einer Figur anzeigen“ wählen,
Figur bzw. Spielfigur und Text eingeben. Die Zeile soll über der Figur
sichtbar sein, ohne ihre Sprechpose oder ihren Sprechablauf zu starten.
Eine folgende gewöhnliche Zeile behält ihre normale Sprechbewegung.
Der Text ist keine VOC-Aufnahme und kein Bildtext im Raum.

[ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L28-L132)
verwendet `actorPrintBegin` bzw. `egoPrintBegin` für die Figur und
`actorPrintOverhead` vor `actorPrintMumble`. In
[ScummVM v6](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L3681-L3725)
setzt Overhead die Sprechbewegung wieder frei, Mumble unterdrückt sie.
`Begin` stellt die Vorgaben wieder her; `End` würde den Zustand als
Vorgabe speichern und wird hier nicht verwendet.

Abnahme: bestehenden Professor am Desktop bearbeiten, bei 430 px wieder
öffnen und denselben Export in unverändertem ScummVM prüfen. Der Gedanke
steht über der Assistentin, während ihr Mund geschlossen bleibt; ihre
folgende reguläre Zeile verwendet wieder beide Sprechbilder. Beide
bisherigen Professor-Enden bleiben intakt.

## Nachweis im regulären Studio

- [Chrome: Desktop, Wiederöffnung bei 430 px und Export](https://github.com/nauen/adventure_studio/actions/runs/48322906553/artifacts/16294905837).
- [Unverändertes ScummVM mit genau diesen Browser-Dateien](https://github.com/nauen/adventure_studio/actions/runs/48327596439/artifacts/16296524437):
  Der gedachte Satz erscheint über der Assistentin. In 50 beobachteten
  Bildern bleibt ihr Mund geschlossen. Die anschließende gewöhnliche Zeile
  zeigt wieder die offene und geschlossene Sprechpose. Beide bisherigen
  Professor-Enden bestehen. Die Spielfigur ist im Quelltest abgedeckt,
  aber nicht Teil dieses nativen Spielnachweises.
