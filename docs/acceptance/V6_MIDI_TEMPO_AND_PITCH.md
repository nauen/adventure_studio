# Tempo und Tonhöhe eines laufenden Musikstücks ändern

Im normalen Interaktionseditor ein bereits laufendes MIDI-Stück wählen.
„Tempo eines Musikstücks ändern“ verwendet 100 % für das normale Tempo.
Bei 0 % kommen keine neuen Noten hinzu; eine gerade klingende Note kann
stehen bleiben. 100 % setzt das Stück ohne Neustart fort. „Tonhöhe eines
Musikstücks ändern“ verschiebt die Tonhöhe gegenüber dem Original; 0
Halbtöne stellt das Original wieder her. Keine der Aktionen startet das
Stück neu oder verändert die MIDI-Datei.

[Browser-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/49527402300/artifacts/16871443270):
In Station 7 wurden 150 % Tempo, fünf Halbtöne höher, 0 % und Rückkehr
zu 100 % im normalen Editor angelegt, gespeichert und bei 430 Pixeln
wieder geöffnet. Desktop und Handy erzeugen bytegleiche Exporte.

[Spiel-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/49527477568/artifacts/16873442162):
Im unveränderten ScummVM beschleunigt das Stück zunächst bei gleicher
Tonhöhe, erklingt dann höher, hält den laufenden Ton bei 0 % und setzt
bei normalem Tempo in der höheren Tonlage fort. Beide bestehenden
Enden und der Kontrollspielstand bleiben erhalten. Relative
Tonhöhenänderung, andere Geräteprofile und Erhalt nach Laden eines
Spielstands sind nicht abgenommen.
