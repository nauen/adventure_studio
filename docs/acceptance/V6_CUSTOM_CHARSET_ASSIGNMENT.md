# Eigene v6-Spielschrift im Studio und im nativen Spiel

Die Auswahl enthält die originalen CHAR-Bytes, einen SHA-256 und die
explizite nicht-ASCII-Zuordnung. Kein Pfad auf dem Autorenrechner und keine
Annahme über den Inhalt des Slots 0x80. Vor dem Linken müssen die
tatsächlich verwendeten Bytepositionen des erzeugten Story- und VOC-Plans
und die festen ASCII-Slots in der unveränderten Schrift vorhanden sein.

Die ScummC-Toolchain generiert bei Stimmen mit erweiterten Zeichen einen
gemeinsamen Zeichensatz. Eine optionale Benutzerschrift muss nach der
Bestimmung dieses gemeinsamen Plans und vor dem Linken gelten; sie
darf nicht still von der automatischen Stimme-/Sprachschrift überschrieben
werden. Ohne Auswahl läuft der bestehende Export unverändert. Ist nach
einer Textänderung die Zuordnung nicht mehr vollständig, zeigt Studio
die betroffenen Slots, statt einen sichtbaren falschen Buchstaben zu erzeugen.

[Abgenommen in Chrome und Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47222137886/artifacts/15781208404): eigenes .char als Spielschrift zuweisen, im gemeinsamen Leuchtturm-Projekt speichern und wieder öffnen. Die SHA-256-Werte der beiden Spieldateien und die zugewiesenen CHAR-Bytes stimmen überein. Die benutzte Dialogmaske unterscheidet sich sichtbar vom Standard (Überlappung 5,4 %); die beiden Endläufe bleiben unverändert erreichbar. [Chrome-Rundlauf](https://github.com/nauen/adventure_studio/actions/runs/47219219163/artifacts/15782165904) zeigt Rückkehr zur Standardschrift ohne andere Änderungen; [der getrennte Compilervergleich](https://github.com/nauen/adventure_studio/actions/runs/47220497827/artifacts/15782825093) bestätigt den bytegleichen Standardexport. Eine Abnahme aller Quellenformate, unabhängiger TTF-/BMP-/NUT-Konvertierungen oder aller Kombinationen mit multilingualen VOC-Untertiteln ist damit nicht umfasst.
