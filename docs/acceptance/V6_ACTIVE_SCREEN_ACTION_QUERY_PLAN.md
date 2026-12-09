# Die Spielaktion unter dem Mauszeiger als Spielwert verwenden

Eine Autorin möchte in einer Erklärung oder einer Eingabesequenz auf die
wirklich anklickbare Aktion reagieren, über der der Zeiger steht. Nicht
die Beschriftung prüfen: Ein umbenanntes oder als Bild gezeichnetes Verb
behält seine Kennung; eine ausgeblendete oder gesperrte Aktion gilt nicht
als Treffer. Ein leerer Bildpunkt soll den vorherigen Spielwert durch 0
ersetzen.

- [ScummC `getVerbAt(x,y)`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L297-L298)
  nimmt Bildschirmkoordinaten. [Der v6-Interpreter](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L1711-L1718)
  liefert die tatsächliche Spielverb-ID, nicht den Listenplatz.
  [Der native Treffertest](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/verbs.cpp#L976-L1001)
  überspringt gesperrte, ausgeblendete und gespeicherte Menüeinträge.
- [Bildschirm- und Weltkoordinaten](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/scumm.cpp#L2842-L2848)
  nicht vermischen: Für das Spielmenü `VAR_MOUSE_X/Y` verwenden,
  nicht `VAR_VIRT_MOUSE_X/Y`. Wiedergabe in einer breiten gescrollten Szene
  darf denselben Punkt auf der Spielleiste weiterhin gleich ermitteln.
- Normale Bedienung bei den Aktionen, die etwas in einen Spielwert speichern.
  Bestehende Spielwerte und Zielauswahl verwenden. Keine numerischen Opcode-
  Parameter und keinen Modus für Entwickler. Den kleinsten vollständigen
  Pfad „unter dem Mauszeiger“ zuerst testen. Eingetippte Bildkoordinaten,
  Überlappungsfälle und das getrennte native Weltobjekt-Abfragen bleiben
  offene Varianten; nicht als abgedeckt ausweisen.

## Konkrete Abnahme

In Station 7 startet das Statuspult unabhängig von der eigentlichen
Mausaktion eine verzögerte Messung. Der Test bewegt den Zeiger auf eine
vorhandene Aktion, ohne sie anzuklicken. Eine vorhandene Raummeldung zeigt
den gespeicherten Wert oder die richtige benannte Konsequenz. Dieselben
Bildschirmkoordinaten liefern nach Sperren des Verbs 0 statt der vorherigen
ID. Über eine freie Fläche ist der Wert ebenfalls 0. Das Spiel soll auf
denselben Klick wie früher reagieren, wenn der Spieler tatsächlich klickt.
Normal im Studio speichern und bei 430 px öffnen; unverändertes ScummVM,
beide Station-7-Enden und vorhandener Kontrollspielstand. Das ist zunächst
eine bewusst rote Abnahme, kein fertiges Feature.

## Nachweis im regulären Studio

Station 7 speichert die aktive Bildschirmaktion in einem benannten
Spielwert, ohne sie auszulösen. Unverändertes ScummVM bestätigt einen
Treffer, 0 an derselben Stelle bei gesperrter Aktion, den erneuten Treffer
nach Freigabe und 0 über freier Fläche. Beide Enden und der bestehende
Kontrollspielstand bleiben erhalten.

Das Studio-Projekt wurde am Desktop gespeichert und bei 430 px wieder
geöffnet. Beide Exportarchive sind bytegleich (SHA-256
`5560fcd735a5d4049161435eb47db44650fbae668ad86f1a3b5dd4331f10ede5`); ihre Spieldateien stimmen mit den
im Lauf geprüften Dateien überein. [Prüfartefakt](https://github.com/nauen/adventure_studio/actions/runs/48401735175/artifacts/16334433757).
