# Station 7: Bildgrenzen eines Raumobjekts im Rätsel verwenden

**Phase 2, dieser Autorenablauf ist abgenommen.** Im normalen
Interaktionseditor „Raumposition als Spielwert speichern“ wählen. Für ein
Raumobjekt lassen sich Bildkante links/oben oder Bildbreite/-höhe auswählen.
Der bisherige Anlaufpunkt bleibt eine getrennte Auswahl; externe
Bearbeitung und Objekt-IDs sind nicht nötig. Ein inzwischen aufgenommener
Gegenstand oder ungültiger Listenplatz lassen den letzten Wert erhalten.

## Nachweis im regulären Studio

[Browserexport und ScummVM-Berichte](https://github.com/nauen/adventure_studio/actions/runs/48204205742/artifacts/16238330903).
Vier neue Messschritte sind der einzige Unterschied zur Ausgangsdatei.
Bei 430 px erneut geöffnet, exportiert und mit exakt denselben
Spieldateien in unverändertem ScummVM gespielt. Die Tür misst erst
296/100, nach Versetzen und erneuter Abfrage 280/64. Davor bleibt die
erste Messung gespeichert. Das Relais misst 16 × 16; nach Aufnahme
bleiben die vor der erneut angeforderten Messung gespeicherten
Werte 67/71 unverändert. Beide bestehenden Endläufe und der
Kontrollspielstand bleiben erhalten.

Ein [getrennter nativer Kurztest](https://github.com/nauen/adventure_studio/actions/runs/48204287494/artifacts/16237294636) spielt einen 24 × 16
Pixel großen Messgegenstand über den normalen nativen Export, um Breite
und Höhe im Interpreter voneinander zu unterscheiden. Er ist kein
zusätzlicher Browsertest oder zweiter Endlauf. Die Quell- und Formtests
halten die bestehenden Anlaufpunkt-Abfragen getrennt. Es wird nur
die Geometrie eines lokalen Raumobjekts gemessen, nicht diejenige eines
frei referenzierten Objekts aus einem fremden Raum.
