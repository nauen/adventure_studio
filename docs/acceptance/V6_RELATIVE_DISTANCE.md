# Station 7: Ein Rätsel reagiert auf tatsächliche Nähe

Im regulären Studio unter **Native Interaktionsabläufe** die Aktion des
Statusfelds wählen. Als Bedingung **Abstand: Technikerin** einstellen,
das **Raumobjekt: Ersatzrelais** auswählen und den Vergleich eingeben.
Zwei Grenzbereiche können verschiedene Aktionen auslösen. Das Studio
verhindert Varianten, die mit denselben Bezugspunkten gleichzeitig passen.

[Chrome legt beide Varianten an und speichert das Projekt](https://github.com/nauen/adventure_studio/actions/runs/47710475765/artifacts/16013676280).
Dieser erste Lauf scheiterte erst am Compiler, weil eine Objektdeklaration
fehlte. [Der Folgelauf](https://github.com/nauen/adventure_studio/actions/runs/47712265513/artifacts/16013821658)
öffnet dieselbe unveränderte Speicherdatei mobil und am Desktop neu und
exportiert sie mit dem korrigierten Compiler-Aufruf. [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47712265513/artifacts/16013773994)
spielt exakt dieses ZIP. Bei 63 und 64 Einheiten greift „höchstens 64“.
Bei 65 Einheiten greift die Gegenvariante. Sobald das Relais im Inventar
liegt, passt keine der beiden Bedingungen. Beide bestehenden Endläufe
und der Kontrollspielstand bleiben erhalten.

Das Spiel-ZIP hat den SHA-256
`6b8192562009153120f6c06baa4512de16437495dfde77b8481ecd6489eacf7d`.
Beide Spieldateien stimmen direkt mit den Dateien des ScummVM-Artefakts
überein. Maßstabsänderungen zwischen zwei Figuren, frei wählbare
Raumpunkte und raumübergreifende Varianten bleiben separat offen.
