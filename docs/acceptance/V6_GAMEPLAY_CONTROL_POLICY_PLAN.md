# Spielsteuerung über eine Interaktion hinaus ändern

In der normalen Interaktionsliste und in spielweiten Abläufen zwei
unabhängige Fähigkeiten anbieten: **Spieleingabe sperren/freigeben** und
**Mauszeiger ausblenden/einblenden**. Anders als bei den vorhandenen
Szenenoptionen hält die Änderung nach der auslösenden Interaktion an.
Eine automatisch ausgelöste Folgeaktion kann sie aufheben; der Spieler
darf zum Freigeben nicht auf eine bereits gesperrte Aktion angewiesen sein.
ScummVM-Menüs und Systemtasten sind nicht Teil der Spieleingabe.

## Native Grenze und bestehendes Verhalten

[ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L159-L170)
trennt die zwei Kanäle. Die
[v6-Engine](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L1283-L1318)
setzt bei den harten Befehlen den jeweiligen nativen Zähler auf 0 oder 1.
Weiche Befehle ändern ihn um 1. Der vorhandene temporäre Szenenpfad muss weiterhin
verschachtelte Sperren ausgleichen: ein hartes Freigeben innerhalb einer
laufenden Sperre würde diese zerstören. Eine erneute Anweisung mit demselben
Zielzustand darf nicht mehrfach auf den Zähler wirken.

Vor dem Studio-Export prüfen, an welchen Road-Einstiegen die Engine-Zähler
hart zurückgesetzt werden. Nur die autorisierte Basis-Einstellung ändern
und temporäre Restwerte beibehalten, auch wenn zwischen den beiden
Autorenaktionen eine reguläre Szene oder ein Raumwechsel liegt. Normale
Dialog-/Cutscene-Hooks sowie der bisherige Pfad ohne Einstellung bleiben
unverändert. Kein eigener Interpreter und kein Expertenmodus.

Roads [showCursor und hideCursor](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/examples/road/common.scc#L355-L397)
schalten im Original beide Kanäle gemeinsam und hart. Sie sind getrennt
von der neuen Autorenentscheidung als Ein-/Ausstiegs-Sperre zu behandeln.
Für Leitpfade mit der neuen Fähigkeit ist ein zusätzliches, wiederholbar
setzbares Haltesignal pro Kanal zu prüfen: Startzustand des betreffenden
Zählers und Road-Schalter getrennt erfassen, bei unverändertem Wunsch
kein zusätzliches Off/On ausgeben. Das muss im unveränderten ScummVM vor der
Produktfreigabe nachgewiesen werden; ein roher hart gesetzter Zähler mit
anschließendem ungeprüftem Hoch-/Runterzählen genügt nicht.

## Kleine Abnahme in Station 7

1. Am Statusfeld einen Vorgang starten, der die Spieleingabe sperrt und
   mit sichtbarem Zeiger endet. Den späteren Ausgleich in einem bereits
   benannten spielweiten Ablauf eintragen, nicht als Klick-Voraussetzung.
2. Nach Ende der auslösenden Interaktion gezielt Klick und Verb-Taste
   prüfen. Sie dürfen kein Folgesignal auslösen. Erst ein neuer Klick nach
   Freigabe tut das. Der währenddessen sichtbare Zeiger wird selbst gemessen.
3. Den Gegenfall mit ausgeblendetem Zeiger und weiterhin wirksamer Eingabe
   separat prüfen. Eine temporäre Sperre, die beim Freigeben bereits
   aktiv ist, muss bis zu ihrem eigenen Ende geschützt bleiben.
4. Normale UI speichern, bei 430 px laden und dasselbe verlinkte Spiel in
   unverändertem ScummVM abspielen. Beide Station-7-Enden und den
   Kontrollspielstand beibehalten. Nicht allein aus Zählerwerten auf
   sichtbares oder interaktives Verhalten schließen.

## Präzisierung der kleinsten Laufzeitlösung

Im [klassischen Laufzeitstart](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/scumm.cpp#L1977-L1978)
sind beide Kanäle 0. Die üblichen Road-Hooks dürfen beim Anzeigen und Verbergen
nur die eigene Sperre ändern, nicht den gespeicherten Autorenwunsch. Für
Projekte mit diesen Aktionen lässt sich die vorhandene Road-Basissperre
deshalb ebenfalls mit ausgeglichenem Soft-On/Off umschalten. Der bestehende
Road-Zustand bleibt für Mauswache und Satzsteuerung unverändert maßgeblich.
Je ein Autorenbit verhindert wiederholtes Abziehen und addiert die eigene
Einheit nur zurück, wenn sie vorher abgezogen wurde. Die temporären Regeln
behalten ihre bisherigen paarigen Befehle. Projekte ohne die neuen Aktionen
behalten ihren unveränderten Export. Der folgende Spielnachweis prüft
diese Trennung im unveränderten Interpreter.

Beide Felder sind im
[Interpreter vorzeichenbehaftet](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/scumm.h#L1238)
und werden im [Spielstand](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/saveload.cpp#L1465-L1470)
mitgespeichert. Die Abnahme gibt dieselbe Sperranweisung zweimal aus,
gibt einmal frei und versucht danach einen neuen Klick. Einen beim
Sperren gestarteten Ablauf die Freigabe ausführen lassen; die auslösende
Interaktion enthält dafür bewusst keine Warteaktion.

## Nachweis im regulären Studio

[Browser- und Laufzeitbericht](https://github.com/nauen/adventure_studio/actions/runs/48349450463/artifacts/16308289857):
Auf Desktop normal bearbeitet und bei 430 px wieder geöffnet; Desktop und
Mobil erzeugen denselben Export (SHA-256
`e6c6df39c7f119b671e9a06ce84a1c373b9eb977e624830e3b9678c1af71a290`).
Unverändertes ScummVM zeigt bei gesperrter Eingabe 300 Zeigerpixel und
verwirft Klick und Taste. Eine wiederholte Sperre wird einmal aufgehoben.
Mit ausgeblendetem Zeiger (0 Pixel) wirkt ein Klick weiterhin; das
Einblenden stellt die 300 Pixel wieder her. Eine automatische Freigabe
ändert währenddessen nicht die unabhängige temporäre Szenensperre. Beide
Station-7-Enden und der Kontrollspielstand bleiben erhalten. Speichern
während aktivem Autoren-Haltezustand wurde nicht eigens im Spiel geprüft.
