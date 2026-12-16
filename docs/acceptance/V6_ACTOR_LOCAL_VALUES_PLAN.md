# In einer Figur eigene Zustände speichern

Ein Ablauf kann einem bestimmten NPC einen eigenen Wert geben und ihn
später wieder lesen, ohne den Wert anderer Figuren zu ändern. Im
vorhandenen Interaktionseditor wird die Figur gewählt; eine gemeinsame
Auswahl benennt die nativen Speicherplätze ab 1. Beim Lesen kann der
Autor das Ergebnis direkt in seinen Spielwert schreiben. Keine
Experten- oder Opcode-Liste.

[ScummC setzt und liest die Figurenwerte](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L487-L491),
der [Lesebefehl](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L916-L920)
adressiert Figur und Platz. Die
[klare v6-Speichergrenze](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.h#L190-L202)
sind 27 vorzeichenbehaftete Wortwerte; die
[Runtime](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L3768-L3777)
indiziert mit 0 bis 26. Der Editor setzt Platz 1 auf den ersten
nativen Platz um. Kein zweiter globaler Zwischenspeicher als Ersatz.

**Kleine Abnahme:** In Station 7 schreibt ein sichtbarer Ablauf −513
in Platz 1 der Technikerin und 42 in Platz 2. Der gleichnamige Platz
des Roboters bleibt 0. Die Werte werden später gelesen und steuern eine
sichtbare Antwort. Desktop-Editor speichern und bei 430 px wieder
öffnen; denselben Export bytegleich im unveränderten ScummVM prüfen.
Nach Laden bleiben die Werte unterscheidbar; beide bisherigen Enden
bleiben spielbar. Ein Wechsel der Animationsgrafik ist kein notwendiger
Teil dieser Grundfunktion.

## Der Ladebeleg darf nicht nur globale Werte wieder anzeigen

Der Zeuge verwendet den vorhandenen StatusPanel-Ablauf in Service:

1. Open schreibt die zwei Figurenwerte, Pull liest die zwei Plätze der
   Technikerin und Platz 1 des Roboters. LookAt zeigt die passende Meldung.
2. Close am StatusPanel löscht nur die **drei globalen Ergebniswerte**
   (mit einem vom erwarteten Ergebnis verschiedenen Startwert); danach
   darf die Meldung nicht sichtbar sein. In einen eigenen nativen
   Testspielstand sichern, ohne die bisherigen Endläufe zu verändern.
3. Close am separaten AlarmPanel überschreibt nur Platz 1 der
   Technikerin mit 0. Die danach erneut angeforderten Werte ergeben
   noch keinen Treffer.
4. Den Spielstand laden. Vor dem erneuten Auslesen fehlt die Meldung
   weiterhin. Pull liest jetzt −513, 42 und 0 und stellt sie wieder her.
   So ist weder ein zuvor gespeichertes globales Ergebnis noch
   unveränderter Speicher nach misslungenem Laden als Beleg ausreichend.

[Stock ScummVM serialisiert die 27 Einträge ab Save-Version 41](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L4580-L4584).
Ältere Save-Versionen sind nicht Gegenstand dieses ersten Tests.

## Nachweis im regulären Studio

Station 7 hält −513 und 42 auf zwei Plätzen des Technikers; derselbe
Platz beim Roboter bleibt 0. Vor dem nativen Speichern werden die drei
globalen Prüfwerte zurückgesetzt. Nach einer Änderung des Technikers
bestätigen Laden und erneutes Lesen alle drei ursprünglichen Werte.

Der [Laufnachweis](https://github.com/nauen/adventure_studio/actions/runs/48474363561/artifacts/16366728958) enthält das gespeicherte Projekt, die bytegleichen
Desktop-/Handy-Exporte und die Wiedergabe in unverändertem ScummVM.
Beide bisherigen Enden und der Kontrollspielstand bleiben erhalten.
Der [Integrationslauf](https://github.com/nauen/adventure_studio/actions/runs/48478161121/artifacts/16369119467) vergleicht die bytegleichen Projekte
und Exporte nach Zusammensetzen mit dem bereits getesteten Tastenstatus.

Der [gezielte Nachlauf](https://github.com/nauen/adventure_studio/actions/runs/48478813308) prüft die bereits erzeugten Dateien und die beiden Editor-Formulare.
