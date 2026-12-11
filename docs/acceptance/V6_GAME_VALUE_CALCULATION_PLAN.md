# Mit aktuellen Spielwerten rechnen

Der vorhandene Werteschritt kann
kopieren, einen Zielwert verändern oder die absolute Abweichung zweier
Werte bestimmen. Ein Rätsel soll auch zwei unabhängige Eingaben addieren,
subtrahieren, multiplizieren oder ganzzahlig teilen und das Ergebnis
in einen vorhandenen Wert speichern, ohne die Eingaben zu ändern.
In Station 7 berechnet die Wartungsroutine damit mehrere Prüfwerte.

- Im regulären Editor für Interaktions- und Hintergrundschritte
  **Spielwert berechnen** mit Ziel, Rechenart und zwei Eingaben anbieten.
  Vorhandene Auswahl für Zahl, Spielwert und Wertelistenplatz wiederverwenden.
  Rechenketten nutzen mehrere normale Schritte, keine freie Skriptsyntax.
- Die [ScummC-Grammatik](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L1566-L1584)
  enthält vier direkte Operatoren. [Stock ScummVM](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L870-L890)
  bricht bei Division durch null ab. Feste null beim Eingeben ablehnen;
  bei einem momentanen Teiler null oder ungültiger Listenposition bleibt
  der Zielwert unverändert. Listenbereiche prüfen, bevor eine Zelle gelesen
  wird, und negative Ganzzahldivision Richtung null prüfen.
- Abnahme: Im normalen Editor alle vier Rechenarten mit nicht vertauschbaren
  Werten speichern und nach Wiederöffnung bei 1440/430 px bytegleich
  exportieren. Im unveränderten ScummVM Ergebnisse `-7 + 3 = -4`,
  `-7 - 3 = -10`, `-7 × 3 = -21`, `-7 ÷ 3 = -2` sowie unverändertes
  Ziel bei einem Teiler null und ungültigem Listenplatz beobachten.
  Quellwerte, beide bisherigen Enden und Kontrollspielstand bleiben erhalten.


## Nachweis im regulären Studio

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48743695413/artifacts/16499898734):
Im Station-7-Editor wurden alle vier Rechenarten im Hintergrundablauf
und zwei geschützte Divisionen direkt an einer Interaktion angelegt.
Die vier Rechenschritte zeigen nach Wiederöffnung bei 430 Pixeln Ziel,
Eingaben und Rechenart wieder an. Die beiden normalen Exporte sind
bei 1440 und 430 Pixeln bytegleich (SHA-256
`38e840b116bbccc83500c73d5b48ec53738fff472ce4aeb3b979ab451a3346ba`).

Im nativen Spiel liefern −7 und der aktuelle Teiler 3 die Ergebnisse
−4, −10, −21 und −2. Ein aktueller Teiler null und ein ungültiger
Listenplatz lassen die bisherigen Zielwerte 17 und 27 unverändert.
Beide Station-7-Enden und der Kontrollspielstand bleiben erhalten.
Weder beliebig verschachtelte Formeln noch andere Operatoren sind belegt.
