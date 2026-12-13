# Mehrere sichtbare Bildzustände eines Raumobjekts

**2-V6: auf dem Arbeitszweig implementiert, noch nicht abgenommen.** Eine Tür,
Anzeige oder Maschine soll mehr als drei unterschiedliche Zustände zeigen
können, ohne sie durch mehrere sich überlagernde Objekte nachbauen zu
müssen. Bisher gab es im Studio nur Grundbild, offenes Bild und drittes Bild.
Der Arbeitszweig erweitert den normalen Objektbildeditor.

## Belegte Grenze, noch nicht im Referenzspiel geprüft

- Der [gepinnte Parser](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L859-L896)
  liest eine Liste von Bildern mit optional jeweils eigenen Masken.
  Der [Writer](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_roobj.c#L1194-L1243)
  schreibt die Anzahl und iteriert über die Bildblöcke. Der [Bild-Tag](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_roobj.c#L1259-L1266) verwendet allerdings `0 + Index` als einzelnes ASCII-Zeichen. Ab zehn entstehen Zeichen wie `:` statt der von ScummVM erwarteten Hex-Ziffer. Der [Linker](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_ld.c#L669-L694) schreibt diese Bild-Tags unverändert weiter.
- Die [feste klassische ScummVM-Bildtabelle](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/object.cpp#L1377-L1425)
  reicht von IM00 bis IM10 (hexadezimal, Zustand 16). Ein 8-Bit-Zustandswert
  bedeutet nicht, dass der Interpreter 255 sichtbare Bilder adressieren kann.
  Zustand 0 bleibt ausgeblendet. Der gepinnte, unveränderte ScummC-Exportweg ist daher auf sichtbare Zustände 1–9 begrenzt, obwohl der Interpreter mehr Tags kennt. Die obere exportierbare Grenze noch mit echten Linkerdaten und ScummVM bestätigen.
- Die Grenze auf drei sichtbare Bilder liegt in Studio-Speicherung, Editor,
  Uploadprüfung und Writer; eine vierte Sonderbehandlung würde nur die
  künstliche Grenze verschieben. Masken je Bild bleiben von der Anzahl
  der Bilder getrennt.

## Kleinste vollständige Lösung

Die vorhandene Objektbildbearbeitung als eine Liste zugänglicher
Bildzustände verwenden. Bilder hinzufügen, einzeln ersetzen und für
Interaktion oder Bedingung wie bisher einen Zustand wählen. Beim Entfernen
eines verwendeten Zustands auf die Referenz hinweisen, statt die Logik
durch stilles Umnummerieren zu ändern. Keine neue Expertenansicht und
keine weitere Uploadbox pro Bild. Vorhandene Größen-, Paletten- und
Maskenprüfung auf die Liste anwenden. Alte Projekte und Exportdateinamen
für die ersten drei Zustände unverändert lassen. Zahlencodes und
Rätselbedingungen nicht mit der Menge vorhandener Bilddateien verwechseln:
Vorhandene rein logische Zustandswerte auf Verträglichkeit separat prüfen.

## Nachweis

An einem normalen Station-7-Objekt vier unterscheidbare Bilder anlegen,
das vierte in vorhandenen Interaktionsschritten setzen und abfragen,
am Desktop speichern, bei 430 px neu öffnen und bytegleich exportieren.
Im unveränderten ScummVM zum vierten Bild schalten, einen zugehörigen
Bedingungszweig auslösen und zu einem der alten Bilder zurückschalten.
Die vorhandene Maske eines anderen Zustands, Kontrollspielstand und beide
Enden bleiben intakt; ungültige Verweise ändern das Projekt nicht.
Zusätzlich den tatsächlich höchsten zulässigen sichtbaren Index und
die Abweisung des ersten Index außerhalb der Bildtabelle gezielt testen,
bevor der Umfang als belegt gilt.
