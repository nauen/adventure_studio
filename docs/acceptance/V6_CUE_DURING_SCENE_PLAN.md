# Station 7: Eine Wartungsanzeige während einer Einspielung weiterlaufen lassen

**Phase 2, dieser Autorenablauf ist abgenommen.** Eine eingeblendete Wartungsanweisung
soll das laufende Rätselzeitfenster anhalten, die unabhängige Wartungsanzeige
aber darf währenddessen fertig werden. Die Einstellung gehört zum benannten
Hintergrundablauf und ist standardmäßig aus. Auslöser, Abbruch, Raumgrenzen und
beim Start gemerkte Werte bleiben getrennt.

- Im regulären Editor an der Wartungsanzeige „Während einer Szenenpause
  weiterlaufen“ einstellen. Die Schaltfrist behält die Voreinstellung.
  Speichern, bei 430 px frisch öffnen und das Projekt unverändert exportieren.
- In unverändertem ScummVM beide Abläufe mit derselben Interaktion starten.
  Während die Szene weiterläuft, endet die Wartungsanzeige sichtbar, die
  Schaltfrist nicht. Nach Szenenende und Escape kehrt die Bedienung zurück;
  die Schaltfrist endet mit ihrer Restzeit. Beide bisherigen Endläufe und
  der Kontrollspielstand bleiben erhalten.
- [Native Ausgangsprobe](https://github.com/nauen/adventure_studio/actions/runs/48122482065/artifacts/16194957729):
  `startScript(1, …)` schützt diesen Aufruf vor weichem Stopp. Das ist
  keine Garantie gegen einen harten Stopp und keine Ausweitung des
  Raum-Geltungsbereichs. Der Ausgangsbeleg ersetzt nicht den Studiopfad.
- Manuelle Auslösung, Raumeintritt, Raumaustritt und Spielstart verwenden
  dieselbe Aufrufregel. Unit-Tests prüfen die native Argumentreihenfolge
  und weiterhin keinen zweiten Aufruf eines bereits laufenden Ablaufs.

## Nachweis im regulären Studio

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48128645254/artifacts/16200466050): Das Studio
ändert nur die Einstellung für die Wartungsanzeige. Die Schaltfrist behält
ihren ursprünglichen Start. Nach frischem Öffnen bei 430 px exportiert das
Studio genau die in ScummVM verwendeten Spieldateien.

Die Wartungsanzeige wurde nach 3,091 s fertig, während die Szene und die
angehaltene Schaltfrist noch liefen. Nach normalem Ende verbrauchte die
Schaltfrist ihre verbliebenen 3,963 s, nach Escape ihre 3,869 s. Die
Bedienung und der Rückweg waren wieder frei. Beide bisherigen Endläufe und
der Kontrollspielstand bleiben erhalten. Die Startregel für automatische
Auslöser ist strukturell geprüft; ihre Kombination mit dieser Einstellung
wurde nicht separat gespielt.
