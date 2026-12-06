# Phase 2: Eine Interaktion an tatsächliche Nähe knüpfen

**Abnahmevorbereitung.** Im normalen Bedingungseditor kann der Autor eine
Aktion erst freigeben, wenn eine Figur nahe genug an einem Objekt, einer
anderen Figur oder einem markierten Raumpunkt ist. Keine feste Wartezeit,
kein versteckter Expertenschalter. Die Auswahl für Figur, Objekt und Punkt
verwendet die vorhandenen Namen und Raumkoordinaten.

## Konkreter Autoren- und Spielnachweis

1. Station 7: Ein Reparaturhinweis am Statuspanel hängt vom Abstand
   Technikerin–Relais ab. Ohne Umweg über eine Rohdatei anlegen, speichern,
   Desktop und Handy neu öffnen und den gespeicherten Stand exportieren.
2. Dieselbe Interaktion mit dem Relais bei vollem Maßstab genau an der
   Grenze sowie je einen Schritt näher und weiter weg auslösen. Stock
   ScummVM zeigt den Hinweis nur im gewählten Bereich. Beide früheren
   Endläufe und der Kontrollspielstand bleiben erhalten.
3. Separat im selben Ablauf die Zielfigur auf der anderen Seite bewegen
   und ihren Maßstab ändern. Damit kann sich der native Abstand trotz
   gleicher Weltkoordinaten ändern; dies als v6-Szenenabstand anzeigen,
   nicht als euklidische Pixelentfernung.
4. Eine Figur verlässt den Raum: Kein Pass sowohl bei „höchstens“ als auch
   bei „mindestens“. Zwei Figuren mit Maßstabssumme unter zwei sind ein
   weiterer negativer Fall: Szene muss weiterlaufen, kein unbelegter
   Wert und insbesondere keine Division durch null.

## Quellenvertrag

[ScummC v6](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L849-L856)
unterscheidet Ressource–Ressource, Ressource–Punkt und Punkt–Punkt mit
den Opcodes 0xC5, 0xC6 und 0xC7. Der
[unveränderte Interpreter](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/object.cpp#L1705-L1733)
liefert für eine nicht auflösbare Position −1. Ansonsten verwendet er
`max(|dx|, |dy|) × 255 ÷ floor((scale1 + scale2)/2)` mit ganzzahliger
Division; feste Punkte und gewöhnliche Objekte haben 255. Deshalb darf
der Compiler in einem „höchstens“-Vergleich weder −1 versehentlich als
nahe behandeln noch bei einem undefinierten Maßstab den Opcode aufrufen.
[Gültiger aktueller Figurenmaßstab](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L640-L643)
ist für diese Prüfung lesbar. Nicht blind auf 1 hochsetzen. Ein Objekt im
Inventar wird von Stock ScummVM ggf. über seinen Besitzer aufgelöst.
Eine ausdrücklich raumgebundene Aussage muss das getrennt prüfen.

Die kleinen Oracle-Werte sind ein Quellen-/Testvertrag, noch keine
Produktabnahme. Erst realer UI-Rundlauf und Stock-Ausführung markieren
die getestete Variante im ScummC-Abgleich.

Für die bestehende Bedingungsausgabe ist kein Hilfsskript nötig:
[ScummC generiert bei `&&` zunächst beide Operanden](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_code.c#L572-L590).
Dagegen setzt der Compiler
[beim bedingten Ausdruck einen echten Sprung](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_code.c#L726-L763).
Der spätere Export muss die sichere Prüfung als kontrollierenden Zweig
verwenden, nicht nur links neben einen möglicherweise unsicheren Aufruf
schreiben.
