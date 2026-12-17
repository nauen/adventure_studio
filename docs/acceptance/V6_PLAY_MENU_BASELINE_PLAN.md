# Spielmenü: Pause und neues Spiel als normale Autorenaktionen

**Grundfunktionen umgesetzt und im regulären Studio abgenommen.** Pause
und Neustart lassen sich als Aktionen an ein vorhandenes Verb bzw. ein
Raumobjekt hängen. Der Nachweis unten belegt beide Pfade in unverändertem
ScummVM. Weitere Menüvarianten sind kein Grund, diese Funktionen neu zu bauen.

| Autorenabsicht | Funktion | Was das Spiel sichtbar belegen soll |
| --- | --- | --- |
| Pause öffnen und unverändert fortsetzen | [`pauseGame`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L749-L755) | Die echte Pause erscheint. Nach normalem Fortsetzen arbeiten bestehende Verben weiter, Inventar und Raum bleiben unverändert. |
| Ein neues Spiel ausdrücklich starten | [`restartGame`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L749-L755) | Ein ausdrücklich gewähltes „Neues Spiel“ kehrt zum Startzustand zurück. Der zuvor erworbene Schlüssel ist nicht mehr im Inventar und kann erneut erworben werden. |

Auf v6 führen beide in getrennte
[Systemoperationen](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2748-L2763).
Pause ist nicht gleich der bereits vorhandenen Szenen-Zeitsteuerung.
Neustart ist eine Endaktion, kein Raumwechsel und kein Nacheinander mit
weiteren Schritten desselben Ablaufs. Im Test nie bestehende reale
Spielstände verwenden: eigener temporärer Save-Pfad wie bei der vorhandenen
ScummVM-Abnahme.

**Kleine Abnahme:** Zwei vorhandene Leuchtturm-Verb-/Objektaktionen in einer
Projektkopie verwenden; im gewöhnlichen Interaktionseditor anlegen,
bei schmaler Breite erneut öffnen und das unveränderte Spiel starten.
Pause und Neustart brauchen denselben normalen Editorpfad, aber eigene
Spielnachweise. Beide Referenzwege bleiben verfügbar. Keine Menügrafik als
Voraussetzung für diese Grundfunktionen.

**Abgrenzung:** `saveLoadThing` ist gemäß
[SCUMM-v6-Code](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2134-L2140)
ein temporärer Save/Load-Auftrag mit eigenen Argumenten. Der reguläre Studio-Weg und die getrennten Speicherdateien sind im
[Zwischenstands-Nachweis](V6_SCRIPTED_CHECKPOINT_PLAN.md) belegt. Das
allgemeine ScummVM-Speichermenü allein wäre dafür kein Nachweis. Verb-Gruppen, Audio beim Pausieren und weitere
Menüvarianten nicht vor die ersten fehlenden Grundfunktionen ziehen.

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48263876225/artifacts/16265620570): Push pausiert, Leertaste
setzt mit erhaltenem Schlüssel fort, Pull startet das Spiel neu.
Anschließend kann die Spielfigur den Schlüssel erneut erwerben; beide
bisherigen Endläufe bestanden. Ein nach Neustart gespielter Speicher-/
Ladelauf ist kein Nachweis für zuvor bestehende Speicherstände.
