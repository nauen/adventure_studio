# Native Laufzeitbedingungen für den erweiterten Studio-Autorenpfad

**Vorbereitung, keine vorhandene Studio-Funktion.** Die vorhandenen
Bedingungen für Objektzustände und Spielvariablen bleiben erhalten.
Der erweiterte Weg soll mehrere ScummC-Abfragen über ein gemeinsames
Bedienmodell zugänglich machen, statt für jede einen eigenen Editor
einzuführen. Stil: typisierte Auswahl der Abfrage, referenzierte
Ressource und gewünschtes Ergebnis. Kein ungeprüfter SCC-Text,
keine zweite Studio-Laufzeit und keine Spiegelvariable für einen
vom Interpreter bereits gepflegten Zustand.

## Erster sichtbarer Prüffall

Am vorhandenen Station-7-Projekt in Airlock einen getrennten freien
Verbpfad nutzen; bisherige Evakuierung und Launch bleiben unverändert.
Eine kurze native Audiosequenz kann stattfinden, während die
gewöhnliche Verboberfläche erreichbar bleibt. Ein anderes freies
Testobjekt meldet eindeutig „Signal läuft“ oder „Signal ist aus“.
Die Bedingung fragt nativ `isSoundRunning(EvacuationSignal)` ab.
Sie soll nicht daran hängen, ob eine Studio-Sequenz vorher ein
Flag gesetzt hat:

1. Vor dem Start desselben Signals die ruhige Antwort sehen.
2. Nach dem Start ein tatsächliches Audiofenster messen und während
   der Wiedergabe die laufende Antwort sehen.
3. Das Signal stoppen oder auslaufen lassen, anschließend wieder
   dieselbe ruhige Antwort sehen. Den tatsächlichen Wechsel im Spiel
   prüfen, nicht allein den SCC-Eintrag.
4. Alles im regulären Studio anlegen, speichern, frisch öffnen und
   genau diesen Export in Stock ScummVM abnehmen. Bisherige
   Evakuierung, Skip-Endzustand und beide alten Endläufe bleiben.

## Vertragsgrenzen

- Erster Operand ist ein tatsächlich deklarierter Raumsound; für
  `getActorRoom` ist es ein passend gebundener Actor. Der zweite
  Operand ist der geprüfte Vergleichswert des Bedingungstyps.
- [ScummC-Quellliste](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L268-L309)
  liefert für beide je genau einen direkten Operand. Erstauflösung
  und Opcode werden gegen die gepinnte Inventur geprüft.
- Weitere Abfragen später per schrittweiser typisierter Ergänzung
  statt falschem Vollständigkeitsversprechen. Fremde Ressourcen,
  Schreibbefehle und v7-Knoten sind **nicht** Teil dieser Vorbereitung.

Die vorbereitete Fixture verwendet den unveränderten, kanonischen
Station-7-Export. `WindowPanel / Pull` startet das vorhandene
`EvacuationSignal`, `HatchPanel / Pull` entscheidet vor der bisherigen
Hatch-Aktion über die passende Antwort. Beide Pull-Verben sind in
diesem Stand frei; Window-, Hatch-, Evacuation- und Launch-**Push**
bleiben nachweislich vorhanden. Die Fixture ändert am Spiel noch nichts.

Der native Soundstatus ist nicht ausschließlich gleichbedeutend mit
„hörbar“: [Stock ScummVM](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/sound.cpp#L1046-L1068)
wertet auch einen noch eingereihten Start als aktiv. Die Oberfläche
sollte „Signal aktiv“ bzw. „Signal ist aus“ sagen. Die Abnahme erfasst
zusätzlich die tatsächliche hörbare Phase und einen Zeitpunkt nach
dem akustischen Ende, ohne eine neue Laufzeitvariable einzuführen.

## Vertrag für Speicherung, Variantenauswahl und Export

Eine optionale native Bedingung muss als typisierte Projektdaten
(Ressourcen-ID, Abfragetyp, gewünschter boolescher Wert) gespeichert
werden. Ohne den neuen Eintrag behalten bisherige Studio-Dateien
und Interaktionen ihre kanonische Ausgabe. Raum- und Ressourcenwechsel
dürfen die gespeicherte Bedingung nicht unbemerkt auf ein anderes
Ziel umbiegen.

Zwei Varianten mit entgegengesetzten Werten **derselben** nativen
Abfrage und Ressource sind disjunkt; verschiedene Sounds können jedoch
gleichzeitig laufen. Keine disjunkte Beziehung aus verschiedenen
Symbolnamen herleiten. Die erste Beispielvariante braucht eine eindeutige
Zuordnung zum bestehenden Verben-Bereich, darf nicht die alte
Push-Logik ersetzen und soll bei entferntem Sound früh mit
Raum, Auslöser und Ressourcen-ID scheitern.

Compilerseitig bleibt die Abfrage direkt im nativen Verb-Guard
und wird zur Laufzeit frisch gelesen. Eine mögliche Erweiterung
um die vorhandenen Objekt- und Variablenbedingungen wird als
ausdrückliche Verknüpfung behandelt. Sie darf weder die bestehende
Priorität der Varianten noch die optionalen Fallbacks ändern.
