# Station 7: Ein Rätsel kann einen Zufallswert verwenden

**Autorenablauf abgenommen.** Im normalen Interaktionseditor
„Spielvariable zufällig setzen“ wählen, Variable und inklusive Grenzen
angeben. Andere Interaktionen können auf den Ziehungswert reagieren.

- [Chrome nach Zusammenführung](https://github.com/nauen/adventure_studio/actions/runs/47678415259/artifacts/16000041079) zeigt den gespeicherten
  Bereich −2 bis 0 im normalen Editor, öffnet das Projekt erneut
  und exportiert es. Die gespeicherte Datei und das Spielarchiv sind
  jeweils bytegleich mit den [ursprünglichen Browserdownloads](https://github.com/nauen/adventure_studio/actions/runs/47676727389/artifacts/15998394973).
- [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47677181764/artifacts/16000095488) prüft genau diese Binärdateien.
  Ein normaler Ablauf und zwölf frühe Escape-Abläufe liefern nur
  erlaubte Werte; alle drei Werte kommen vor. Die separate
  Auslese-Interaktion zeigt zuerst den Kontrollzustand ohne Ziehung.
  Beide bisherigen Enden und der Kontrollspielstand bleiben erhalten.
- Export-SHA-256: `1732f0e474e042250d1e673cab28afce2ff30a8606a6877be8113f86204f9094`.
  Speicherdatei, ZIP und die nativen Dateien sind über exakte Hashes verknüpft.

[ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L261-L266)
stellt eine Ziehung ab null und einen expliziten Bereich bereit. Die
[separate Stock-Quellprobe](https://github.com/nauen/adventure_studio/actions/runs/47675680255/artifacts/15999201248)
verifiziert feste sowie signed/unsigned Grenzen. Die verwendeten
nativen Opcodes haben pro Ziehung einen 15-Bit-Wertevorrat. Die Probe
macht keine Aussage über Gleichverteilung oder Listenoperationen.

Escape führt noch offene Variablenaktionen der Sequenz aus. Bereits
ausgeführte Ziehungen werden in der Compilerprüfung nicht erneut
aufgerufen; im Spiel geprüft wurde der frühe Sprung vor der Ziehung.

## Ziehung ab null im selben Autorenablauf

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47784639812/artifacts/16044695138) speichert und öffnet 0 bis 2 im normalen Studio.
[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47784639812/artifacts/16045340349) spielt exakt dieses Archiv
(`4c3d5fe27419c5a5823d282fbe8c7c50c6033598a807f12c4b39114b37af279d`).
Nach der Kontrollanzeige ohne Ziehung beobachtet der Replay 0 im
Normalablauf sowie 2, 2 und 1 nach frühem Escape. Beide bisherigen
Enden und der Kontrollspielstand bleiben erhalten. Dies prüft die
tatsächliche Null-basierte Compilerfunktion, nicht die Verteilung.
