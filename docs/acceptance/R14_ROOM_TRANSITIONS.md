# R14: Ein- und Ausblenden beim Raumwechsel

Bereits abgenommen ist direktes Ein-/Ausblenden innerhalb eines Raums. Der Raumwechsel ist ein eigener ScummC-v6-Pfad: `screenEffect` setzt laut [Stock ScummVM v2.8](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L1944-L1952) im niedrigen Byte den Einblend-Effekt und im hohen Byte den Ausblend-Effekt. Operand Null ist ein unmittelbarer Einblend-Aufruf mit dem aktuellen Effekt, kein Paar zum Zurücksetzen. [Raumwechsel](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/room.cpp#L48-L63) blendet zuerst den bisherigen Raum aus und übernimmt die Einblendung für den neuen Raum. Rollen unterscheiden sich: [Grafikcode](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/gfx.cpp#L4073-L4186) implementiert beispielsweise Scrollrichtung 130–133 nur beim Einblenden.

## Autoren- und Spieltest

Am Leuchtturm den Übergang Werkstatt → Hafen nutzen. Die bestehenden Koordinaten und Rätselbindungen nicht neu erstellen. Der Zielraum mit ihrer eigenen Palette macht die alte Raumfarbe und die neue Pixelblende im selben nativen Spiel eindeutig messbar. Die Oberfläche muss den Geltungsbereich der Einstellung erklären: Standardübergang, ausdrücklich so authorierter Durchgang oder der native globale Zustand sind unterschiedliche Wirkungen. Kein verstecktes Umsetzen zum Standard, das einen nachfolgenden Raumwechsel verfälscht.

- Vor dem Öffnen der Passage den alten Raum beobachten. Für den geprüften Paarwert sind alter Ausblendzustand (Palette-Farbe 0, nicht pauschal Schwarz), neue Zwischenframes und korrekt sichtbarer Zielraum nachzuweisen. Anderen Übergang und Rückweg separat testen; nicht beide aus derselben Probe ableiten.
- Bei einer falschen Effektseite einen nutzbaren Fehler anzeigen, nicht still einen anderen Effekt exportieren. Weitere vorkommende native Modi im Test separat klassifizieren. Benutzung, Inventarregeln, Ankunft und Leuchtturm-Ende müssen unverändert funktionieren.
- Keine v7-Videoformate; das gekoppelte Studio-Datei-/Chrome-/Native-Artefakt bleibt der Abnahmenachweis. Der getrennte Packtest ist nur ein Compiler-/Engine-Vertrag.

## Getrennter Studio-Schritt

„Raumwechsel-Effekte einstellen“ ist ein explizit global gesetzter v6-Übergang, kein versteckter Wert an jeder Tür. Im Sequenzeditor tragen zwei getrennte Felder Ein- und Ausblenden ein; die Hinweise nennen die Engine-Modi und ihre Seite. Speicherung hält beide Werte einzeln. Im überspringbaren Ablauf übernimmt Escape das letzte beabsichtigte Übergangspaar vor dem abschließenden Raumwechsel, anstatt frühere Einstellungen oder Wartezeiten erneut abzuspielen. Das Anwenden auf genau einen Durchgang mit anschließender Wiederherstellung ist hiervon zu unterscheiden.

## Nachweisgrenze des Stock-Profils

Ausblendeffekt 2 ist in ScummC kodierbar, löste im Leuchtturm-Export aber einen Abbruch in ScummVMs `drawStripToScreen` aus ([nativer Lauf](https://github.com/nauen/adventure_studio/actions/runs/47209923848)). Studio weist genau diese Kombination aus Effektseite und v6-Profil mit einer Alternative zurück. Andere tabellenbasierte Übergänge sind getrennt zu prüfen. Die positive Abnahme nutzt ausgehend 135 (Spalten) und eingehend 128 (Standard-Pixelblende), einschließlich Escape und bestehenden Enden. Ein abgestürztes oder stehengebliebenes Bild gilt nicht als Übergangsnachweis.

[Chrome und Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47217103841/artifacts/15779124062) verwenden bytegleiche `.000` und `.001`. Das geprüfte Paar bleibt im Spiel nach Escape aktiv. Beide bisherigen Endläufe (normal und nach Laden) melden Exit-Code 0. Das Ausblenden wird getrennt von Dock-Pixeln und stabiler Hafenkulisse beobachtet.

## Korrektur des übernommenen Standardübergangs (#1074)

Der gepinnte [ScummC-Road-Bootstrap](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/examples/road/common.scc#L993-L1012)
setzt den sichtbaren Bereich 0–144 und die Einblende auf 5. Die
[Stock-ScummVM-Tabelle](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/gfx.cpp#L164-L177)
für den inversen V1/V2-Iris-Effekt hat neun Iterationen. Bei der realen
Rückkehr zur Funkwache blieben die unteren acht Zeilen zu 100 % vom
vorherigen Kai bestehen; das ursprüngliche Spiel war technisch spielbar,
die Grafik aber sichtbar fehlerhaft.

Der Bootstrap übernimmt als Standard die native Pixel-Einblende 128,
die Ausblende bleibt 0. Ausdrücklich authorierte Übergangspaare bleiben
unverändert. [Das unveränderte Studio-Projekt wurde erneut regulär
exportiert](https://github.com/nauen/adventure_studio/actions/runs/53168182579/job/164644146925). [Stock-ScummVM](https://github.com/nauen/adventure_studio/actions/runs/53168182579/job/164645055259) prüft beim Rückweg jede
der acht Bildzeilen; alle liegen bei mindestens 97,5 % Treffer, nach
Abschluss der Pixelblende beim Funkruf alle bei 100 %. Die komplette
Rätselkette und Stimme/Musik bleiben erhalten. [Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53168182579/artifacts/18413661013).
