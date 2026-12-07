# Station 7: Ein Wartungsablauf setzt unterschiedliche Rätselzustände

Die Wartungsdiagnose im Technikraum läuft im Hintergrund. Nach ihrer
Wartezeit wird der Befund verfügbar. Wird sie vorher quittiert oder der
Raum verlassen, gilt stattdessen „Diagnose abgebrochen“. Das Statusfeld
reagiert auf den tatsächlich erreichten Zustand, auch beim Wiederbetreten
des Raums. Während der Wartezeit bleibt das Spiel bedienbar.

- Den vorhandenen Editor für Hintergrundabläufe verwenden. Im Ablauf und
  beim Stoppen ganz normale Rätselvariablen setzen oder ändern. Den
  vorhandenen Schritten, Start- und Stoppverknüpfungen keine zweite
  Skriptebene oder ein Spezialmenü hinzufügen.
- Im regulären Editor speichern, neu öffnen und exportieren. Der identische
  Export unterscheidet laufend, normal beendet und vorzeitig abgebrochen
  sichtbar. Ein Abbruch darf den späteren normalen Befund nicht mehr
  auslösen. Erneuter Start nach Abschluss oder Abbruch beginnt wieder
  beim vorgesehenen Eingangszustand.
- Ein vor oder nach dem Ereignis gespeicherter Spielzustand bleibt
  nachvollziehbar. Beide bisherigen Endläufe und der native Kontrollstand
  bleiben intakt; keinen Neustart, keine eigens gepatchte Runtime.
- Der normale Autorenschritt soll sich auch in vorhandene Ablauf- und
  Stoppfolgen einreihen. Weitere Variablenoperationen und globale
  Ereignisse nur als getrennt belegten Umfang zählen.

## Belegt mit dem identischen Studio-Export

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47801936207/artifacts/16052355733) speichert im regulären Hintergrundeditor drei
Zuweisungen: Diagnose startet mit 1, setzt nach normalem Ende 2 und
setzt beim Stoppen −1. Der Editor öffnet dieselben Schritte wieder.
Spiel-ZIP: `630e2ffb4816b83c1a91aa99654baffaeceb2e96db8600843c5b925b17376a2c`.

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47801936207/artifacts/16053245387) spielt genau diesen Export. Das
Statusfeld zeigt nach dem Ende „Befund verfügbar“, nach früher
Quittierung „Diagnose abgebrochen“. Nach Weggehen und Rückkehr
erscheint ebenfalls nur der Abbruchhinweis. Beide alten Endläufe
und der Kontrollspielstand bleiben erhalten. Dies ist kein eigener
Ladenachweis für die neue Diagnosevariable und keine native Abnahme
aller Arten von Variablenoperationen im Hintergrund.
