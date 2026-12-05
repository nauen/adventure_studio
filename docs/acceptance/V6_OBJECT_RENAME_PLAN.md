# Leuchtturm: Einen Objektfund im Spiel umbenennen

ScummC stellt `setObjectName` in v6 bereit. Bisher verwendet Studio es
für Namen aus dem Sprachkatalog, nicht für eine vom Autor angelegte
Aktion. Der nächste Nutzen: Eine schon vorhandene Notiz im Leuchtturm
verrät ihren eigentlichen Inhalt erst nach dem Untersuchen.

## Normaler Autorenweg und Abnahme

1. Im vorhandenen Leuchtturm-Projekt die Hafen-Notiz bearbeiten. In ihrem
   normalen Interaktionsablauf eine Aktion „Objekt umbenennen“ anlegen,
   ein vorhandenes Zielobjekt wählen und den neuen sichtbaren Namen
   eingeben. Keine zweite Notiz, kein Skriptfeld, keine Exportreparatur.
2. Speichern und erneut öffnen. Die Auswahl und der Name müssen sich
   bearbeiten lassen. Beim tatsächlichen ScummVM-Export zeigt die
   Aktionszeile vor der Interaktion „Notiz“, danach „Signalplan“; andere
   Gegenstände und verfügbare Rätselwege bleiben unverändert.
3. Über den Wechsel zu einem vorhandenen Nachbarraum und die Rückkehr
   messen, ob der neue Name erhalten bleibt. Einen echten Spielstand
   laden; der Name muss zur Handlung passen. Falls der Engine-Zustand
   allein nicht reicht, denselben Autorenablauf mit dem kleinsten
   nachgewiesenen nativen Zustandsweg vervollständigen.
4. Existierende Übersetzungen nicht verdrängen. Mit dem Beispiel für
   gespeicherte Sprachwahl prüfen, dass ein reiner Sprachwechsel weiter
   funktioniert. Die Kombination aus bewusst umbenanntem Objekt und
   mehreren Sprachen getrennt in demselben Spiel prüfen, bevor dafür
   vollständige Abdeckung gezählt wird.

Referenz: [ScummC v6, setObjectName](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L302).

## Native Quellspur

