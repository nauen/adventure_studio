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

## Nachweis im regulären Studio

[Browser und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48638474587/artifacts/16453532160):
Im Technikgang blieb das Statuspult beim ersten Versuch unverändert,
solange der Wartungsroboter dort war. Nach dem Wechsel in den Kontrollraum
reagierte dasselbe Pult. Die Spielfigur blieb im Technikgang. Der normal
gespeicherte und frisch bei 430 px geöffnete Stand ergab bytegleiche
Exporte (SHA-256 `6348a310562c78335e75e41d8cddf09723cacfc40424bf0d3cca1c8d226a4c0c`).
Beide Spielenden und der Kontrollspielstand bestanden. Die formale
Pflichtabnahme 2-V6 bleibt offen.
