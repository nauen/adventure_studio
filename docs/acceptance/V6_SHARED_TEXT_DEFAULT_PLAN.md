# Eine Anzeigevorgabe für mehrere Spieltexte wiederverwenden

**Abnahme vorbereitet, keine Umsetzung.** Im normalen Editor gibt es
Stilwerte für einzelne Meldungen und Sprechzeilen. Ein Autor kann aktuell
keine native Vorgabe bewusst für mehrere folgende Texte übernehmen und
später wieder zurücksetzen. Das ist eine gemeinsame Autorenfunktion,
nicht je ein Knopf für `printEnd`, `actorPrintEnd` und `egoPrintEnd`.

## Tatsächlicher v6-Vertrag

- Der [klassische v6-Interpreter](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2808-L2832)
  benutzt **denselben** Slot 0 für Raummeldungen, benannte Figuren und
  die aktuelle Spielfigur. Bildtext benutzt Slot 1. Keine separaten
  Vorgaben für die drei Slot-0-Quellnamen versprechen. Die tatsächliche
  Sprecherwahl bleibt Teil jeder Sprechzeile, nicht der gespeicherten
  Stilvorgabe.
- [Begin und End](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L3681-L3725)
  laden/speichern die Vorgabe. Auch die gewöhnliche Sprechfunktion
  lädt sie vor dem Ausgeben; explizite Einstellungen eines einzelnen
  Textes sollen den gespeicherten Standard weiterhin nicht überschreiben.
- [StringTab-Speicherung](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/saveload.cpp#L1179-L1197)
  synchronisiert unter anderem X/Y, rechte Grenze und Ausrichtung sowie
  die entsprechenden Standardwerte. Die [StringTab-Tabelle wird im
  Spielstand tatsächlich serialisiert](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/saveload.cpp#L1734-L1740).
  Das ist ein Quellnachweis, keine bestätigte Studio-Abnahme. Kein
  zusätzlicher Kopierspeicher in Spielwerten ohne belegten Bedarf.

## Minimaler Nachweis

Im passenden bestehenden Textbereich bequem eine Vorgabe mit sichtbarer
fester Position setzen; eine Raummeldung und eine von der Spielfigur
gesprochene Zeile ohne eigenen Stil erben sie. Eine Zeile mit eigener
Position übersteuert sie nur für sich. Gewöhnlicher Raumwechsel und
Speichern/Laden vor der nächsten Meldung prüfen. Nach bewusstem Reset
wieder am ursprünglichen Standardort messen. Bildtext in derselben
Szene und beide bisherigen Enden bleiben unverändert. Kein neuer
Expertenmodus und keine separate Bedienung pro Opcode.

Zu prüfen bleiben native Reset-Initialwerte des Zielprofils, Escape beim
noch offenen Text und konkurrierende Textabläufe. Erst gemeinsamer und
getrennter Slot, dann Stilvarianten. Noch keine neuen Schrift- oder
Farbfelder, solange breitere nicht belegte Autorenfunktionen offen sind.
