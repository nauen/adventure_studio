# Offener Autorenweg: TTF/OTF als v6-Spielschrift vorbereiten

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

Noch abzunehmen: Im regulären Leuchtturm-Projekt eine sichtbar andere
Schriftquelle mit einer benötigten sauberen Sonderglyphe einlesen,
die erzeugte Zuordnung in der Vorschau ansehen, ohne externen Zwischenschritt
übernehmen, speichern, erneut öffnen und das exakt verlinkte Spiel in
ScummVM bis zu beiden bisherigen Endläufen prüfen. Das normale Schrift-
und VOC-Verhalten bleibt Regression. Unabhängige NUT/BMP-Konvertierungen,
dynamische Größen/DPI und separate GUI-Font-Zuweisung bleiben außerhalb
dieses ersten TTF/OTF-Abschnitts.

[Konvertierungsnachweis mit originalem ScummC](https://github.com/nauen/adventure_studio/actions/runs/47224580734/artifacts/15783645811): DejaVu Sans Bold wurde tatsächlich gerastert und als native CHAR-Datei geschrieben; Ä, Ö, ß und ö wurden den Slots 128–131 zugeordnet und enthalten sichtbare Pixel. Das Prüf-/Übernahmeformular ist getrennt vorbereitet. Der Anschluss an der vorhandenen Studio-Oberfläche und die eigentliche Browser-/ScummVM-Abnahme stehen noch aus.
