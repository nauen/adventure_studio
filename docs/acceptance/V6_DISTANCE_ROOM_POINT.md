# Station 7: Ein Rätsel reagiert auf einen festen Raumpunkt

Im regulären Interaktionseditor **Abstand: Technikerin** und als Ziel
**Raumpunkt** wählen. X und Y sind Koordinaten im Raum, nicht im
Kameraausschnitt. Der Editor meldet, wenn eine Koordinate außerhalb
des Raums liegt. Die eingetragenen Werte werden mit der Bedingung
gespeichert und beim erneuten Öffnen angezeigt.

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47721615344/artifacts/16017043452)
legt im normalen Editor zwei Varianten für Raumpunkt (80, 130) an:
`<= 48` und `> 48`. Die vorhandenen Bewegungsaktionen dienen als
Testaufbau. Der Browser weist zuerst X=320 ab, speichert dann beide
Varianten korrekt, öffnet das Projekt mobil und am Desktop und
exportiert den wieder geöffneten Stand.

In [unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47721615344/artifacts/16018545326)
greift die nahe Variante bei (32, 85), die ferne bei (32, 81) und
nach Rückkehr die nahe erneut. Die gemessene Figur blieb in X gleich
und änderte ihre Y-Position um vier Spielpixel. Beide bestehenden
Endläufe und der Kontrollspielstand bleiben erhalten. Die beiden
Spieldateien wurden mit denen aus dem Browserexport direkt verglichen.
SHA-256 des ZIP:
`99064a6fda32a87b2c9face408b804cd9f554d2aa2962a6ab4a0d9ebcce5c331`.

Damit ist `getDistObjPt` für Figur und festen Raumpunkt teilbelegt.
Andere Bezugspunkte, wechselnde Maßstäbe und Punkt–Punkt bleiben separat offen.
