# Station 7: Zwei Anforderungen an denselben Hintergrundablauf bearbeiten

**Phase 2, dieser Autorenablauf ist abgenommen.** Kommt eine zweite Wartungsanforderung
während der ersten herein, soll sie unabhängig weiterlaufen, statt
verworfen zu werden. Beide Aufrufe behalten den beim Start gemerkten
Wert. Die Option „Jede Auslösung separat ausführen“ steht beim
Hintergrundablauf und ändert alte Projekte nicht.

- Zwei Station-7-Interaktionen starten dieselbe Wartungsabfrage kurz
  hintereinander mit den Werten 7 und 41. Beide Ergebnisse erscheinen
  nacheinander, ohne eine dritte Anforderung. Die Einstellung im normalen
  Studio speichern, bei 430 px neu öffnen und regulär exportieren.
- Eine separate Abbruchaktion beendet alle noch laufenden Aufrufe
  genau dieses Hintergrundablaufs. Bereits ausgeführte Spieländerungen
  werden nicht zurückgesetzt. Beide bisherigen Endläufe und der
  Kontrollspielstand bleiben erhalten.
- [ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L123)
  nutzt das Start-Flag 2. [ScummVM](https://github.com/scummvm/scummvm/blob/750f2373fb100efe08c6444e36b68c01387fc307/engines/scumm/script_v6.cpp#L930-L934)
  behält bestehende Slots und führt Argumente pro Aufruf. Mit dem separaten
  Schutz während einer Szenenpause kombiniert sich das als Flag 3; hier
  nur strukturell geprüft. ScummVM teilt echte Slots zu, keine künstliche
  Studio-Obergrenze. Warten prüft wie bisher den laufenden Ablauf samt
  eingestellter Höchstdauer, nicht eine bestimmte Startinstanz.

## Nachweis im regulären Studio

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48146334528/artifacts/16210425750): Im normalen
Editor wurde ausschließlich „Jede Auslösung separat ausführen“ geändert.
Nach dem Öffnen bei 430 px wurden genau die in ScummVM geprüften
Spieldateien exportiert.

Zwei Anforderungen im Abstand von 2,515 Sekunden zeigten erst den
gespeicherten Wert 7, dann 41, ohne dritten Start. Beim nächsten Paar
beendete ein einziger Abbruch beide noch laufenden Aufrufe; nach beiden
ursprünglichen Fristen blieb der letzte Wert 41 erhalten. Beide bisherigen
Endläufe und der Kontrollspielstand bleiben erhalten. Die Kombination mit
Szenenpausenschutz ist strukturell belegt, nicht im selben Spielnachweis.
