# Offene ScummC-Einträge nach Autorenaufgabe prüfen

**Arbeitsplan, kein neuer Fertigstellungsgrad.** Ausgangspunkt ist
`main` nach dem Musik-Gesamtpegel (#852): 49 „Nicht geprüft“, davon
46 Einträge in den Text-/Zeichenfamilien einschließlich Fonts und
Bestätigungen. Diese Zeilen beschreiben keine 46 fehlenden Studio-Funktionen.
Mehrere Namen sind Varianten desselben nativen Textparsers.

| Autorenaufgabe | Nächster belastbarer Schnitt | Nicht vorweg als fertig zählen |
| --- | --- | --- |
| Platzierter Raumtext und Bildtext | Gleicher Text, anderer Anker und Palettenplatz; die nächste Standardmeldung bleibt gleich. | Vorübergehender Standard und dauerhaft gespeicherte Vorgaben brauchen getrennte Belege. |
| Figur spricht am Kopf oder an fester Stelle | Gemeinsames Sprechformular für die gewählte Figur und Spielfigur, mit vorhandener Aufnahme und erstem/letztem native frame. | Bei echten Figuren gilt der native Figuren-Farbwert. Verhalten und Kopplung an die Figurenanimation sind nicht aus einer Raummeldung ableitbar. |
| Bestätigung und Entwicklungsprotokoll | Je einen tatsächlichen Output aktivieren und mit/ohne vom Compiler akzeptierte Positions- und Stilanweisungen vergleichen. | Keine wirkungslosen Schalter bauen. Nur als Zielgrenze behandeln, wenn der konkrete Ausgabeweg und der Test das bestätigen. |
| Spielschrift während des Spiels wählen oder laden | Vorhandene Studio-Ressourcenzuweisung vom Wechsel des getrennten nativen Rendering-Kanals abgrenzen. | Statischer Font-Import beweist nicht das Verhalten bei laufendem Dialog oder Raumwechsel. |
| Musikspieler als Gruppe konfigurieren | Laufenden MIDI-Player und Spiel-, Mixer- oder Gruppenwert bewusst getrennt prüfen; eine reale Änderung hörbar machen. | Nicht bloß Takt-Randfälle ergänzen. Unbekannte Steuerbefehle nur dort als relevant führen, wo der Ziel-Interpreter sie verarbeitet. |
| Figuren- und Objektwerkzeuge | Aktuellen Frame beobachten, auf sichtbare Animation warten, Name/Ressource zur Laufzeit ändern und Z-Verdeckung erkennbar kontrollieren. | Nicht angezeigte Änderung oder interne Sonderfälle ohne Autorenweg sind noch keine Abnahme. |

[ScummC-Print-Familien](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L28-L124)
und [native v6-Kanäle](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2808-L2832)
beschreiben den gemeinsamen Parser, nicht automatisch die sichtbare Wirkung.
[Die Ausgabepfade](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/string.cpp#L95-L177)
zeigen, warum derselbe Alias für Bildtext, einen Diagnoselog oder das
Systemfenster unterschiedliche Bedeutung hat.

Die grammatikgesteuerte Ablaufwiederholung ist wiederum keine dieser
325 Builtin-Zeilen. Die Grammatik, Ressourcen und Werkzeuge separat
abgleichen. Produktabnahme 6/13 nicht mit diesem Arbeitsplan erhöhen.

## Bestätigter Ausgabeweg für das Testprotokoll

[Der Stock-Quelltest](https://github.com/nauen/adventure_studio/actions/runs/48545660859/artifacts/16404363863) schreibt sowohl den unveränderten
als auch den mit nativen Positions-, Ausrichtungs-, Farb- und
Default-Anweisungen aufgebauten Text in dasselbe Debug-Protokoll.
An der angegebenen Position bleibt das Spielbild pixelgleich (0
geänderte Pixel). Der Textpfad der klassischen Ziel-Engine ruft für
Kanal 2 die Protokollfunktion auf und keinen der grafischen Renderer.
Die akzeptierten Layoutnamen definieren in diesem geprüften Pfad daher
keinen zusätzlichen sichtbaren Autorenregler. Andere Textkanäle und
abweichende Zielprofile werden nicht hiermit freigegeben.

## Nach #859: 42 ungeprüfte Namen, nicht 42 fehlende Autorenfunktionen

Im [Abgleich des integrierten Stands](https://github.com/nauen/adventure_studio/blob/f119d91e10e905e59b822ba861cf0a160e2fad4f/docs/scumm-v6-reference/scummc-studio-abgleich.csv)
liegen 34 davon in bereits bekannten Textkanälen. Gruppierung für die
weitere Prüfung; keine zusätzlichen Schalter oder Statusänderung:

| Autorenaufgabe | Ungeprüfte Namen | Nächster sinnvoller Nachweis |
| --- | ---: | --- |
| Sprechtext von Spielfigur oder Nebenfigur | 9 Spielfigur, 3 Figur | Alle 9 Spielfigur-Namen haben dieselben Opcodes und Operanden wie die Figurvarianten. Nur das bereits erfasste `egoPrintBegin` setzt den anderen Sprecher. [Studio-Nachweis](V6_POSITIONED_SPEECH_PLAN.md) und [Quellsonde](https://github.com/nauen/adventure_studio/actions/runs/48541998332/artifacts/16403967140) weiterverwenden. |
| Raum- und Bildtext sichtbar platzieren | 4 Raum, 2 Bildtext | Erst unterscheiden, was der Zielrenderer tatsächlich nutzt, und welche Einstellungen dauerhaft auf Folgeaktionen wirken. Kein dauerhaft gespeicherter Standard aus einem Reset-Nachweis. |
| Spielerhinweis als Fenster | 8 | [Klassische Fenster-Quellprüfung](V6_CLASSIC_SYSTEM_BANNER_LAYOUT_SOURCE.md): eigene GUI-Fenstergeometrie und GUI-Farben; nicht die Actor-Slot-Regler anbieten. Andere Profile getrennt. |
| Ablauf im Entwicklungsprotokoll beobachten | 8 | [Vorhandener Stock-Quelltest](https://github.com/nauen/adventure_studio/actions/runs/48545660859/artifacts/16404363863): lesbarer Debugtext ohne sichtbare Pixeländerung. Keine in dieser Ausgabe wirkungslosen Textlayout-Schalter erfinden. |
| Übrige Autorenbereiche / Werkzeugprüfung | 8 | Schrift-/Maskenfamilie, Tondatei und Spielaktionslayout getrennt von Textrendering einordnen; eigenständige Produktlücken haben Vorrang. |

Der Zähler nennt 2 vollständig, 260 teilweise, 18 Prüfbedarf, 42
ungeprüft und 3 außerhalb des v6-Ziels. Die 6 von 13 Produktabnahmen
sind eine separate Messung. Insbesondere zählt ein Alias nicht als
separate neue Produktfunktion. Eine direkte normale Spielfigur-
Abnahme für fest platzierte Sprache kann später die bestehende
Form und den Stock-Test ergänzen, nicht ein zweites Sprecherformular.
