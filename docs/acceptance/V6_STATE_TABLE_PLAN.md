# Wertetabellen für Rätselzustände und temporäre Daten

**Quellabgleich, keine zusätzliche Studio-Abnahme.** Normale
Wertelisten bleiben erhalten. Im festgelegten klassischen
ScummVM-v6-Profil nutzt die Runtime für deklarierte numerische
Bit-, Nibble- und Byte-Arrays ebenfalls gesicherte Wortzellen.
Unterschiedliche Compiler-Namen sollen dort nicht zu doppelten
Schaltern oder künstlichen Eingabebeschränkungen führen.
Zeichen-/Stringzellen bleiben dagegen native Byte-Ressourcen.
Abweichendes Verhalten anderer Engineprofile ist gesondert zu prüfen.

Für einen zusammenhängenden Autorenablauf im Leuchtturm den Zustand
zweier Stellräder als Zeile und Spalte speichern. In derselben
sichtbaren Wertetabelle einen eindeutig unterscheidbaren Wert je
Feld anlegen. Ein aktiver Rätselzweig prüft den gewählten Platz.
Kein Sprung in die nächste Zeile bei einer zu großen Spaltenzahl:
in nativen Ausdrücken müssen zuerst beide Achsen getrennt geprüft
werden, bevor auf die Zelle zugegriffen wird. Negative Werte und
beide oberen Grenzen getrennt testen, Save/Load einschließen.
Ein separater kleiner Zeichenfall prüft echte Byteausgabe; ein
temporärer Zwischenspeicher zeigt Freigabe und sichere Neuzuweisung.
Spielprojekt wie gewohnt speichern, öffnen, exportieren und im
unveränderten ScummVM spielen. Vorhandene Enden bleiben erhalten.
