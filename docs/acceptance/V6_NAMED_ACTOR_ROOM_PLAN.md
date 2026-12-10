# Ereignisse auf den tatsächlichen Aufenthaltsort einer Figur reagieren lassen

Die normale Interaktionsbedingung für Figurenaufenthalt bietet zusätzlich
zum aktuellen Raum einen benannten Raum an. Alte Bedingungen behalten
„Aktueller Raum“ und ihr Verhalten. Autoren müssen weder Skripte eingeben
noch numerische Raum-IDs kennen.

1. In Station 7 im Technikgang für das Statuspult den Wartungsroboter,
   Raum Control und „Ja“ als Bedingung wählen. Im regulären Editor speichern
   und bei 430 px wieder öffnen. Beide normalen Exporte sind bytegleich.
2. In unverändertem ScummVM das Statuspult im Technikgang bedienen, solange
   der Roboter dort ist. Das Statuspult reagiert nicht. Den Roboter mit
   einer anderen Aktion nach Control versetzen, ohne die Spielfigur zu
   bewegen. Erst jetzt reagiert dasselbe Statuspult.
3. Beide Station-7-Enden und den Kontrollspielstand des exakten
   Standardexports prüfen. Unbekannte Zielräume werden vor dem Export
   abgewiesen.
