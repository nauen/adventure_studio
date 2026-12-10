# Einen Hintergrundablauf ohne Kopien wiederholen

**Vorschlag für eine fehlende Grundfunktion; kein Implementierungsnachweis.**
Ein benannter Hintergrundablauf kann bereits beim Betreten eines Raums oder
bei einer Interaktion starten, warten, angehalten werden und beim Abbruch
aufräumen. Die Anzahl, nach der der wiederverwendbare Ablauf endet, lässt
sich im normalen Ablaufeditor noch nicht einstellen. Das ist etwas anderes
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
