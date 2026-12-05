# Leuchtturm: Nach einer Einstellung wieder der Spielfigur folgen

An der Hafentür eine Zwischeneinstellung auf den äußeren Hafen erstellen.
„Kamera folgt Spielfigur“ beendet die Einstellung. Anders als „Kamera folgt
Actor“ bindet der Schritt keine feste Figur-ID, sondern nutzt in SCUMM v6
den zu diesem Zeitpunkt tatsächlich aktiven Spieler. Dieselbe Bindung ist
nach normalem Ende und Escape erforderlich.

Abnahme am im Studio angelegten, gespeicherten und erneut geöffneten Ablauf:
Während der Einstellung ist X480 sichtbar. Danach führt derselbe Klick
die Kamera mit der Spielfigur nach rechts und ein weiterer Klick wieder
nach links. Diese Bewegung unterscheidet Folgen von einem einmaligen
Zurücksetzen der Position. Bei Escape während der gehaltenen Einstellung
gilt derselbe Ablauf. Beide bisherigen Endläufe bleiben erhalten.

## Abnahme 05.12.2026

[Regulärer Chrome-Editor](https://github.com/nauen/adventure_studio/actions/runs/47493191095/artifacts/15921847553):
Schnitt, vier Sekunden Halt und „Kamera folgt Spielfigur“ an der
Hafentür angelegt, gespeichert, erneut geöffnet und verlinkt.
[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47495914666/artifacts/15922437184)
spielte exakt denselben Export ohne erneutes Verlinken. Die Kamera
springt von X160 auf X480 und bindet sich anschließend bei X240 wieder
an die Spielfigur. Nach normalem Ablauf und nach Escape folgten weitere
Kamerabewegungen nach rechts (bis mindestens X320) und links (bis X160)
auf echte Spielereingaben. Beide bestehenden Endläufe bestanden.

Die aktive Figur wird nativ über `VAR_EGO` aufgelöst. Die freie Folge
mehrerer unterschiedlicher, benannter Kamera-Ziele ist nicht Teil dieser
Abnahme.
