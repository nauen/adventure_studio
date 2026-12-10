# Rätsel reagieren auf die gerade gesteuerte Figur

Im vorhandenen Interaktionseditor „Gesteuerte Figur ist Wartungsroboter“ (bzw.
„ist nicht“) als Bedingung wählen. Benannte Figuren und die ursprüngliche
Spielfigur werden angeboten. Kein Zahlencode, Merkwert oder zusätzliches
Skript. Treffen die Bedingungen nicht zu, gilt wie bisher die Standardaktion.

**Abnahme:** Der Wartungsroboter ist im Technikgang anwesend, aber noch
nicht gesteuert: „Ziehen“ am Relais lässt die entfernte Bildmarke aus.
Danach am Statuspult zum Roboter wechseln und ihn per normalem
Laufklick bewegen. Erst jetzt zeichnet dasselbe Ziehen am Relais die
Marke sichtbar. Wechsel und Prüfaktion haben getrennte Ziele; das alte
Ego kann den Messbereich nicht verdecken. Die im Studio
gespeicherte Bedingung muss beim frischen Öffnen mit 430 px unverändert
sichtbar sein; normale Desktop- und Handy-Exporte müssen bytegleich sein.
Beide bisherigen Enden und der Kontrollspielstand bleiben erhalten.

Native Quelle ist `VAR_EGO` (nicht `setCurrentActor`, das nur nachfolgende
Figurenbefehle adressiert), siehe [Laufzeitvertrag des
Figurenwechsels](V6_PLAYER_SWITCH_PLAN.md).
