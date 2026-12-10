# Einen Ton direkt an eine Figurenanimation binden

Eigenständige Grundfunktion, nicht Musik-Takt-Synchronisation:
Eine laufende Figur kann z. B. bei einem Schritt oder beim Aufsetzen
eines Werkzeugs einen kurzen Ton auslösen. Die Animation selbst
bestimmt den Zeitpunkt. Kein zusätzliches Rätsel, Wartescript oder
Musik-Zeitformat als Voraussetzung.

## Konkreter Unterschied zwischen Compiler und Laufzeit

[ScummVM 2.8.0, klassisches COST](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/costume.cpp#L1165-L1174)
behandelt 0x71–0x78 als acht direkt kodierte Tonmarken. Der Actor
bekommt die zugehörigen Soundressourcen über
[setActorSounds](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L2047-L2055).
Die Actor-Tabelle selbst ist größer. Acht ist der nachgewiesene
Bereich dieser klassischen COST-Marken, nicht pauschal die Zahl
der Töne, die eine Figur oder ein Abenteuer nutzen kann.

[ScummCs COST-Parser](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/cost_parse.y)
akzeptiert SOUND(1) bis SOUND(8), legt im sichtbaren Compilerpfad
aber 0x70 und die Nummer als zwei Bytes ab. Dieser Pfad ist daher
nicht ohne verbundenen Ressourcenvergleich gleichbedeutend mit
der klassischen nativen Ein-Byte-Marke. Erst einen direkt erzeugten
COST-Ausschnitt im originalen Interpreter prüfen. Falls nötig
die Compileradaptergrenze für genau diese Befehle korrigieren
und mit Pinned-Compiler-Quellnachweis führen, nicht den Interpreter
ändern. Keine Testpassage mit einem gewöhnlichen startSound-Ereignis
als Beleg für eine Costume-Marke umetikettieren.

## Kleine, nutzbare Abnahme

Im bestehenden normalen Animationswerkzeug eine Tonmarke zwischen
zwei Bildern setzen und am zugehörigen Actor einen vorhandenen kurzen
Ton für diese Marke wählen. Ein zweiter Test verwendet eine andere
Marke und einen unterscheidbaren zweiten Ton. Beim Abspielen in
unverändertem ScummVM muss aus dem nativen Actor-/Costume-Ablauf
jeweils der ausgewählte Ton hörbar ausgelöst werden. Ein Durchlauf
ohne Marker bleibt an dieser Stelle ohne Ton.

Auf Desktop speichern, bei 430 px wieder öffnen und bytegleich
exportieren. Den verlinkten COST-Befehlsstrom und die Stock-Audio-
Aufnahme gemeinsam prüfen; keine Meldung allein aus dem sichtbaren
Animationsbild ableiten. Bestehende stumme Bewegungen und beide
Referenzendläufe bleiben unverändert. Mehrfachschleifen und
fortgeschrittene Tonmischung nach dem Erstnachweis angehen.

## Compilerbeleg, noch kein Nachweis einer hörbaren Animation

Der [isolierte Prüflauf](https://github.com/nauen/adventure_studio/actions/runs/48482095578/artifacts/16371175475)
liest den gebauten klassischen COST-Befehlsstrom mit dem vorhandenen
Studio-Leser. Unverändertes ScummC erzeugt zwischen denselben Bildern
112,1 sowie 112,8; der exakt begrenzte Compilerpatch erzeugt 113 bzw. 120.
Die Kontroll-COST-Datei ohne Tonmarken ist vor und nach dem Patch bytegleich.
Das ist ein Compilerbeleg, keine native Audioabnahme. Die Standardverteilung
soll den kompatiblen Compiler verwenden, ohne Autorinnen und Autoren
einen separaten Quellcodebau aufzubürden.

## Nachweis im regulären Studio

Station 7 spielt aus der Bewegungsfolge der Technikerin zwei
verschiedene kurze Töne ab. In der Entwickleransicht stehen an
denselben Stellen Tonmarke 1 und Tonmarke 8; die Vergleichsanimation
ohne Marke bleibt stumm. Die auslösende Aktion startet nur die
Animation. Der [Laufnachweis](https://github.com/nauen/adventure_studio/actions/runs/48484840730/artifacts/16372367378) enthält das gespeicherte Projekt,
die bytegleichen Desktop-/Handy-Exporte und die Audioaufnahme aus
unverändertem ScummVM. Beide bisherigen Enden und der Kontrollspielstand
bleiben erhalten.
