# Spielmenü: Pause und neues Spiel als normale Autorenaktionen

**Grundlücke, nicht eine weitere Menüvariante.** Das Studio kann Spielverben
bereits anzeigen bzw. beschriften. Im regulären Editor fehlt dagegen ein
Pfad, die native Pause oder einen Spielneustart als Aktion eines vorhandenen
Verbs bzw. eines Raumobjekts anzulegen. In den Produktquellen existiert
kein entsprechender Emitter. Zuerst diese Grundaktionen mit dem bestehenden
Werkzeug liefern, nicht Menüfarben oder spezielle Verb-Slot-Varianten.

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
ein temporärer Save/Load-Auftrag mit eigenen Argumenten. Nicht als bereits
abgedeckt zählen, nur weil das allgemeine ScummVM-Speichermenü und Standard-
Spielstände funktionieren. Separat zuerst Bedeutung, Spielprofil und
gewollten Autorenweg prüfen. Verb-Gruppen, Audio beim Pausieren und weitere
Menüvarianten nicht vor die ersten fehlenden Grundfunktionen ziehen.

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48263876225/artifacts/16265620570): Push pausiert, Leertaste
setzt mit erhaltenem Schlüssel fort, Pull startet das Spiel neu.
Anschließend kann die Spielfigur den Schlüssel erneut erwerben; beide
bisherigen Endläufe bestanden. Ein nach Neustart gespielter Speicher-/
Ladelauf ist kein Nachweis für zuvor bestehende Speicherstände.
