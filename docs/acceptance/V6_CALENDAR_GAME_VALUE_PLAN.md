# Lokales Datum und Uhrzeit als Spielwert nutzen

Ein Spiel kann in einem normalen Interaktionsablauf Jahr, Monat, Tag,
Stunde oder Minute der Spieluhr als vorhandenen Spielwert speichern, um
z. B. einen saisonalen Hinweis oder einen tageszeitabhängigen Dialog
auszulösen. Gemeint ist die lokale Uhr des laufenden Spiels, nicht die
Zeit des Studio-Exports. Auswahl des Teils und Zielfelds im normalen
Interaktionseditor; bestehende Spielwert-Bedingungen wiederverwenden.

- [ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L912-L914)
  hat getDateTime (0xD0) ohne Operanden. [Mitgelieferter v6-Header](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/include/scummVars6.s#L155-L165)
  und [ScummVM](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/vars.cpp#L199-L203)
  verwenden dieselben fünf reservierten globalen Adressen, ihnen keine
  zusätzlichen Spielwertspeicher zuweisen. Das Opcode-Ergebnis nicht als
  Rückgabewert behandeln; anschließend die passende Variable lesen.
- [Interpreter](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L3607-L3620)
  übernimmt Jahr seit 1900 und Monat ab 0 aus
  [TimeDate](https://github.com/scummvm/scummvm/blob/v2.9.0/common/system.h#L106-L115).
  Für Autoren tatsächliches Jahr und Monate 1–12 anbieten, Tag/Stunde/Minute
  unverändert. SDL liefert [lokale Systemzeit](https://github.com/scummvm/scummvm/blob/v2.9.0/backends/platform/sdl/sdl.cpp#L769-L781).
  Sekunden schreibt der Opcode nur unter v8; nicht im regulären v6-Weg
  erfinden. Mehrere Schritte können zu bewusst verschiedenen Zeitpunkten
  lesen; keine behauptete gemeinsame Zeitaufnahme über wartende Schritte.
- Akzeptanz: Im Studio einen bestehenden Spielwert mit Kalendermonat
  aktualisieren und einen passenden sichtbaren Hinweis auslösen. Desktop
  speichern, 430 px wieder öffnen und denselben Export im unveränderten
  ScummVM auslösen. Launch-TZ in der Testumgebung deterministisch wählen und
  Monat/Jahr aus dem Hostkalender desselben isolierten Prozesses erwarten;
  Mitternacht beim Test nicht als Anwendungsfehler behandeln. Unpassender
  Hinweis bleibt aus, Auswahl ändert nicht automatisch bestehende Zeitgeber,
  normale Referenzendungen bleiben spielbar.

Der kleine Spieltest verwendet zwei normale Schritte an einem Testobjekt:
`Push` speichert den Monat in einem Spielwert; ein anschließendes `LookAt`
zeigt nur dann einen Hinweis, wenn dieser Spielwert dem erwarteten lokalen
Monat entspricht. Im gleichen Export bleibt der Hinweis vor dem Auslösen von
`Push` aus. Den erwarteten Monat nicht als ersten Wert der Variable setzen.
Runner und Hostdatum verwenden dieselbe explizite Zeitzone (UTC), und der
Hostmonat wird vor und nach dem Test geprüft. Fällt der Lauf genau auf einen
Monatswechsel, wiederholen statt die Erwartung breit zu tolerieren.

## Beleg

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48300002862/artifacts/16284805435).
Im normal bei 430 px wieder geöffneten Leuchtturm-Export zeigt dasselbe
„Ansehen“ zuerst keinen Hinweis (0 Bildpunkte). Nachdem „Drücken“ den
lokalen Monat erfasst hat, zeichnet „Ansehen“ die vollständige Hinweisfläche
(1.972 Bildpunkte). Beide bisherigen Endläufe bestehen. Die weiteren
Zeitbestandteile sind im erzeugten v6-Quelltext geprüft, nicht separat im
Spiel vorgeführt.
