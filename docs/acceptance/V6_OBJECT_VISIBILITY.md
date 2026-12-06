# Station 7: Ein Objekt erst hinter einer geöffneten Abdeckung finden

**Vorbereitung; nicht abgenommen.** Im visuellen Raumeditor des regulären
Studios den Schalter auswählen, bei „Sichtbar abhängig von“ die Abdeckung
und als erforderlichen Zustand 2 wählen. Ohne Abhängigkeit bleibt die eigene
Sichtbarkeit des Schalters unverändert. Zwei normale Statusfeld-Interaktionen
schalten die Abdeckung um. Der Schalter liegt für die Probe in anderen
Bildstreifen als die Abdeckung, damit zufälliges Überlappen keinen
Zeichenfehler verdeckt.

Abnahme: Nach dem Speichern und erneuten Öffnen muss die Beziehung im Editor
sichtbar bleiben. Im selben exportierten Spiel darf der Schalter bei
geschlossener Abdeckung weder gezeichnet noch anklickbar sein. Beim Öffnen
sind Bild und Ansehen-Hinweis sichtbar, nach Schließen wieder nicht. Beide
vorhandenen Enden und der Kontrollspielstand bleiben erhalten.

Native Abbildung: ScummC parst [parent und parent_state](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L803)
raumlokal und schreibt den [einsbasierten Objektindex als Byte](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_roobj.c#L954).
[Stock ScummVM v6](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/object.cpp#L1127)
wertet für normale Zustände die unteren vier Bits aus. Abhängigkeiten
dürfen keinen Kreis bilden. Der [isolierte Quelltest](https://github.com/nauen/adventure_studio/actions/runs/47687572519/artifacts/16003248591)
beobachtete 0 → 1024 Schalterpixel bei Änderung allein der Abdeckung. Der
Schalter-Hinweis erschien erst nach dem Öffnen. Seine automatische
Löschprüfung maß auch bewegte Figurenpixel; der Studio-Test prüft dafür
nur den Textbereich und ergänzt das Schließen ohne zusätzlichen
Zeichenbefehl. Der Quelltest ist keine Produktabnahme. Beim ersten regulären Export
zeigte der native Test nach dem Schließen noch 1024 alte Schalterpixel,
obwohl die Abdeckung wieder geschlossen war. ScummVM zeichnet bei
`setObjectState` nur die Streifen des geänderten Objekts neu. Der nächste
Export markiert deshalb auch abhängige Objektflächen, ohne deren eigenen
Zustand zu ändern. Die Beobachtung nach Schließen bleibt Pflicht.
