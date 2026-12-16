# Das Ergebnis eines wiederverwendbaren Ablaufs nutzen

**Sofortige Ergebnisse sind im regulären Studio und in unverändertem
ScummVM belegt.** Ein vorhandener benannter Hintergrundablauf kann eine
Zahl, einen Spielwert oder einen temporären Wert als Ergebnis liefern.
Für geeignete Abläufe ohne Wartepunkt wählt der normale Startschritt
den Zielspielwert. Der vorhandene Start ohne Ergebnis bleibt unverändert.

## Sofortige Ergebnisse in Station 7

Im normalen Editor wurde der temporäre Wert „Messergebnis“ gewählt und
für drei Aufrufe derselben Routine dem Spielwert „ProbeResult“ zugewiesen.
Beim Öffnen, Ziehen und Schließen zeigt eine bestehende Spielentscheidung
in unverändertem ScummVM jeweils 7, 24 und 41. Beide ursprünglichen Enden
und der Kontrollspielstand bleiben erhalten. [Autoren- und Spielnachweis](https://github.com/nauen/adventure_studio/actions/runs/49778408013/artifacts/16989947224).

Projekt und Export wurden bei 1440 und 430 Pixeln regulär gespeichert bzw.
wieder geöffnet. Die Spielarchive sind bytegleich (SHA-256:
`3953b2814dc5d614df4c94febc30d6fd76ef5ed3a4511a37b9bfac25212e7c0e`).
Andere Aufrufkontexte, Überspringen und Ergebnisse aus wartenden
Aufrufen sind nicht Teil dieses Spielnachweises.

## Nachgewiesene Grenze

Der [ScummC-Compiler](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_code.c)
schreibt ein Skriptergebnis in den gemeinsamen `VAR_RETURN`-Wert. Ablesen direkt
nach dem Start eines noch wartenden Ablaufs ist deshalb keine sichere Übergabe.
Der [isolierte Versuch im unveränderten ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49766951781/artifacts/16981924415)
ergab: sofortige Berechnung 20, direkt nach Start des wartenden Ablaufs noch
der alte Wert 77, unabhängige Berechnung 32, nach Weiterlaufen der geteilte
Wert 42. Das ist Compiler-/Laufzeitevidenz am Station-7-Testexport, kein Beleg
eines normalen Autorenwegs.

## Wartende Ergebnisse in Station 7

In einem Hintergrundablauf den gespeicherten Startschritt auswählen.
Mit „Warten und Ergebnis speichern in“ wird der eigene Ablauf nach
Abschluss mit dem gewählten Spielwert oder temporären Wert fortgesetzt.
„Unabhängig starten (nicht warten)“ behält die bisherige Startart.

Im regulären Studio wählten zwei aufrufende Abläufe denselben Zielablauf
mit verschiedenen Eingaben. Das unveränderte ScummVM bestätigte 7 und 24
in derselben sichtbaren Spielentscheidung. Ein dritter Aufruf wurde vor
seinem Abschluss gestoppt; sein bereits gesetzter Wert 90 blieb bestehen.
Desktop und Handy speicherten und exportierten bytegleich. Beide
ursprünglichen Enden und der Kontrollspielstand blieben erhalten.
[Autoren- und Spielnachweis](https://github.com/nauen/adventure_studio/actions/runs/49799471828/artifacts/17001063965) (Spiel-ZIP SHA-256:
`a7232291906f03c4ce3a1cafd2dd4180a323761fa3bfb6b26c73fc8e77c7b279`).

Der wartende Aufruf bleibt im lokalen Speicher seines Aufrufers und
schreibt erst bei Abschluss; er liest nicht den geteilten Rückgabewert.
Belegt sind Hintergrund-Aufrufer und Zielabläufe mit Werten,
Entscheidungen und Wartepunkten. Escape, weitere Abschlussarten des Zielablaufs und gezieltes
Speichern/Laden während eines noch wartenden Aufrufs sind damit nicht
abgenommen.

## Eine Objektaktion wartet auf das Ergebnis

Bei einer normalen Objektinteraktion ohne Escape-Überspringen den
gespeicherten Startschritt auswählen. „Auf … warten und Ergebnis
speichern in“ verwendet denselben bestehenden Ergebniswert. Der nächste
Schritt der Objektaktion beginnt erst nach dessen Zuweisung.

In Station 7 führten Öffnen, Ziehen und Schließen dieselbe Messroutine
mit verschiedenen Eingaben aus. Im unveränderten ScummVM wurde die
darauffolgende sichtbare Aktion je nach Aufruf nach etwa 2,05 Sekunden
ausgeführt. Die Spielentscheidung danach las 7, 24 oder 41. Beide
ursprünglichen Enden und der Kontrollspielstand funktionierten weiter.
Desktop und Handy speicherten und exportierten bytegleich:
[Autoren- und Spielnachweis](https://github.com/nauen/adventure_studio/actions/runs/49805636983/artifacts/17005250836) (Spiel-ZIP
SHA-256 `495bee93580211d3fe0929133fe89b7a9d6ef6f62c1f38d64ef8c57d7276226d`).
