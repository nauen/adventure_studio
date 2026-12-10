# Den automatischen Abstand zu einer Figur festlegen

„Zu einer Figur laufen“ kann den üblichen Abstand zur Zielfigur selbst
bestimmen. Die Annäherungsbreite gehört zur Figur, nicht zu ihrer Spritegrafik
und nicht zur Lauf- oder Skalierungsoption. Ein ausdrücklich an der Bewegung
gewählter Abstand bleibt unabhängig davon.

## Kleinste vollständige Lösung

Im regulären Figuren-/Interaktionswerkzeug die Annäherungsbreite der
ausgewählten Figur ändern und als Spielwert lesen. Kein zweiter Kostümeditor.
Im [klassischen v6-Interpreter](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L1547-L1562)
berechnet die Aktion mit Abstand 0 den Abstand aus der Breite und Skalierung
der Zielfigur und addiert danach die Hälfte des Ergebnisses. Die getrennte
[Abfrage](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L1830-L1833)
liest die unskalierte Breite; die [Figurenaktion](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2295-L2298)
setzt genau dieses Feld. Der klassische Spielstand
[speichert es als vorzeichenlose 16 Bit](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L4562-L4565),
nicht als Bildschirmbreite oder Byte. Größere gültige Werte müssen auch
beim Kompilieren unverändert bleiben; keine kleinere Studio-Quote einführen.

## Vorgesehene Abnahme

Station 7 verwendet denselben Weg auf dieselbe Figur. Bei unskalierter
Breite 24 ist der automatische Abstand 36, bei Breite 48 beträgt er 72.
Die normale lesende Aktion zeigt 24 und 48 unabhängig vom beobachteten
Abstand. Ein ausdrücklicher Abstand von 24 bleibt nach der Breitenänderung
24; die Zielfigur bewegt sich nicht und ihr Kostüm ändert sich nicht.
Denselben im normalen Editor angelegten Stand bei 430 px wieder öffnen
und bytegleich exportieren; Stock ScummVM prüft die genannten Zustände
und die bisherigen Referenzendpfade. Das vorhandene Szenario ist nur ein
vorbereiteter Prüffall, noch kein Nachweis für eine neue Studio-Funktion.
