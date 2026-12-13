# Einen Rätseldurchlauf überspringen oder die Wiederholung gezielt abschließen

**Teilfunktion für 2-V6; Browser- und Spielprüfung belegt.** Ein
Wartungsablauf in Station 7 prüft mehrere Bedienfelder. Ein bereits
geprüftes Feld überspringt nur die restlichen Aktionen dieses Durchlaufs.
Wird das Ziel vorzeitig erreicht, endet die Prüfung regulär und der
gewählte nächste Ablauf aktualisiert die Anzeige genau einmal. Ein
ausdrücklicher Stopp bleibt ein Abbruch. Das sind keine neuen Musik-
oder Timingvarianten.

## Bestehenden Editor verwenden

Im regulären Hintergrundablauf mit Wiederholung die zwei
Aktionen für den Wiederholungsblock verwenden: „Nächster Durchlauf“ und
„Wiederholung beenden“. Eine Bedingung verwenden Autoren wie bisher über
„Wenn …, sonst …“ oder einen Fall. Kein zweiteiliger Ersatz aus neu
gestarteten Hintergrundskripten und keine Rohskripte. Der vorhandene
Schritt „Ablauf nur fortsetzen, wenn“ beendet weiterhin den kompletten
Aufruf; der Stopp führt weiterhin die Abbruchaktionen aus.

Im Hauptablauf ohne Wiederholung und in „Beim Stoppen“ diese zwei Aktionen
nicht anbieten und ungültige gespeicherte Kombinationen erkennbar ablehnen.
Innerhalb einer Entscheidung wirken sie auf den Wiederholungsblock,
nicht nur auf den gewählten Zweig. Erste Prüfung mit fester Durchlaufzahl
und bestehender Folgeübergabe; die Variante ohne feste Zahl bleibt beim
bisherigen getrennten Stoppvertrag, bis sie ausdrücklich getestet ist.
Bereits gespeicherte Abläufe ohne neue Aktionen unverändert exportieren.

## Native Grenze und Test

[Der festgelegte ScummC-Compiler](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_code.c#L931-L974)
verlegt beim `for` ein `continue` zum Nachausdruck und ein `break`
hinter die Schleife. Der Studio-Emitter setzt die Skriptpause heute ans
Ende des Schleifenkörpers. Ein nacktes `continue` würde sie auslassen.
Den Scheduler-Wartepunkt also auch auf dem Überspringpfad vor dem
nächsten Durchlauf ausführen (nicht nach dem letzten). Beim Abschließen
genau einmal die bestehende Folgeübergabe erreichen. Die tatsächlichen
Sprungweiten vor dem Linken prüfen, nicht still kürzen. Eine Folge
von Übergaben darf nicht ohne Wartepunkt im Kreis laufen. Eine Pause
nach einem möglichen frühen Abschluss schützt diese Folge nicht.
Das ist vom schon belegten
[Wiederholen bis zum Stopp](V6_CONTINUOUS_CUE_PLAN.md) getrennt.

Im normalen Station-7-Editor einen Ablauf mit vier Durchläufen anlegen.
Jeder erhöht zuerst den Prüfwert. Bei 2 den Rest überspringen, bei 3
vorzeitig regulär abschließen. Ein zweiter Messwert, der nur am Ende
des Körpers steigt, muss 1 bleiben. Das Folgesignal muss genau einmal
erscheinen; Durchlauf 4 und Abbruchsignal dürfen nicht auftreten.
Ein Kontrolllauf ohne frühes Ende zeigt, dass Überspringen beim letzten
Durchlauf nicht blockiert. Ein ausdrücklicher Stopp während des Ablaufs
bewirkt nur Aufräumen, keine Folgeübergabe. Desktop und 430 Pixel
speichern, erneut öffnen und bytegleich exportieren; mit demselben
Export in unverändertem ScummVM prüfen. Beide bisherigen Enden und
Kontrollspielstand bleiben erhalten.

## Nachweis im regulären Studio

[Browser und unverändertes ScummVM mit Originalartefakt](https://github.com/nauen/adventure_studio/actions/runs/49068151172/artifacts/16656533605):
Die drei Aktionen wurden in normalen Fällen und einem Wenn-Zweig
eingefügt. Beide Ansichten (1440 und 430 Pixel) speichern dieselbe
Projektdatei und exportieren bytegleich. SHA-256 des ZIP:
`b010f800a2dbd665f6c8aa23e1f7a47e264dff179ba66f77c898b7c2dc8e12df`.

Drei unabhängige Läufe im selben Spiel unterscheiden die Ergebnisse. Beim
frühen Ende bleibt es bei drei begonnenen Durchläufen und einer vollständig
ausgeführten Folge; die Übergabe läuft einmal ohne Abbruchaktion. Der
Kontrolllauf erreicht Durchlauf vier und überspringt dessen Rest, bevor
ebenfalls genau eine Übergabe erfolgt. Der ausdrückliche Stopp löst einmal
die Abbruchaktion aus und keine Übergabe. Beide bisherigen Station-7-Enden
und der Kontrollspielstand bleiben erhalten. Die Pflichtabnahme 2-V6
bleibt offen.
