# Die Aktionsleiste im laufenden Spiel umgestalten

Ein Rätsel darf vorübergehend andere Aktionen anbieten und deren Texte
oder Bilder wechseln. Autorinnen und Autoren wählen weiterhin eine
vorhandene Spielaktion im normalen Interaktions-Editor. Die vorhandenen
Aktionen für Sperren, Ausblenden und Menüsätze bleiben getrennt: Sie
sichern Zustände, entfernen aber nicht unbedingt den aktiven Platz.

## Kleinster vollständiger Ablauf

- Eine eigene Spielaktion aus dem aktuellen Menü entfernen und aus
  der Projektdefinition wieder einsetzen. „Ausblenden“ nicht als
  „Entfernen“ zählen. Andere Verben, ihre Tastenkürzel und der aktuelle
  Auswahlzustand bleiben erhalten. Ist die entfernte Aktion ausgewählt,
  fällt die Aktionszeile auf den normalen Leerlauf zurück.
- Im gleichen Werkzeug sichtbare Beschriftung, Symbol und Anker
  (links/zentriert) ändern, dann über normale Spielaktion und Taste
  prüfen. Einen gespeicherten Spielwert nur über den vorhandenen
  Text-/Wertpfad einfügen, keinen Rohstring oder Scriptmodus einführen.
- Die normale Vorschau in der Leiste zeigt den fertigen Text oder das
  Bild. Hintergrundfarbe nur dort anbieten, wo sie sich im nativen
  sichtbaren Autorenfall auswirkt; nicht bloß ein Register belegen.

## Was bereits vorhanden ist und was zu belegen bleibt

[Der gepinnte v6-Interpreter](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp)
trennt die Operationen: delete gibt den Slot frei; off hält den Slot;
image liest das Bild im physischen aktuellen Raum; image-in-room
nimmt den Raum ausdrücklich an. Name-from-string liest eine native
String-ID, während die vorhandene Textbeschriftung ein Literal
schreibt. Center gilt für die native Textankerberechnung, nicht
für die acht-Pixel-Ausrichtung eines Symbols. Für diese Unterscheidungen
zählen sichtbarer Klickbereich und Verhalten im Spiel, nicht der
Name eines Compilerbefehls.

Die bestehende Aktionszeile wird in Road mit `verbCenter` eingerichtet
und bleibt auch bei eigenen Aktionen sichtbar. Das ist kein Beleg, dass
man eine beliebige eigene Aktion im Studio zentrieren kann.
`setVerbNameString(0)` räumt in Road ungenutzte Inventarplätze auf.
Das ist kein Nachweis dynamischer Autorenbeschriftung. Die statisch
zugewiesenen Bildaktionen nutzen `setVerbObject`; den Fall „aktuelles
Raumobjekt als sichtbares Aktionssymbol übernehmen“ separat nachweisen.

## Gezielte Abnahme

In Station 7 stellt der Spielende die Aktion „Scannen“ erst bereit,
entfernt sie und setzt sie wieder ein. Maus und Taste wirken jeweils
genau dann, wenn die Aktion im aktiven Satz steht. Eine zweite Aktion
behält in allen Zuständen Klickbereich und Taste. Eine neue Farbe oder
Beschriftung des aktiven Modus unterbricht weder die normalen Raumwechsel
noch beide Enden. Speicherung, Wiederöffnung bei 430 px und bytegleicher
Export bleiben Voraussetzung. Weitere optische Varianten erst nach
diesem Grundpfad.

## Nachweis: Eine eigene Spielaktion entfernen und zurückholen

