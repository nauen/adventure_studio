# Kleiner Zeuge: Spielwerte beim Testen am richtigen Autorenereignis sehen

Vorbereitung zur [nativen Rätseldiagnose](V6_SCVM_DIAGNOSTICS_PLAN.md),
erster Studio- und Stock-ScummVM-Nachweis in Station 7 unten. Ein ausführbarer Beleg soll zeigen, dass sich
ein ursprünglicher Rätselzustand in der laufenden Engine erklären lässt,
nicht nur, dass ein Haltepunkt existiert.

## Kleinstes sinnvolles Beispiel

Im Testlauf des Leuchtturms die bekannte Interaktion zum Einsetzen des
Drahts wählen. Ein Diagnosepunkt erfasst denselben ausgewählten Spielwert
vor der Interaktion und nach deren Ende. Die normale Szene pausiert am
gewählten Diagnosepunkt. Die Person liest im Testlauf Raum, Objekt,
Aktion und beide Werte anhand ihrer Studio-Bezeichnungen. Enter setzt die
Szene fort. Ein falscher Klick vor dem Einsetzen darf weder anhalten noch
einen Messwert dieses Diagnosepunkts erzeugen.

Weitere Diagnoseansichten, Einzelschritte, freies Schreiben von
Laufzeitwerten und ein Ersatzinterpreter gehören nicht in diesen
ersten Nachweis. Die Original-Exportabnahme bleibt getrennt.

## Reale Grenzen und vorhandene Bausteine

- Das [ScummVM-Debuggerregister](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/debugger.cpp#L56-L103)
  enthält unter anderem Raum, Skripte und native Spielvariablen, aber
  dort keinen Befehl für einen frei gesetzten Autor-Haltepunkt.
  Keine solche Stock-Schnittstelle voraussetzen. ScummCs
  [eigene Prototypkonsole](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scvm_dbg.c#L596-L661)
  ist als Referenz für Funktionen wichtig, aber keine Ersatzabnahme.
- Der Compilerbefehl `trace` ist für den Zielinterpreter bereits als nicht
  verfügbar belegt: Die [native Opcode-Tabelle](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L235-L244)
  registriert C1 nicht. Die vorhandenen `dbgPrint`-Testmarke und das
  sichtbare `sysPrint`-Bestätigungsfenster nutzen dagegen belegte Pfade.
  Bei einer alternativen Diagnose-Datei ist ein eigener Spiel-/Save-Ordner
  nötig; der Release-Export erhält weder Logging noch Wartepunkt.
- Ein möglicher kleiner Probeaufbau verknüpft zwei typisierte
  Log-Messpunkte (internes Kennzeichen des gewählten Testlaufs plus
  Vorher/Nachher) mit dem bestehenden normalen Fenster nach der Aktion.
  Die Variable wird zweimal aus der laufenden Engine gelesen und nicht
  aus Studio-Defaults kopiert. Für die Textsubstitution dieselbe
  formatierte Zahl und dieselben Größen-/Escapingregeln wie bei der
  vorhandenen Live-Raummeldung benutzen.

## Negativbelege für die erste Prüfung

1. Unbeteiligte Aktion: keine Messpunkte und kein Halten.
2. Tatsächlicher Vorher/Nachher-Wert unterschiedlich. Der Test darf
   „vorher“ nicht aus einem erwarteten Wert oder einem späteren Frame
   herleiten. Solange das Fenster offen ist, reagiert die nächste
   normale Interaktion nicht.
3. Fortsetzen, anschließend denselben Leuchtturm normal spielen. In
   einer normalen Ausgabe desselben Studio-Projekts keine Diagnose-
   Nachrichten. Das Testpaket als solches kennzeichnen und nicht an
   Stelle der üblichen Original-Engine-Evidenz eintragen.

## Tatsächlicher Erstnachweis in Station 7

Im normalen Studio **Schließen** am Statusfeld und den gespeicherten
Messwert gewählt. Der [Laufnachweis](https://github.com/nauen/adventure_studio/actions/runs/48482527407/artifacts/16371232144) enthält das separate Testspiel,
dessen natives Protokoll, den sichtbaren Halt und das Fortsetzen in
unverändertem ScummVM. Die normale Studio-Protokollansicht zeigt die
wirklich gemessenen Werte 0 und 32767. Öffnen löst den Testpunkt nicht aus.
Der normale Export enthält keine Testmarken und besteht beide Enden.
Der geplante Leuchtturm-Fall ist damit nicht automatisch abgedeckt.
