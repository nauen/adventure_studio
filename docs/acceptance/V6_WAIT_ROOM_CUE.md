# Station 7: Einen laufenden Hintergrundablauf abwarten

Am Servicefeld soll die Abschlussanzeige erst nach dem tatsächlichen Ende
des Warnsignals umschalten. Wer das Signal im normalen Editor verlängert,
muss die Abschlussaktion nicht separat neu stoppen oder durchtakten.

**Bedienung:** In einer normalen Interaktion „Auf Hintergrundablauf warten“
einfügen, einen benannten Ablauf desselben Raums wählen und eine maximale
Wartezeit setzen. Die Sequenz läuft weiter, sobald genau dieser Ablauf nicht
mehr läuft oder die Frist endet. Nicht gestartet, bereits abgeschlossen oder
gestoppt heißt sofort weiter. Bei Fristablauf den Hintergrundablauf nicht
implizit stoppen. Im Hintergrund selbst und in den sofortigen Stopp-Aktionen
keine solche Warteaktion anbieten: Das verhindert gegenseitiges Warten und
verändert den bestehenden Vertrag für die Raumaufräumung nicht.

| Probe am bestehenden Servicefeld | Beobachtung |
| --- | --- |
| Natürlich zu Ende laufen lassen | In ScummVM wechselt die Abschlussanzeige nach 2,62 s mit dem Warnsignal, während das Relais weiterläuft. |
| Ohne gestartetes Signal | Die Abschlussanzeige folgt nach der regulären Bewegung zur Interaktion; es kommt keine Wartefrist hinzu. |
| Signal länger als die Frist | Die Abschlussanzeige wechselt nach 1,98 s. Warnsignal und Relais laufen danach unabhängig weiter. |
| Escape während des Wartens | Die Abschlussanzeige erreicht denselben Zustand nach 0,28 s; das Warnsignal wird nicht gestoppt. |
| Umbenennen | Modell-/Speichertest: Die stabile Auswahl bleibt beim richtigen Ablauf und die Anzeige nutzt den neuen Namen. |

Im [Chrome-Speicherstand](https://github.com/nauen/adventure_studio/actions/runs/47651869139/artifacts/15989475180)
wurden zwei feste Pausen im normalen Studio durch die Auswahl „Warnsignal“
ersetzt. Ziehen wartet höchstens sieben Sekunden und lässt Escape zu;
Schließen wartet höchstens zwei Sekunden. Story und übrige Aktionen sind
unverändert. [Eine frische Chrome-Sitzung](https://github.com/nauen/adventure_studio/actions/runs/47654464502/artifacts/15989194219)
prüfte beide gespeicherten Werte und exportierte direkt aus dem Studio
genau dieselbe Projektdatei (SHA-256 `acc68fedb8e0ed2d6f0ab41c55b06a9bbde6ee170bcc97bf5ccdc4026257acb0`).
[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47654966015/artifacts/15990009414)
spielte exakt diesen Export (ZIP SHA-256 `541f4fc7b9a946fa3e00c7fa11956c3c341d0a6a53e10c95b43af3f829017c43`).
Ein [durchgehender Chrome-Nachtest](https://github.com/nauen/adventure_studio/actions/runs/47657650082/artifacts/15991134633)
legte beide Werte ohne vorigen Download neu an, öffnete sie in einer frischen
Sitzung und erzeugte bytegleich dieselbe Projektdatei und denselben Spiel-Export.
Der Browsertest klappt nur die für diesen Ablauf nicht benötigte Raumvorschau
über deren normalen Schalter zu; die Autoren- und Exportaktionen bleiben unverändert.

Beide ursprünglichen Enden bleiben erreichbar; der Kontrollspielstand
bleibt unverändert. Eine [separate Test-Fixture](https://github.com/nauen/adventure_studio/actions/runs/47642985850/artifacts/15984768338)
belegt den Effekt unterschiedlicher Warnlängen (2,62 s gegen 4,62 s).

Der [lokale Hintergrundablauf](V6_STATION_ROOM_CUE.md) wird mit
`isScriptRunning` geprüft. `breakScript` gibt den Spieltakt während des
Wartens frei; die Frist verwendet den vorhandenen
[`VAR_TIMER`-Vertrag](V6_WAIT_ANIMATION_MARKER.md). Nicht belegt sind globale
Skripte, gegenseitige Warteabhängigkeiten und die Station-7-Timeline.
