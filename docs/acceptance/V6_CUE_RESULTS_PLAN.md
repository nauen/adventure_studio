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

## Noch offen: Ergebnis eines wartenden Aufrufs

Einen vorhandenen Ablauf im regulären Editor mit einem Ergebnis versehen.
In einer Interaktion oder einem anderen Ablauf die Startwerte und das Ziel für
das Ergebnis wählen. Ein unmittelbar laufender Ablauf kann sein Ergebnis ohne
Warten liefern. Ein wartender Ablauf darf erst am tatsächlich erreichten
Ende genau seines Aufrufs liefern. Abbruch, ausbleibender Abschluss oder ein
anderer parallel laufender Aufruf dürfen keinen alten oder fremden Wert
übernehmen. Das sind zwei sichtbare Aufrufarten, keine Einschränkung für
bestehende Hintergrundabläufe und kein neuer Expertenbereich.

- Station 7: Zwei Aufrufe derselben Routine erhalten verschiedene Eingaben.
  Beide Ausgaben werden unmittelbar in einer sichtbaren Entscheidung
  verwendet. Zusätzlich einen Aufruf vor dem Ende abbrechen: sein Zielwert
  muss unverändert bleiben.
- Bei 1440 und 430 Pixeln regulär speichern, wieder öffnen und bytegleich
  exportieren. Das unveränderte ScummVM muss passende Ergebnisse für beide
  Aufrufe sowie den unveränderten Zielwert beim Abbruch zeigen. Beide
  ursprünglichen Enden und der Kontrollspielstand bleiben erhalten.
- Ein direkter Aufruf darf den gemeinsamen nativen Rückgabewert nur lesen,
  wenn der aufgerufene Pfad bis zur Rückgabe nicht an den Scheduler abgibt.
  Für längere Aufrufe muss die Zuordnung unabhängig von diesem geteilten
  Wert sein. Abbruch, Raumwechsel, Speichern und Laden dürfen keine
  verspätete Zuweisung aus einer alten Ausführung auslösen.
