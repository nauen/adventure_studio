# Zeichencodes in Wertelisten und Wertetabellen

In den normalen Werkzeugen für Rätselzustände steht neben „Ganze Zahlen“
das Werteformat „Zeichencodes (0–255)“. Listenplätze und Tabellenzellen
bleiben die gewöhnlichen Ziele für Aktionen und Bedingungen. Änderungen
am Format und an Startwerten gelten ab einem neuen Spiel; native
Spielstände speichern Typ und Inhalt der jeweiligen Liste bzw. Tabelle.
Bestehende Projekte ohne diese Einstellung behalten das Wortformat.

Die klassische Engine speichert bei dieser Auswahl Zeichenwerte als
Bytes: 255 bleibt 255, 256 wird beim Schreiben zu 0. Startwerte außerhalb
des angezeigten Bereichs gibt das Studio nicht stillschweigend neu vor.
Eine Wertetabelle bleibt ein Raster und wird nicht automatisch als Text
ausgegeben. Direkte Auswahl sichtbarer Buchstaben und Beschriftung aus
solchen Listen sind getrennte Autorenfunktionen.

Die [Stock-Vorprobe](https://github.com/nauen/adventure_studio/actions/runs/48508678190/artifacts/16384008713)
weist die kompilierten Grundlagen beider Formen nach: unabhängige
Tabellenplätze, gespeicherte Zeichenwerte und Wiederherstellung im
nativen Zwischenstand. In der separaten Probe zur Textausgabe endet die
sichtbare Zeichenfolge korrekt am Nullbyte (AB → A4 → AB; ein späteres
C wird nicht dargestellt). Die Vorprobe allein schließt keinen
regulären Studio-Ablauf.

## Nachweis im regulären Studio

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48512900684/artifacts/16387972538) öffnen und speichern beide
Werteformen regulär. Die bei 430 px wieder geöffnete Fassung erzeugt
denselben ZIP-Export wie Desktop (SHA-256 `d619f276f478eb2a0f4421c36f7b63074569627081d70338d4ddaff82aa7aae4`).
Station 7 beobachtet 255 → 52 in der Liste und 89 → 81 in Zeile 2,
Spalte 1 der Tabelle. Die Auslöser schreiben 308 bzw. 337, sodass nur
Byte-Speicherung die beobachteten Werte ergibt. Nach dem Laden des
temporären Spielstands werden beide Startwerte erneut bestätigt. Beide
bisherigen Endläufe und der unveränderte Kontrollspielstand bleiben erhalten.
