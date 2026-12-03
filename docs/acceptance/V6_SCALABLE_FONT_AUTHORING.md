# Skalierbare Schrift als v6-Spielschrift vorbereiten

Der vorhandene native CHAR-Import ist abgenommen. Dieses nächste Paket
bereitet aus einer gewählten skalierbaren Schrift und einem optionalen
Unicode-Sprachkatalog eine sofort zuweisbare v6-CHAR-Datei vor. Die bereits
verwendete Studio-Rasterung erzeugt ein indexiertes BMP und lässt das
versionierte ScummC-Werkzeug daraus die eigentliche Ressource bauen.
Quelle, Fallback, Katalog, Glyphen-Zuordnung und fertige CHAR werden separat
geprüft, bevor das Ergebnis zur Zuweisung angeboten wird.

Bereits vorbereitet: UTF-8-Katalog mit passender Bytebelegung; ohne
Sprachkatalog gilt der normale ASCII-Pfad. Fallback auf dieselbe Schrift ist
nur eine Voreinstellung, nicht eine stille Ersetzung fehlender Zeichen.
Dieses Paket ändert keine gespeicherte Spielschrift, bevor ein Autor
ausdrücklich das geprüfte Ergebnis übernimmt.

[Abgenommen in Chrome und Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47225746636/artifacts/15783798189): TTF im regulären Leuchtturm-Projekt einlesen, als Native CHAR zuweisen, speichern, erneut öffnen und das exakt verlinkte Spiel ausführen. Die Dialogmaske hat 4,4 % Überlappung zum Standard. Die beiden bisherigen Endläufe funktionieren. Nach Entfernen der Schrift bleibt das ursprüngliche Projekt ohne sonstige Änderung. Der tatsächliche TTF-Browser-/Spielnachweis nutzt den Standardtext; der unabhängige Katalogtest belegt die vier Sonderglyphen im CHAR, nicht alle mehrsprachigen Laufzeitkombinationen. OTF-Wiedergabeprofile, frei wählbare Größen/DPI und weitere Werkzeugformate bleiben eigenständig offen.

[Konvertierungsnachweis mit originalem ScummC](https://github.com/nauen/adventure_studio/actions/runs/47224580734/artifacts/15783645811): DejaVu Sans Bold wurde tatsächlich gerastert und als native CHAR-Datei geschrieben; Ä, Ö, ß und ö wurden den Slots 128–131 zugeordnet und enthalten sichtbare Pixel. Die Katalogzuordnung ist unabhängig vom sichtbaren Standardtext-Durchlauf dokumentiert.
