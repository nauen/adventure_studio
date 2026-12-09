# Professor: Bild und Dialog vor der Übernahme prüfen

Vorarbeit für die KI-Phase, noch nicht in `main` integriert und keine
Phasenabnahme. Der Test verwendet einen lokalen, reproduzierbaren
Testanbieter statt eines Kredits oder API-Zugriffs.

- [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47863840262/artifacts/16077824418)
  zeigt das alte und vorgeschlagene Office-Bild. Ein gleichnamiger
  Bildtausch mit anderen Bytes entwertet den Vorschlag; der nach dem
  abgewiesenen Versuch gespeicherte Stand ist bytegleich zum Original.
  Das gebundene Bild und die geprüfte Dialogzeile werden gemeinsam
  übernommen, gespeichert und im normalen Studio neu geöffnet.
- [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47864613627/artifacts/16081585453)
  spielt genau .000/.001 und Projekt-JSON aus diesem Studio-Export.
  Die genehmigte Bildstelle umfasst 4096 sichtbare Pixel bei zweifacher
  Darstellung. Die neue Antwort bleibt ohne Notizbuch gesperrt,
  erscheint mit Notizbuch, und dieses bleibt erhalten. Beide bekannten
  Endwege bestehen, einschließlich des geladenen Entscheidungswegs.

Der Geltungsbereich ist ein gebundener Raumhintergrund mit einem
begleitenden Dialogvorschlag. Weitere Ressourcentypen, Anbietergrenzen
und Vorarbeiten der gesamten KI-Phase bleiben getrennt. Integration
nach den vorausgehenden Produktphasen.

### Bestehende Objektaktion bei der Übernahme erhalten

Der Autorentwurf kann während der Prüfung um eine Abbruchaktion ergänzt
werden. Im fokussierten Test hält die gemeinsame Übernahme das gewählte
Ziel und seine Warteaktion intakt, übernimmt das konkret geprüfte Bürobild
und ergänzt den vorbereiteten Dialog. Speichern und erneutes Öffnen
behalten alles im regulären Projekt. 18 gezielte Prüfungen bestanden.
Keine neue Browser-/Spielabnahme und keine Freigabe für Phase 4.

### Vorbereitet: Figurenlogik nach bereits geöffneter KI-Vorschau

Eine nach der Vorschau im regulären Modell ergänzte Positionsmessung,
der Lauf zum gemerkten Ort und das Warten auf Ankunft bleiben beim
Annehmen von neuem Bild und Dialog unverändert. Der erneut gespeicherte
und geladene kombinierte Stand enthält sowohl die geprüften Bildpixel
als auch den Dialogzweig. Der ScummC-Quelltest bestätigt die Reihenfolge
der Figurenaktionen auch im Escape-Zweig. Noch keine neue Browser- oder
ScummVM-Gesamtabnahme.

### Gemeinsamer Browser- und Spielnachweis (09.12.2026)

[Ein zusammenhängender Lauf auf dem Vorbereitungszweig](https://github.com/nauen/adventure_studio/actions/runs/48198799222/artifacts/16236290765)
prüft im normalen Studio Vorschau, Verwerfen, Dialogkorrektur, Bindung des
konkret geprüften Bildes, Übernahme, Speichern, Wiederöffnen und Export.
Ein gleichnamiger Bildtausch lässt die Originaldatei unverändert. Ein
späterer Vorschlag, das für den anderen Weg benötigte Foto zu entfernen,
wird abgewiesen; der bereits geprüfte Projektstand bleibt unverändert.
Der Anbieterschritt nutzt die vorhandene lokale Testattrappe, keinen
echten API-Aufruf.

Prüfsummen bestätigen, dass ScummVM exakt die von Chrome exportierten
Spieldateien verwendet. Das Bürobild zeigt alle 4096 erwarteten Pixel
im Prüfbereich. Die neue Antwort ist ohne Notizbuch gesperrt und bei
Besitz sichtbar; das Notizbuch bleibt erhalten. Beide bekannten Enden
bestehen. Der Lauf prüft nicht zusätzlich die Figurenlogik im vorigen
Abschnitt. Kein Merge nach main und keine Phasenabnahme.

### Benannte MIDI-Musik bei ausstehendem Vorschlag

Während eine Bild- und Dialogvorschau offen ist, legt der Autor über die
reguläre Bedienung ein zusätzliches Musikstück an und bearbeitet seinen
Start und Stopp. Das bestätigte Bild und der Dialog werden übernommen,
ohne die parallele Musikbearbeitung zu verlieren oder die automatisch
gespielte Raummusik zu ersetzen. Der Callback-Test prüft die gespeicherte
und erneut geöffnete Spielprojektdatei auf die unveränderten MIDI-Bytes
und beide Aktionen. Keine neue Browser- oder Spielabnahme; die Basis
des Musikpakets ist zunächst ein separater Kandidat.

### Benannten musikalischen Wartepunkt erhalten

Nach Öffnen des Bild- und Dialogvorschlags fügt der Autor zusätzlich
einen Wartepunkt auf Schlag 7 des neuen Musikstücks hinzu. Die
bestätigte Änderung lässt den ausgewählten Track, den Schlag und
die benachbarten Start-/Stopp-Schritte unverändert, auch nach
Speichern und Wiederöffnen. Gezielter realer Studio-Callback mit
lokalem Testanbieter; kein neuer Browser- oder Spielnachweis.

### Vorgemerkten Musikstart bei gleichzeitiger Prüfung erhalten

Während die Bild-/Dialogvorschau offensteht, werden zwei Musikstücke
importiert und das zweite Stück an einen Schlag des ersten gebunden.
Die ausdrückliche Bild-/Dialogfreigabe verändert die zwischenzeitliche
Musikbearbeitung nicht. Nach erneutem Öffnen zeigt das Projekt dieselben
Original-MIDI-Daten und denselben Schlag; der reguläre Quellenexport
ergänzt nur im auslösenden Stück die native Marke. Lokale echte
Gradio-Callbacks und Quellenexport, noch keine zusätzliche Browser-
oder Spielabnahme für den kombinierten Zweig.

### Nachträgliches Verwerfen einer Musikvormerkung erhalten

Die KI-Vorschau bleibt offen, während der Autor hinter dem vorgemerkten
Start eine Aktion zum Verwerfen ergänzt. Nach Freigabe der Bild-/Dialog-
Änderung und erneutem Öffnen zeigt der native Quellenexport erst das
Vormerken und dann das Verwerfen. Keine Änderung an der gespeicherten
MIDI-Quelle. Noch keine zusätzliche native Phasenabnahme.
