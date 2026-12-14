# Zusammengehörige Spielwerte am selben Testpunkt beobachten

Im vorhandenen Testspiel einen Messpunkt und mehrere Werte wählen. Ein
Rätselwert allein verrät nicht, ob die zugehörige Sperre gleichzeitig
geändert wurde. Der Test soll beide Werte am selben Aufruf vergleichen,
statt zwei Spielstände nachträglich zuzuordnen. Das reguläre
exportierte Spiel enthält weiterhin keine Messmarken.

## Nachweis im regulären Studio

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48734812535/artifacts/16496442726):
Im regulären Studio-Testspiel wurde in Station 7 am Statuspult zusätzlich
zum Zustand des Ersatzrelais die Inventaranzahl des Wartungsroboters
ausgewählt. Derselbe Aufruf liest vor und nach der Aktion beide Werte:
Ersatzrelais **1 → 0**, Inventar des Wartungsroboters **0 → 1**.
Der Test unterbricht einmal, setzt nach Enter fort und zeigt beide
benannten Werte nach Import des echten Spielprotokolls im Studio zusammen an.
Eine andere Interaktion unterbricht nicht.

Der normale Export bleibt frei von Messmarken und ist nach dem Wiederöffnen
bei 1440 und 430 Pixeln bytegleich (SHA-256
`3c36d3b589bdfb58fcc0252f73ceb93b10baffeaf4d5b293d4efdd5c152e8098`).
Beide Station-7-Enden und der Kontrollspielstand bleiben erhalten.

Offen bleiben der Leuchtturm-Autorenfall und der wiederholte Besuch desselben
Punkts in einem realen Lauf; die Trennung mehrerer Besuche ist auf
Parser-Ebene getestet. Dies ist keine Abnahme des gesamten ScummC-Debuggers.
