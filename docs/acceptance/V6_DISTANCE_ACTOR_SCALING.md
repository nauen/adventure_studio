# Station 7: Ein Größenwechsel ändert den Abstand zwischen Figuren

Im normalen Interaktionseditor kann eine Figur als Ziel einer
Abstandsbedingung gewählt werden. Der Vergleich nutzt den nativen
Szenenabstand. Bei unveränderten Weltkoordinaten kann sich der Wert
ändern, wenn sich der Maßstab einer Figur ändert.

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47724473798/artifacts/16019167465)
legt zwei Varianten des Statusfelds für Technikerin und Wartungsroboter
an: höchstens 300 oder größer als 300. Die Benutzeroberfläche
speichert beide Varianten, öffnet sie mobil und am Desktop neu und
exportiert den wieder geöffneten Stand. Vorgegebene Testaktionen
ändern anschließend nur die Größe des Roboters: 255, 127, 255.

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47724473798/artifacts/16019272324)
zeigt am selben Statusfeld zuerst den nahen, dann den fernen und
schließlich wieder den nahen Ausgang. Das entspricht nativ 256, 341
und 256 Einheiten. Die Figurzeichnung fällt von 1280 auf 352 gemessene
Pixel und kehrt auf 1280 zurück, ohne dass die Figuren versetzt werden.
Beide vorhandenen Endläufe und der Kontrollspielstand bleiben erhalten.
Beide Spieldateien stimmen direkt mit dem Browserexport überein
(ZIP-SHA-256 `2b2e340586a6705cda6ef505b74845844f2bffc1869c33794d13852cbf4eb058`).

Teilnachweis für `getDistObjObj`: Der Test prüft die tatsächlich
skalierte Figur im aktuellen Raum. Andere Räume und weitere
Ressourcenkombinationen bleiben separat.
