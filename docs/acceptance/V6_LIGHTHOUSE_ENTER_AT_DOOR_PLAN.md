# Leuchtturm: Einen Raum an der richtigen Tür betreten

**Vorbereitung.** Der Designer wählt im normalen Interaktionswerkzeug
einen Zielraum mit einem vorhandenen Eintrittsobjekt. Mehrere Türen in
denselben Raum landen an ihrem jeweiligen Anlaufpunkt. Dort stehen
bleiben oder ausdrücklich zu einem zweiten Punkt gehen ist getrennt
wählbar. Kein Fallback auf den Raummittelpunkt, wenn ein Eintrittsobjekt
falsch benannt, gelöscht oder nicht in diesem Zielraum liegt.

Der [ScummC-v6-Eintrag](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L976-L981)
hat vier Argumente. Der [v6-Handler](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L1695-L1717)
setzt den Spieler am Zielobjekt, richtet die Kamera neu aus und läuft nur
bei ausdrücklich gesetztem X zu einem zweiten Punkt. Das ist nicht bloß
der bereits vorhandene Raumwechsel oder ein späteres Versetzen der Figur.
Nach Escape darf der Wechsel nur einmal und erst nach Wiederherstellung
von Eingabe und Cursor laufen. Bestehende Rückweg- und Rätselsperren
nicht durch neue generische Türregeln ersetzen.

## Nachweis

Im bestehenden Leuchtturm-Projekt zwei vorhandene passende
Eintrittspunkte über den normalen Editor belegen; optionalen Nachlauf
nur für einen Weg setzen. Frisch wieder öffnen und denselben Export im
unveränderten ScummVM spielen. Vor der ersten Bewegung Weltposition und
Blickrichtung nachweisen, beim zweiten Weg den Zwischenpunkt und die
eigentliche Ankunft getrennt messen. Gegenprobe: eine gesperrte Tür
bleibt zu, nach Escape wird genau ein gültiger Übergang ausgeführt,
und beide vorhandenen Endläufe bleiben erreichbar. Für ungültige
Zielobjekte bleibt das Modell fail-closed.

### Relevante Wechselwirkung mit dem Zielraum

[ScummVM lädt das Objekt und setzt die Spielfigur schon vor dem
Einstiegsskript](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/room.cpp#L214-L246).
Unser Einstiegsskript setzt Ego bislang immer auf die Standardposition oder
den alten separat authorierten Übergangspunkt. Das überschreibt den nativen
Eintritt: [putActor setzt das interne Positionsmerkmal](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L1739-L1747).
Ein richtiger Opcode allein wäre deshalb kein ausreichender Nachweis.

Die Platzierung beim normalen und bereits authorierten Übergang bleibt
erhalten, wenn kein natives Eintrittsobjekt gesetzt ist. Nur bei einem
nativen Objekteintritt soll die Zielraum-Logik dessen Position bestehen
lassen. Der [gepinnte ScummC-v6-Variablensatz](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/include/scummVars6.s#L62-L70)
deklariert `VAR_WALKTO_OBJ`; der Interpreter setzt und löscht diese
Variable selbst. Das Studio muss sie nicht schreiben. Die Prüfung umfasst
Zielräume mit und ohne bereits authorierte Ankunftskoordinaten.

### Konkrete Prüfpunkte im bestehenden Leuchtturm

Der [bereits exportierte Leuchtturm](https://github.com/nauen/adventure_studio/actions/runs/48234983183/artifacts/16251722050)
enthält in der Werkstatt zwei unterscheidbare Zielobjekte. In der
verlinkten `tentacle.001` haben `Back2` (Ressource 22) und `Door2`
(Ressource 23) je ein passendes CDHD/IMHD-Paar. Ihre Anlaufpunkte sind
(120, 100) und (280, 100); beide haben den IMHD-Offset (0, 0). Das folgt
dem [v6-Leser für Objektposition und Ausrichtung](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/object.cpp#L442-L507).
Die bisher gespeicherte Ankunft am Hafenausgang ist (60, 100). Drei
unterschiedliche Positionen machen ein Überschreiben erkennbar.

- Am Hafenausgang zwei Interaktionen mit der vorhandenen Bedingung
  „Tür offen“ testen. Bei geschlossener Tür bleiben beide im Hafen.
- Erst direkt an `Workshop::Back2` ankommen. Der erste ruhende Frame
  muss (120, 100) statt der alten Ankunft (60, 100) zeigen.
- Zurück zum Hafen, den zweiten Ablauf auch mit Escape auslösen:
  `Workshop::Door2` lädt am Eintrittspunkt (280, 100), dann läuft
  Ego zu (208, 123). Eintritt und Bewegung getrennt beobachten.
- Die alte WalkTo-Aktion und ihre gespeicherte Ankunft unverändert
  lassen; Rückweg und beide regulären Abschlüsse weiter prüfen.

Die beobachtbaren Punkte sind eine Testvorbereitung, keine bereits
geprüften Studio-Aktionen oder Spielabläufe.

### Reguläre Tür statt Ersatz-Interaktion

Die Wahl des Eintrittsobjekts gehört auch in das vorhandene Feld
„Ego-Ankunft im Zielraum“ einer Raumverbindung. Dort neben Raumstart und
Koordinatenplatzierung den Modus „An Raumobjekt“ anbieten. Nur Objekte
des bereits festgelegten Zielraums zeigen und das gewählte Objekt im
Zielraumbild markieren. Der Klick auf den Ausgang bleibt die gewohnte
WalkTo-Interaktion; er braucht keinen zweiten Autorenschritt unter Push
oder Pull. Die Szenenaktion bleibt für ausdrücklich inszenierte Wechsel
mit optionalem Weiterlaufen gedacht.

Für die bestehende Leuchtturm-Tür ist der vorbereitete Modelltest
`test_native_door_object_arrival_workflow` rot: Die reguläre
Ankunftsbearbeitung nimmt derzeit kein Objekt entgegen. Der alte Export
setzt für (60, 100) weiterhin ASArrivalX = 61. Die neue objektgebundene
Variante soll genau einen nativen Übergang im bereits vorhandenen
offenen Türzweig erzeugen; der geschlossene Zweig, gespeicherte
Koordinaten in anderen Ausgängen und der Rückweg bleiben unverändert.
Die authentifizierte alte Spielaufnahme kalibriert die vorhandene
Positionsmessung bei (58,5 / 100,5) für Soll (60 / 100); sie ist kein
Nachweis für die neue Option.

Der erste Produktzweig verknüpft bestehende Türen über das normale
Raumwerkzeug mit einem Eintrittsobjekt, ohne anschließenden Lauf.
Eine ausdrücklich inszenierte Weiterbewegung bleibt getrennt offen.

[Abnahme des regulären Ausgangs](https://github.com/nauen/adventure_studio/actions/runs/48259142237/artifacts/16261739022): Auswahl im Studio
gespeichert und bei 430 px erneut geöffnet. Unverändertes ScummVM misst
Back2 (120 / 102,5) und Door2 (280 / 102,5) aus den jeweiligen normalen
Editor-Exporten. Schlossprüfung, Rückweg und beide bisherigen Endläufe
bestanden in beiden Varianten.
