# Spieltexte als Werte setzen und später verwenden

Eigenständige Autorenfähigkeit: Ein Zweig setzt einen benannten
Textwert, ein späterer Ablaufschritt verwendet ihn beispielsweise
als Beschriftung einer vorhandenen Spielaktion. Der Titel darf im
normalen Editor frei gesetzt werden; kein JSON, keine Ressourcennummern.
Diese Fähigkeit ist etwas anderes als eine einmalige feste Beschriftung
oder Typografie.

## Nachgewiesene Compiler- und Engine-Eigenschaften

- ScummCs [String-Zuweisung](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_code.c)
  erzeugt den besonderen Array-Schreibbefehl. In
  [ScummVM 2.8.0, script_v6.cpp](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp)
  alloziert `SO_ASSIGN_STRING` den String-Puffer selbst. Das belegt
  keinen ausdrücklich ausgegebenen `dimChar`-Opcode. Eine spätere
  Ressourcenprüfung soll unterscheiden: gespeicherten Text zuweisen,
  explizite Größe eines Char-Puffers, zweidimensionale Puffer, und
  Freigabe mit `undim`.
- [`setVerbNameString`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/man/functions/setVerbNameString.xml)
  verwendet die Textressource. Der Originalinterpreter kopiert sie
  in die Verb-Ressource und schaltet den Platz auf Text. Null erzeugt
  eine leere Beschriftung. Erneute Zuweisung zum Textwert verändert
  eine bereits kopierte Beschriftung erst nach erneuter Übernahme.
  [OpenQuests Dialogliste](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/examples/openquest/dialog.scc)
  ist ein reales Beispiel für diese Trennung.
- Im klassischen Zielprofil vor HE61 wandelt der Stock-Interpreter
  im selben `defineArray`-Code alle nicht als String allozierten
  Arrays in native 16-Bit-Integer-Arrays um. Bit/Nibble/Byte und ihre
  2D-Pendants ergeben deshalb keinen zusätzlichen Author-Modus.
  Vor einer Umstufung derselben Zeilen einen Stock-Vergleich (z. B.
  513 in 1D und 2D tatsächlich schreiben/lesen) durchführen, nicht
  nur die Namen oder den Compiler-Opcode zählen. HE-Profile bleiben
  getrennt.

## Kleiner erster Autoren- und Spielnachweis

Eine vorhandene eigene Spielaktion in Station 7 verwenden. Zwei
alternative normale Interaktionen setzen denselben Textwert auf
unterscheidbare Beschriftungen. Ein dritter Schritt liest den Textwert
zur Laufzeit und beschriftet die Spielaktion. Die räumliche Position,
Anklickbarkeit und Tastenzuordnung der Aktion bleiben bestehen.
Den Textwert anschließend wechseln, solange die alte Beschriftung
noch angezeigt wird; erst erneute Übernahme zeigt den neuen Text.
Keine zweite feste Verb-Beschriftung als vermeintlichen Nachweis
dafür verwenden. Wenn ein „Textwert leeren“-Schritt separat angeboten
wird, den alten Speicher freigeben und die native Null-Auswirkung
getrennt nachweisen.

Normal auf Desktop anlegen, auf 430 px wieder öffnen, dasselbe ZIP
ausführen. Vor- und Nachzustand sichtbar und per Tastenkürzel am
unveränderten ScummVM prüfen. Beide bestehenden Enden und
Kontrollspielstand bleiben erhalten. Den Wort-/String-Array-Quellbefund
bis zur tatsächlichen Ausführung nicht als neue Vollabnahme ausweisen.

## Vergleich im unveränderten klassischen Interpreter

Der [separate native Prüflauf](https://github.com/nauen/adventure_studio/actions/runs/48488387601/artifacts/16374275300)
schreibt 513 und liest 513 aus Bit-, Nibble-, Byte- und Word-Arrays
(jeweils ein- und zweidimensional). Char-Arrays lesen in beiden
Dimensionen 1 zurück; `undim` setzt den Ressourcenzeiger danach auf 0.
Dieser geprüfte Unterschied erklärt, warum das Studio keine eigenen
Bit-/Nibble-/Byte-Modi für identische klassische Werte braucht.
Es ist ein Stock-Laufzeitbeleg, noch kein weiterer eigener
Desktop-/Handy-Autorenablauf.

## Nachweis im regulären Studio

Station 7 wurde im normalen Editor mit einem Textwert und zwei wechselnden
Beschriftungen gespeichert und bei 430 px Wiederöffnung bytegleich exportiert.
Der [Browser-Lauf](https://github.com/nauen/adventure_studio/actions/runs/48493958784/artifacts/16375807229) belegt die gespeicherten Einstellungen und das ursprüngliche Spielpaket.
Das Spiel zeigt nacheinander SUCHEN und MESSEN erst bei ausdrücklicher
Übernahme. Eine Zuweisung und die Speicherfreigabe ändern den zuletzt
kopierten Titel nicht von selbst. Nach Übernahme des leeren Werts bleibt
der Platz ohne Beschriftung, aber mit seinem ursprünglichen Tastenkürzel.
Der [native Prüflauf](https://github.com/nauen/adventure_studio/actions/runs/48494948018) spielt dieselben Originalbytes ohne neu zu exportieren.
Beide bisherigen Endläufe und der Kontrollspielstand bleiben erhalten. ZIP SHA-256: `42c0a23aa1f920f9729e3dd3c3f65312fa7b487dae11418499e881a3d7607f0d`.

Die Namenslänge folgt dem tatsächlichen ScummC-Objektformat, nicht einer
Studio-Quote: [ein Längenbyte für das native Symbol](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_roobj.c#L1012-L1017)
ergibt 245 ASCII-Zeichen zuzüglich des generierten Präfixes. Der
[gezielte Compiler-/Linker-Prüflauf](https://github.com/nauen/adventure_studio/actions/runs/48495974563)
prüft Namen an dieser Grenze.
