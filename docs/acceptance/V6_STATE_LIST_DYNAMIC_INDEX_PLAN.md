# Rätsel: Spielzustand wählt den Listenplatz

Im normalen Interaktionseditor unter Spielwerten eine Werteliste
wählen. Neben festen Plätzen gibt es „Platz aus …“ für einen
vorhandenen Spielwert, zum Beispiel die Nummer eines gewählten
Archivfachs. Die Nummerierung beginnt bei 1. Keine freie
Compiler-Syntax und kein separater Experteneditor.

## Laufzeitvertrag

Der Platz wird zur Laufzeit gewählt. Für einen nicht vorhandenen Platz
bleibt eine Änderung wirkungslos; dafür angelegte Bedingungen sind
nicht erfüllt. Keine automatische Begrenzung auf den nächsten Platz
und keine falsche Gleichheit mit Null. Verknüpfungen behandeln diesen Fall wie eine nicht erfüllte Bedingung.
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

## Belegter Professor-Ablauf

- [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47783771084/artifacts/16043489116): Der normale Editor speichert die dynamische
  Schreibaktion sowie die passende Lesebedingung und öffnet beide mobil
  erneut. Export-ZIP:
  `043bf445cd29a13e6ddea52538cbcfaa84b219ad7ba8ed52e72d081a99677347`.
- [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47784252361/artifacts/16045155426): Dasselbe Foto setzt denselben
  Wert 11 in Fach 2 und in Fach 4. Die entsprechende Bedingung
  reagiert erst nach der Änderung. Auswahl 0 bleibt wirkungslos,
  auch bei „ungleich“; drei Kontrollplätze bleiben unverändert.
  Nach Neustart und Laden sind beide Werte noch da. Beide alten Enden
  bleiben spielbar.
- [Compiler-Gegenprobe](https://github.com/nauen/adventure_studio/actions/runs/47784339138/artifacts/16044136156): Eine Regel für Auswahl 0
  neben der dynamischen Bedingung kompiliert. Eine potentiell
  überlappende Regel bleibt im Modelltest abgewiesen. Der schon
  gespielte ZIP ist nach der Korrektur vollständig bytegleich.

Modell-/Exporttests prüfen die Schutzgrenzen, den Zugriffsschutz und
die Einmal-Ausführung bei Escape. Der native Ablauf belegt nicht
jede einzelne Grenzzahl, jeden Vergleich oder Escape für diesen
dynamischen Schreibschritt. Mehrdimensionale Felder und erneute
Dimensionierung sind davon getrennt und nicht abgenommen.
