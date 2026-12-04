# ST06: Die vorhandene Evakuierung als Szene in der Timeline bearbeiten

**Vorbereitung, keine Phase-3-Abnahme.** Die eigentliche Implementierung
folgt der [Roadmap](../roadmap.md) nach den nötigen Phase-2-Abnahmen.
Getestet wird die vorhandene Evakuierung, nicht ein separates Testspiel,
ein Video oder eine neu erzeugte Cutscene.

## Ausgangspunkt

Das [abgenommene Station-7-Projekt](https://github.com/nauen/adventure_studio/actions/runs/46970766153/artifacts/15656745101)
lässt sich kanonisch aus `examples/build_station.py` reproduzieren (SHA-256
`ec2a4fc58c0f6060767ab9d50bbe36940818000611a1db201fcbb8baf85b999c`).
Die 21 Aktionen von **Airlock → EvacuationPanel → Push** werden in
die Timeline übernommen. Auslöser, Bedingung
`AirlockOpened == 1 und EvacuationReady == 0` und Escape bleiben
erhalten. `Service / AlarmPanel / Push` bleibt ein eigener paralleler
Spielablauf. `LaunchPanel / Push` bleibt der erreichbare Abschluss.

| Abschnitt der vorhandenen Szene | Spuren und Abhängigkeiten | Studio-Edit für ST06 |
| --- | --- | --- |
| Evakuierung startet | Audio: VOC starten; Kamera: Pilot folgen; Figur: zum rechten Ende laufen. VOC läuft während der Bewegung und wird vor dem Warten auf die Ankunft gestoppt. | Pilot-Ziel X504→512 ändern, VOC-Fenster 3→2 s verkürzen. |
| Signal am rechten Abschnitt | Erst Ankunft, dann Kameraposition, dann Geste und MIDI. Geste und Musik teilen sich die Haltezeit. | Gehaltenen Bildausschnitt X480→472 ändern, Haltezeit 6→7 s setzen. |
| Rückkehr und Freigabe | Pilot X216/Y132 und Blick nach Westen, Standanimation, Kamera X160, Audio aus, Evakuierung bereit. | Nicht ändern; gilt auch unmittelbar nach Escape. |

Eine geraffte Grafik ist keine neue Taktquelle: Geh- und Kamerafahrzeit
entstehen im Interpreter. Wartepunkte bleiben an ihre konkreten
Abhängigkeiten gebunden. Vorschau darf nominale Sekunden anzeigen,
muss aber engineabhängige Dauer davon unterscheiden. Überspringen
setzt den erforderlichen Endzustand; es spielt keine vorherigen Sound-
oder Musikstarts nachträglich ab. Die Daten bleiben reguläre
Studioprojektdaten und werden auf vorhandene native SCUMM-v6-Aktionen
abgebildet. Keine parallelen widersprüchlichen Wahrheiten in Timeline,
vorhandenem Ablaufeditor und Export.

## Reproduzierbare Abnahme

1. Originaldatei im normalen Studio öffnen, in der Timeline alle 21
   Aktionen ohne Umwandlungsverlust darstellen. Vergleich mit dem
   vorhandenen Ablaufeditor; Öffnen und Schließen allein ändert weder
   die Bedingungen noch die Reihenfolge oder die native Ausgabesemantik.
2. Die vier Werte über sichtbare Timeline-Bedienelemente ändern, speichern,
   in einer frischen Session öffnen, prüfen und nativ exportieren.
   `tests/test_station_timeline_baseline.py` bestimmt dafür den erwarteten
   Modelldiff über die bestehende Service-API: exakt diese vier Felder,
   Alarm, Abschluss, alle anderen Räume, Actor-Daten und Audio unverändert.
   Das ist eine Vergleichsgrundlage, **keine** Abkürzung für das UI oder
   eine Reparatur der Browserdatei.
3. In unverändertem ScummVM ausschließlich das exakte Browserpaket spielen.
   Regulär: Bewegung während des ersten VOC-Fensters sehen, den Pilot im
   rechten Abschnitt bei X512 und die gehaltene Kamera bei X472 messen.
   Kamerafahrt und stabilen Bildausschnitt getrennt erkennen; die
   Baseline erreicht X472 nur auf der Durchfahrt. Die Geste und das
   hörbare MIDI-Zeitfenster zeitgeordnet erfassen. Den kürzeren VOC- und
   längeren Halteabschnitt gegen einen Lauf des Originalexports abgleichen;
   wegen Scheduler-/Sichtlatenz keine pixelgenaue Uhrzeit verlangen.
4. Eine zweite Ausführung aus dem ursprünglichen echten ScummVM-Spielstand
   erst während der aktiven Geste mit Escape abbrechen. Regulärer und
   übersprungener Ablauf müssen auf Kamera X160, Pilot X216/Y132 in Standpose
   und Ruhe im Audiosignal zurückkehren. Die Freigabe darf erst danach
   erfolgen. Das gewöhnliche Launch-Verb muss in beiden Fällen das alte
   Spielende erreichen; Alarm, Inventar und vorangegangene Reparatur bleiben
   intakt. Vor der Freigabe muss das Launch-Verb weiterhin abgewiesen werden.

Der bestehende native Station-Probe misst diese Spielausgänge bereits
für den Originalexport. Neue Zielkoordinaten und unabhängige
Audiofenster benötigen im ST06-Test explizite Erwartungen; die
Original-Regression behält ihre bisherigen Schwellen.
