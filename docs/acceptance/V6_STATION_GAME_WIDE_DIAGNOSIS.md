# Station 7: Dieselbe Diagnose über mehrere Räume steuern

Im normalen Werkzeug **Hintergrundablauf** die Wartungsdiagnose einmal
anlegen und als **Spielweit** einstellen. Dann lässt sich derselbe Ablauf
an Interaktionen im Technikgang und im Kontrollraum binden. Bestehende
und neue lokale Abläufe bleiben standardmäßig raumgebunden. Ein Spielwert
hält fest, ob die Diagnose noch läuft, beendet wurde oder abgebrochen ist.

[Der normale Chrome-Editor](https://github.com/nauen/adventure_studio/actions/runs/47808498181/artifacts/16055162056)
legt beide Start- und Stoppverknüpfungen an, speichert, öffnet das Projekt
erneut und exportiert es regulär. Die Opt-in-Auswahl und die Wartezeit von
acht Sekunden bleiben gespeichert. SHA-256 des ZIP:
`a1fc66aff3edbe96de3d1aa10c56fc5fdd7af080e29cfcd7d99171ddd3e7cbe0`.

[Das unveränderte ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47818189039/artifacts/16059177365)
spielt dieselben Spieldateien. Die Diagnose startet im Technikgang,
läuft nach dem Besuch im Kontrollraum weiter und liefert nach der Rückkehr
den Befund. Ein zweiter Start startet keine zweite Instanz. Im anderen
Durchlauf beginnt sie im Kontrollraum und wird erst im Technikgang gestoppt.
Beide bisherigen Endläufe und der native Kontrollspielstand bleiben erhalten.

[Bei 390 Pixel Breite](https://github.com/nauen/adventure_studio/actions/runs/47823166254/artifacts/16061156734)
lässt sich derselbe gespeicherte Ablauf im normalen Editor öffnen.
Die Bereichsauswahl liegt vollständig im sichtbaren Bereich und der
erneute Export ist bis auf das letzte Byte identisch mit dem Desktop-ZIP.

## Grenzen dieser Abnahme

Raumgebundene Ressourcen wie die lokale Palette oder Objektzustände
bleiben im lokalen Ablauf. Abgenommen sind gespeicherte Spielwerte,
Warten und der gezeigte Start/Stopp aus zwei Räumen, nicht freie
Skriptparameter, automatische globale Auslöser, Speichern/Laden eines
laufenden globalen Skripts oder beliebige Zeitplaner.
