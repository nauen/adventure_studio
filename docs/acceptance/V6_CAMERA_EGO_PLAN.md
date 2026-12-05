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
