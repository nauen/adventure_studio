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
| Signal zweimal mit verschiedener Länge starten und jeweils währenddessen die Abschlussaktion wählen | Die Abschlussanzeige folgt dem Ende desselben Signals statt einer festen Verzögerung. Ein zweiter, noch laufender Ablauf hält sie nicht zurück. |
| Ohne gestartetes Signal dieselbe Aktion wählen | Anzeige wechselt ohne künstliche Pause. |
| Signal bewusst länger als die Frist laufen lassen | Anzeige wechselt nahe der Frist; der andere Ablauf und das Signal werden nicht gestoppt. |
| Überspringbare Interaktion während des Wartens per Escape verlassen | Abschlussanzeige erreicht denselben Endzustand, ohne zu warten oder das Warnsignal zu stoppen. |
| Umbenennen, speichern, frisch öffnen und exportieren | Die Anzeige im normalen Editor nutzt den neuen Namen, die Verknüpfung bleibt beim richtigen Ablauf. Den genauen Browser-Export in unverändertem ScummVM prüfen; beide alten Station-7-Enden und den Kontrollspielstand erhalten. |

Der belegte [lokale Hintergrundablauf](V6_STATION_ROOM_CUE.md) liefert
`isScriptRunning` für genau dieses Skript. Für das Zeitlimit den
[`VAR_TIMER`-Vertrag](V6_WAIT_ANIMATION_MARKER.md) wiederverwenden, falls
dieser integrierte Stand vorliegt. Keine globalen Skripte und keine neue
Laufzeitmodellierung. Die Modell- und Exporttests sind bestanden. Chrome-Autorennachweis
und native Abnahme des exakten Browser-Exports sind noch offen.
Kein Vorgriff auf die Station-7-Timeline.
