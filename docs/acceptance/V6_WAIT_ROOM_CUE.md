# Station 7: Einen laufenden Hintergrundablauf abwarten

Am Servicefeld soll die Abschlussanzeige erst nach dem tatsächlichen Ende
des Warnsignals umschalten. Wer das Signal im normalen Editor verlängert,
muss die Abschlussaktion nicht separat neu stoppen oder durchtakten.

**Bedienung:** In einer normalen Interaktion „Auf Hintergrundablauf warten“
einfügen, einen benannten Ablauf desselben Raums wählen und eine maximale
Wartezeit setzen. Die Sequenz läuft weiter, sobald genau dieser Ablauf nicht
mehr läuft oder die Frist endet. Nicht gestartet, bereits abgeschlossen oder
gestoppt heißt sofort weiter. Bei Fristablauf den Hintergrundablauf nicht
implizit stoppen. In den sofortigen Stopp-Aktionen keinen Warteweg
anbieten; der Vertrag für die Raumaufräumung bleibt unverändert.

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

## Hintergrundabläufe kombinieren und Eingaben übergeben

Auch innerhalb eines regulären Hintergrundablaufs lassen sich ein anderer
benannter Ablauf starten, mit Frist abwarten oder gezielt stoppen. Ein
Startschritt kann eine benannte Eingabe des Zielablaufs aus einem temporären
Wert des Aufrufers befüllen. Der Wert gehört zum jeweiligen Aufruf; es ist
keine zusätzliche globale Spielvariable nötig.

In [Station 7 mit Start, Warten und Stopp](https://github.com/nauen/adventure_studio/actions/runs/49686495390/artifacts/16948939626)
und im [Nachweis der Werteübergabe](https://github.com/nauen/adventure_studio/actions/runs/49690862305/artifacts/16951850732)
blieben beide ursprünglichen Enden und der Kontrollspielstand erhalten.
In unverändertem ScummVM übernimmt der Zielablauf beim regulären Ende den
Wert 41; das Warten dauert 3,10 s. Beim Stopp läuft der Aufrufer nach 0,77 s
weiter; der gestoppte Ablauf überschreibt den Wert 7 auch später nicht.
Desktop und Handy speichern dieselbe Projektdatei (SHA-256
`db3c542dd418439f740d4636b49e1c89b75df49a51e3498976f775818b0bbdae`)
und exportieren bytegleich (SHA-256
`f387a54154429f0f0181968d03bcaf66a109b1e8076d171d554769f3b176bbfb`).
Geprüft ist die Kombination benannter Abläufe desselben Raums, nicht jede
automatische, globale oder zeitgleiche Aufrufform.
