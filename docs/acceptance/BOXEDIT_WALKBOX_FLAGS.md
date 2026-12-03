# boxedit-Abgleich: Walkbox-Eigenschaften bearbeiten

Die fünf Schalter des [ScummC-Editors](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/boxedit.c#L2188-L2221) ändern je ein Bit. Studio soll im vorhandenen Raumeditor dieselbe Eigenschaft an der ausgewählten gespeicherten Box bearbeiten können, ohne Boxnummer, Eckpunkte, Z-Maske, Skalierung oder Routing-Daten zu verändern.

| Bit | Eigenschaft |
| --- | --- |
| 0x08 / 0x10 | Figurenrichtung X- bzw. Y-spiegeln. |
| 0x20 | Spielerspezifisch / Skalierung ignorieren. Ein einzelnes Bit, keine zwei Schalter. In Stock ScummVM greift die Sonderbehandlung für Skalierung gezielt bei Sam & Max; ein Studio-Export ist kein allgemeiner Nachweis dafür. |
| 0x40 | Gesperrt. |
| 0x80 | Unsichtbar bei der Auswahl einer Zielbox; keine pauschale Aussage über explizit verknüpfte Zwischenwege. |

Die [ScummVM-Bits](https://github.com/scummvm/scummvm/blob/f7e4d1fe80cb7b9e2374f511d3bac626cb806d30/engines/scumm/boxes.h#L35-L41), [Sonderbehandlung der Skalierung](https://github.com/scummvm/scummvm/blob/f7e4d1fe80cb7b9e2374f511d3bac626cb806d30/engines/scumm/actor.cpp#L429-L442) und [Zielwahl](https://github.com/scummvm/scummvm/blob/f7e4d1fe80cb7b9e2374f511d3bac626cb806d30/engines/scumm/actor.cpp#L1873-L1885) bleiben unterschiedliche Verträge. Die unteren drei Richtungsbits bleiben bytegenau erhalten. Eine bestehende Rätselbindung besitzt die Laufzeitsperre; keine statische Sperre oder Unsichtbarkeit setzen, die nach dem Öffnen bestehen bliebe. Die UI muss den konkreten Konflikt nennen und eine bearbeitete Auswahl nach Zustandswechsel erneut prüfen.

Nachweis: alle fünf Bits einzeln am BOXD-Export und im Projekt-Roundtrip, unbeteiligte Bytes unverändert. Danach geometrisch eindeutige Seitenbox mit und ohne Sperre beziehungsweise Unsichtbarkeit im regulären Raumeditor einstellen und die unterschiedliche Laufwirkung bei unverändert begehbarem Hauptweg prüfen. X-/Y-Spiegelung getrennt mit asymmetrischen Kostümposen messen; das 0x20-Verhalten nach Spielprofil ausweisen. Keine Abnahme von Dateiaustausch, Undo oder ungeprüften Runtime-Varianten aus diesen Tests ableiten.

## Vorbereitungsstand

[Gezielter GitHub-Actions-Lauf](https://github.com/nauen/adventure_studio/actions/runs/47155976880) reproduzierte den fehlenden Autorenpfad am vorbereiteten RED-Stand und prüfte anschließend neun Fälle zu Flags, Entfernen und Leuchtturm-Raumeditor ohne Fehler. Die native Wirkung und der visuelle Autorenpfad sind noch nicht abgenommen.

Für die Oberfläche: dieselbe gespeicherte Box-Auswahl wie beim Entfernen verwenden und die Felder bei einer anderen Box oder einem anderen Raum aus dem gespeicherten Zustand laden. Beim Speichern keine veralteten Booleans aus dem vorherigen Raum anwenden. Eine Vorher-/Nachher-Prüfung soll die gespeicherte Box-ID, alle fünf Schalter und das unveränderte Routing vergleichen. Das Spielbeispiel verwendet zuerst eine fakultative Seitenbox statt einer Rätselbox auf dem Hauptweg.

Isolierter [nativer Vergleich](https://github.com/nauen/adventure_studio/actions/runs/47160558579): identische Boxen und BOXM-Routen in allen vier Varianten; offen, gesperrt, unsichtbar und wieder geöffnet. Die beiden Negativfälle müssen Ego am nahen Rand zeigen, die Positivfälle den erreichbaren entfernten Bereich. Dieser Vergleich ist noch kein Chrome-Workflow. Der getrennte Chrome-Test `tests/gradio_browser_walkbox_flags.py` beschreibt die fünf Schalter, einen Boxwechsel ohne veralteten Zustand und den unveränderten Leuchtturm-Hauptweg im exportierten Projekt. Erst mit durchgängiger Browser- und nativer Evidenz den betreffenden Teil als abgenommen werten.