Im normalen Interaktionseditor angelegt, gespeichert und bei 430 px
wieder geöffnet. Der [Laufnachweis](https://github.com/nauen/adventure_studio/actions/runs/48456980343/artifacts/16359197916) enthält bytegleiche Desktop-
und Handy-Exporte und prüft das verlinkte `killVerb` (0x9E83).
Unverändertes ScummVM bestätigt in Station 7 das Entfernen, die
wirkungslosen Klicks und Tasten währenddessen, eine weiterhin nutzbare
zweite Aktion, den Raumwechsel ohne Wiederauftauchen und das
Wiedereinsetzen mit ursprünglichem Klick und Kürzel. Beide bisherigen
Enden und der Kontrollspielstand bleiben erhalten. Die Aktion bleibt als
Definition im Projekt erhalten.

## Zwei noch fehlende Fähigkeiten im normalen Aktionswerkzeug

### Platzierung einer Textaktion als echte Layout-Aufgabe

Die linke Kante und die Mitte sind zwei unterschiedliche Anker derselben
Textaktion. Bei einer mittigen Aktion bleibt die Mitte auch nach einer
längeren Übersetzung unverändert. Die normale Vorschau soll den
resultierenden Platz neben den anderen Aktionen zeigen. Die vorhandenen
X/Y-Felder und die sichtbare Aktionsbeschriftung dafür wiederverwenden,
keine zweite Werkzeugseite erstellen.

[ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L542-L582)
kennt `verbCenter` (0x9E88) ohne Argument.
[ScummVM 2.9.0](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2412-L2489)
setzt damit das Flag nur auf 1. `setVerbXY` verschiebt den Anker, löscht
die Ausrichtung aber nicht. `initVerb` setzt sie auf 0, setzt zugleich
Taste, Farben und Modus zurück; es ist **kein** harmloser Rückschalter.
Eine dynamische Rückkehr nach links braucht daher eine Rekonstruktion aus
der normalen Aktionsdefinition mit erhaltener relevanter Laufzeitlogik.
[Zeichnen und Trefferprüfung](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/verbs.cpp#L989-L1013)
benutzen die Ausrichtung getrennt. Symbole folgen dem Bitmap-Pfad
und sind keine zentrierten Textaktionen.

**Erstnachweis:** In der vorhandenen Station-7-Aktionsleiste „Scannen“
am selben X/Y links und mittig zeichnen; der Anfang wandert bei mittiger
Ausrichtung nach links, die Mitte bleibt bei zwei unterschiedlich
langen Beschriftungen stabil. Die gemessenen Textrechtecke müssen
mindestens einen ausschließlich alten und einen ausschließlich neuen
Trefferpunkt liefern. Prüfen, dass nur der jeweils gültige Klick
„Scannen“ ausführt, das Kürzel unverändert funktioniert und „Prüfen“
unberührt bleibt. Die bereits verwendeten grünen und cyanfarbenen
Raumsignale in `tests/check_v6_live_action_bar.py` bleiben der
fachliche Beleg, nicht bloß eine Positionsmessung.

### Hintergrund einer Textaktion beim Neuzeichnen

`setVerbBackColor` (0x9E8C) setzt die Palette für das Entfernen des
**bisherigen** Textbereichs, nicht für die gesamte Leiste. Beim
[Neuzeichnen](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/verbs.cpp#L1101-L1187)
räumt ScummVM zuerst dieses Rechteck, ehe es Text neu zeichnet. Je nach
[virtuellem Bildbereich](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/gfx.cpp#L1185-L1259)
kann stattdessen der vorhandene Hintergrund kopiert werden. Ein Opcode
oder ein Palettenfeld im Projekt genügt daher nicht.

**Erstnachweis:** Auf demselben Textplatz in Station 7 eine längere
Beschriftung durch eine deutlich kürzere ersetzen. Zuerst Referenz ohne
neue Farbe, dann mit einem im Spiel sichtbar abweichenden Palettenplatz.
Im vorigen Textrechteck muss hinter der neuen Beschriftung der Unterschied
sichtbar sein, an einem Kontrollpixel zwischen zwei Aktionen nicht. Auf
gleichem Kamera-/Raumzustand messen, Maus aus der Leiste entfernen
und `redrawVerb` im verlinkten Ablauf belegen. Keine Aussage über
Flächen hinter Bitmap-Aktionen oder die gesamte Leiste. Die UI-Benennung
und der gültige Platz stehen erst nach diesem nativen Ersttest fest.

Für beide Punkte gilt: Diese Quellprüfung ist Vorbereitung. Weder
Ausrichtung noch Hintergrund sind damit im Studio abgenommen. Ein
Diagnoseexport mit eingesetzten Befehlen kommt vor der UI-Erweiterung;
die eigentliche Produktabnahme braucht danach den echten Studio-Export
mit Desktop/Handy-Wiederöffnung und Regression beider Enden.

## Nativer Diagnosenachweis und nächster Produktvertrag

Der [Stock-Lauf](https://github.com/nauen/adventure_studio/actions/runs/48851563129/artifacts/16558956341)
benutzte denselben Diagnoseexport (`5270684e6c1ff91938c972d14fce2f1ada1e89c61e9d5b216fb0b16cbd0cbb46`)
ohne Neubauen. Der erste Lauf war rot, weil sein Messbereich die reguläre
Verbzeile und den Scrollpfeil mitgezählt hatte. Im isolierten Textbereich
auf dem 2×-Bild wechselte die Begrenzung von X 458–542 auf 414–498. Die
lange Beschriftung lag bei 340–570, die kürzere bei 432–478. Während der
neuen Darstellung traf (436, 579), (520, 579) dagegen nicht mehr.
Das unveränderte Kürzel und die benachbarte Kontrollaktion funktionierten.
Nach dem Verkürzen waren 860 statt null Pixel der neu gewählten Farbe
im alten Textbereich zu sehen; außerhalb änderte sich der Kontrollpunkt
nicht. Diese Werte zeigen natives Verhalten, **keinen** Studio-Nachweis.

**Vor einer Produktintegration den Wechsel Text → Grafik → Text testen.**
Der native Bildzeichner zeichnet ab seiner linken X-Kante und setzt die
rechte Kante auf X plus Bitmapbreite
([ScummVM 2.9.0, Verb-Bitmap](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/verbs.cpp#L1248-L1259)).
Die Trefferprüfung verwendet bei gesetztem Center-Flag trotzdem links
`2 * X - rechts`. Einfach `verbCenter` im bisherigen Editor nachzurüsten
kann beim späteren Bildwechsel also eine leere Zone links vom Symbol
anklickbar machen. Ein bloßer sichtbarer Bildwechsel reicht nicht.
Auf dem vorhandenen Station-7-Objektsymbol-Test aufbauen: ein Klick
innerhalb muss auslösen, einer unmittelbar links nicht; danach müssen
die Textmitte und die wirksame Taste wieder stimmen. Dieselbe Aktion
während des Wechsels mindestens einmal sperren und wieder freigeben.
Ein Reinitialisieren darf Namen, Tastenzuordnung, Menüsatz oder
Klickbarkeit nicht versehentlich verlieren. Eine bisher mögliche
Bildaktion nicht als Abkürzung künstlich verbieten.

**Normale Oberfläche:** Auswahl des Textankers am vorhandenen
Aktionslayout, nicht an einer zweiten Seite; bei Text „Linke Kante“ bzw.
„Mitte“ verständlich mit X-Bezug anzeigen. Die Option für die Farbe des
alten Textbereichs erst bei tatsächlicher Textänderung anbieten und
nicht als Hintergrund der ganzen Leiste bezeichnen. Die gespeicherten
Felder müssen ohne neue Angaben identisch zu alten Projekten bleiben.

## Der Wechsel von zentriertem Text zum Symbol braucht echte Slot-Erneuerung

Der [zweite Stock-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/48852825457/artifacts/16559152408)
spielt denselben nativen Export vor und nach dem Zentrieren des Texts.
Die Symbolpixel bleiben gleich. Ein Klick links neben dem 16-Pixel-Bild
(418, 550 bei 2×) löst das Rätsel zuerst nicht aus, nach der vorherigen
Textzentrierung aber schon. Das ist kein Screenshot-Artefakt und kein
fehlendes Button-Label. Normales Ausschalten/Neuzeichnen oder
`setVerbImage` allein setzt den Center-Zustand nicht zurück.

`initVerb` ist dafür der native Rückweg, setzt aber auch Taste, Farben,
Sichtbarkeit und Schrift auf Interpreter-Standard. Der Folgeversuch
stellt gezielt die zuletzt im Spiel gesetzte Taste und die zur
Projektaktion gehörenden Farben wieder her. Nur den sichtbaren
Bildrahmen zu korrigieren, während die ursprüngliche Taste wieder
aktiv wird, wäre kein vollständiger Fix. Auch nach Rückkehr zum Text
muss der zentrierte Anker wieder gelten.

Beim Produktentwurf keine zweite editierbare Schattenkopie des
Spielverbs einführen. Vorhandene Projektdefinition für Standardwerte,
die bisherige Sichtbarkeitslogik für aktiv/gedimmt/aus und nur tatsächlich
überschriebene Werte im Spiel wiederverwenden. Vor einer gemeinsamen
Integration über `Menüsatz merken/zurückholen` prüfen, welche
Darstellungswerte der native Slot schon erhält. ScummVM bewahrt
[den gesamten Slot in der Bank](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2563-L2607),
aber ScummC besitzt hierfür keinen separaten Getter der Taste.
Ein gespeichertes/entferntes Verb darf durch Anwenden eines Stils
nicht ungewollt wieder aktiv werden. Die normal gespeicherte
Anpassung eines Text-Hintergrunds ist vom Bitmap-Wechsel unabhängig.

**Abnahmereihenfolge:** 1. bereits nachgewiesene Fehlstelle mit identischem
Bild vor/nach Textzentrierung; 2. native Gegenprobe mit geänderter eigener
Taste, ausgeschlossener linker Zone und erneuter Textmitte; 3. erst dann
reguläre Oberfläche, Speicherung/Wiederöffnung und ein echter Export,
inklusive kurzer Regression für eine gesperrte Aktion und einen Menüsatz.

## Native Gegenprobe: Zentrum zurück, Symbol ohne falsche Klickfläche

Die [unveränderte ScummVM-Gegenprobe](https://github.com/nauen/adventure_studio/actions/runs/48857585957/artifacts/16561191591)
verwendet exakt denselben Diagnoseexport nach gezielter Slot-Erneuerung
(`a7fd10f5dfdbc6f4ca509b7d67b6f99d9c21e13042cc69f2ceacfccb26e35bd1`).
(418, 550) löst links neben dem Bild nicht aus, (448, 550) innerhalb
schon. Die während des Spiels geänderte Taste X wirkt vor dem Wechsel,
beim Symbol und nach der Rückkehr zur zentrierten Beschriftung.
Die alte Taste Z wird nicht reaktiviert. Zwei getrennte Bildstreifen
der Beschriftung bestätigen die ursprüngliche Mitte; eine absichtliche
Überlappung im Diagnoseaufbau mit „Pull“ bleibt aus der Messung
ausgenommen. Nicht behauptet: allgemein unverändertes Rendering
überlappender Verben, Wiederherstellung aus dem Spielstand oder
Menüsatz-Verhalten. Es war ein Compiler-Diagnosetest, kein Studio-Export.

Damit ist der kleinste Reparaturmechanismus belegt. Für die Produktlösung
nur für davon betroffene Spielaktionen aktuell geänderte Einstellungen
vorhalten. Die bestehende Verfügbarkeit nutzen und vor dem
Rekonstruieren zwischen vorhandenem, entferntem und in einem
Menüsatz abgelegtem Slot unterscheiden; nicht versehentlich einen
entfernten Slot neu erzeugen. Danach erst UI und echten Export prüfen.
