# R14: Ein- und Ausblenden mitten im Spiel

Die bereits abgenommene Erschütterung bleibt unverändert. Dieses Paket
erschließt die beiden unmittelbaren ScummC-Befehle für Ein- und Ausblenden,
nicht vorgerenderte Zwischensequenzen. Beispiel: Im vorhandenen Leuchtturm
beim Umschalten einer Lampe die Szene kurz abdunkeln und den neuen Zustand
sichtbar einblenden. Als alternative Bedienung getrennt vom originalen
Rätsel testen; das normale Ende bleibt erreichbar.

## Quellen und Grenzen

- [ScummC v6, Compiler-Einträge](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L983-L992): `fadeOut(effect)` und `fadeIn(effect)` sind verschiedene v6-Kernel-Unterbefehle (5 und 6 bei Opcode 0xC9).
- [ScummVM 2.8.0, v6-Ausführung](https://github.com/scummvm/scummvm/blob/f7e4d1fe80cb7b9e2374f511d3bac626cb806d30/engines/scumm/script_v6.cpp#L2986-L2998): Fade-In baut Hintergrund und Figuren vor dem sichtbaren Effekt wieder auf. Die [Room-Fade-Einstellung](https://github.com/scummvm/scummvm/blob/f7e4d1fe80cb7b9e2374f511d3bac626cb806d30/engines/scumm/script_v6.cpp#L1944-L1952) konfiguriert dagegen Raumwechsel und ist nicht derselbe Autorenbefehl.
- [ScummVM-Effekttabelle](https://github.com/scummvm/scummvm/blob/f7e4d1fe80cb7b9e2374f511d3bac626cb806d30/engines/scumm/gfx.cpp#L4073-L4186) unterscheidet 0 (kein sichtbarer Effekt), 1–6, 128, 129, 134 und 135 sowie 130–133 (nur Fade-In). Einen nicht zulässigen Wert nicht ausprobieren lassen: Er kann den Interpreter beenden. 129 füllt sofort mit dem Farbindex 0 des Raums, kein allmählicher Effekt; 130–133 niemals auf die Ausblendseite durchreichen.

## Erster vertikaler Nachweis

1. Im bestehenden Sequenzeditor erlaubte Effekte mit eindeutiger Richtung
   anbieten. In einem Chrome-Autorenablauf natives Ausblenden, sichtbare
   Zustandsänderung und natives Einblenden setzen; speichern, neu öffnen,
   dieselbe Datei verknüpfen und herunterladen.
2. In ScummVM vor, während und nach dem Ablauf dieselben festen Flächen
   messen. Für eine allmähliche Variante mindestens einen Zwischenframe
   fordern, der sowohl bereits gefüllte als auch unveränderte Pixel
   enthält. Menüs, Neueröffnen eines Fensters und Objektanimationen
   sind kein Nachweis. Danach neuen Lampen-/Objektzustand und weiter
   erreichbares originales Ende prüfen.
3. Für einen überspringbaren Ablauf nach festgestelltem Abdunkeln, aber
   vor dem Einblenden Escape auslösen. Derselbe sichtbare Szenenzustand
   muss zugänglich bleiben; im Skip-Pfad keine langen sichtbaren
   Übergänge wiederholen. Keine ungeprüfte Annahme, dass ein reiner
   Quellcodecheck eine stehengebliebene Vollfläche ausschließt.
4. Unterschiedliche v6-Richtungs-/Effektbereiche separat testen und
   dokumentieren. Eine grüne Referenzszene belegt nicht jeden Effektwert,
   und ein abgeschlossener Fade ist nicht die Abnahme der konfigurierbaren
   Raumwechsel-Übergänge.

## Prüfszene im vorhandenen Leuchtturm

Alternative Aktion **Ziehen** am Lichtschalter: sofort ausblenden (129), vier Sekunden warten, Lampenabdeckung verschieben und per Pixelblende (128) wieder einblenden. Die reguläre Aktion **Drücken** und beide ursprünglichen Endläufe bleiben unverändert. Zwei zusätzliche native Prüfungen laden denselben zuvor im normalen Spiel erzeugten Spielstand, beobachten entweder die Pixelblende oder Escape nach erreichter Vollfläche und bestätigen die verschobene Abdeckung. Die rätselkritische Abdeckung bleibt auf den normalen Endläufen unangetastet.

## Erkenntnis aus der ersten verlinkten Spielprüfung

[Chrome-Export und ScummVM-Aufnahmen](https://github.com/nauen/adventure_studio/actions/runs/47160276909/artifacts/15755673414): Die alte Prüfung erwartete Schwarz. Der originale Interpreter füllt Index 0; im Laternenraum ist das (70, 130, 190), nicht Schwarz. Die aufgezeichnete Fläche wechselte für gut vier Sekunden vollständig von der Laternenkulisse weg und kam über Zwischenframes zurück. Die neue Messung verlangt die **vorab bekannte Raumfarbe 0**, nicht bloß eine beliebige Abweichung. Das UI verspricht deshalb nur bei schwarzer Raumfarbe 0 Schwarz. Gemessene Vollfläche, Pixelblende, Lampenposition und Escape bleiben separate Prüfungen; beide unveränderten Endläufe bestanden bereits.

## Nachweis am Leuchtturm (03.12.2026)

[Browser, exakter Link-Export und ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47166737242/artifacts/15759486595): Vollfläche in Indexfarbe 0 (70, 130, 190), im normalen Ablauf gut vier Sekunden gehalten, Zwischenbild der Pixelblende und wieder sichtbarer Raum. Die 784 sichtbaren Lampenpixel wechselten von der Ausgangs- zur Zielposition. Der gleiche Zielzustand erschien nach Escape aus der Vollfläche, ohne die Pixelblende erneut abzuspielen. Beide regulären Endläufe bestanden mit unveränderten Spieldateien (durchgehend bzw. nach Laden eines nativen Spielstands). Kein Nachweis für die übrigen Effektwerte oder Raumwechsel-Einstellungen.