[ScummVM 2.9.0](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/object.cpp#L1289-L1312)
speichert neue Namen als dynamische Objektressourcen und aktualisiert
das Inventar. [Die Spielstandlogik](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/saveload.cpp#L2337-L2374)
speichert und liest diese Daten. Das ist noch kein Abnahmenachweis für
den Leuchtturm. Den gemeinsamen Speicherplatz mit lokalisierten Namen
berücksichtigen; keine eigene Mengen- oder Formatgrenze aus dieser
Quellspur ableiten. Im mehrsprachigen Export darf die Aktualisierung
der übersetzten Ausgangsnamen einen bereits enthüllten Namen nicht
stillschweigend zurücksetzen.

## Gemessenes Zielformat und nächster Kombinationstest

Der native Vorversuch [47547213747](https://github.com/nauen/adventure_studio/actions/runs/47547213747)
benutzte den normalen Projektserializer, aber noch nicht den Browser.
Im unveränderten ScummVM änderte sich „Close Notiz“ zu „Close Signalplan“;
im neu gestarteten Prozess blieb der Name nach dem Laden erhalten.

Im geprüften `tentacle.000` (SHA-256
`ba98c92fb3c9704b2d4f80772de840b6805815b9f317ef039faacb988070a10c`)
ist `MAXS` 38 Bytes groß. Das ist der Pfad, auf dem
[ScummVM 2.9.0 v6](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/resource.cpp#L1297-L1312)
50 dynamische Namensplätze anlegt. Eine neue Benennung desselben Objekts
verwendet wieder einen Platz; die 50 sind **keine** Zahl erlaubter Aktionen
im Studio. Lokalisierte Namen nutzen denselben Vorrat. [Beim Raumwechsel](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script.cpp#L1082-L1109)
entfernt die Engine Namen von Objekten, die einem Raum oder niemandem
gehören, aber nicht die von weiterhin besessenen Inventarobjekten. Welche
größere Projektkonfiguration die Grenze tatsächlich erreicht, ist noch
nicht praktisch geprüft.

Für die Kombination mit Übersetzung im selben Zwei-Sprachen-Spiel:
1. Vor dem Auslösen der Aktion prüfen, dass das Objekt und ein zweites
   vorhandenes Objekt normal der Sprache folgen.
2. Die Notiz einmal offenbaren. Danach einen bestehenden Raum verlassen
   und zurückkehren, die Sprache wechseln und einen echten Spielstand
   laden. Die Notiz soll als „Signalplan“ erkennbar bleiben, das zweite
   Objekt soll weiterhin den Sprachwechsel zeigen.
3. Die derzeitige Namensauffrischung schreibt aus dem Katalog bei
   Raumeintritt und beim Sprachwechsel. Erst wenn die Kollisionsprüfung
   durchläuft, diese Kombination als abgenommen werten.


Der Rückweg in der vorhandenen Leuchtturm-Regression verwendet die
Hafennotiz nach dem Aufheben. Ein gleiches Ergebnis für eine **im Raum
verbliebene** umbenannte Notiz folgt daraus nicht. Dafür muss ein eigener
Test nach Rückkehr die sichtbare Bezeichnung erneut abfragen. Wenn der
Autorenablauf einen raumübergreifend enthüllten Namen verlangt, genügt
beim Export der zuletzt gewählte Namensindex pro tatsächlich
umbenanntem Objekt: beim Eintritt diesen Namen wiederherstellen, beim
Sprachwechsel nicht durch den ursprünglichen Katalognamen ersetzen.
Mehrere mögliche Namen desselben Objekts dürfen nicht zu einem
einzigen Wahrheitswert zusammenfallen. Das ist zunächst ein
Nachweisentwurf, kein neuer Editor-Schalter.

Für Eingabetext sind zwei Dinge getrennt zu prüfen. `setObjectName`
liest [den String aus dem Spielskript](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L1940-L1943).
Die vorgesehene Satzzeile expandiert **Verb, bis zu zwei Objektbezeichnungen
und Präposition zusammen**. Im v6-Renderer ist der dafür verwendete
[Puffer 270 Bytes groß](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/string.cpp#L1212-L1225);
der [Objektname wird beim Rendern expandiert](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/string.cpp#L1690-L1707).
Die bisher wiederverwendete 160-Zeichen-Prüfung ist damit weder die
native Namensgrenze noch eine Prüfung für den vollständigen Satz.
Belege lange tatsächlich kodierbare Namen mit der normalen Satzzeile
und die Glyphen für „Ölstand“ mit dem im Projekt eingebundenen Zeichensatz.
Eine nachgewiesene Grenze als Satz-/Zeichensatzgrenze erklären, nicht
als willkürliche Zeichenanzahl im neuen Editor.

## Nachweis für die Hafen-Notiz, 05.12.2026

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47555895742)
legte die Aktion im normalen Interaktionsformular an, speicherte das
Projekt, öffnete es wieder, änderte „Signalhinweis“ zu „Signalplan“ und
exportierte nach dem erneuten Öffnen. [ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47555741722)
prüfte eine unabhängig erstellte, **bytegleiche** Projektdatei und Ausgabe.
Der ZIP-SHA-256 lautet
`4afd0de902d26d5df11cf93b73d332487d94a2e276d3b1c3f06ceb77b38fdbac`;
beide verlinkten Spieldateien und die gespeicherte Projektdatei stimmen
ebenfalls exakt überein. „Signalplan“ blieb nach einem nativen
Spielstand-Neustart und als mitgeführter Gegenstand nach der Rückkehr
sichtbar (jeweils 0 abweichende Textpixel). Der getrennte normale
Regressionstest spielte beide ursprünglichen Endläufe mit genau diesen
Spieldateien. Das ist noch keine Freigabe für fest im Raum verbliebene
oder gleichzeitig lokalisierte Gegenstände.

## Gemeinsamer Nachweis mit Sprachwahl, 05.12.2026

Ein gespeichertes Leuchtturm-Projekt mit deutschem und englischem
Sprachkatalog **ohne** Sprachaufnahmen stellte in der ersten
[ScummVM-Probe](https://github.com/nauen/adventure_studio/actions/runs/47559279849)
beide sichtbaren Sprachschalter nicht dar. Der Spiellauf war intakt;
die bisherige grafische Wahl war an Sprachvarianten in Tonaufnahmen
gekoppelt. Der normale Studio-Export verwendet für mehrsprachige
Kataloge innerhalb des bereits geprüften Bildschirmlayouts nun
dieselben Sprachschalter mit und ohne Aufnahmen. Umfangreichere
Kataloge behalten ihre bisherige Bedienung und bleiben separat offen.

Im [Stock-ScummVM-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/47559475439)
zeigt die Satzzeile vor der Enthüllung „Close Notiz“ bzw. „Close
Hafennotiz“. Danach bleibt „Close Signalplan“ in beiden Sprachen und
nach Laden eines echten Spielstands exakt sichtbar (0 abweichende
Pixel). Die andere Beschriftung reagiert weiterhin: „Close the exit“
wird zu „Close Kellertor“. Die sichtbare deutsche Auswahl blieb
markiert. Dieser getrennte native Versuch nutzte die normale
Studio-Datei und den normalen Export, aber keine Browser-Eingaben.
Sein ZIP-SHA-256 lautet
`e38cc10b28b767bd845cc104769f11ac8832dc725d8815d0bed2e537ce111f48`.

## Fest im Raum vorhandenes Objekt nach der Rückkehr

Im selben Ablauf benennt die Notiz auch den vorhandenen Ausgang von
„the exit“ zu „Signalsteg“ um. Der Ausgang bleibt im Hafen. Vor der
Korrektur konnte ScummC das später deklarierte Ziel nicht auflösen.
Die Aktion benutzt jetzt die vorhandenen Objektdeklarationen und
eine native gespeicherte Auswahl der zuletzt verwendeten Benennung.
[Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47558986167)
bestätigt den neuen Namen auf der Rückkehr (0 abweichende Textpixel),
den Namen der getragenen Notiz nach Rückkehr und echtem Laden sowie
beide unveränderten Endläufe. [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47561490397/artifacts/15951205171)
hat beide Schritte im normalen Studio angelegt bzw. geändert, gespeichert,
nach erneutem Öffnen einzeln angezeigt und den Export heruntergeladen.
Beim Abgleich mit dem unabhängig erzeugten und gespielten ScummVM-Export
stimmten Projektdatei, ZIP und beide Spieldateien bytegenau überein.
Beide ZIPs haben den SHA-256
`beff450d2734d4637a74d9b191b6a6ad99f29b5bc92574db86e15626dcc0fdd8`.
