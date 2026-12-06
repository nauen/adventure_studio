# Station 7: Ein Objekt erst hinter einer geöffneten Abdeckung finden

**Im normalen Studio und in unverändertem ScummVM am selben Export geprüft.** Im visuellen Raumeditor des regulären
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
dürfen keinen Kreis bilden.

Die [erste Chrome-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/47688505679/artifacts/16004361841)
legte die Abhängigkeit und die Öffnen-/Schließen-Interaktionen im
normalen Studio an. Beim [korrigierten Export](https://github.com/nauen/adventure_studio/actions/runs/47689546370/artifacts/16004661097) wurde
dieselbe gespeicherte Projektdatei in getrennten mobilen und breiten
Ansichten neu geöffnet. Der [identische reguläre Export](https://github.com/nauen/adventure_studio/actions/runs/47689546370/artifacts/16004906106)
zeigt den Schalter erst beim Öffnen, ohne
seinen eigenen Zustand oder seine Position zu ändern. Ansehen gibt nur
dann den verfassten Hinweis aus. Nach Schließen fehlt der Schalter wieder.
Bei einem Zustandswechsel markiert der Export auch die abhängigen
Zeichenflächen, weil ScummVM sonst getrennte Bildstreifen nicht entfernt.
Die ursprünglichen Enden und der Kontrollspielstand bleiben erhalten.

Noch nicht nativ abgenommen: mehrstufige Abhängigkeiten, sämtliche
Objektklassen und Zustandskombinationen sowie eigene Spielstände mitten
im neuen Schrankrätsel.
