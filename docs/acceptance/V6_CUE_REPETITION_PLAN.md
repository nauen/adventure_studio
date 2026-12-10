# Einen Hintergrundablauf ohne Kopien wiederholen

**Im regulären Studio nutzbar.**
Ein benannter Hintergrundablauf kann bereits beim Betreten eines Raums oder
bei einer Interaktion starten, warten, angehalten werden und beim Abbruch
aufräumen. Die Anzahl, nach der der wiederverwendbare Ablauf endet, lässt
sich jetzt im normalen Ablaufeditor einstellen. Das ist etwas anderes
als die vorhandene Wiederholung einer Animation oder MIDI-Phrase.

## Kleinste vollständige Variante

Im bestehenden Hintergrundablauf-Editor die normale Start- und
Abbruchbedienung erhalten. Ergänze einen einzigen Wiederholungsmodus
**Einmal / Feste Anzahl**. Dieselbe Gruppe vorhandener Aktionen läuft
entsprechend oft, ohne Aktionen zu duplizieren. Standard ist einmal;
alte Projekte müssen daher ohne einen neuen Wert unverändert bleiben.
Eine Anzahl unter eins wird im Formular als Eingabefehler erklärt.
Keine künstliche kleine Obergrenze; nur Grenzen akzeptieren, die
der Compiler und das native Skript tatsächlich nachweisen.

Der native Zähler gehört **in den Script-Slot**, nicht in eine
spielweite Variable. Vor der ersten Aktion deklarieren. Für jeden
weiteren Durchlauf dem normalen Scheduler Gelegenheit geben, zu
arbeiten (mindestens einmal zwischen Durchläufen). Das gilt auch
für eine Folge ohne Warteaktion; der Spielablauf soll währenddessen
reagieren und gestoppt werden können. Beim Abbruch gilt der bestehende
Aufräumpfad einmal, nicht pro Durchlauf. Eine konfigurierte Übergabe
wird erst nach dem letzten regulären Durchlauf erreicht. Räume,
spielweite Läufe, Auslösung, paralleler Start und vorhandene
Wartepunkte behalten ihre Bedeutung.

Prüfe zuerst die vom gepinnten Compiler verwendete Adresse und
Operandenbreite des lokalen Zählers. Der dokumentierte Adressbereich
`0x4000–0x400F` umfasst die bereits ausgelesenen Eingabelokale.
Ein wiederholter Ablauf braucht einen lokalen Zähler zusätzlich;
nicht still ein vorhandenes Eingabelokal überschreiben oder alle
bestehenden Abläufe beschränken. Ein separater Rechenwert bzw.
konstante Default-1-Semantik verbraucht für nicht wiederholte
Abläufe keinen zusätzlichen Platz.

## Kleiner normaler Produkttest

In Station 7 einen normalen benannten Wartungsablauf einmal anlegen:
Warnleuchte einschalten, kurze sichtbare Pause, Warnleuchte
ausschalten. Aus demselben Formular zweimal/dreimal wiederholen
und einen Rätselwert pro Durchlauf erhöhen. Nach dem Wiederöffnen
am Handy bleiben Anzahl und identischer Export erhalten. Unverändertes
ScummVM beobachtet die korrekte Zahl und die Abschaltung am Ende.
Ein weiterer Lauf wird bewusst vor dem Ende über die normale
Stoppaktion abgebrochen; weder Restdurchläufe noch die
Hintergrund-Übergabe starten danach. Ein unabhängiger kurzer
Vertrag prüft zwei gleichzeitig gestartete Slots mit individuellen
Zählern sowie gebliebene Captures. Beide vorhandenen Station‑7‑Enden
und der Kontrollspielstand bleiben.

[ScummC-Quellgrammatik](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L1185-L1239)
unterscheidet vorgeprüfte Schleifen, zählergesteuerte Schleifen und
nachgeprüfte Schleifen. Bedingtes Wiederholen sowie Abbruch aus einem
verschachtelten Kontrollblock sind weitere Sprachausprägungen und
werden durch das feste Wiederholen **nicht** als erledigt gewertet.

## Compiler- und Laufzeitgrenzen, die wir prüfen

[ScummC erzeugt Sprungdistanzen mit vorzeichenbehafteten 16 Bit](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_code.c#L931-L974).
Der Wiederholungs-Export muss deshalb einen tatsächlich zu großen
kompilierten Sprung melden, statt ihn zum falschen Ziel zu kürzen.
Das ist eine Grenze der Bytecode-Distanz, keine pauschale Anzahl
zulässiger Aktionen. Für gewöhnliche Folgen reicht dieselbe native
Schleife; ein sehr großer Block kann bei Bedarf in selbstverständlich
nutzbare kleinere Abläufe getrennt werden.

[Script-Lokale sind int32](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script.h#L120-L129),
[ein gepushter Wortoperand nur int16](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L487-L497).
Die vorbereitete reine Codeerzeugung zerlegt große positive feste
Zählwerte daher in kleinere positive Literale. Ein kleiner nativer
Zahlenvertrag muss den Übergang 32.767 → 32.768 belegen, bevor dieser
Bereich beworben wird; der reine Python-Vertrag prüft bisher nur die
Wortbreiten der erzeugten Teilausdrücke.

[Die getrennte Quellsonde](https://github.com/nauen/adventure_studio/actions/runs/48535621207/artifacts/16399739344) bestätigt in unverändertem ScummVM: Zwei parallel gestartete Slots in derselben Definition zählen getrennt (2 und 3 Durchläufe, jeder anschließend genau einmal abgeschlossen). Der Nachweis des echten Produktexports folgt unten.

Der vorbereitete Export prüft die tatsächlichen vorwärts- und rückwärtsgerichteten Sprungdistanzen im kompilierten Raumobjekt vor dem Linken. Die bestehenden Anfangs- und Folgeanweisungen sind eindeutige Anker; keine zusätzliche Testanweisung läuft im normalen Spiel. Ein gültiger nativer Sprung und die Diagnose bei zu großem Block sind getrennt getestet. Der zusätzliche Spielnachweis ist unten verlinkt.

## Nachweis im regulären Studio

[Der Browserlauf](https://github.com/nauen/adventure_studio/actions/runs/48538478446/artifacts/16402588203) stellt den bestehenden Hintergrundablauf
auf drei Durchläufe. Dieselben vier Aktionen und beide Abbruchschritte
bleiben einmal gespeichert. Desktop und Wiederöffnen bei 430 px exportieren
bytegleich (SHA-256 17de34711ce13aca3d11ad40576328eddb84bcfffc46735ae913a6cf36e7b8c2).
[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48538478446/artifacts/16402588203) erreicht den Rätselzustand nach genau drei
Durchläufen, stoppt einen zweiten Lauf vorzeitig mit nur einem Aufräumschritt
für den Abbruchwert und lässt denselben Ablauf anschließend erneut vollständig
durchlaufen. Beide bisherigen Station‑7‑Enden und der Kontrollspielstand
bleiben. Weitere Bedingungen, verschachtelte Schleifen, die maximale Zahl
und ein nativer Abnahmelauf mit Übergabe nach dem letzten Durchlauf sind
durch diesen normalen Studio-Nachweis nicht abgedeckt.
