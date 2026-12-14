# Offene Textbefehle: fünf Prüfungen statt elf neuer Bedienelemente

**Quellabgleich, keine zusätzliche Abnahme.** Die elf noch als
„Nicht geprüft“ geführten Compiler-Namen fallen in fünf Autorenaufgaben
oder technische Verträge. Die bestehenden Nachweise bleiben unverändert.

| Autorenaufgabe | Befehle | Was vorhanden ist und welcher Nachweis fehlt |
| --- | --- | --- |
| Text der aktuellen Spielfigur ausrichten und umbrechen | `egoPrintLeft`, `egoPrintClipped` | Derselbe Sprechkanal wie bei einer benannten Figur. Der [normale Ablauf mit Figurenwechsel](V6_CURRENT_PLAYER_SPEECH.md) belegt mittigen Text, nicht linksbündigen Text mit Umbruch. Nur einen Ablauf prüfen: „Spielfigur“, feste Position, linksbündig und rechte Kante; im bestehenden Station-7-Wechsel Position und Zeilen zählen. Kein neues Formularfeld. |
| Farbe für eine sprechende Figur wählen | `actorPrintColor`, `egoPrintColor` | Der v6-Interpreter liest für eine tatsächliche Figur deren Sprechfarbe, nicht die Farbe des Textslots. Die normale Aktion „Actor Sprechfarbe“ setzt genau den Figurenwert. Den vorhandenen Autorenweg mit benannter und danach gesteuerter Figur und einer getrennten Raummeldung messen. Keine zweite Farbwahl für wirkungslose Slot-Farbe erzeugen. |
| Text ohne Figur zeigen oder in das Bild einprägen | `printMumble`, `printOverhead`, `cursorPrintOverhead` | `print` setzt ausdrücklich keinen Sprecher; dort fehlen Mund- und Kopfbezug. Der Bildtext liest das Animationsflag als Einprägung, und `cursorPrintOverhead` setzt das Flag auf den Einprägungszustand zurück. [Einprägen und flüchtig zeichnen](V6_RASTER_TEXT_LIFETIME_PLAN.md) sind bereits sichtbar belegt. Für die offenen Alias-Namen eine kleine native Gegenprobe mit identischer Ausgabe bzw. gleichwertiger Einprägung verwenden; kein Kopfpositionsfeld für Bildtext. |
| In einer Szene zwischen zwei vorhandenen Zeichensätzen wechseln | `initCharset` | [Spielschrift zuweisen](V6_CUSTOM_CHARSET_ASSIGNMENT.md) ist bereits belegt. Der Bootstrap wechselt die beiden Standards im generierten Spiel selbst; ein gesteuerter Wechsel zwischen zwei projektgebundenen Ressourcen ist dadurch nicht belegt. Standardwechsel betrifft Sprech-/Meldungs- und Bildtextkanal, nicht pauschal das GUI. Falls der normale Ablauf fehlt, zuerst Wechsel und Rückkehr mit bereits vorhandenem CHAR-Import prüfen. |
| Zeichensatz vorbereiten, freigeben oder seine Farbtabelle ändern | `loadCharset`, `nukeCharset`, `setCharsetColors` | Laden übernimmt die eingebettete Farbtabelle, Freigeben entfernt die Ressource aus dem Engine-Cache. Eine andere Tabelle betrifft den Zeichensatz des Bildtext-Standards, nicht eine neue Raum-Palette. Erst nativen Ablauf mit zweiter Ressource, Vergleich und Kalt-/Wiederverwendung prüfen; nicht mit einem neuen Glypheneditor, Schriftvarianten oder Gestaltung beginnen. |

Die Zuordnung folgt [ScummC-Printmakros und Opcode-Liste](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h),
[ScummVM-Kanalwahl](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2808-L2832),
[Textregistern](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L3681-L3725),
[Sprechfarbe einer Figur](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L3486-L3511),
[Bildtextpuffer](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/string.cpp#L1337-L1357),
[Zeichensatzvorgaben](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/string.cpp#L1815-L1828)
und [Ressourcen-Lebenszyklus](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/resource.cpp#L563-L592).
Für das Zusammenführen von Nachweisen jeweils klar trennen: gleicher Opcode,
gleiche Laufzeitwirkung und eigener regulärer Autorenweg.
