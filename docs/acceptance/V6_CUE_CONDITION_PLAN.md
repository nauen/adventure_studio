# Einen laufenden Ablauf erst nach einer aktuellen Bedingung fortsetzen

**Vorbereitung, keine Produktabnahme.** Das Studio kann den Start einer
Interaktion bereits von einer Bedingung abhängig machen. Einen Spielwert
nach einer Pause innerhalb eines bereits laufenden Hintergrundablaufs
zu prüfen, ist ein eigener, derzeit nicht erreichbarer Autorenfall.
Beispiel: Nach einer kurzen Druckprüfung prüft der Ablauf den *jetzigen*
Druck. Nur wenn er noch stimmt, gibt er das Ventil frei.

## Kleinste vollständige Variante

- Im vorhandenen Hintergrundablauf eine normale Aktion „Nur fortsetzen,
  wenn …“ mit bekannter Spielvariable, Vergleich und Zahl oder zweitem
  Spielwert. Dieselbe Auswahl verwenden wie für Interaktionsbedingungen,
  aber der tatsächliche Lesepunkt ist dieser Schritt, nicht der Start.
- Bei erfüllter Bedingung den nächsten Schritt ausführen. Sonst nur
  diese Instanz normal beenden. Kein globaler Spielstopp, keine
  künstliche Pause oder unverlangte Startwert-Kopie. Ein bewusst
  ausgelöster Stopp bleibt für die vorhandenen Abbruchaktionen zuständig.
- Falls die Prüfung einen Durchlauf vorzeitig beendet, keine restlichen
  Schritte dieses Ablaufs abspielen. Die normale Übergabe nach
  vollständigem Abschluss wird nicht fälschlich ausgelöst.

## Geplanter Beleg

In Station 7 dieselbe Wartefolge zweimal starten. Beim ersten Durchlauf
während des Wartens einen Spielwert ändern, so dass der Folgeschritt
nicht ausgeführt wird. Beim zweiten Durchlauf den Wert gültig lassen
und sichtbares Ende und eventuelle Übergabe prüfen. Dritter, separater
Stopp geht durch die normale Abbruchaktion. Die beiden bestehenden
Spielenden und der Kontrollspielstand bleiben. Die kleine Codeprobe
ist noch kein Nachweis für Bedienung oder Export.

[ScummC-Return-Grammatik](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L1140-L1161)
und [native Compiler-Ausgabe](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_code.c#L1039-L1053)
unterstützen das vorzeitige Ende eines Skripts. Mehrere verschachtelte
Wenn-/Sonst-Blöcke oder vollständige Switch-Logik sind ein separater
Schritt, nicht automatisch mit dieser Aktion abgenommen.

## Bestätigte Stock-Quellsonde

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48542613725/artifacts/16405065837) bestätigte die
Laufzeitsemantik im gezielt kompilierten Probeexport: Der Cue beginnt,
der Wert ändert sich während des Wartens, und nur der unabhängige
zweite Cue läuft bis zum Ende. Beim anschließenden Versuch bleibt der
Wert gültig und beide Cues erreichen ihren Abschluss. Die Probe ändert
den generierten Quelltext nur für diesen Nachweis. Sie ist kein Beleg
für die Bedienung im Studio.
