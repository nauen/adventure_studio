# Station 7: Auf die tatsächliche Zeichenebene einer Figur reagieren

**Vorbereitung, keine Studio-Abnahme.** Das Statusfeld antwortet abhängig von
der aktuellen Zeichenebene desselben Roboters. Eine autorierte Bedingung
liest den Interpreterzustand, nicht die letzte Einstellung im Projekt,
eine Ersatzvariable oder die Y-Position. Figur und Vergleich gehören dort
in den normalen Bedingungseditor, wo Kostüm und andere Figurenwerte
bereits auswählbar sind. Null steht für normale Sortierung nach Bodenhöhe.

- [ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L953-L958)
  stellt `getActorLayer` neben `setActorLayer` im gemeinsamen v6/v7-Teil
  bereit; [die v6-Opcodetabelle](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L258-L265)
  bindet 0xEC. [Die Implementierung](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L1680-L1683)
  liest das Feld des übergebenen Actors. Die sichtbare Sortierung eines
  Spielprofils ist eine andere Aussage als der Speicherwert.
- Kleine Station-7-Probe: Drei Aufrufe derselben Interaktion ergeben
  drei unterschiedliche Antworten für 0, +1 und −1. Nur die beiden
  anderen Verben ändern die Roboterebene. Eine zweite, unveränderte
  Figur ist Gegenprobe für die richtige Zuordnung. Beide Enden und
  der bisherige Kontrollspielstand bleiben Regression.
- Erst nach positivem nativen Nachweis die bestehende Bedingungslogik
  erweitern. Eingabe, Speichern, Wiederöffnen, Export und die drei
  Ergebniswege im identischen Stock-Spiel prüfen. Einen künstlichen
  Stolperdraht bei 0 oder negativen Werten nicht einführen.

[Stock-Quellprobe](https://github.com/nauen/adventure_studio/actions/runs/47672663593/artifacts/15998175012):
Derselbe Close-Klick zeichnet bei 0, +1 und −1 jeweils exklusiv den
passenden Text (2.512, 2.788 beziehungsweise 2.908 Pixel). Kein anderer
Messbereich wird verändert. Beide bisherigen Enden und der Kontrollspielstand
bleiben erhalten. Die Leseprobe war ein gezielter Quelltest; regulärer
Browser-Autorenablauf und dessen identischer Export stehen aus.
