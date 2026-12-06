# Station 7: Eine Figur anheben und auf ihre Höhe reagieren

**Im normalen Studio und in unverändertem ScummVM am selben Export geprüft.** Das Statusfeld hebt den
Wartungsroboter an, senkt ihn ab und stellt die Bodenposition wieder her.
Beim Ansehen desselben Felds erscheint abhängig von der wirklichen
Figurenhöhe ein anderer Hinweis. Die Aktion ändert weder Laufzone noch
die X-/Y-Koordinaten am Boden.

Im regulären Interaktionseditor **Figur anheben oder absenken** wählen.
Positive Pixelwerte heben die Darstellung an; bei 0 entspricht sie
der Bodenposition. Für die Bedingung die Höhe derselben Figur wählen,
statt ihre Position in einer zweiten Variable nachzubauen.

Der [kleine native Quellnachweis](https://github.com/nauen/adventure_studio/actions/runs/47684152537/artifacts/16001029808)
beobachtete Höhe 24, −8 und Rückstellung auf 0 in unverändertem
ScummVM. Bei zweifacher Ansicht wanderte das Kostüm exakt 48 Pixel
nach oben bzw. 16 nach unten; die horizontalen Grenzen und alle
1280 Kostümpixel blieben gleich. Er verwendet die vom Compiler
bereitgestellten Setter-/Getter-Befehle, aber noch nicht die neuen
Studio-Bedienelemente. Die [Chrome-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/47684689848/artifacts/16002402307) speichert und öffnet die drei Aktionen und beide Hinweise erneut. Der [native Lauf mit exakt diesem Export](https://github.com/nauen/adventure_studio/actions/runs/47684689848/artifacts/16002329283) bestätigt erneut die drei Kostümpositionen, die zwei getrennten Hinweise und beide ursprünglichen Enden. Der Kontrollspielstand bleibt unverändert.

Der Editor speichert eine vorzeichenbehaftete ScummC-Konstante von −32768 bis 32767; das ist keine Begrenzung auf den Bildausschnitt. Weitere Profile, Raumwechsel, Höhen nach Laden und alle Ausdrucks-/Skriptkontexte sind hier nicht abgenommen.
