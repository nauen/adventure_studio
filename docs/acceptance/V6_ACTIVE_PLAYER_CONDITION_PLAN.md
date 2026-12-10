# Rätsel reagieren auf die gerade gesteuerte Figur

Im vorhandenen Interaktionseditor „Gesteuerte Figur ist Pilotin“ (bzw.
„ist nicht“) als Bedingung wählen. Benannte Figuren und die ursprüngliche
Spielfigur werden angeboten. Kein Zahlencode, Merkwert oder zusätzliches
Skript. Treffen die Bedingungen nicht zu, gilt wie bisher die Standardaktion.

**Abnahme:** In der Abnahme-Fassung von Station 7 steht eine Ersatzpilotin im Technikgang. Solange sie dort
nur anwesend ist, reagiert das Statuspult nicht. Erst wenn die Steuerung
zur Pilotin wechselt, reagiert dieselbe Interaktion sichtbar. Die im Studio
gespeicherte Bedingung muss beim frischen Öffnen mit 430 px unverändert
sichtbar sein; normale Desktop- und Handy-Exporte müssen bytegleich sein.
Beide bisherigen Enden und der Kontrollspielstand bleiben erhalten.

Native Quelle ist `VAR_EGO` (nicht `setCurrentActor`, das nur nachfolgende
Figurenbefehle adressiert), siehe [Laufzeitvertrag des
Figurenwechsels](V6_PLAYER_SWITCH_PLAN.md).
