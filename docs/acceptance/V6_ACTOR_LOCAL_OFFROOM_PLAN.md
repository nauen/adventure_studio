# Einen Figurenwert ohne erzwungenen Raumwechsel abfragen

Der Nachweis der [Figurenwerte](V6_ACTOR_LOCAL_VALUES_PLAN.md) im aktuellen
Raum bleibt gültig. Aktuell prüft die Oberfläche zusätzlich den Raum und
der erzeugte Code übergeht eine Änderung, wenn die Figur gerade anderswo
ist. Das ist keine Begrenzung des nativen Werts und wird durch dieselbe
normale Autorenaktion behoben, nicht durch einen neuen Sondermodus.

[Unverändertes ScummVM v6 liest die ausgewählte Figur](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L1649-L1672)
und [setzt ihren Platz](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L2130-L2135)
ohne Prüfung auf den sichtbaren Raum. [Studio bindet Figuren im Startscript](../scumm-v6-execution-lifecycle.md).
Keine Sichtbarkeitsregel aus Bewegungs-/Kostümaktionen übernehmen: Die
Figurenwerte liegen am Actor, nicht in der Raumgrafik. Unbekannte Figuren
und ungültige Slots werden weiterhin abgewiesen; der Schreibbefehl
stellt weiterhin den nativen aktiven Actor zurück.

## Kleiner Zeuge

Neue eigenständige Testfigur „Techniker Leitstand“ in Control; die
bisherigen Station-Figuren und Abläufe bleiben unangetastet. Im normalen
Interaktionseditor des Service-Raums in Platz 1 dieses Technikers −513
schreiben und in einen Ziel-Spielwert lesen. Beide Bearbeitungsfelder
müssen die Figur zeigen. Desktop speichern und auf 430 px wieder öffnen.

In unverändertem ScummVM zunächst nur lesen, solange die Spielfigur
nachweislich in Service ist und der Techniker nicht anwesend ist.
Der Statushinweis darf nicht erscheinen. Von dort schreiben und erneut
lesen; die Meldung wird sichtbar. Zielwert löschen und erneut auslesen,
ohne den Ort zu wechseln. Die Meldung muss wiederkehren. Das verhindert,
dass eine gecachte globale Variable den nativen Lesezugriff vortäuscht.
Bestehender gleicher Raum und Spielstandsbeleg bleiben unabhängig.

## Nachweis im regulären Studio

Station 7 setzt den Wert −513 beim Techniker in Control, während die
Spielfigur in Service bleibt. Vor dem Schreiben und nach Löschen des
globalen Lesewerts bleibt der Hinweis aus. Beide expliziten nativen
Lesevorgänge nach dem Schreiben bringen ihn wieder hervor.

Der [Laufnachweis](https://github.com/nauen/adventure_studio/actions/runs/48480785795/artifacts/16369873051) enthält das gespeicherte Projekt, die bytegleichen
Desktop-/Handy-Exporte und die Wiedergabe in unverändertem ScummVM.
Beide bisherigen Enden und der Kontrollspielstand bleiben erhalten.
