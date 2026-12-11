# Mit aktuellen Spielwerten rechnen

**Vorbereitung, keine Studio-Abnahme.** Der vorhandene Werteschritt kann
kopieren, einen Zielwert verändern oder die absolute Abweichung zweier
Werte bestimmen. Ein Rätsel soll auch zwei unabhängige Eingaben addieren,
subtrahieren, multiplizieren oder ganzzahlig teilen und das Ergebnis
in einen vorhandenen Wert speichern, ohne die Eingaben zu ändern.
Zum Beispiel berechnet dieselbe Aktion in der Professor-Archivwerkstatt
den Prüfwert der aktuell gewählten beiden Archivwerte.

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
  Der erste Baustein erzeugt und prüft nur native Anweisungen. Modell-,
  Speicher-/Lade-, UI- und echte Laufzeitintegration stehen noch aus.
