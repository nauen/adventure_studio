# Rätsel: Spielzustand wählt den Listenplatz

Vorgesehener Autorenweg, noch nicht umgesetzt: Im regulären
Interaktionseditor unter Spielwerten die Liste wählen. Neben konkreten
Plätzen soll „Platz aus Spielvariable“ einen vorhandenen Spielwert
auswählen, zum Beispiel die Nummer eines gewählten Archivfachs. Die
Nummerierung bleibt dieselbe wie in der Liste (erster Platz = 1).
Keine freie Compiler-Syntax und kein separater Experteneditor.

## Laufzeitvertrag

Der Platz wird zur Laufzeit gewählt. Für einen nicht vorhandenen Platz
bleibt eine Änderung wirkungslos; dafür angelegte Bedingungen sind
nicht erfüllt. Keine automatische Begrenzung auf den nächsten Platz
und keine falsche Gleichheit mit Null. AND/OR und sonstige Reflexe
behandeln diesen Fall genauso wie eine nicht erfüllte Bedingung.
Der Wert eines gültigen Platzes bleibt normal lesbar und beschreibbar.

- [ScummC erzeugt bei binären Operatoren beide Operanden vor dem
  Operator](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_code.c#L572-L588).
  `gültigerIndex && Liste[index] == Wert` schützt den Zugriff deshalb
  im v6-Ziel nicht. Der Compiler
  [verzweigt beim ternären Ausdruck](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_code.c#L726-L764).
  Nur der gültige Pfad darf einen Lese- oder Schreibopcode ausführen.
  Auch der ungültige Pfad eines negierten Vergleichs ist im UI nicht
  erfüllt, statt einen erfundenen Wert zu vergleichen.
- [Stock ScummVM prüft Array-Grenzen](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L393-L427).
  In einer vergleichenden Bedingung außen verzweigen, dann gültig den
  jeweiligen Operator anwenden. Für Schreiben eine native Verzweigung
  um die Mutation nutzen.
- Die Autorengrenzen derselben Liste gelten unverändert. Zwei
  dynamische Bezüge können auf denselben Platz zeigen; die bestehende
  Prüfung auf überlappende Bedingungen darf aus unterschiedlichen
  Auswahlvariablen nicht automatisch Disjunktheit ableiten.
- Bei Escape keine erneute Auswahl nach einer bereits ausgeführten
  Mutation. Vorhandenes geordnetes Commit-Verfahren verwenden, statt
  ganze Listen oder einen späteren Index zu sichern.

## Konkreter Professor-Nachweis

Im vorhandenen Rätsel fünf Startwerte anlegen; drei davon sind
mögliche Fächer, zwei sichtbare Kontrollwerte am Rand. Die aktuelle
Fachnummer kann der Spieler ändern. Dasselbe Foto setzt denselben
Wert zuerst in Fach 2, danach in Fach 4. Zulässige Fachwerte 1 und 5
gesondert prüfen, zusammen mit 0, einer negativen Auswahl und 6
(keine Schreibwirkung, kein passender Hinweis, Spiel läuft weiter).
Eine alternative Regel hinter ODER bleibt bei ungültigem Index
erreichbar. Mobil wieder öffnen und denselben Export in
unverändertem ScummVM inklusive Speichern/Laden und alter Enden
spielen. Kleine zusätzliche Grenzproben sind Testnachweise, kein
weiteres Referenzspiel.
