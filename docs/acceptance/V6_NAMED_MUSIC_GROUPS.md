# Musikgruppen in Station 7

Im Musikbereich eine Gruppe mit einem Namen wie „Grundthema“ oder
„Alarmmusik“ anlegen. Im normalen Interaktionseditor lassen sich ein
laufendes MIDI-Stück einer Gruppe zuordnen, die Gruppenlautstärke ändern
und die Anzahl gleichzeitig laufender Stücke pro Gruppe begrenzen.
Zuordnen startet kein Stück: Zuerst muss es laufen. Das v6-Zielprofil
stellt acht Gruppen bereit; der Grenzwert 8 bedeutet keine zusätzliche
Gruppenbegrenzung. VOC-Effekte und Stimmen bleiben getrennt.

[Browser-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/49490635626/artifacts/16855721498):
Gruppen und Aktionen im normalen Editor angelegt, gespeichert, bei
430 Pixeln wieder geöffnet und bytegleich exportiert.

[Spiel-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/49490681670/artifacts/16856353425):
Unverändertes ScummVM spielt beide Gruppen hörbar. Beim Stummschalten
bleibt das Alarmstück hörbar; danach sind beide wieder hörbar. Das
Verschieben des Alarmstücks in die auf ein Stück begrenzte Gruppe
verdrängt das bisherige Stück. Geprüft wurde derselbe Studio-Export,
ohne Neubau oder Skripteingriff. Beide bisherigen Enden und der
Kontrollspielstand bleiben erhalten. Nicht geprüft: weitere Geräteprofile,
Speichern/Laden der Gruppenzuordnung im laufenden Spiel und andere
Verdrängungskonstellationen.
